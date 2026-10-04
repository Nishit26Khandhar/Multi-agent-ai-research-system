FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Model cache lives in a fixed folder so we can bake the models into the image.
ENV HF_HOME=/opt/hf-cache \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

COPY requirements.txt .

# CPU-only torch first. The default torch wheel pulls ~2GB of CUDA libraries
# you do not need, which makes builds slow and can fill the disk.
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu \
    && pip install --no-cache-dir -r requirements.txt

# Download both models NOW (build time), not on the first request.
# Otherwise the container looks "unhealthy" while it downloads them.
RUN python -c "from sentence_transformers import SentenceTransformer, CrossEncoder; \
SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2'); \
CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2')"

COPY src/ ./src

# chroma_db must exist and belong to appuser BEFORE the volume is mounted.
# If it does not, Docker creates it as root and Chroma cannot write to it.
RUN useradd -m appuser \
    && mkdir -p /app/src/chroma_db \
    && chown -R appuser:appuser /app /opt/hf-cache
USER appuser

WORKDIR /app/src

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=10s --start-period=180s --retries=5 \
    CMD curl -f http://localhost:8000/health || exit 1

CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
