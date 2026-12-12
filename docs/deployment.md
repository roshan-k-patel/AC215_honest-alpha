# Deployment: the API on Cloud Run

The API runs as one Cloud Run service. This page says what is deployed, how to deploy and redeploy it, how to read its logs, and how to call it.

| Setting | Value |
|---|---|
| Project | `ac215-508515` |
| Region | `us-central1` |
| Service | `honest-alpha-api` |
| Image | `us-central1-docker.pkg.dev/ac215-508515/honest-alpha/api:<git commit>` |
| Data | bucket `honest-alpha-api-data`, mounted at `/data` |
| Identity | service account `honest-alpha-api@ac215-508515.iam.gserviceaccount.com` |
| Size | 1 CPU, 2 GiB memory, 0 to 2 instances |

The files are in [`deploy/cloudrun/`](../deploy/cloudrun/): `Dockerfile`, `stage.sh`, `deploy.sh` and `smoke.sh`.

## What is deployed

- The API: the pages, dataset upload and preparation, the run and evaluation views, and search over run transcripts.
- One recorded run, baked into the image as a seed. It is the free agent on a no-signal case of suite v2, with the scorer's verdict. The service copies it into the bucket at the first start, so the pages have something to show.
- The suite specs and the JSON schemas, baked into the image. Compose mounts them locally.

## What is not deployed

- **Postgres.** The service has no database. Its registry and its search index are in memory.
- **The free agent and the scorer.** They run locally through Compose.
- **The harness and the test interface are not part of this service.** They run on Cloud Run as a separate, private job with its own log: see [`deploy/cloudrun/harness-job/`](../deploy/cloudrun/harness-job/README.md).
- **Starting a run.** See the last section.

## How data survives a restart

Uploads and run records are files under `/data`, and `/data` is the bucket. With `RESTORE_FROM_DISK=1` the service rebuilds its registry and its search index from those files each time it starts (`src/api/api/restore.py`). A restart, a new revision or a scale to zero loses nothing that is in the bucket.

Two instances can run at once, each with its own registry. Before a dataset listing, an instance rescans the bucket if its last scan is older than 15 seconds. An upload taken by one instance shows on the other within that time.

Counted tests and suite versions exist only in Postgres. The deployed service shows none, because it starts no runs.

## Deploy

You need `gcloud` signed in to an account that owns the project, and a clean checkout of the commit to deploy.

```bash
deploy/cloudrun/deploy.sh setup    # enable three APIs; create the image repository, bucket and service account
deploy/cloudrun/deploy.sh build    # build for linux/amd64 with Cloud Build and push
deploy/cloudrun/deploy.sh grants   # print the access commands; the project owner runs commands 1 and 2
deploy/cloudrun/deploy.sh deploy   # deploy the image; the new service is private
SMOKE_TOKEN=$(gcloud auth print-identity-token) deploy/cloudrun/smoke.sh "$(deploy/cloudrun/deploy.sh url)"
```

Then the project owner runs command 3 from `deploy.sh grants` to open the service to the public, and the smoke test runs once more without a token.

`deploy.sh` with no argument runs `setup`, `build` and `deploy` in order. It stops before `deploy` and prints the access commands if the service account cannot yet use the bucket.

The script grants no role and opens nothing to the public. It prints three commands for the owner:

1. The service account reads and writes the data bucket (`roles/storage.objectUser`). The bucket cannot be mounted without it, and the service does not start.
2. The service account reads the embedding key (`roles/secretmanager.secretAccessor` on `honest-alpha-llm-key`). This applies only when that secret exists.
3. Anyone may call the service (`roles/run.invoker` for `allUsers`).

### The embedding key

Search embeds the question with the key in `LLM_API_KEY`. The key is the Secret Manager secret `honest-alpha-llm-key`, and Cloud Run passes it to the container as that environment variable. The key is in no image and in no file in the repository.

If the secret does not exist, `deploy.sh` deploys without it. The service starts and search uses a local word-hash embedder. Results are rougher and nothing is sent to a model provider.

### What the build sends

`stage.sh` copies the build context into a temporary folder: the `api` and `generator` packages, `specs/`, `schemas/` and the four files of the recorded run. Cloud Build receives that folder only. `data/`, `.env` and `../secrets` are never copied.

## Redeploy

```bash
git pull
deploy/cloudrun/deploy.sh build && deploy/cloudrun/deploy.sh deploy
deploy/cloudrun/smoke.sh "$(deploy/cloudrun/deploy.sh url)"
```

A redeploy keeps the bucket, so uploads stay. It also keeps the access setting: the script leaves the access flag out when the service already exists.

To go back to an earlier build, deploy its tag: `TAG=<earlier short commit> deploy/cloudrun/deploy.sh deploy`.

## Logs

Cloud Run sends the container's output to Cloud Logging. The API logs each request, each upload, and one `restored from /data` line at start that counts the datasets and transcripts it found.

```bash
gcloud run services logs read honest-alpha-api --project ac215-508515 --region us-central1 --limit 100
```

To follow the log live, use the Logs tab of the service in the Cloud Run console. The command-line `logs tail` needs the gcloud beta component, which is an extra install.

In the console, open Logging, then Logs Explorer, with this filter:

```
resource.type="cloud_run_revision"
resource.labels.service_name="honest-alpha-api"
```

Add `severity>=ERROR` for failures only, or `textPayload:"restored from"` for the start-up lines. The service's page in the Cloud Run console also has a Logs tab and a Metrics tab with request count, latency and instance count.

## Calling the service

```bash
URL=$(deploy/cloudrun/deploy.sh url)

# is it up, and which commit is it running
curl -s "$URL/health"

# the runs it knows, with the scorer's verdict where there is one
curl -s "$URL/runs"

# search the run transcripts
curl -s "$URL/ask?q=which+runs+claimed+V10&k=3"

# upload the synthetic sample and prepare it
curl -s -X POST "$URL/datasets" \
  -F "data=@src/generator/examples/user_upload/panel.csv" \
  -F "dictionary=@src/generator/examples/user_upload/dictionary.csv" \
  -F "hypotheses=@src/generator/examples/user_upload/hypotheses.yaml"
```

`/docs` lists every endpoint with its inputs and outputs.

## The smoke test

`deploy/cloudrun/smoke.sh <base-url>` prints one line per check and exits non-zero if any check fails.

| Check | Passes when |
|---|---|
| `GET /health` | 200 and `ok` is true |
| `GET /runs` | 200 and the list contains the seeded run |
| `POST /datasets` with the sample | 201, or 200 when the sample was prepared before |
| `GET /datasets` | 200 and the list contains that upload |
| `POST /runs` | 503, 404 or 405. Any success code fails the test. |
| `GET /ask` | 200 with a list of hits |

It works against a local container too:

```bash
deploy/cloudrun/stage.sh /tmp/ha-stage && docker build -t honest-alpha-api-cloudrun /tmp/ha-stage
docker run --rm -p 127.0.0.1:18080:8000 -v /tmp/ha-data:/data honest-alpha-api-cloudrun
deploy/cloudrun/smoke.sh http://127.0.0.1:18080
```

## The live image with recorded runs

The plain image shows one seeded run. The live service runs a second image built on top of it, with
a set of recorded runs baked in, read-only. Its tag ends in `-meeting`.

```dockerfile
FROM us-central1-docker.pkg.dev/ac215-508515/honest-alpha/api:<commit>
COPY --chown=api:api runs /presentation/runs
ENV RUNS_DIR=/presentation/runs \
    RESTORE_INDEX_DIR=/seed/runs
```

`runs/` holds one folder per run (`run.json`, `claim.json`, `outcome.json`, `launch.json`,
`transcript.jsonl` and `stages/`), plus two files the service reads at start because it has no
database: `registry_tests.jsonl`, one row of the tests table per line, oldest first, and
`suite_versions.json`. Build it with `gcloud builds submit <folder> --tag ...api:<commit>-meeting`
and deploy it with `TAG=<commit>-meeting deploy/cloudrun/deploy.sh deploy`.

To move to a new commit and keep the same recorded runs, copy them from the image that is live:

```dockerfile
FROM us-central1-docker.pkg.dev/ac215-508515/honest-alpha/api:<old commit>-meeting AS old
FROM us-central1-docker.pkg.dev/ac215-508515/honest-alpha/api:<new commit>
COPY --from=old --chown=api:api /presentation/runs /presentation/runs
ENV RUNS_DIR=/presentation/runs \
    RESTORE_INDEX_DIR=/seed/runs
```

These recorded runs include the scorer's verdict for benchmark cases. That is a choice made for the
milestone 3 meeting. The plain image, with the seeded run alone, shows no benchmark result.

### An uploaded dataset, run in the cloud and shown on the live service

The public service cannot start a run, and it has no database, so a run on an uploaded dataset
reaches the live console in four steps. This was done on 21 November for the example bundle
(`make demo-zip`), dataset `u-c21bae3f8f`.

1. **Upload** the zip in the live console, or with `curl -F data=@demo/data/example-dataset.zip <url>/datasets`.
   The service prepares it into the bucket under `prepared/<hash>/cases/<id>/`.
2. **Hand it to the harness job.** Copy `case.json` and `train.parquet` to
   `cloud-harness/cases/<id>/`, and `case.json` and `brief.md` to `cloud-harness/briefs/<id>/`. Then
   `deploy/cloudrun/harness-job/job.sh deploy <id>` and `job.sh run`.
3. **Fetch** the run folder from `cloud-harness/runs/` and the exported log from
   `cloud-harness/logs/<execution>/task-0/tests.csv`.
4. **Add it to the live image.** Build on the live image: copy the run folder into
   `/presentation/runs/`, and append the log rows to `registry_tests.jsonl` as JSON, with their ids
   moved above the ids already in the file. Deploy that image.

The run of 21 November: execution `honest-alpha-harness-xbdm4`, gpt-6.1-sol, locked settings, 31
seconds, $0.026. It counted 14 tests, claimed `gross_profitability` (5.67) and dropped the copy,
`operating_margin`, at the re-test. The log refused the update attempt. The live console shows the
dataset with 14 tests counted and a pass mark of 2.91, and the run opens step by step. Live image:
`api:82e5e4f-meeting-r2`.

One limit shows here. The cloud log lasts for one task, so a second cloud run on the same dataset
would start its own count. Carrying the count between cloud runs needs Cloud SQL.

## Why the public service starts no runs

A run starts an agent that has a shell. The agent reads the uploaded dictionary and hypotheses as part of its task. In a service that holds a model key, that key is in the agent's environment.

A stranger could upload a file whose text tells the agent to print its environment into its report. The service would then hand that report to anyone who asked for it. The key would be public.

So the deployed service has no launcher. `POST /runs` answers 503, and the smoke test fails if it ever answers with a success code. Runs happen locally through Compose, where the agent sits in its own container on its own network and the person who uploads the data is the person who owns the key. The only use the public service makes of the key is to embed search questions.

## Known limits

- The data folder is a bucket mounted with Cloud Storage FUSE. It has no file locking. If two instances prepare the same new file at the same moment, one of the two uploads can fail. Uploading the file again fixes it.
- A cold start reads the bucket and embeds the stored transcripts again. With a key that is one small embedding request per transcript.
- Uploads are open to anyone once the service is public. The instance cap and the memory limit bound the cost. The bucket has no size cap.
