# Kubernetes deployment

This deployment runs the API, counted statistical service, research worker and
PostgreSQL together. It uses the existing research pipeline and persistent ledger.
`render.py` emits Kubernetes resources; it never emits credentials.

## Supported topology

One dedicated Linux storage node carries three persistent POSIX volumes: prepared
data, run artifacts and PostgreSQL. The API can scale from one to two replicas on
that node. File locks coordinate preparation and publication; PostgreSQL controls
counting and holdout reservations. The worker remains a singleton with a `Recreate`
deployment strategy. A graceful termination finishes its current bounded job and
stops accepting work. Forced termination preserves evidence and marks the run
uncertain on recovery; it never silently repeats statistical tests.

This is a bounded deployment, not high availability or multi-node research
execution. Do not put these volumes on GCS FUSE, disable locking, enable node
autoscaling, or label multiple storage nodes. A larger deployment needs a shared
storage and queue adapter. `deploy.sh` refuses a cluster with zero or multiple
matching nodes. A node outage causes downtime while its disks are reattached.

## Build and test on an existing local cluster

Requirements: Docker, Python 3, `kubectl`, kind 0.33.0, Node 22 and npm.
Use a fresh, dedicated namespace for the browser suite: the sample's consumed
holdout must remain consumed. Do not reset a research ledger to rerun a demo.

```bash
export IMAGE_PREFIX=honest-alpha
export IMAGE_TAG=$(git rev-parse HEAD)
export KUBE_CONTEXT=kind-honest-alpha-validation
deploy/kubernetes/build.sh
kind create cluster --name honest-alpha-validation --image kindest/node:v1.37.0
kubectl --context "$KUBE_CONTEXT" label node honest-alpha-validation-control-plane honest-alpha-storage=true
kind load docker-image --name honest-alpha-validation "$IMAGE_PREFIX/api:$IMAGE_TAG" "$IMAGE_PREFIX/test-interface:$IMAGE_TAG" "$IMAGE_PREFIX/harness:$IMAGE_TAG"
kubectl --context "$KUBE_CONTEXT" create namespace honest-alpha
```

Create an operator token in a private file **outside the checkout**, then pass its
path as `OPERATOR_TOKEN_FILE`. `create_secrets.py` generates database credentials
and sends them directly to Kubernetes on stdin. Existing secrets are retained;
the script refuses to repair a partial set by silently rotating a database password.
For deterministic mode `LLM_API_KEY` can be absent. Live mode also requires a model
credential in that environment variable and an explicit `LLM_MODEL`.

```bash
export OPERATOR_TOKEN_FILE=/absolute/private/path/operator-token
python3 deploy/kubernetes/create_secrets.py --context "$KUBE_CONTEXT"
deploy/kubernetes/deploy.sh
# Keep this tunnel running in a separate terminal; it reconnects after pod restarts.
deploy/kubernetes/forward.sh
```

Open http://127.0.0.1:18771. Reads are public; every write requires the operator
token. The workspace asks for it when needed and retains it only in page memory.
Only share synthetic demonstration data on this shared public workspace. This is
an operator-controlled application, not isolated accounts for multiple customers.

```bash
npm ci
npx playwright install chromium
MS4_BASE_URL=http://127.0.0.1:18771 npm run test:e2e
python3 deploy/kubernetes/verify_scaling.py --context "$KUBE_CONTEXT"
```

The browser tests cover upload, actual counted tests, freezing a claim, one-shot
validation, repeated access, restart persistence and direct test-service bypass
attempts. The scaling check probes **both** API pods concurrently, verifies that
duplicate submissions resolve to the original run, and checks that the closed
family and saved evidence remain unchanged before restoring the replica count.
Evidence is written under `test-results/`. kind 0.33 includes NetworkPolicy
enforcement. Run the isolation check locally and repeat it on GKE, whose network
implementation differs.

## GKE provisioning prerequisites

An authorized project operator must provision the infrastructure and identity.
This repository does not create a cluster or billing account during normal deploys.
Use a zonal Standard GKE cluster with one dedicated node (for example an
`e2-standard-4`), Dataplane V2, the persistent disk CSI driver and the node label
`honest-alpha-storage=true`. Disable node autoscaling; use no surge nodes for
node upgrades so all three disks migrate together. Keep API access and the node
service account's Artifact Registry read permissions scoped to this deployment.

Create a storage class named `honest-alpha-retained` with:

```yaml
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: honest-alpha-retained
provisioner: pd.csi.storage.gke.io
parameters:
  type: pd-balanced
reclaimPolicy: Retain
allowVolumeExpansion: true
volumeBindingMode: WaitForFirstConsumer
```

Set `STORAGE_CLASS=honest-alpha-retained`. Provision the `honest-alpha` Docker
Artifact Registry repository. Build Linux amd64 images on a Linux runner or with
Docker's target platform configured for the GKE node architecture. Authenticate
Docker using `gcloud auth configure-docker REGION-docker.pkg.dev`, then build with
`IMAGE_PREFIX=REGION-docker.pkg.dev/PROJECT/honest-alpha` and `PUSH_IMAGES=1`.

Create the namespace and credentials using the procedure above against an explicit
GKE context. Set `PUBLIC_HOSTNAME` to a domain you control, point its DNS to the GKE
Ingress address, and wait for the generated ManagedCertificate to become active.
The Ingress, backend health check and certificate are generated together. Browser
operator access refuses plain HTTP except on localhost. The model provider key is
mounted only into the worker; it is never placed in the API image or browser.

The generated network policies admit public traffic only to the API. The statistical
service accepts only API/worker traffic; PostgreSQL accepts only API/statistical
service traffic. The worker has no database credentials or raw-data volume. Live
mode permits external HTTPS to the model provider; demo mode makes no model calls.
Verify these policies before accepting a public deployment:

```bash
python3 deploy/kubernetes/verify_isolation.py --context "$KUBE_CONTEXT"
```

The check requires successful API/statistical-service/database paths and denies
worker connections to the API and database. A cluster without policy enforcement
must fail the negative controls; resource definitions alone do not prove isolation.

## CI/CD configuration

Pull requests run all backend tests, real PostgreSQL integration and browser tests,
then independently build and test the same containers in Kubernetes. Deployed
Python packages each enforce 70% coverage; the aggregate includes reference-agent
adapters and also enforces 70%. Coverage artifacts identify uncovered lines.

The `main` push job waits for both validation jobs and deploys immutable commit-tagged
images. Configure these GitHub repository/environment variables before merging:

| Variable | Meaning |
|---|---|
| `GCP_PROJECT`, `GCP_REGION` | Project and Artifact Registry region |
| `GKE_CLUSTER`, `GKE_LOCATION` | Cluster and zone |
| `GCP_WIF_PROVIDER` | Full Workload Identity Federation provider resource |
| `GCP_DEPLOY_SERVICE_ACCOUNT` | Deployment service account email |
| `PUBLIC_HOSTNAME` | Application HTTPS domain |

Restrict the provider to this repository's immutable numeric ID and `refs/heads/main`.
Give the deployment identity Artifact Registry write and the Kubernetes permissions
needed for this namespace; the project owner manages IAM and billing. Prefer
Workload Identity Federation over exporting a service account key. The workflow
fails explicitly if deployment configuration is missing.

The automated public release is deterministic mode: it validates the software and
real statistics, **not** LLM quality. Model/prompt promotion requires a separately
reviewed real-model evaluation; do not represent this workflow as model retraining.

## Operations and recovery

- `/live` checks the API process. `/ready` returns 503 when the database is unavailable.
- Queue limits default to three pending and 100 total runs in this deployment.
  Adjust these deliberately; do not discard history to reset the limit.
- Before a release, take a PostgreSQL `pg_dump` and snapshots of the prepared/run
  disks. Test restoring them into an isolated namespace. Treat them as one recovery
  set: a database without its matching artifacts is not a complete recovery.
- `deploy.sh` applies the additive holdout migration before readiness and rollout
  checks. It does not delete volumes or reset databases.
- Roll back application images by deploying a previously verified `IMAGE_TAG` and
  matching manifests. Keep the additive schema; do not roll the ledger backward.
- `kubectl scale deployment/api --replicas=2` increases API replicas; restore one
  after demonstrating both pods read the same history. Do not scale the worker.
- Logs are available with `kubectl logs deployment/api`, `deployment/worker`, and
  `deployment/test-interface`. GKE can collect these through Cloud Logging.

Kubernetes does not turn a trusted deployment into a raw-data sandbox. Administrators
and the API/statistical-service containers still have privileged access to prepared
data. Holdout validation measures marginal predictive persistence, not causality.
