#!/usr/bin/env bash
# Pass when the public site reports the given commit. Fail if it never does.
# The machine follows main on its own (bin/update), so the release job only has to wait and check.
set -euo pipefail
url=${1:?usage: wait_for_release.sh <public-url> <commit>}
want=${2:?usage: wait_for_release.sh <public-url> <commit>}
attempts=${RELEASE_WAIT_ATTEMPTS:-90}
seen=unknown
for ((attempt = 1; attempt <= attempts; attempt++)); do
  seen=$(curl -fsS -m 10 "$url/health" 2>/dev/null |
    python3 -c 'import json,sys; print(json.load(sys.stdin).get("git_commit") or "unknown")' 2>/dev/null || echo unknown)
  if [[ $seen == "$want" ]]; then
    curl -fsS -m 10 "$url/ready" >/dev/null
    echo "The site is serving ${want:0:7}"
    exit 0
  fi
  sleep "${RELEASE_WAIT_SECONDS:-10}"
done
echo "The site is still on ${seen:0:7}; expected ${want:0:7}" >&2
exit 1
