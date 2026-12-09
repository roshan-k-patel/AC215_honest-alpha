# View the MS4 UI on GKE

The shared deployment is in project `ac215-508515`, cluster
`honest-alpha-ms4-demo`, zone `us-central1-a`, namespace `honest-alpha`.
It uses a private ClusterIP service; there is no public website address.

With Google Cloud CLI, the GKE authentication plugin, kubectl, and an account
already authorized for this cluster:

```sh
gcloud container clusters get-credentials honest-alpha-ms4-demo \
  --zone us-central1-a --project ac215-508515
kubectl --context gke_ac215-508515_us-central1-a_honest-alpha-ms4-demo \
  -n honest-alpha port-forward service/api 18781:80
```

Keep that terminal running, then open:

- Landing page: http://127.0.0.1:18781/#home
- Research library: http://127.0.0.1:18781/#overview
- Saved GKE investigation: http://127.0.0.1:18781/#run/r-8598d4af4068

These localhost links work on each teammate's machine after starting their own
tunnel. They do not depend on another teammate's laptop. Reconnect the tunnel
if its selected pod is replaced by a deployment.

Browsing records needs no operator token. Uploading, launching research and
freezing findings require the existing operator access code, shared separately
through the team's private channel. Do not commit it or put it in a URL.
The shared demo uses synthetic data and fixed model responses; its statistical
tests and persistent ledger are real. Freezing a finding permanently closes
research on that data family.

The UI redesign is packaged in the API image. Worker and statistical-service
images do not need rebuilding for an exclusively frontend release. The rollout
preserves the existing database, prepared datasets and run artifacts.
