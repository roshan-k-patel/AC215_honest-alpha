#!/usr/bin/env bash
# Smoke test for a running API, local or deployed. One line per check; exits non-zero on a failure.
#
#   deploy/cloudrun/smoke.sh http://127.0.0.1:18080
#   deploy/cloudrun/smoke.sh https://honest-alpha-api-xxxx.a.run.app
#
# A service that is still private needs an identity token:
#   SMOKE_TOKEN=$(gcloud auth print-identity-token) deploy/cloudrun/smoke.sh https://...
#
# SEED_RUN_ID   the recorded run the image seeds (default: the run in evidence/v2)
set -uo pipefail

BASE=${1:?usage: smoke.sh <base-url>}
BASE=${BASE%/}
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
SAMPLE="$ROOT/src/generator/examples/user_upload"
SEED_RUN_ID=${SEED_RUN_ID:-$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["run_id"])' "$ROOT/evidence/v2/run.json")}
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

AUTH=()
if [ -n "${SMOKE_TOKEN:-}" ]; then AUTH=(-H "Authorization: Bearer $SMOKE_TOKEN"); fi

fails=0
pass() { echo "ok    $1"; }
fail() { echo "FAIL  $1"; fails=$((fails + 1)); }
# req <outfile> <curl args...>: prints the HTTP status, body goes to the file
req() {
  local out=$1 code; shift
  code=$(curl -sS -o "$out" -w '%{http_code}' --max-time 180 ${AUTH[@]+"${AUTH[@]}"} "$@" 2>/dev/null) || code=000
  echo "$code"
}

# 1. health
code=$(req "$TMP/health" "$BASE/health")
if [ "$code" = 200 ] && python3 -c 'import json,sys; sys.exit(0 if json.load(open(sys.argv[1])).get("ok") is True else 1)' "$TMP/health" 2>/dev/null; then
  pass "GET /health 200 ($(python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print("registry", d.get("registry"), "commit", str(d.get("git_commit"))[:7])' "$TMP/health"))"
else fail "GET /health -> $code"; fi

# 2. runs: a JSON list that contains the seeded run
code=$(req "$TMP/runs" "$BASE/runs")
if [ "$code" = 200 ] && python3 -c 'import json,sys; rs=json.load(open(sys.argv[1])); sys.exit(0 if isinstance(rs, list) and any(r.get("run_id") == sys.argv[2] for r in rs) else 1)' "$TMP/runs" "$SEED_RUN_ID" 2>/dev/null; then
  pass "GET /runs 200, lists the seeded run $SEED_RUN_ID"
else fail "GET /runs -> $code, seeded run $SEED_RUN_ID not listed"; fi

# 3. upload the committed synthetic sample: 201 the first time, 200 when it was prepared before
code=$(req "$TMP/upload" -X POST "$BASE/datasets" -F "data=@$SAMPLE/panel.csv;type=text/csv" \
  -F "dictionary=@$SAMPLE/dictionary.csv;type=text/csv" -F "hypotheses=@$SAMPLE/hypotheses.yaml;type=application/x-yaml")
HASH=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("dataset_hash", ""))' "$TMP/upload" 2>/dev/null || true)
if { [ "$code" = 201 ] || [ "$code" = 200 ]; } && [ ${#HASH} = 64 ]; then
  pass "POST /datasets $code, dataset ${HASH:0:12}"
else fail "POST /datasets -> $code $(head -c 300 "$TMP/upload" 2>/dev/null)"; fi

# 4. the upload is listed
code=$(req "$TMP/datasets" "$BASE/datasets")
if [ "$code" = 200 ] && [ -n "$HASH" ] && python3 -c 'import json,sys; sys.exit(0 if any(d.get("dataset_hash") == sys.argv[2] for d in json.load(open(sys.argv[1]))) else 1)' "$TMP/datasets" "$HASH" 2>/dev/null; then
  pass "GET /datasets 200, lists the upload"
else fail "GET /datasets -> $code, upload not listed"; fi

# 5. starting a run must be off: 503 (no launcher), or 404/405 before the endpoint exists. Any 2xx fails.
REQUEST_ID=$(python3 -c 'import uuid; print(uuid.uuid4())')
code=$(req "$TMP/start" -X POST "$BASE/runs" -H 'content-type: application/json' \
  -d "{\"dataset_hash\": \"${HASH:-$(printf '0%.0s' $(seq 1 64))}\", \"request_id\": \"$REQUEST_ID\"}")
case "$code" in
  503|404|405) pass "POST /runs $code, starting a run is off" ;;
  *) fail "POST /runs -> $code (expected 503, 404 or 405) $(head -c 200 "$TMP/start" 2>/dev/null)" ;;
esac

# 6. search over the run log
code=$(req "$TMP/ask" "$BASE/ask?q=which+runs+claimed+V10&k=3")
if [ "$code" = 200 ] && python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); sys.exit(0 if isinstance(d.get("hits"), list) else 1)' "$TMP/ask" 2>/dev/null; then
  pass "GET /ask 200 ($(python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print(len(d["hits"]), "hits, embedder", d.get("embed_model"))' "$TMP/ask"))"
else fail "GET /ask -> $code"; fi

if [ "$fails" -gt 0 ]; then echo "smoke: $fails check(s) failed against $BASE"; exit 1; fi
echo "smoke: all checks passed against $BASE"
