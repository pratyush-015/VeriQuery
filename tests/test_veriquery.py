"""Integration tests run the actual MiniLM and RoBERTa weights, including abstention."""

from io import BytesIO

import numpy as np
import pymupdf
import pytest
from docx import Document
from fastapi.testclient import TestClient

from app.db import Store
from app.main import SAMPLE, SAMPLE_QUESTION, app
from app.parsing import sections, windows


@pytest.fixture(scope="module")
def api():
    with TestClient(app) as client:
        yield client


def lease(rent):
    doc = Document()
    doc.add_heading("Rental agreement", 0)
    doc.add_heading("Clause 1. Payment", 1)
    doc.add_paragraph(
        f"The monthly rent is {rent}. Payment is due on the fifth day of each month."
    )
    doc.add_heading("Clause 2. Termination", 1)
    doc.add_paragraph(
        "Either party may terminate this agreement by providing 45 days of written notice."
    )
    doc.add_heading("Clause 3. Security deposit", 1)
    doc.add_paragraph("A refundable security deposit of $2,000 is required on signing.")
    doc.add_heading("Clause 4. Property", 1)
    table = doc.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "Property address"
    table.cell(0, 1).text = "78 Oak Lane, Brighton"
    data = BytesIO()
    doc.save(data)
    return data.getvalue()


def query(api, question, key="sample"):
    r = api.post("/query", json={"document_id": key, "question": question})
    assert r.status_code == 200, r.text
    result = r.json()
    passages = result["passages"]
    scores = [p["cosine"] for p in passages]
    assert 0 < len(scores) <= 3 and scores == sorted(scores, reverse=True)
    sources = [p for p in passages if p["highlight"]]
    if result["decision"] == "answered":
        assert len(sources) == 1
        start, end = sources[0]["highlight"]
        assert result["answer"] == sources[0]["text"][start:end]
        assert 0.2 <= result["confidence"] <= 1
    else:
        assert (
            result["decision"] == "unknown" and not sources and result["answer"] is None
        )
    return result


@pytest.mark.parametrize(
    "question,expected,page",
    [
        (SAMPLE_QUESTION, "$75 per day", 3),
        ("How much can I spend on meals per day?", "$75", 3),
        (
            "When must I submit my expense report?",
            "within 30 days of returning from a business trip",
            4,
        ),
        ("What is the nightly hotel rate cap?", "$180", 2),
        ("What is the mileage reimbursement rate?", "$0.67 per mile", 3),
        ("Who approves international trips?", "finance director", 2),
    ],
)
def test_pdf_answers(api, question, expected, page):
    result = query(api, question)
    assert len(result["passages"]) == 3
    assert result["answer"] == expected
    assert next(p for p in result["passages"] if p["highlight"])["page"] == page


@pytest.mark.parametrize(
    "question",
    [
        "What is the dental allowance?",
        "Who is the CEO?",
        "What is the train fare limit?",
        "How much paid leave do employees get?",
    ],
)
def test_missing_answers(api, question):
    assert query(api, question)["decision"] == "unknown"


def test_cosine_ranking_and_uploaded_pdf(api):
    r = api.post("/upload", files={"file": ("copy.PDF", SAMPLE.read_bytes())}).json()
    index = app.state.store.get(r["document_id"])
    assert index.matrix.shape == (r["num_chunks"], 384)
    assert np.allclose(np.linalg.norm(index.matrix, axis=1), 1)
    vector = app.state.pipeline.retriever.embed([SAMPLE_QUESTION])[0]
    scores = (index.matrix @ vector) / (
        np.linalg.norm(index.matrix, axis=1) * np.linalg.norm(vector)
    )
    res = query(api, SAMPLE_QUESTION, r["document_id"])
    assert [p["passage"] - 1 for p in res["passages"]] == np.argsort(-scores)[
        :3
    ].tolist()
    assert res["answer"] == api.get("/sample").json()["result"]["answer"]


def test_docx_isolation_and_deletion(api):
    def upload(rent):
        r = api.post("/upload", files={"file": ("lease.docx", lease(rent))}).json()
        assert r["pages"] is None
        return r["document_id"]

    a, b = upload("$1,250"), upload("$875")
    assert a != b
    assert query(api, "How much is the monthly rent?", a)["answer"] == "$1,250"
    assert query(api, "How much is the monthly rent?", b)["answer"] == "$875"
    assert query(api, "How much is the security deposit?", a)["answer"] == "$2,000"
    assert (
        query(
            api, "How much notice must the tenant give to terminate the agreement?", a
        )["answer"]
        == "45 days"
    )
    assert query(api, "When does the lease expire?", a)["answer"] is None
    data = api.post("/document", json={"document_id": a}).json()
    assert any("78 Oak Lane, Brighton" in p["text"] for p in data)
    assert api.post("/remove", json={"document_id": a}).status_code == 204
    assert api.post("/document", json={"document_id": a}).status_code == 404
    assert api.post("/document", json={"document_id": b}).status_code == 200


def test_rejections(api):
    with pymupdf.open() as pdf:
        pdf.new_page()
        empty = pdf.tobytes()
        locked = pdf.tobytes(
            encryption=pymupdf.PDF_ENCRYPT_AES_256, owner_pw="owner", user_pw="locked"
        )
    for name, data in [
        ("a.pdf", b"bad"),
        ("a.docx", b"bad"),
        ("a.doc", b"old"),
        ("empty.pdf", empty),
        ("locked.pdf", locked),
    ]:
        assert api.post("/upload", files={"file": (name, data)}).status_code == 422
    assert (
        api.post(
            "/upload", files={"file": ("big.pdf", b"x" * (10 * 1024**2 + 1))}
        ).status_code
        == 413
    )
    assert api.post("/query", json={"question": "Hello"}).status_code == 422
    assert (
        api.post("/query", json={"question": " ", "document_id": "sample"}).status_code
        == 422
    )
    assert (
        api.post(
            "/query", json={"question": "Hello", "document_id": "missing"}
        ).status_code
        == 404
    )


def test_small_pdf_and_skipped_page(api):
    with pymupdf.open() as pdf:
        pdf.new_page()
        pdf.new_page().insert_text((72, 72), "The central office is located in Mumbai.")
        r = api.post("/upload", files={"file": ("one.pdf", pdf.tobytes())}).json()
    assert r["skipped_pages"] == [1]
    res = query(api, "Where is the central office located?", r["document_id"])
    assert len(res["passages"]) == 1 and res["passages"][0]["page"] == 2
    assert res["answer"] == "Mumbai"


def test_boundaries_and_long_clause():
    blocks = [
        ("Section 1. Costs", False),
        ("There is no fee.", False),
        ("Section 2. Term", False),
        ("One year.", False),
    ]
    assert list(sections(blocks)) == [
        ("Section 1. Costs", "There is no fee."),
        ("Section 2. Term", "One year."),
    ]
    text = " ".join("word" + str(i) for i in range(1000))
    parts = list(windows(text, []))
    assert len(parts) > 1 and max(map(len, parts)) <= 900
    assert set(text.split()) == set(" ".join(parts).split())


def test_expiry_and_capacity(monkeypatch):
    monkeypatch.setattr("app.db.monotonic", lambda: 100)
    store = Store("demo", limit=1, ttl=10)
    a = store.put("a")
    b = store.put("b")
    assert store.get(a) is None and store.get(b) == "b"
    monkeypatch.setattr("app.db.monotonic", lambda: 111)
    store.expire()
    assert store.get(b) is None and store.get("sample") == "demo"
