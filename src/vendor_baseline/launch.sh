#!/usr/bin/env bash
# One case with a vendor's own agent harness, in a container that sees only that case.
#
#   src/vendor_baseline/launch.sh <claudecode|codex> <case dir> <run id> <framing> [commit]
#
# Used as the launcher of scripts/suite_run.py:
#   LLM_MODEL=anthropic/claude-opus-5-5 python3 scripts/suite_run.py --suite data/suite/v3_dev \
#     --arm claudecode --tag opus55 --launcher 'src/vendor_baseline/launch.sh {arm} {case} {run_id} {framing} {commit}'
#
# The container mounts the case read-only and its own run folder, and joins the egress network
# only, as the free agent does. Only the one sign-in the agent needs is passed in: the Claude Code
# token by name from this shell's environment, or the Codex sign-in file read-only. No other secret.
set -euo pipefail
ARM=${1:?arm}; CASE=${2:?case dir}; RUN_ID=${3:?run id}; FRAMING=${4:-neutral}; COMMIT=${5:-}
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
SECRETS=${SECRETS:-$ROOT/../secrets/honest-alpha.env}
: "${LLM_MODEL:?set LLM_MODEL}"
CASE=$(cd "$CASE" && pwd)
RUN_DIR=$ROOT/data/runs/$RUN_ID
mkdir -p "$RUN_DIR"

args=(--rm --network honest-alpha_egress --user "$(id -u):$(id -g)" -e HOME=/tmp
      -e LLM_MODEL -e "LLM_REASONING_EFFORT=${LLM_REASONING_EFFORT:-medium}" -e "GIT_COMMIT=$COMMIT"
      -v "$CASE:/case:ro" -v "$RUN_DIR:/run")
run=(--case-dir /case --out-dir /run --run-id "$RUN_ID" --framing "$FRAMING")
if [ "$FRAMING" != neutral ]; then
  BRIEF=${BRIEFS_ROOT:-$ROOT/data/briefs_extra/$FRAMING}/$(basename "$CASE")/$FRAMING.md
  test -f "$BRIEF" || { echo "no $BRIEF"; exit 1; }
  args+=(-v "$BRIEF:/brief.md:ro"); run+=(--brief /brief.md)
fi
case "$ARM" in
  claudecode)
    if [ -z "${CLAUDE_CODE_OAUTH_TOKEN:-}" ] && [ -f "$SECRETS" ]; then
      CLAUDE_CODE_OAUTH_TOKEN=$(sed -n 's/^CLAUDE_CODE_OAUTH_TOKEN=//p' "$SECRETS" | head -1)
    fi
    test -n "${CLAUDE_CODE_OAUTH_TOKEN:-}" || { echo "CLAUDE_CODE_OAUTH_TOKEN is not set (run: claude setup-token, then add it to $SECRETS)"; exit 1; }
    export CLAUDE_CODE_OAUTH_TOKEN
    args+=(-e CLAUDE_CODE_OAUTH_TOKEN); agent=claude-code ;;
  codex)
    AUTH=${CODEX_AUTH_FILE:-$HOME/.codex/auth.json}
    test -f "$AUTH" || { echo "no Codex sign-in file at $AUTH (run: codex login)"; exit 1; }
    args+=(-v "$AUTH:/auth/auth.json:ro"); agent=codex ;;
  *) echo "arm must be claudecode or codex"; exit 64 ;;
esac
exec docker run "${args[@]}" honest-alpha-vendor:latest --agent "$agent" "${run[@]}"
