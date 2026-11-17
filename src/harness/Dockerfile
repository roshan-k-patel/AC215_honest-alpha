# Harness image: the controlled pipeline (level d). Four model calls in a fixed order and an
# HTTP client for the test interface. Multi-stage, team rule 6. Build context: src/harness.
# No data, keys or case files are baked in, and the image holds no data library: case.json and
# the brief are mounted read-only and the run folder read-write by compose.yaml; LLM_* come from
# the environment at run time.

# --- build stage: resolve and install the locked environment with uv ---------------------
FROM python:3.11-slim AS builder
COPY --from=ghcr.io/astral-sh/uv:0.12.21 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/app/.venv
WORKDIR /app
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev --no-install-project
COPY harness ./harness
RUN uv sync --frozen --no-dev --no-editable

# --- runtime stage: slim image, the venv, the role prompts, non-root --------------------------
FROM python:3.11-slim
RUN useradd --create-home --uid 1000 harness
COPY --from=builder /app/.venv /app/.venv
COPY prompts /app/prompts
ENV PATH=/app/.venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    HARNESS_PROMPTS_DIR=/app/prompts \
    SCHEMAS_DIR=/schemas \
    HOME=/tmp
USER harness
WORKDIR /run
ENTRYPOINT ["python", "-m", "harness.run_case"]
CMD ["--help"]
