FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    HOST=0.0.0.0 \
    PORT=3000 \
    OPENBLAS_NUM_THREADS=1 \
    OMP_NUM_THREADS=2 \
    DATABASE_URL=sqlite:////app/state/predictions.sqlite3 \
    TEST_DATA_PATH=/app/state/KDDTest+.txt

WORKDIR /app

# Keep one dependency list. Plot generation and tests stay in the development environment.
COPY requirements.txt ./
RUN --mount=type=secret,id=pip_ca \
    if [ -f /run/secrets/pip_ca ]; then export PIP_CERT=/run/secrets/pip_ca; fi \
    && sed '/^# Model evaluation and tests/,$d' requirements.txt > /tmp/serving.txt \
    && pip install --no-cache-dir --no-compile --only-binary=:all: -r /tmp/serving.txt \
    && rm /tmp/serving.txt \
    && useradd --create-home --uid 10001 app \
    && install -d -o app -g app /app/state

# The allowlist supplies runtime files. Keep this layer separate to cache dependencies.
COPY --chown=10001:10001 . .

USER app
EXPOSE 3000
HEALTHCHECK --start-period=30s --interval=30s --timeout=4s --retries=3 \
    CMD python -c 'import os, urllib.request; urllib.request.urlopen("http://127.0.0.1:" + os.environ["PORT"] + "/health", timeout=3).close()'
CMD ["python", "-m", "backend"]
