# API image for Cloud Run. Same build as src/api/Dockerfile, plus what Compose mounts locally:
# specs/ and schemas/ are baked in, and one recorded run is baked in as a seed.
#
# Build context: a staged folder written by deploy/cloudrun/stage.sh, never the repository root.
# The staged folder holds only src/api, src/generator, specs/, schemas/ and seed/. That keeps
# data/, .env and every virtual environment out of anything sent to a builder.
#
#   deploy/cloudrun/stage.sh /tmp/stage && docker build -t honest-alpha-api-cloudrun /tmp/stage
#
# Nothing secret is in the image. The embedding key, when there is one, arrives at run time as
# the environment variable LLM_API_KEY.

# --- build stage ---------------------------------------------------------------------------
FROM python:3.11-slim AS builder
COPY --from=ghcr.io/astral-sh/uv:0.12.21 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/app/.venv
WORKDIR /src
# the generator package (path dependency) and the lockfiles first: cached layers
COPY src/generator/pyproject.toml src/generator/uv.lock src/generator/.python-version ./generator/
COPY src/generator/generator ./generator/generator
COPY src/api/pyproject.toml src/api/uv.lock src/api/.python-version ./api/
WORKDIR /src/api
RUN uv sync --frozen --no-dev --no-install-project
COPY src/api/api ./api
RUN uv sync --frozen --no-dev --no-editable

# --- runtime stage -------------------------------------------------------------------------
FROM python:3.11-slim
RUN useradd --create-home --uid 1000 api && mkdir -p /data && chown api:api /data
COPY --from=builder /app/.venv /app/.venv
COPY specs /specs
COPY schemas /schemas
# recorded runs, copied into /data/runs at the first start when that folder holds no run
COPY seed /seed
ENV PATH=/app/.venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    HOME=/tmp \
    MPLCONFIGDIR=/tmp/matplotlib \
    DATA_DIR=/data \
    SPECS_DIR=/specs \
    SCHEMAS_DIR=/schemas \
    RESTORE_FROM_DISK=1 \
    SEED_RUNS_DIR=/seed/runs \
    PORT=8000
USER api
WORKDIR /app
EXPOSE 8000
ENTRYPOINT ["api"]
