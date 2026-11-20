#!/usr/bin/env bash
# The harness on Cloud Run, as a job with three containers: the harness, the test interface and
# the log (Postgres). One task runs one case. Nothing here is public: a job has no address, and
# only an account with permission on the project can start it.
#
#   deploy/cloudrun/harness-job/job.sh build              build the three images with Cloud Build and push them
#   deploy/cloudrun/harness-job/job.sh cases <id> [...]   copy those cases to the bucket (data for the test interface, brief for the harness)
#   deploy/cloudrun/harness-job/job.sh deploy <id> [...]  create or update the job, one task per case
#   deploy/cloudrun/harness-job/job.sh run [--stub]       start the job and wait; --stub uses no model and no key
#   deploy/cloudrun/harness-job/job.sh fetch <out-dir>    copy the run folders and the exported logs from the bucket
#
# Settings (environment, with defaults):
#   PROJECT=ac215-508515  REGION=us-central1  REPOSITORY=honest-alpha  BUCKET=honest-alpha-api-data
#   JOB=honest-alpha-harness  SA_NAME=honest-alpha-api  SECRET=honest-alpha-llm-key  LLM_MODEL=gpt-6.1-sol
#
# Access: the job runs as the API's existing service account, which can already use the bucket and
# read the model key, so this script grants no role and changes no access. A dedicated account for
# the harness, with no access to the case data at all, is the next step (see README.md here).
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/../../.." && pwd)
HERE=$ROOT/deploy/cloudrun/harness-job
PROJECT=${PROJECT:-ac215-508515}
REGION=${REGION:-us-central1}
REPOSITORY=${REPOSITORY:-honest-alpha}
BUCKET=${BUCKET:-honest-alpha-api-data}
PREFIX=${PREFIX:-cloud-harness}
JOB=${JOB:-honest-alpha-harness}
SA=${SA_NAME:-honest-alpha-api}@$PROJECT.iam.gserviceaccount.com
SECRET=${SECRET:-honest-alpha-llm-key}
LLM_MODEL=${LLM_MODEL:-gpt-6.1-sol}
SUITE=${SUITE:-$ROOT/data/suite/v3_dev}
COMMIT=$(git -C "$ROOT" rev-parse --short HEAD)
TAG=${TAG:-$COMMIT}
AR=$REGION-docker.pkg.dev/$PROJECT/$REPOSITORY
say() { printf '\n== %s\n' "$*"; }

stage() {  # stage <dir>: three build contexts holding only what each image needs
  local out=$1
  rm -rf "$out"; mkdir -p "$out/harness-cloud/harness" "$out/ti-cloud/generator" "$out/ti-cloud/test_interface" "$out/log-cloud/db"
  for f in pyproject.toml uv.lock .python-version; do
    cp "$ROOT/src/harness/$f" "$out/harness-cloud/harness/"
    cp "$ROOT/src/generator/$f" "$out/ti-cloud/generator/"
    cp "$ROOT/src/test_interface/$f" "$out/ti-cloud/test_interface/"
  done
  cp -R "$ROOT/src/harness/harness" "$ROOT/src/harness/prompts" "$out/harness-cloud/harness/"
  cp -R "$ROOT/src/generator/generator" "$out/ti-cloud/generator/"
  cp -R "$ROOT/src/test_interface/test_interface" "$out/ti-cloud/test_interface/"
  cp -R "$ROOT/schemas" "$out/harness-cloud/schemas"; cp -R "$ROOT/schemas" "$out/ti-cloud/schemas"
  cp "$ROOT/db/01-schema.sql" "$ROOT/db/02-grants.sql" "$out/log-cloud/db/"
  cp "$HERE/Dockerfile.harness" "$out/harness-cloud/Dockerfile"; cp "$HERE/entry_harness.py" "$out/harness-cloud/"
  cp "$HERE/Dockerfile.test-interface" "$out/ti-cloud/Dockerfile"; cp "$HERE/entry_test_interface.py" "$out/ti-cloud/"
  cp "$HERE/Dockerfile.log" "$out/log-cloud/Dockerfile"; cp "$HERE/entry_log.sh" "$out/log-cloud/"
  find "$out" -name __pycache__ -type d -prune -exec rm -rf {} +
}

build() {
  local out; out=$(mktemp -d)
  stage "$out"
  for name in harness-cloud ti-cloud log-cloud; do
    say "build $AR/$name:$TAG"
    gcloud builds submit "$out/$name" --project "$PROJECT" --tag "$AR/$name:$TAG" --quiet
  done
  rm -rf "$out"
}

cases() {
  test $# -gt 0 || { echo "usage: job.sh cases <case id> [...]"; exit 64; }
  for id in "$@"; do
    local dir=$SUITE/cases/$id
    test -f "$dir/case.json" || { echo "no $dir/case.json"; exit 1; }
    say "case $id"
    # the test interface gets the case and its training data; the harness gets the case and the brief only
    gcloud storage cp "$dir/case.json" "$dir/train.parquet" "gs://$BUCKET/$PREFIX/cases/$id/" --project "$PROJECT" --quiet
    gcloud storage cp "$dir/case.json" "$dir/brief.md" "gs://$BUCKET/$PREFIX/briefs/$id/" --project "$PROJECT" --quiet
  done
}

deploy() {
  test $# -gt 0 || { echo "usage: job.sh deploy <case id> [...]"; exit 64; }
  local n=$# list; list=$(IFS=,; echo "$*")
  local frozen; frozen=$(grep -v '^#' "$ROOT/specs/harness_frozen.env" | grep . | paste -sd@ -)
  local vol="type=cloud-storage,bucket=$BUCKET"
  say "deploy job $JOB: $n task(s), model $LLM_MODEL, images tagged $TAG"
  gcloud run jobs deploy "$JOB" --project "$PROJECT" --region "$REGION" --quiet \
    --service-account "$SA" --tasks "$n" --parallelism "$n" --max-retries 0 --task-timeout 20m \
    --add-volume name=signal,type=in-memory,size-limit=4Mi \
    --add-volume name=dbsecret,type=in-memory,size-limit=4Mi \
    --add-volume "name=cases,$vol,readonly=true,mount-options=only-dir=$PREFIX/cases" \
    --add-volume "name=briefs,$vol,readonly=true,mount-options=only-dir=$PREFIX/briefs" \
    --add-volume "name=runs,$vol,mount-options=only-dir=$PREFIX/runs;uid=1000;gid=1000" \
    --add-volume "name=logs,$vol,mount-options=only-dir=$PREFIX/logs" \
    --container harness --image "$AR/harness-cloud:$TAG" --cpu 1 --memory 1Gi --depends-on test-interface \
      --set-env-vars "^@^LLM_MODEL=$LLM_MODEL@CASES=$list@GIT_COMMIT=$COMMIT@$frozen" \
      --set-secrets "LLM_API_KEY=$SECRET:latest" \
      --add-volume-mount volume=signal,mount-path=/signal \
      --add-volume-mount volume=briefs,mount-path=/briefs \
      --add-volume-mount volume=runs,mount-path=/out \
    --container test-interface --image "$AR/ti-cloud:$TAG" --cpu 1 --memory 2Gi --depends-on log \
      --startup-probe httpGet.path=/health,httpGet.port=8001,periodSeconds=3,failureThreshold=80,timeoutSeconds=2 \
      --set-env-vars "CASE_ROOTS=/cases,TEAM_ID=team-honest-alpha,GIT_COMMIT=$COMMIT" \
      --add-volume-mount volume=signal,mount-path=/signal \
      --add-volume-mount volume=dbsecret,mount-path=/dbsecret \
      --add-volume-mount volume=cases,mount-path=/cases \
    --container log --image "$AR/log-cloud:$TAG" --cpu 1 --memory 1Gi \
      --startup-probe tcpSocket.port=5432,periodSeconds=2,failureThreshold=90,timeoutSeconds=1 \
      --add-volume-mount volume=signal,mount-path=/signal \
      --add-volume-mount volume=dbsecret,mount-path=/dbsecret \
      --add-volume-mount volume=logs,mount-path=/export
}

run() {
  local extra=()
  if [ "${1:-}" = --stub ]; then extra=(--container harness --update-env-vars HARNESS_STUB=1); fi
  say "execute $JOB ${1:-}"
  gcloud run jobs execute "$JOB" --project "$PROJECT" --region "$REGION" --wait ${extra[@]+"${extra[@]}"}
}

fetch() {
  local out=${1:?usage: job.sh fetch <out-dir>}
  mkdir -p "$out"
  gcloud storage cp -r "gs://$BUCKET/$PREFIX/runs" "gs://$BUCKET/$PREFIX/logs" "$out/" --project "$PROJECT" --quiet
}

cmd=${1:-}; shift || true
case "$cmd" in
  build) build ;; cases) cases "$@" ;; deploy) deploy "$@" ;; run) run "$@" ;; fetch) fetch "$@" ;;
  stage) stage "${1:?usage: job.sh stage <dir>}" ;;
  *) sed -n '2,12p' "$0"; exit 64 ;;
esac
