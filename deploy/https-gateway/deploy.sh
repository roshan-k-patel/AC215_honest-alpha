#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
: "${KUBE_CONTEXT:?Set the GKE context}"
: "${IMAGE_TAG:?Set the gateway source commit}"
project=${GCP_PROJECT:-ac215-508515}
region=${GCP_REGION:-us-central1}
namespace=${KUBE_NAMESPACE:-honest-alpha}
image="${region}-docker.pkg.dev/${project}/honest-alpha/https-gateway:${IMAGE_TAG}"
kubectl --context "$KUBE_CONTEXT" apply -f deploy/https-gateway/internal-service.yaml
kubectl --context "$KUBE_CONTEXT" -n "$namespace" wait --for=jsonpath='{.status.loadBalancer.ingress[0].ip}' service/api-gateway --timeout=300s
upstream=$(kubectl --context "$KUBE_CONTEXT" -n "$namespace" get service api-gateway -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
docker build --platform linux/amd64 -t "$image" deploy/https-gateway
docker push "$image"
gcloud run deploy honest-alpha-gateway --project "$project" --region "$region" \
  --image "$image" --allow-unauthenticated --port 8080 \
  --service-account "honest-alpha-gateway@${project}.iam.gserviceaccount.com" \
  --network default --subnet default --vpc-egress private-ranges-only \
  --set-env-vars "GKE_UPSTREAM=${upstream}:80" \
  --memory 256Mi --cpu 1 --concurrency 40 --min-instances 0 --max-instances 2 --timeout 300 --quiet
