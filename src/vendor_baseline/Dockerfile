# Vendor-harness baselines: Claude Code and Codex CLI, each run on one case with no rules of ours.
# Built on the free agent's image, so the agent finds the same Python and the same data libraries
# (pandas, numpy, scipy, statsmodels) that OpenHands had. Build context: src/vendor_baseline.
# No data, keys or sign-in files are baked in. The case is mounted read-only and the run folder
# read-write at run time; the sign-in comes from the environment or a read-only mount.

FROM node:22-slim AS node
RUN npm install -g --no-fund --no-audit @anthropic-ai/claude-code@2.1.329 @openai/codex@0.165.0

FROM honest-alpha-baseline:latest
USER root
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates \
    && rm -rf /var/lib/apt/lists/*
COPY --from=node /usr/local/bin/ /usr/local/bin/
COPY --from=node /usr/local/lib/node_modules/ /usr/local/lib/node_modules/
# Codex runs its commands in a login shell, which resets PATH. Keep the data libraries on it.
RUN printf 'export PATH=/app/.venv/bin:$PATH\n' > /etc/profile.d/00-venv.sh
COPY run_case.py /app/vendor_run_case.py
ENV DISABLE_AUTOUPDATER=1 \
    CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 \
    VENDOR_TASK_TEMPLATE=/app/task_template.txt
USER baseline
WORKDIR /run
ENTRYPOINT ["python", "/app/vendor_run_case.py"]
CMD ["--help"]
