# syntax=docker/dockerfile:1
FROM node:22-bookworm-slim AS node
FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HF_HUB_OFFLINE=1 \
    TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=2 HOME=/home/user
WORKDIR /home/user/app
COPY --chown=1000:1000 . .
# Mount Node for compilation only. CPU inference uses the bundled weights offline.
RUN --mount=type=bind,from=node,source=/usr/local,target=/node \
    useradd --no-create-home -u 1000 user && chown user:user /home/user && \
    (cd frontend && export PATH="/node/bin:$PATH" && npm ci --no-audit --no-fund && npm run build && npm cache clean --force && rm -rf node_modules) && \
    pip install --no-compile --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.8.0+cpu && \
    pip install --no-compile --no-cache-dir -r requirements.txt && \
    python scripts/download_models.py
USER user
EXPOSE 7860
HEALTHCHECK --start-period=60s --interval=30s CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:7860/health', timeout=5)"
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "7860", "--workers", "1"]
