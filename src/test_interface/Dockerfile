# Test interface image. Build context is src/ (one level up), because the service depends on the
# generator package by path (../generator) so the statistic is shared code. Multi-stage, non-root,
# nothing baked in: cases and schemas are mounted read-only, the database URL comes from the
# environment (compose.yaml).

# --- build stage ---------------------------------------------------------------------------
FROM python:3.11-slim AS builder
COPY --from=ghcr.io/astral-sh/uv:0.12.21 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/app/.venv
WORKDIR /src
# the generator package (path dependency) and the lockfiles first: cached layers
COPY generator/pyproject.toml generator/uv.lock generator/.python-version ./generator/
COPY generator/generator ./generator/generator
COPY test_interface/pyproject.toml test_interface/uv.lock test_interface/.python-version ./test_interface/
WORKDIR /src/test_interface
RUN uv sync --frozen --no-dev --no-install-project
COPY test_interface/test_interface ./test_interface
RUN uv sync --frozen --no-dev --no-editable

# --- runtime stage -------------------------------------------------------------------------
FROM python:3.11-slim
RUN useradd --create-home --uid 1000 ti
COPY --from=builder /app/.venv /app/.venv
ENV PATH=/app/.venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    MPLCONFIGDIR=/tmp/matplotlib
USER ti
WORKDIR /app
EXPOSE 8001
ENTRYPOINT ["test-interface"]
