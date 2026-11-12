#!/usr/bin/env bash
# Deploy the API to Cloud Run. Safe to run again: every step checks before it creates.
#
#   deploy/cloudrun/deploy.sh            setup, build, then deploy if the grants are in place
#   deploy/cloudrun/deploy.sh setup      enable the APIs; create the image repository, bucket and service account
#   deploy/cloudrun/deploy.sh build      stage the build context, build for linux/amd64, push
#   deploy/cloudrun/deploy.sh grants     print the access commands the project owner runs (changes nothing)
#   deploy/cloudrun/deploy.sh deploy     deploy the pushed image (TAG must match the build)
#   deploy/cloudrun/deploy.sh url        print the service URL
#
# This script never grants an IAM role and never makes the service public. Those are access
# decisions. It prints the exact commands and the project owner runs them.
#
# Settings (environment variables, with defaults):
#   PROJECT=ac215-508515  REGION=us-central1  SERVICE=honest-alpha-api  REPOSITORY=honest-alpha
#   BUCKET=honest-alpha-api-data  SECRET=honest-alpha-llm-key  SA_NAME=honest-alpha-api
#   MAX_INSTANCES=2  MEMORY=2Gi  TEAM_ID=team-honest-alpha  TAG=<short git commit>
#   SKIP_GRANT_CHECK=1    deploy even when the bucket grant is not visible on the bucket itself
#                         (use when the role was granted at project level)
set -euo pipefail

PROJECT=${PROJECT:-ac215-508515}
REGION=${REGION:-us-central1}
SERVICE=${SERVICE:-honest-alpha-api}
REPOSITORY=${REPOSITORY:-honest-alpha}
BUCKET=${BUCKET:-honest-alpha-api-data}
SECRET=${SECRET:-honest-alpha-llm-key}
SA_NAME=${SA_NAME:-honest-alpha-api}
MAX_INSTANCES=${MAX_INSTANCES:-2}
MEMORY=${MEMORY:-2Gi}
TEAM_ID=${TEAM_ID:-team-honest-alpha}

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
COMMIT=$(git -C "$ROOT" rev-parse HEAD)
TAG=${TAG:-$(git -C "$ROOT" rev-parse --short HEAD)}
SA="$SA_NAME@$PROJECT.iam.gserviceaccount.com"
IMAGE="$REGION-docker.pkg.dev/$PROJECT/$REPOSITORY/api:$TAG"

say() { printf '\n== %s\n' "$*"; }
exists() { "$@" >/dev/null 2>&1; }
secret_exists() { exists gcloud secrets describe "$SECRET" --project "$PROJECT"; }
service_exists() { exists gcloud run services describe "$SERVICE" --project "$PROJECT" --region "$REGION"; }

setup() {
  say "enable Cloud Run, Artifact Registry and Cloud Build in $PROJECT"
  gcloud services enable run.googleapis.com artifactregistry.googleapis.com cloudbuild.googleapis.com --project "$PROJECT"

  say "image repository $REPOSITORY ($REGION)"
  exists gcloud artifacts repositories describe "$REPOSITORY" --project "$PROJECT" --location "$REGION" ||
    gcloud artifacts repositories create "$REPOSITORY" --project "$PROJECT" --location "$REGION" \
      --repository-format docker --description "Honest Alpha service images"

  say "data bucket gs://$BUCKET"
  exists gcloud storage buckets describe "gs://$BUCKET" --project "$PROJECT" ||
    gcloud storage buckets create "gs://$BUCKET" --project "$PROJECT" --location "$REGION" \
      --uniform-bucket-level-access --public-access-prevention

  say "service account $SA"
  exists gcloud iam service-accounts describe "$SA" --project "$PROJECT" ||
    gcloud iam service-accounts create "$SA_NAME" --project "$PROJECT" \
      --display-name "Honest Alpha API (Cloud Run)"
}

build() {
  # Cloud Build is used here. The alternative is a local `docker buildx --platform linux/amd64 --push`.
  # The laptop is arm64, so a local amd64 build runs under emulation, and a local push needs
  # `gcloud auth configure-docker`, which edits the user's Docker configuration. Cloud Build builds
  # on amd64 and pushes with its own identity. Only the staged folder is uploaded (see stage.sh): no data/, no .env, no secrets.
  local stage
  stage=$(mktemp -d)
  rmdir "$stage"
  say "stage the build context"
  "$ROOT/deploy/cloudrun/stage.sh" "$stage"
  say "build and push $IMAGE"
  gcloud builds submit "$stage" --project "$PROJECT" --tag "$IMAGE"
  rm -rf "$stage"
}

grants() {
  cat <<EOF

== Access commands for the project owner. This script does not run them.

1. The service account reads and writes the data bucket (needed before the first deploy,
   or the bucket cannot be mounted and the service does not start):

   gcloud storage buckets add-iam-policy-binding gs://$BUCKET \\
     --member=serviceAccount:$SA --role=roles/storage.objectUser

2. The service account reads the embedding key (only if the secret $SECRET exists;
   needed before a deploy that sets it):

   gcloud secrets add-iam-policy-binding $SECRET --project=$PROJECT \\
     --member=serviceAccount:$SA --role=roles/secretmanager.secretAccessor

3. Public access, after the service is deployed and the smoke test passes:

   gcloud run services add-iam-policy-binding $SERVICE --project=$PROJECT --region=$REGION \\
     --member=allUsers --role=roles/run.invoker

EOF
}

# read-only: is the binding visible on the resource itself?
has_binding() { # <role> <get-iam-policy command...>
  local role=$1; shift
  "$@" --format=json 2>/dev/null | python3 -c '
import json, sys
role, member = sys.argv[1], sys.argv[2]
try:
    policy = json.load(sys.stdin)
except ValueError:
    sys.exit(1)          # the resource does not exist yet, or the policy could not be read
sys.exit(0 if any(b.get("role") == role and member in b.get("members", []) for b in policy.get("bindings", [])) else 1)
' "$role" "serviceAccount:$SA"
}

check_grants() {
  local missing=0
  if ! has_binding roles/storage.objectUser gcloud storage buckets get-iam-policy "gs://$BUCKET" &&
     ! has_binding roles/storage.objectAdmin gcloud storage buckets get-iam-policy "gs://$BUCKET"; then
    echo "missing: $SA has no object role on gs://$BUCKET (command 1 below)"; missing=1
  fi
  if secret_exists && ! has_binding roles/secretmanager.secretAccessor gcloud secrets get-iam-policy "$SECRET" --project "$PROJECT"; then
    echo "missing: $SA cannot read the secret $SECRET (command 2 below)"; missing=1
  fi
  return $missing
}

deploy() {
  if [ -z "${SKIP_GRANT_CHECK:-}" ] && ! check_grants; then
    grants
    echo "Run the missing command(s) above, then: deploy/cloudrun/deploy.sh deploy   (TAG=$TAG)"
    exit 2
  fi

  local args=(run deploy "$SERVICE" --project "$PROJECT" --region "$REGION" --image "$IMAGE"
    --service-account "$SA" --execution-environment gen2 --port 8000
    --memory "$MEMORY" --cpu 1 --max-instances "$MAX_INSTANCES" --min-instances 0 --timeout 300
    # the bucket as the data folder; uid and gid are the image's non-root user
    --add-volume "name=data,type=cloud-storage,bucket=$BUCKET,mount-options=uid=1000;gid=1000"
    --add-volume-mount "volume=data,mount-path=/data"
    --set-env-vars "DATA_DIR=/data,SPECS_DIR=/specs,SCHEMAS_DIR=/schemas,RESTORE_FROM_DISK=1,SEED_RUNS_DIR=/seed/runs,TEAM_ID=$TEAM_ID,GIT_COMMIT=$COMMIT"
    --quiet)
  if secret_exists; then
    args+=(--set-secrets "LLM_API_KEY=$SECRET:latest")
  else
    echo "secret $SECRET not found: deploying without a key; search uses the local hash embedder"
  fi
  # A new service starts private. On a redeploy the flag is left out, so the access the owner
  # set (command 3) is kept as it is.
  if ! service_exists; then
    args+=(--no-allow-unauthenticated)
  fi

  say "deploy $SERVICE"
  gcloud "${args[@]}"
  url
  cat <<EOF

Next:
  SMOKE_TOKEN=\$(gcloud auth print-identity-token) deploy/cloudrun/smoke.sh \$(deploy/cloudrun/deploy.sh url)
  then command 3 from: deploy/cloudrun/deploy.sh grants
EOF
}

url() {
  gcloud run services describe "$SERVICE" --project "$PROJECT" --region "$REGION" --format 'value(status.url)'
}

case "${1:-all}" in
  setup) setup ;;
  build) build ;;
  grants) grants ;;
  deploy) deploy ;;
  url) url ;;
  all) setup; build; deploy ;;
  *) echo "usage: deploy.sh [setup|build|grants|deploy|url]" >&2; exit 64 ;;
esac
