#!/usr/bin/env bash
# Existing cluster and credentials only. This never creates paid cloud resources.
set -euo pipefail
cd "$(dirname "$0")/../.."
: "${KUBE_CONTEXT:?Set an explicit KUBE_CONTEXT}"
: "${IMAGE_PREFIX:?Set IMAGE_PREFIX}"
: "${IMAGE_TAG:?Set an immutable IMAGE_TAG}"
namespace=${KUBE_NAMESPACE:-honest-alpha}
k=(kubectl --context "$KUBE_CONTEXT" -n "$namespace")
nodes=$("${k[@]}" get nodes -l honest-alpha-storage=true -o name | wc -l | tr -d ' ')
[[ "$nodes" == 1 ]] || { echo 'This adapter requires exactly one labeled POSIX-storage node.' >&2; exit 1; }
for secret in runtime database-admin model-provider; do
  "${k[@]}" get secret "$secret" -o name >/dev/null
done
args=(--prefix "$IMAGE_PREFIX" --tag "$IMAGE_TAG" --namespace "$namespace" --mode "${RESEARCH_MODE:-demo}")
[[ -z ${STORAGE_CLASS:-} ]] || args+=(--storage-class "$STORAGE_CLASS")
[[ -z ${PUBLIC_HOSTNAME:-} ]] || args+=(--hostname "$PUBLIC_HOSTNAME")
[[ -z ${LLM_MODEL:-} ]] || args+=(--model "$LLM_MODEL")
[[ -z ${GIT_COMMIT:-} ]] || args+=(--commit "$GIT_COMMIT")
[[ ${PUBLIC_ACCESS:-0} != 1 ]] || args+=(--public)
manifest=$(mktemp)
trap 'rm -f "$manifest"' EXIT
python3 deploy/kubernetes/render.py "${args[@]}" > "$manifest"
"${k[@]}" apply -f "$manifest"
"${k[@]}" wait --for=jsonpath='{.status.phase}'=Running pod/postgres-0 --timeout=180s
for attempt in {1..60}; do
  if "${k[@]}" exec postgres-0 -- pg_isready -U honest -d honest_alpha >/dev/null 2>&1; then break; fi
  sleep 2
done
# Use the release's exact migration bytes, not a potentially stale projected ConfigMap.
"${k[@]}" exec -i postgres-0 -- psql -X -v ON_ERROR_STOP=1 -U honest -d honest_alpha < db/04-holdout-results.sql
for component in postgres api test-interface worker; do
  kind=deployment
  [[ "$component" != postgres ]] || kind=statefulset
  timeout=300s
  [[ "$component" != worker ]] || timeout=660s
  "${k[@]}" rollout status "$kind/$component" --timeout="$timeout"
done
"${k[@]}" exec deployment/api -- python -c 'import json,urllib.request; r=json.load(urllib.request.urlopen("http://localhost:8000/ready")); assert r["ready"]; print("Application and database ready")'
"${k[@]}" get deployments,statefulsets,services,pvc
