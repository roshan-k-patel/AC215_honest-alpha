# API image. Build context is src/ (one level up), because the service depends on the generator
# package by path (../generator) so `prepare` runs in-process with the same code as the CLI.
# Multi-stage, non-root, nothing baked in: data, specs and schemas are mounted by compose.yaml
# and the database URL comes from the environment.

# --- build stage ---------------------------------------------------------------------------
FROM python:3.11-slim AS builder
COPY --from=ghcr.io/astral-sh/uv:0.12.21 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/src/api/.venv
WORKDIR /src
# the generator package (path dependency) and the lockfiles first: cached layers
COPY generator/pyproject.toml generator/uv.lock generator/.python-version ./generator/
COPY generator/generator ./generator/generator
COPY api/pyproject.toml api/uv.lock api/.python-version ./api/
WORKDIR /src/api
RUN uv sync --frozen --no-dev --no-install-project
COPY api/api ./api
RUN uv sync --frozen --no-dev --no-editable

# --- runtime stage -------------------------------------------------------------------------
FROM python:3.11-slim
RUN useradd --create-home --uid 1000 api
COPY --from=builder /src/api/.venv /app/.venv
ENV PATH=/app/.venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    HOME=/tmp \
    MPLCONFIGDIR=/tmp/matplotlib
USER api
WORKDIR /app
EXPOSE 8000
ENTRYPOINT ["api"]
