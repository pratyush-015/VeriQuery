"""Turn document blocks into attributable, token-bounded passages."""

import re
from dataclasses import dataclass
from io import BytesIO
from zipfile import ZipFile

import pymupdf
from docx import Document
from docx.table import Table


class DocumentError(ValueError):
    pass


@dataclass(frozen=True)
class Passage:
    page: int | None
    title: str
    text: str


# Do not consume the clause identifier when starting a new passage.
NUMBER = re.compile(
    r"^(?:(?:clause|section|article|part|chapter)\s+[\w.-]+|\d+(?:\.\d+)+[.)]?|\d+[.)])(?:\s|$)",
    re.IGNORECASE,
)
SPACE = re.compile(r"\s+")
SENTENCE = re.compile(r"(?<=[.!?;])\s+(?=[A-Z0-9(•])")
MAX_CHARS = 350_000
MAX_PASSAGES = 600


def pdf_blocks(data):
    if b"%PDF-" not in data[:1024]:
        raise DocumentError("That file does not appear to be a PDF.")
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        if doc.needs_pass:
            raise DocumentError("Unlock this PDF before uploading it.")
        if len(doc) > 150:
            raise DocumentError("Choose a PDF with at most 150 pages.")
        for n, page in enumerate(doc, 1):
            blocks = []
            for *_, string, _, kind in page.get_text("blocks", sort=True):
                if kind:
                    continue
                current = []
                for line in string.splitlines():
                    line = line.strip()
                    if current and (
                        NUMBER.match(line)
                        or not line
                        or line.startswith(("◦", "•", "▪"))
                    ):
                        blocks.append((" ".join(current), False))
                        current = []
                    if line:
                        current.append(line)
                if current:
                    blocks.append((" ".join(current), False))
            yield n, blocks


def docx_blocks(data):
    with ZipFile(BytesIO(data)) as archive:
        if "word/document.xml" not in archive.namelist():
            raise DocumentError("Please upload a Word document saved as .docx.")
        if (
            len(archive.infolist()) > 2000
            or sum(f.file_size for f in archive.infolist()) > 40_000_000
        ):
            raise DocumentError("This Word document is too large when unpacked.")
    doc = Document(BytesIO(data))
    blocks = []
    for element in doc.iter_inner_content():
        if isinstance(element, Table):
            for row in element.rows:
                blocks.append(
                    (" | ".join(cell.text.strip() for cell in row.cells), False)
                )
        else:
            style = element.style.name if element.style else ""
            for line in element.text.splitlines():
                blocks.append((line, style.startswith(("Heading", "Title"))))
    yield None, blocks


def sections(blocks):
    heading, body = "", []
    size = 0
    for line, styled in blocks:
        line = SPACE.sub(" ", line).strip()
        if not line:
            continue
        numbered = NUMBER.match(line)
        short = len(line) <= 95 and not line.endswith((".", ";", "?", "!"))
        is_title = styled or (
            short and (numbered or line.isupper() or line.endswith(":"))
        )
        bullet = line.startswith(("•", "◦", "▪"))
        if body and (
            numbered or is_title or (bullet and size > 100) or size + len(line) > 500
        ):
            yield heading, " ".join(body)
            body, size = [], 0
            if numbered or is_title:
                heading = ""
        if is_title and len(line) <= 120:
            if heading and not body:
                yield "", heading
            heading = line
        else:
            body.append(line)
            size += len(line)
    if body or heading:
        yield heading if body else "", " ".join(body) if body else heading


def windows(text, tokenizers):
    """Prefer sentence breaks. Split very long sentences with word overlap."""

    def fits(value):
        return len(value) <= 900 and all(
            len(t(value, add_special_tokens=False, verbose=False).input_ids) <= limit
            for t, limit in tokenizers
        )

    remaining = text
    while not fits(remaining):
        low, high = 1, min(900, len(remaining))
        while low < high:
            mid = (low + high + 1) // 2
            if fits(remaining[:mid]):
                low = mid
            else:
                high = mid - 1
        breaks = [
            m.start()
            for m in SENTENCE.finditer(remaining[: low + 1])
            if m.start() > low // 2
        ]
        if breaks:
            end = start = breaks[-1]
        else:
            end = remaining.rfind(" ", low // 2, low + 1)
            if end < 1:
                end = low
            start = remaining.find(" ", max(1, end - 90, end * 3 // 4), end)
            if start < 1:
                start = end
        yield remaining[:end].strip()
        remaining = remaining[start:].lstrip()
    if remaining:
        yield remaining


def parse(data, suffix, tokenizers):
    if suffix not in (".pdf", ".docx"):
        raise DocumentError(
            "Choose a PDF or DOCX file. Save older .doc files as .docx first."
        )
    if not data:
        raise DocumentError("The file is empty.")
    passages, pages, skipped, chars = [], None, [], 0
    try:
        source = pdf_blocks(data) if suffix == ".pdf" else docx_blocks(data)
        records = []
        for pages, blocks in source:
            chars += sum(len(s) for s, _ in blocks)
            if chars > MAX_CHARS:
                raise DocumentError(
                    "This document is too long. Upload a shorter section."
                )
            if pages and not any(s.strip() for s, _ in blocks):
                skipped.append(pages)
            records.append((pages, blocks))
    except DocumentError:
        raise
    except Exception as exc:
        raise DocumentError(
            "Could not read this file. Check the format and remove password protection."
        ) from exc
    for page, blocks in records:
        # A running header and page title immediately above a numbered section
        # should not displace real clauses in the nearest neighbours.
        groups = list(sections(blocks))
        if (
            page
            and len(groups) > 1
            and NUMBER.match(groups[1][0])
            and len(groups[0][1]) < 65
            and not re.search(r"[.!?0-9]", groups[0][1])
            and not NUMBER.match(groups[0][0])
            and not NUMBER.match(groups[0][1])
        ):
            groups.pop(0)
        for title, body in groups:
            if not body.strip():
                continue
            for part in windows(body, tokenizers):
                passages.append(Passage(page, title, part))
                if len(passages) > MAX_PASSAGES:
                    raise DocumentError(
                        "Too many passages. Please upload a shorter document."
                    )
    if not any(re.search(r"\w", p.text) for p in passages):
        raise DocumentError(
            "No readable text found. For scans, run OCR and upload a searchable PDF."
        )
    return passages, pages, skipped
