#!/usr/bin/env bash
# One-time setup that lets GitHub Actions deploy main to GKE without a stored key.
# A project owner runs this once. It is safe to run again: existing pieces are kept.
#
# What it creates:
#   * Workload Identity pool `github` and OIDC provider `github-actions`. The provider accepts
#     tokens only from REPO and only for refs/heads/main.
#   * Service account `github-deployer` with Kubernetes Engine Developer on the project and
#     Artifact Registry Writer on the `honest-alpha` repository. No IAM roles.
#   * Permission for workflows in REPO to act as that account.
#   * The GitHub repository variables the deploy job in .github/workflows/ms4.yml reads, and a
#     `production` environment that only main can deploy to.
set -euo pipefail

PROJECT=${PROJECT:-ac215-508515}
REGION=${REGION:-us-central1}
REPO=${REPO:-roshan-k-patel/AC215_honest-alpha}
CLUSTER=${CLUSTER:-honest-alpha-ms4-demo}
CLUSTER_LOCATION=${CLUSTER_LOCATION:-us-central1-a}
PUBLIC_URL=${PUBLIC_URL:-https://honest-alpha-api-545275608783.us-central1.run.app}
POOL=github
PROVIDER=github-actions
ACCOUNT=github-deployer

number=$(gcloud projects describe "$PROJECT" --format='value(projectNumber)')
email="$ACCOUNT@$PROJECT.iam.gserviceaccount.com"
provider="projects/$number/locations/global/workloadIdentityPools/$POOL/providers/$PROVIDER"

gcloud services enable iamcredentials.googleapis.com sts.googleapis.com --project "$PROJECT"

gcloud iam workload-identity-pools describe "$POOL" --project "$PROJECT" --location global >/dev/null 2>&1 ||
  gcloud iam workload-identity-pools create "$POOL" --project "$PROJECT" --location global \
    --display-name "GitHub Actions"

gcloud iam workload-identity-pools providers describe "$PROVIDER" --project "$PROJECT" --location global \
    --workload-identity-pool "$POOL" >/dev/null 2>&1 ||
  gcloud iam workload-identity-pools providers create-oidc "$PROVIDER" --project "$PROJECT" --location global \
    --workload-identity-pool "$POOL" --display-name "AC215_honest-alpha main" \
    --issuer-uri https://token.actions.githubusercontent.com \
    --attribute-mapping "google.subject=assertion.sub,attribute.repository=assertion.repository,attribute.ref=assertion.ref,attribute.repository_owner=assertion.repository_owner" \
    --attribute-condition "assertion.repository=='$REPO' && assertion.ref=='refs/heads/main'"

gcloud iam service-accounts describe "$email" --project "$PROJECT" >/dev/null 2>&1 || {
  gcloud iam service-accounts create "$ACCOUNT" --project "$PROJECT" --display-name "GitHub Actions deployer" \
    --description "Deploys $REPO main to GKE. Kubernetes Engine Developer and image push only."
  sleep 10   # a new account takes a few seconds to become visible to IAM
}

gcloud projects add-iam-policy-binding "$PROJECT" --member "serviceAccount:$email" \
  --role roles/container.developer --condition=None --format=none
gcloud artifacts repositories add-iam-policy-binding honest-alpha --project "$PROJECT" --location "$REGION" \
  --member "serviceAccount:$email" --role roles/artifactregistry.writer --format=none
gcloud iam service-accounts add-iam-policy-binding "$email" --project "$PROJECT" \
  --role roles/iam.workloadIdentityUser --format=none \
  --member "principalSet://iam.googleapis.com/projects/$number/locations/global/workloadIdentityPools/$POOL/attribute.repository/$REPO"

gh variable set GCP_PROJECT -R "$REPO" -b "$PROJECT"
gh variable set GCP_REGION -R "$REPO" -b "$REGION"
gh variable set GKE_CLUSTER -R "$REPO" -b "$CLUSTER"
gh variable set GKE_LOCATION -R "$REPO" -b "$CLUSTER_LOCATION"
gh variable set GCP_WIF_PROVIDER -R "$REPO" -b "$provider"
gh variable set GCP_DEPLOY_SERVICE_ACCOUNT -R "$REPO" -b "$email"
gh variable set PUBLIC_URL -R "$REPO" -b "$PUBLIC_URL"
gh api -X PUT "repos/$REPO/environments/production" \
  -F 'deployment_branch_policy[protected_branches]=false' \
  -F 'deployment_branch_policy[custom_branch_policies]=true' >/dev/null
gh api -X POST "repos/$REPO/environments/production/deployment-branch-policies" \
  -f name=main -f type=branch >/dev/null 2>&1 || true

echo "Done. PUBLIC_HOSTNAME stays unset while the Cloud Run gateway serves HTTPS."
