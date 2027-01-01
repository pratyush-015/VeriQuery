---
title: VeriQuery
emoji: 📄
colorFrom: purple
colorTo: indigo
sdk: docker
app_port: 7860
models:
  - sentence-transformers/all-MiniLM-L6-v2
  - deepset/roberta-base-squad2
---

# VeriQuery
<<<<<<< HEAD
A system that uses Large Language Models (LLMs) to process natural language queries and retrieve relevant information from large unstructured documents such as policy documents, contracts, and emails.
Learnt about RAG, LLMs, chunking and embeddings here.
=======
>>>>>>> 89d7f83 (functional and deployable)

Ask a factual question about an English PDF or Word document. VeriQuery returns an answer copied directly from an indexed passage, highlights its source and shows up to three passages ranked by meaning. If no answer passes the filters, the passages remain available for review.

## Try the sample

The opening example uses the four-page fictional [Travel & Expense Policy](sample/Travel%20%26%20Expense%20Policy.pdf). The server indexes the actual PDF and computes the first answer when it starts. Every subsequent search runs through the same pipeline. Try these questions or upload your own document.

| Question | Expected result |
| --- | --- |
| What is the daily meal allowance? | $75 per day, page 3 |
| What is the nightly hotel rate cap? | $180, page 2 |
| Who approves international trips? | finance director, page 2 |
| When must I submit my expense report? | within 30 days of returning from a business trip, page 4 |
| What is the dental allowance? | No confident answer |

Click **View in document** to see the surrounding indexed text. The sample viewer also links to the original PDF. Word citations use passage numbers because page boundaries vary by renderer.

## Run with Docker

Use Docker with BuildKit on Linux x86-64 or Docker Desktop. A 2-core CPU with 4 GB available RAM and several GB of free disk space is recommended. No GPU, model API key or vector database is required. The first build downloads dependencies and about 590 MB of model weights.

```sh
docker build -t veriquery .
docker run --rm -p 127.0.0.1:7860:7860 veriquery
```

Open [VeriQuery](http://localhost:7860) after startup. The built container includes the frontend, tokenizers and models. It can answer questions without internet access. On ARM hosts, use Docker's linux/amd64 emulation or a native Python environment with compatible CPU PyTorch wheels.

## Deploy on Hugging Face Spaces

1. Create a [new Space](https://huggingface.co/new-space) with Docker, the blank template and free CPU Basic hardware. Choose private visibility for personal testing. Public visibility lets anyone use the upload endpoint and read the repository.
2. Extract the project ZIP. Put the **contents** of the VeriQuery folder at the repository root. Include this README with its configuration block, Dockerfile, .dockerignore, requirements.txt, app, scripts, sample and frontend. Do not upload the ZIP itself, personal documents, virtual environment, node_modules or model cache.
3. Commit the files to the Space. Its builder installs the CPU dependencies, verifies public model files and builds React. Check build logs, then the App tab. Verify the sample and one new upload before sharing.
4. The app listens on port 7860. A sleeping free Space may need time to wake. Restarting it clears the temporary indexes. Hosting availability, quotas and visibility options follow the provider's current terms.

A public demo processes untrusted documents on a shared server. Use non-sensitive files. For wider public use add per-user rate limits and isolate document parsing. This single-worker version is designed for a portfolio demo.

## Run from source

Use Python 3.12 and Node.js 22 on x86-64 Linux. Run these commands in the project root. On Windows activate the environment with `.\.venv\Scripts\Activate.ps1` in PowerShell. On macOS, skip the Linux CPU wheel command and install the OS-compatible PyTorch package through requirements.txt.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.8.0+cpu
python -m pip install -r requirements-dev.txt
python scripts/download_models.py
npm --prefix frontend ci
npm --prefix frontend run build
python -m uvicorn app.main:app --host 127.0.0.1 --port 7860 --workers 1
```

Open [the UI](http://localhost:7860) or [interactive API docs](http://localhost:7860/docs). Rebuild after frontend changes. Keep one worker so uploads and queries use the same in-memory store. The model download script verifies SHA-256 checksums in `scripts/models.sha256`. It tries pinned Hugging Face revisions first and only accepts byte-identical files on retry.

## How the answer is selected

1. **Parse and split.** PyMuPDF reads text blocks by page. python-docx reads paragraphs, headings and table rows in document order. Numbered sections, clause headings, lists and Word styles guide splitting. Long clauses prefer sentence breaks with overlapping word windows as a fallback.
2. **Retrieve.** [MiniLM](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) encodes passage text with headings and the question using Sentence Transformers. Embeddings have 384 dimensions and unit length. NumPy ranks the dot products, equivalent to cosine similarity, and selects up to three passages. Retrieval rank stays visible even when a lower-ranked passage supplies the answer.
3. **Extract.** The [RoBERTa SQuAD 2 reader](https://huggingface.co/deepset/roberta-base-squad2) evaluates the question against each passage separately. It considers spans of up to 48 tokens. The confidence score multiplies the selected start and end probabilities. The span must beat the model's no-answer score, reach 0.20 confidence and have at least 0.20 cosine similarity. Among eligible spans, the highest product of confidence and similarity wins.
4. **Verify.** The answer is sliced from the normalized source with character offsets. PDF whitespace and line breaks may be normalized. A confidence value measures model preference for the span. It does not measure the probability that the answer is correct.

## API and document lifetime

| Method and route | Behavior |
| --- | --- |
| GET /health | Returns readiness after both models load |
| GET /sample | Sample metadata and startup result |
| POST /upload | Multipart field `file`. Returns an opaque `document_id`, passage count and preview |
| POST /query | JSON containing `document_id` and `question`. Returns the decision, answer, confidence and ranked passages |
| POST /document | JSON containing `document_id`. Returns indexed text and source locations |
| POST /remove | JSON containing `document_id`. Deletes an uploaded index |

```sh
curl -s http://localhost:7860/query -H 'Content-Type: application/json' \
  -d '{"document_id":"sample","question":"What is the daily meal allowance?"}'
```

The random document ID grants access to the index. Keep it private. The frontend keeps the ID in tab memory, so refreshing opens the sample again. Upload processing can use a temporary file. The app retains extracted passages and embeddings in memory, with no persistent document database. Removing or replacing a file deletes its index. An index expires after 30 minutes of inactivity and the cleanup task runs every minute. Only the 20 most recently used uploaded indexes are retained. The sample is shared.

## Scope and tests

- Accepted inputs are searchable PDF and modern .docx, up to 10 MiB, 150 PDF pages, 350,000 extracted characters and 600 passages. Save legacy .doc files as .docx. Run OCR separately for scans. Questions are limited to 500 characters and 100 tokens.
- Ask one specific factual question at a time. Headings, multi-column layouts, tables and information spread across clauses can cause misses. The reader may extract a partial phrase, such as a street without the city. Check the supporting passage before relying on the result.
- Run `python -m pytest -q` after downloading models. Tests use real weights and cover expected answers, abstention, full cosine ranking, exact source offsets, DOCX tables, cross-document isolation, expiry, invalid uploads, and long clauses. These are focused regression checks, not a general accuracy benchmark.
- `scripts/sample.py` regenerates the example PDF. The test documents are fictional. No personal résumé is included.
