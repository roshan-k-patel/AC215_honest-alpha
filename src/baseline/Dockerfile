# Baseline (free agent) image: OpenHands in process mode with a model endpoint, running
# model-written code inside this container. Multi-stage, team rule 6. Build context: src/baseline.
# No data, keys or case files are baked in: the case is mounted read-only and runs/ read-write
# by compose.yaml; LLM_* come from the environment at run time.

# --- build stage: resolve and install the locked environment with uv ---------------------
FROM python:3.13-slim AS builder
COPY --from=ghcr.io/astral-sh/uv:0.12.21 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/app/.venv
WORKDIR /app
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev --no-install-project
COPY baseline ./baseline
RUN uv sync --frozen --no-dev --no-editable

# --- runtime stage: slim image, the venv, tmux for the agent's terminal, non-root ----------
FROM python:3.13-slim
RUN apt-get update && apt-get install -y --no-install-recommends tmux bash procps \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 1000 baseline
COPY --from=builder /app/.venv /app/.venv
COPY task_template.txt /app/task_template.txt
ENV PATH=/app/.venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    OPENHANDS_SUPPRESS_BANNER=1 \
    BASELINE_TASK_TEMPLATE=/app/task_template.txt
USER baseline
WORKDIR /runs
ENTRYPOINT ["python", "-m", "baseline.run_case"]
CMD ["--help"]
