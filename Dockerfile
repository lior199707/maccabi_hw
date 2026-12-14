# syntax=docker/dockerfile:1
FROM --platform=linux/amd64 python:3.12-slim AS builder

COPY --from=ghcr.io/astral-sh/uv:0.11.21 /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-install-project


FROM --platform=linux/amd64 python:3.12-slim AS final

# Must match the EMBEDDING_MODEL / RERANKER_MODEL settings used at runtime.
ARG EMBEDDING_MODEL=BAAI/bge-m3
ARG RERANKER_MODEL=BAAI/bge-reranker-v2-m3

WORKDIR /app

# Named volumes inherit the ownership of the image directory they are first mounted on,
# so the mount points must exist and belong to the runtime user before USER is set.
RUN useradd --no-create-home --shell /bin/false appuser \
 && mkdir -p /artifacts /models /work \
 && chown appuser:appuser /artifacts /models /work

COPY --from=builder /app/.venv /app/.venv

ENV PATH="/app/.venv/bin:${PATH}" \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/models/huggingface

USER appuser

# Bake the model weights into the image (the only step that needs internet for the models).
# Before the source copy, so code changes do not trigger a multi-gigabyte re-download.
RUN python -c "from sentence_transformers import CrossEncoder, SentenceTransformer; \
SentenceTransformer('${EMBEDDING_MODEL}', device='cpu'); \
CrossEncoder('${RERANKER_MODEL}', device='cpu')"

COPY app/ ./app/

CMD ["python", "-m", "app.main"]
