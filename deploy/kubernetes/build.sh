#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
: "${IMAGE_PREFIX:?Set IMAGE_PREFIX, for example REGION-docker.pkg.dev/PROJECT/honest-alpha}"
: "${IMAGE_TAG:?Set an immutable IMAGE_TAG}"
context=$(mktemp -d)
trap 'rm -rf "$context"' EXIT
docker build -f src/api/Dockerfile -t "${IMAGE_PREFIX}/api-base:${IMAGE_TAG}" src
cp -R specs "$context/specs"
cp -R src/generator/examples/user_upload "$context/sample"
cp deploy/kubernetes/Dockerfile.api "$context/Dockerfile"
docker build --build-arg "API_BASE=${IMAGE_PREFIX}/api-base:${IMAGE_TAG}" -t "${IMAGE_PREFIX}/api:${IMAGE_TAG}" "$context"
docker build -f src/test_interface/Dockerfile -t "${IMAGE_PREFIX}/test-interface:${IMAGE_TAG}" src
docker build -t "${IMAGE_PREFIX}/harness:${IMAGE_TAG}" src/harness
if [[ ${PUSH_IMAGES:-0} == 1 ]]; then
  for component in api test-interface harness; do
    docker push "${IMAGE_PREFIX}/${component}:${IMAGE_TAG}"
  done
fi
