# Automatic deployment from GitHub to GKE

The `deploy` job in [`.github/workflows/ms4.yml`](../../.github/workflows/ms4.yml) releases `main` to the GKE
cluster after the `validate` and `kubernetes` jobs pass. It signs in to Google Cloud with Workload Identity
Federation. GitHub hands the job a short-lived token, and Google trades it for access as one service
account. No key is stored in GitHub.

## What is set up

| Piece | Value |
|---|---|
| Identity pool | `github` (global) |
| Provider | `projects/545275608783/locations/global/workloadIdentityPools/github/providers/github-actions` |
| Provider condition | repository `roshan-k-patel/AC215_honest-alpha` and ref `refs/heads/main` only |
| Deploy account | `github-deployer@ac215-508515.iam.gserviceaccount.com` |
| Its roles | Kubernetes Engine Developer on the project; Artifact Registry Writer on the `honest-alpha` repository |
| Cluster | `honest-alpha-ms4-demo` in `us-central1-a` |
| GitHub environment | `production`, which only `main` may deploy to |

The deploy account holds no IAM roles. It cannot grant access, create service accounts or keys, or read
Secret Manager. A workflow on any branch other than `main`, or in a fork, cannot get a token.

## Repository variables

Set on the repository. The deploy job reads them as `vars.*`.

| Variable | Value |
|---|---|
| `GCP_PROJECT` | `ac215-508515` |
| `GCP_REGION` | `us-central1` |
| `GKE_CLUSTER` | `honest-alpha-ms4-demo` |
| `GKE_LOCATION` | `us-central1-a` |
| `GCP_WIF_PROVIDER` | the provider name above |
| `GCP_DEPLOY_SERVICE_ACCOUNT` | the deploy account above |
| `PUBLIC_URL` | `https://honest-alpha-api-545275608783.us-central1.run.app`, the Cloud Run gateway. The job checks `<url>/ready` after the release. |
| `PUBLIC_HOSTNAME` | Leave unset. When set, the release adds a public GKE Ingress and a managed certificate for that host, beside the gateway. |

The job stops at its first step until every variable is set.

## Who can deploy

Anyone who can push to `main` can release to the cluster, because the deploy account can read the
Kubernetes secrets in the cluster. Protect `main` with required reviews. To require a person to approve
each release as well, add a required reviewer to the `production` environment in the repository settings.

## Doing it again

[`deploy/kubernetes/setup_github_deploy.sh`](../../deploy/kubernetes/setup_github_deploy.sh) creates all of
the above. A project owner runs it once. It keeps anything that already exists.

## Taking it away

```bash
gcloud iam workload-identity-pools providers disable github-actions \
  --project ac215-508515 --location global --workload-identity-pool github
```

Disabling the provider stops every GitHub sign-in at once. Deleting `github-deployer` removes its roles.
