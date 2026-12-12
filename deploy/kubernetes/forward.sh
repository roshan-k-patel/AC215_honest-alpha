#!/usr/bin/env bash
# Test/development tunnel that reconnects after the selected API pod is replaced.
set -euo pipefail
: "${KUBE_CONTEXT:?Set KUBE_CONTEXT}"
child=''
stop() { [[ -z "$child" ]] || kill "$child" 2>/dev/null || true; exit 0; }
trap stop INT TERM EXIT
while true; do
  kubectl --context "$KUBE_CONTEXT" -n "${KUBE_NAMESPACE:-honest-alpha}" port-forward service/api "${LOCAL_PORT:-18771}:80" &
  child=$!
  # Some kubectl versions retain the listener after its chosen pod disappears.
  # Probe the tunnel and replace that process instead of serving permanent EOFs.
  failures=0
  while kill -0 "$child" 2>/dev/null; do
    sleep 1
    if curl --connect-timeout 1 --max-time 2 -fsS "http://127.0.0.1:${LOCAL_PORT:-18771}/live" >/dev/null 2>&1; then
      failures=0
    else
      failures=$((failures + 1))
      if [[ "$failures" -ge 3 ]]; then kill "$child" 2>/dev/null || true; break; fi
    fi
  done
  wait "$child" || true
  child=''
  sleep 1
done
