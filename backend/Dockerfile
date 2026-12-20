FROM python:3.13.13-slim-bookworm@sha256:355bfa66770995d7e9a0da4b3473b44d0cb451f6b56f5615ad9c39e3c4eca03f AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

FROM base AS weights
WORKDIR /build
COPY docker/model.json docker/model.py ./
RUN python model.py
COPY docker/LICENSE-MiniLM.txt /opt/minilm/LICENSE

FROM base AS tools
COPY docker/pip.lock /build/pip.lock
RUN --mount=type=cache,target=/root/.cache/pip \
    python -m pip install --disable-pip-version-check --only-binary=:all: --require-hashes -r /build/pip.lock

FROM tools AS packages
COPY docker/requirements-linux.lock /build/requirements-linux.lock
RUN --mount=type=cache,target=/root/.cache/pip \
    python -m venv --without-pip /opt/venv && \
    python -m pip --python /opt/venv install --disable-pip-version-check \
    --no-compile --only-binary=:all: --require-hashes -r /build/pip.lock -r /build/requirements-linux.lock && \
    /opt/venv/bin/python -m pip check

FROM tools AS runtime
ENV PATH="/opt/venv/bin:$PATH" HOME=/tmp HF_HOME=/tmp/hf HF_HUB_OFFLINE=1 \
    HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=2 \
    MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1
RUN useradd --no-create-home --uid 10001 --home-dir /tmp --shell /usr/sbin/nologin career
WORKDIR /app
COPY --from=packages /opt/venv /opt/venv
COPY --from=weights /opt/minilm /opt/minilm
COPY data/taxonomy/ data/taxonomy/
COPY knowledge_base/ knowledge_base/
COPY src/ src/
COPY backend/app/ backend/app/
COPY backend/container.py backend/container.py
USER 10001:10001
HEALTHCHECK --start-period=90s --interval=10s --timeout=4s --retries=3 \
  CMD ["python","-c","from urllib.request import urlopen;urlopen('http://127.0.0.1:8000/ready',timeout=3).close()"]
CMD ["python","-m","uvicorn","backend.container:app","--host","0.0.0.0","--port","8000","--workers","1","--no-proxy-headers","--no-access-log","--timeout-graceful-shutdown","30"]
