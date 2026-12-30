# syntax=docker/dockerfile:1

# ---- builder: install dependencies and the package into /app/.venv with uv ----
# Same base image as the runtime stage, so the copied .venv points at an interpreter that
# exists there.
FROM python:3.12-slim AS builder
COPY --from=ghcr.io/astral-sh/uv /uv /bin/uv

# UV_PYTHON_DOWNLOADS=0: use the image's Python, never download another one.
# UV_COMPILE_BYTECODE=1: precompile .pyc files for faster container start.
# UV_LINK_MODE=copy: the cache mount is a different filesystem, so hard links can't work.
ENV UV_PYTHON_DOWNLOADS=0 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy
WORKDIR /app

# Dependencies first, in their own layer: rebuilt only when pyproject.toml or uv.lock change,
# not on every code change.
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --frozen --no-dev --no-install-project

COPY . .
# --no-editable: copy the package into .venv, so the runtime stage needs no source tree.
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-editable

# ---- runtime: Python plus the virtualenv, nothing else ----
FROM python:3.12-slim

# An unprivileged user: a compromised process can't modify the app or the system.
RUN groupadd --system app && useradd --system --gid app --no-create-home app

WORKDIR /app
COPY --from=builder /app/.venv /app/.venv
# For the `migrate` compose service (alembic upgrade head).
COPY alembic.ini ./
COPY migrations ./migrations

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1

USER app
EXPOSE 8000

# python:slim has no curl, so the health check uses Python's urllib.
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"]

# Exec form (a JSON list) keeps uvicorn as PID 1, so `docker stop` (SIGTERM) reaches it and it
# shuts down gracefully.
# Workers: no --workers flag; uvicorn reads WEB_CONCURRENCY itself (default 1). Keep 1 unless
# you need more: each worker is a separate process with its own copy of everything in memory,
# e.g. an ML model.
# --proxy-headers: trust X-Forwarded-* only from the IPs in FORWARDED_ALLOW_IPS
# (uvicorn's default is 127.0.0.1).
CMD ["uvicorn", "--factory", "reflens.main:create_app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--no-access-log"]
