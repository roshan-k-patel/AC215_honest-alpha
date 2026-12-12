# The harness as a Cloud Run job

The controlled pipeline on Google Cloud. One job, `honest-alpha-harness`, with three containers in
every task. One task runs one case.

| Container | What it is | What it mounts |
|---|---|---|
| `harness` | The seven steps (`src/harness`), unchanged | The case's `case.json` and `brief.md`, read-only. A folder for finished runs. The model key. |
| `test-interface` | The only place a test can run (`src/test_interface`), unchanged | The case with its training data, read-only |
| `log` | Postgres with the project's schema and grants | A folder for the exported log |

The harness never mounts the case data. It reaches the test interface on `localhost`, and the test
interface writes each test to the log before it answers. The application role can add rows to the
log and can never change or delete them. Before the task ends, the log container writes its tables
to the bucket, with the result of an attempt to update a row as the application role.

A job has no address. Only an account with permission on the project can start it, so the reason
the public service starts no runs (`docs/deployment.md`) does not apply here.

## Commands

```bash
deploy/cloudrun/harness-job/job.sh build                 # three images, with Cloud Build
deploy/cloudrun/harness-job/job.sh cases <id> [...]      # copy cases to the bucket
deploy/cloudrun/harness-job/job.sh deploy <id> [...]     # create or update the job, one task per case
deploy/cloudrun/harness-job/job.sh run --stub            # a run with no model and no key
deploy/cloudrun/harness-job/job.sh run                   # a real run
deploy/cloudrun/harness-job/job.sh fetch <out-dir>       # run folders and exported logs
```

Where things land in the bucket `honest-alpha-api-data`, under `cloud-harness/`:
`cases/<id>/` (data, for the test interface), `briefs/<id>/` (no data, for the harness),
`runs/r-cloud-<execution>-<id>/` (the run folder) and `logs/<execution>/task-<n>/` (the log).
The public service reads none of these folders.

## What was checked

Execution `honest-alpha-harness-zxx5p`, three development cases, gpt-6.1-sol, frozen settings:
three of three tasks succeeded. Against the laptop runs of the same cases the counted tests, every
planned-test statistic and the claims are identical. Each exported log has one row per counted
test, and the update attempt was refused with "permission denied for table tests".

## How a task ends

Cloud Run ends a task when any container exits. So the test interface and the log run until the
platform stops them, and the harness is the only container that exits. It raises a flag when it has
finished, the log container exports its tables and raises a second flag, and the harness then exits.

## Limits, and the next step

- **The log lives for one task.** A count does not carry from one cloud run to the next. The next
  step is Cloud SQL, which needs `roles/cloudsql.client` for the job's service account.
- **One service account for the three containers.** The separation is by what each container
  mounts, as in Compose. A dedicated account for the harness, with no access to the bucket's case
  data, would make it a rule of the platform. The project owner grants those roles.
- **The model key is the OpenAI key already in Secret Manager**, so the job runs gpt-6.1-sol. A
  Claude model needs a second secret and the grant to read it.
- **The scorer still runs locally**, because it reads the answer keys.
