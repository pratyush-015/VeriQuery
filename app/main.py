import asyncio
import base64
from contextlib import asynccontextmanager, suppress
from dataclasses import asdict
from pathlib import Path
from threading import Lock

import pymupdf
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .db import Store
from .rag import ROOT, DocumentError, Pipeline

SAMPLE = ROOT / "sample/Travel & Expense Policy.pdf"
SAMPLE_QUESTION = "What is the daily meal allowance?"
MAX_BYTES = 10 * 1024**2
# PyMuPDF isn't thread-safe. Bound CPU and memory use to one inference at a time.
compute = Lock()


def cover(data):
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        p = doc[0]
        scale = min(560 / max(p.rect.width, 1), 760 / max(p.rect.height, 1), 2)
        image = p.get_pixmap(matrix=pymupdf.Matrix(scale, scale), annots=False)
        return base64.b64encode(image.tobytes("jpeg")).decode()


async def cleanup(store):
    while True:
        await asyncio.sleep(60)
        store.expire()


@asynccontextmanager
async def lifespan(app):
    pipeline = Pipeline()
    data = SAMPLE.read_bytes()
    index = pipeline.index(SAMPLE.name, data)
    app.state.pipeline = pipeline
    app.state.store = Store(index)
    app.state.example = dict(
        **index.metadata("sample"),
        cover=cover(data),
        result=pipeline.query(index, SAMPLE_QUESTION),
    )
    task = asyncio.create_task(cleanup(app.state.store))
    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task


app = FastAPI(title="VeriQuery", lifespan=lifespan)


@app.middleware("http")
async def limits(request, call_next):
    if request.method == "POST":
        size = request.headers.get("content-length", "")
        if not size.isdecimal():
            return JSONResponse(
                {"detail": "Content-Length is required."}, status_code=411
            )
        limit = MAX_BYTES + 65536 if request.url.path == "/upload" else 16384
        if int(size) > limit:
            return JSONResponse(
                {"detail": "Request too large. Files must be at most 10 MB."},
                status_code=413,
            )
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    if request.method == "POST":
        response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(DocumentError)
async def invalid_document(request, exc):
    return JSONResponse({"detail": str(exc)}, status_code=422)


@app.get("/health")
def health():
    return {"ready": True, "embedding_dimension": 384, "top_k": 3}


@app.get("/sample")
def sample():
    return app.state.example


@app.get("/sample.pdf")
def sample_pdf():
    return FileResponse(SAMPLE, media_type="application/pdf")


@app.post("/upload")
def upload_document(file: UploadFile):
    name = Path((file.filename or "").replace("\\", "/")).name[-200:]
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "Please choose a file up to 10 MB.")
    with compute:
        index = app.state.pipeline.index(name, data)
        try:
            image = cover(data) if index.pages else None
        except (RuntimeError, ValueError, OverflowError, OSError):
            image = None  # A rendering failure should not discard readable text.
    key = app.state.store.put(index)
    return dict(**index.metadata(key), cover=image, excerpt=index.passages[0].text)


class DocumentRequest(BaseModel):
    document_id: str = Field(min_length=1, max_length=60)

    def lookup(self):
        index = app.state.store.get(self.document_id)
        if index is None:
            raise HTTPException(
                404, "This document has expired. Please upload it again."
            )
        return index


class QueryRequest(DocumentRequest):
    question: str = Field(min_length=1, max_length=500)


@app.post("/query")
def query_document(req: QueryRequest):
    with compute:
        return app.state.pipeline.query(req.lookup(), req.question.strip())


@app.post("/document")
def read_document(req: DocumentRequest):
    return [asdict(p) for p in req.lookup().passages]


@app.post("/remove", status_code=204)
def remove_document(req: DocumentRequest):
    app.state.store.remove(req.document_id)


dist = ROOT / "frontend/dist"
if dist.is_dir():
    app.mount("/", StaticFiles(directory=dist, html=True), name="ui")
