# Scorer image: a job that compares each run's claim with the sealed answer key. Build context is
# src/ (the generator package is a path dependency, for the same statistic the answer key used).
# The only container that mounts answer_keys/; mounts are in compose.yaml, nothing is baked in.

# --- build stage ---------------------------------------------------------------------------
FROM python:3.11-slim AS builder
COPY --from=ghcr.io/astral-sh/uv:0.12.21 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/app/.venv
WORKDIR /src
COPY generator/pyproject.toml generator/uv.lock generator/.python-version ./generator/
COPY generator/generator ./generator/generator
COPY scorer/pyproject.toml scorer/uv.lock scorer/.python-version ./scorer/
WORKDIR /src/scorer
RUN uv sync --frozen --no-dev --no-install-project
COPY scorer/scorer ./scorer
RUN uv sync --frozen --no-dev --no-editable

# --- runtime stage -------------------------------------------------------------------------
FROM python:3.11-slim
RUN useradd --create-home --uid 1000 scorer
COPY --from=builder /app/.venv /app/.venv
ENV PATH=/app/.venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    MPLCONFIGDIR=/tmp/matplotlib
USER scorer
WORKDIR /app
ENTRYPOINT ["scorer"]
CMD ["--help"]
