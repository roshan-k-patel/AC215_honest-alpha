# Use Honest Alpha over HTTPS

Open **https://honest-alpha-api-545275608783.us-central1.run.app/#home**.
No Google Cloud CLI, Kubernetes access or tunnel is needed.

- Research library: https://honest-alpha-api-545275608783.us-central1.run.app/#overview
- Upload / new investigation: https://honest-alpha-api-545275608783.us-central1.run.app/#new
- Saved GKE report: https://honest-alpha-api-545275608783.us-central1.run.app/#run/r-8598d4af4068

Reading records is public. Uploading data, starting research and evaluating
holdout requires the existing shared operator access code. The browser prompts
when a write is needed and keeps the code only in page memory. Share the code
separately in the team's private channel; do not commit it or add it to a URL.

The shared deployment still uses fixed model responses with real statistical
tests and a persistent ledger. HTTPS does not switch the research model to live
inference. Freezing findings closes further research on that data family.

## Deployment

The existing Cloud Run service `honest-alpha-api` now acts as an Nginx HTTPS
gateway. Direct VPC egress connects it to GKE's internal `api-gateway` load
balancer. The API, worker, statistical service, database and artifacts remain on
GKE in `ac215-508515`, cluster `honest-alpha-ms4-demo`, zone `us-central1-a`,
namespace `honest-alpha`. Previous Cloud Run application revisions and their
stored data were not deleted.

The old public HTTP load balancer is retired after HTTPS verification. Keep
`PUBLIC_ACCESS` unset when applying the ordinary GKE manifests. The separate
internal `api-gateway` service stays in place across those non-pruning applies.
See [gateway deployment and rollback notes](../../deploy/https-gateway/README.md).
The gateway permits uploads up to 32 MiB, has at most two instances, and can scale
to zero. An initial visit after inactivity can take longer.

## Optional operator tunnel

This remains available for diagnostics; teammates do not need it for normal use.

```sh
gcloud container clusters get-credentials honest-alpha-ms4-demo \
  --zone us-central1-a --project ac215-508515
kubectl --context gke_ac215-508515_us-central1-a_honest-alpha-ms4-demo \
  -n honest-alpha port-forward service/api 18781:80
```

Then open http://127.0.0.1:18781. Restart the tunnel if its selected pod is replaced.
