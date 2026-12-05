FROM python:3.14-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
COPY requirements*.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ARG SOURCE_COMMIT=UNAVAILABLE_IN_IMAGE
LABEL org.opencontainers.image.source="https://github.com/MasabTahir732/nvda-23i-0006"
LABEL org.opencontainers.image.revision=${SOURCE_COMMIT}
ENV SOURCE_COMMIT=${SOURCE_COMMIT} PYTHONUNBUFFERED=1 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 DVC_NO_ANALYTICS=1 DVC_SITE_CACHE_DIR=/tmp/dvc-site-cache MLFLOW_DISABLE_AGENT_HINT=1 GIT_PYTHON_REFRESH=quiet
RUN python -m dvc init --no-scm -f && python -m dvc remote add -f -d packaged artifacts/dvc-store && python -m dvc pull && mkdir -p /data && cp data/nvda.csv /data/nvda.csv
EXPOSE 8000
CMD ["python", "-m", "src.api"]
