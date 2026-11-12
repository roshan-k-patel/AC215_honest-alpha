#!/usr/bin/env bash
# Write the build context for deploy/cloudrun/Dockerfile into an empty folder.
#
#   deploy/cloudrun/stage.sh <out-dir>
#
# Only what the image needs is copied: the api and generator packages with their lockfiles,
# specs/, schemas/ and one recorded run as the seed. data/, .env, ../secrets and the virtual
# environments are never copied, so nothing private can reach a builder through this folder.
set -euo pipefail

OUT=${1:?usage: stage.sh <out-dir>}
ROOT=$(cd "$(dirname "$0")/../.." && pwd)

if [ -e "$OUT" ] && [ -n "$(ls -A "$OUT" 2>/dev/null)" ]; then
  echo "stage.sh: $OUT exists and is not empty" >&2
  exit 1
fi
mkdir -p "$OUT/src/generator" "$OUT/src/api" "$OUT/seed/runs/evidence-v2"

cp "$ROOT/deploy/cloudrun/Dockerfile" "$OUT/Dockerfile"
for pkg in generator api; do
  cp "$ROOT/src/$pkg/pyproject.toml" "$ROOT/src/$pkg/uv.lock" "$ROOT/src/$pkg/.python-version" "$OUT/src/$pkg/"
  cp -R "$ROOT/src/$pkg/$pkg" "$OUT/src/$pkg/$pkg"
done
cp -R "$ROOT/specs" "$OUT/specs"
cp -R "$ROOT/schemas" "$OUT/schemas"
# the recorded run: the free agent on one no-signal case of suite v2, with the scorer's verdict
for f in run.json claim.json outcome.json transcript.jsonl; do
  cp "$ROOT/evidence/v2/$f" "$OUT/seed/runs/evidence-v2/$f"
done
find "$OUT" -name __pycache__ -type d -prune -exec rm -rf {} +
find "$OUT" -name '*.pyc' -delete

echo "staged $(find "$OUT" -type f | wc -l | tr -d ' ') files in $OUT"
