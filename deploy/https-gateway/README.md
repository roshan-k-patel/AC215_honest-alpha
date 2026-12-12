# HTTPS gateway to GKE

Cloud Run terminates HTTPS on its default `run.app` hostname. Nginx forwards
requests, including the browser's operator Authorization header, over Direct VPC
egress to the internal GKE `api-gateway` load balancer. The gateway holds no
operator token, model key, data volume or database credentials. It reuses the existing Cloud Run runtime identity; no new IAM roles are granted.
API write authorization stays in GKE.

Uploads are limited to 32 MiB by the gateway; Cloud Run HTTP/1 request limits also
apply. Proxy requests time out after 300 seconds. Research execution remains an
asynchronous GKE worker job, so the gateway does not need a long-lived connection.
Maximum two gateway instances, minimum zero. The first visit after idling can have
a cold start. This is one shared workspace, with public reads and operator writes.

## Deploy

Use the existing GKE context and authenticated Docker Artifact Registry access.
The existing public `honest-alpha-api` Cloud Run service is reused. Its old
revision remains available for rollback; old storage is not deleted. Its volume
mount and application secrets are detached from the gateway revision. The
checked-in internal service assumes default VPC, us-central1 default subnet
`10.128.0.0/20`; adjust these together for a different environment.

```sh
export IMAGE_TAG=$(git rev-parse HEAD)
deploy/https-gateway/deploy.sh
```

After verifying HTTPS readiness, upload, research completion and saved records,
retire the old public HTTP load balancer:

```sh
kubectl --context "$KUBE_CONTEXT" -n honest-alpha patch service api \
  --type merge -p '{"spec":{"type":"ClusterIP"}}'
```

Keep `PUBLIC_ACCESS` unset on ordinary GKE manifest releases. The separate internal
`api-gateway` service is retained by those non-pruning applies. Do not replace the
internal Service without updating the gateway upstream address. The original
`api` service remains available for operator port-forwarding and diagnostics.

No application image rebuild is required to change the gateway. Deploying new API
images on GKE automatically updates the application served through HTTPS.
