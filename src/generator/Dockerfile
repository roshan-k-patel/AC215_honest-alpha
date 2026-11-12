# Suite generator image (multi-stage, team rule 6). Build context: src/generator.
# Run with `make -C src/generator <target>` or `docker compose -f src/generator/compose.yaml run --rm generator <command>`;
# data/, specs/, schemas/ and the secrets folder are mounted at run time (compose.yaml).
# No data, seed or credentials are baked in.

# --- build stage: resolve and install the locked environment with uv ---------------------
FROM python:3.11-slim AS builder
COPY --from=ghcr.io/astral-sh/uv:0.12.21 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/app/.venv
WORKDIR /app
# Dependencies first (cached layer), exact versions from uv.lock.
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev --no-install-project
# Then the package itself, installed non-editable into the venv.
COPY generator ./generator
RUN uv sync --frozen --no-dev --no-editable

# --- runtime stage: slim image with only the venv, no uv, non-root ------------------------
FROM python:3.11-slim
RUN useradd --create-home --uid 1000 generator
COPY --from=builder /app/.venv /app/.venv
ENV PATH=/app/.venv/bin:$PATH \
    MPLCONFIGDIR=/tmp/matplotlib \
    PYTHONUNBUFFERED=1
USER generator
WORKDIR /work
ENTRYPOINT ["generator"]
CMD ["--help"]
