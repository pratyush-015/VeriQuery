from dataclasses import dataclass
from pathlib import Path

import numpy as np
import torch

from .embeddings import Retriever
from .llm import Reader
from .parsing import DocumentError, Passage, parse

ROOT = Path(__file__).resolve().parents[1]
MIN_CONFIDENCE = 0.20
MIN_COSINE = 0.20


@dataclass
class Index:
    filename: str
    passages: list[Passage]
    matrix: np.ndarray
    pages: int | None
    skipped: list[int]

    def metadata(self, key):
        return {
            "document_id": key,
            "filename": self.filename,
            "pages": self.pages,
            "num_chunks": len(self.passages),
            "skipped_pages": self.skipped,
        }


class Pipeline:
    def __init__(self):
        torch.set_num_threads(2)
        self.retriever = Retriever(ROOT / "models/mini")
        self.reader = Reader(ROOT / "models/qa")

    def index(self, name, data):
        tokenizers = [
            (self.retriever.encoder.tokenizer, 205),
            (self.reader.tokenizer, 340),
        ]
        passages, pages, skipped = parse(data, Path(name).suffix.lower(), tokenizers)
        # Ignore list markers for similarity. Preserve the original excerpt and offsets.
        texts = [f"{p.title}\n{p.text.lstrip('◦•▪ ')}".strip() for p in passages]
        return Index(name, passages, self.retriever.embed(texts), pages, skipped)

    def query(self, index, question):
        if not question.strip() or any(
            len(t(question, verbose=False).input_ids) > 100
            for t in (self.reader.tokenizer, self.retriever.encoder.tokenizer)
        ):
            raise DocumentError("Ask a shorter, specific question (up to 100 tokens).")
        matches = self.retriever.search(question, index.matrix)
        excerpts = []
        for i, cosine in matches:
            p = index.passages[i]
            excerpts.append(
                {
                    "passage": i + 1,
                    "page": p.page,
                    "title": p.title,
                    "text": p.text,
                    "cosine": cosine,
                    "highlight": None,
                }
            )
        guesses = self.reader.read(question, [e["text"] for e in excerpts])
        candidates = [
            (s.confidence * e["cosine"], k, s)
            for k, (e, s) in enumerate(zip(excerpts, guesses))
            if s and s.confidence >= MIN_CONFIDENCE and e["cosine"] >= MIN_COSINE
        ]
        answer, confidence = None, None
        if candidates:
            _, k, best = max(candidates)
            excerpts[k]["highlight"] = [best.start, best.end]
            answer = excerpts[k]["text"][best.start : best.end]
            confidence = best.confidence
        return {
            "question": question,
            "decision": "answered" if answer else "unknown",
            "answer": answer,
            "confidence": confidence,
            "passages": excerpts,
        }
