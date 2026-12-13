# Security and isolation

This page lists what the system enforces, where each rule lives in the code, and how to check it. It ends with the limits: what is left unprotected.

## Network policy

On Kubernetes, `deploy/kubernetes/render.py` writes a `default-deny` policy that blocks all traffic to and from every pod in the namespace. One policy per workload then opens the paths below. Every workload may also reach cluster DNS on port 53.

| Workload | Accepts connections from | May connect to |
|---|---|---|
| `api` | Any source, on port 8000 | `postgres` on 5432, `test-interface` on 8001 |
| `test-interface` | `api` and `worker`, on port 8001 | `postgres` on 5432 |
| `postgres` | `api` and `test-interface`, on port 5432 | nothing |
| `worker` | nothing | `test-interface` on 8001 |

The worker has no path to the database or to the API. In live mode the renderer adds one rule to the worker: outbound TCP on port 443 to any address outside the private ranges `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16` and `169.254.0.0/16`. Demo mode has no such rule.

The test interface has a cluster-internal Service only. Its routes and its MCP endpoint are not reachable from outside the cluster.

Check the policies on the running cluster:

```bash
python3 deploy/kubernetes/verify_isolation.py --context "$KUBE_CONTEXT"
```

The script opens real connections from inside the pods. It fails if an allowed path is closed or if the worker can reach the API or Postgres.

The Compose stacks separate services by network membership. In `compose.ms4.yaml` the worker joins only the `tests` network, Postgres joins only `backend`, and the test interface joins both.

## Pod settings

The `api`, `test-interface` and `worker` containers run as a non-root user with a read-only root file system, all Linux capabilities dropped, privilege escalation off and the default seccomp profile. No pod mounts a Kubernetes service-account token.

## Database grants

`db/02-grants.sql` creates the application role that the API and the test interface connect as. `db/04-holdout-results.sql` adds one table with the same pattern.

| Tables | The application role can | The application role cannot |
|---|---|---|
| `tests`, `holdout_looks`, `events`, `event_chunks`, `holdout_results` | select, insert | update, delete |
| `runs`, `datasets`, `cases`, `claims` | select, insert, update | delete |
| `suite_versions`, `families`, `outcomes` | select, insert | update, delete |

The role has no delete grant on any table. A counted test, once written, stays as written for every service that uses this role.

To check the grants on the development stack:

```bash
make db-check
```

This runs `scripts/check_db_grants.sh` inside the Postgres container as the application role. Inserts must succeed. An update or delete on `tests`, an update on `holdout_looks`, a delete on `events`, a delete on `runs` and a `drop table` must all be refused. The superuser then removes the check rows.

## What the worker can see

| Stack | Mounts | Credentials |
|---|---|---|
| Kubernetes | The `runs` volume, the schemas (read-only), a scratch `/tmp` | The model key only |
| No-keys stack | The `runs` volume, the schemas (read-only) | None. The live overlay adds the model settings. |

The worker has no mount of the prepared data and no database URL. When the API queues an investigation, it copies two files into the run folder: `case.json` (the dataset's description) and `brief.md`. The pipeline reads those and gets every statistic from the test interface, which counts it.

In the development stack the pipeline runs as a job. That container mounts `case.json` and the brief read-only, its own run folder, the schemas and the prompts.

## The operator write token

When `WRITE_ACCESS_TOKEN` is set on the API, every request that is not GET, HEAD or OPTIONS must carry `Authorization: Bearer <token>`. A request without it gets status 401. Uploading a dataset, starting an investigation and running the held-back check are all writes.

Reads are public. Anyone who can reach the API can read every page and every GET route.

`GET /capabilities` reports `write_access_required`. The workspace asks for the token when a write needs it and keeps it in page memory only. It refuses to send the token over plain HTTP unless the host is `localhost` or `127.0.0.1`. `create_secrets.py` rejects a token shorter than 32 characters.

## MCP token rules

These rules are in `src/test_interface/test_interface/mcp_server.py` and `app.py`.

- `/mcp` is off unless `TI_MCP_TOKEN` is set or `TI_MCP_OPEN` is `1`.
- With `TI_MCP_TOKEN` set, every `/mcp` request must carry `Authorization: Bearer <token>`. Others get status 401.
- The token must be at least 24 characters. The service refuses to start with a shorter one.
- The token guards `/mcp` only. `POST /tests` and the other routes stay open. `TI_MCP_ONLY=1` removes `POST /tests`, `GET /cases` and `GET /families`, and it requires a token. `/mcp`, `/health` and the generated FastAPI pages stay.
- The endpoint checks the `Host` header against local names plus `TI_MCP_ALLOWED_HOSTS`.

The Kubernetes and no-keys stacks set `TI_MCP_OPEN=1` with no token. The network rules above are what protect the endpoint there. `make mcp-token` creates a token for the development stack and writes it to the secrets file without printing it.

## What is kept private

- **Held-back data and benchmark answers.** For a benchmark suite, the held-back months and the answer keys are mounted only into the scorer job, which runs after an investigation ends. The test interface mounts the suite's `cases/` folder and reads only `case.json` and `train.parquet`. It rejects any test on months outside the research months.
- **Run folders.** Everything under `data/` is ignored by git. A scored benchmark run folder holds the scorer's verdict, which reveals the answer for that dataset. The pipeline job in the development stack therefore mounts only its own run folder. `make backup-runs` archives run records and copies them to `RUNS_BACKUP_URL`. Point that setting at a private location.

The reason is the same in both cases. A benchmark result means something only if the model under test could not have seen the answer.

## How secrets are stored

- **Development stack.** Secrets live in `../secrets/honest-alpha.env`, one level above the repository. `.env` holds settings only, and `make env-check` fails if a secret is set there. `.env` is ignored by git.
- **No-keys stack.** The database credentials in `compose.ms4.yaml` are public fixtures. The ports bind to the loopback address. Do not expose this stack on a network.
- **Live overlay.** Model keys come from your shell. Only the worker receives them.
- **Kubernetes.** `create_secrets.py` sends values to `kubectl` on standard input and prints none. `render.py` writes no Secret. Each workload receives only the secret values it uses.
- **Releases.** The deploy job uses short-lived identity tokens. No cloud key is stored in the repository or in CI.

## Limits

- **Reads are public.** There are no user accounts. Runs, tests, transcripts, findings and exports are readable by anyone who can reach the API. If a run folder on the server holds a scorer verdict, `GET /runs/{run_id}` returns it.
- **One token covers all writes.** Anyone who holds it can upload, start investigations and open held-back data. If `WRITE_ACCESS_TOKEN` is unset, as in the local stacks, writes are open to anyone who can reach the port.
- **The database superuser can change anything.** The append-only rule is a set of grants on the application role. There are no triggers behind it. Anyone with the superuser password, or with shell access to the Postgres pod, can update or delete ledger rows.
- **The application role can still insert.** A compromised API or test interface could add rows to the ledger tables and update rows in `runs`, `datasets`, `cases` and `claims`.
- **A live-mode worker can reach any public HTTPS address.** The rule allows port 443 to all public addresses. It does not name the model provider.
- **Network policies need an enforcing cluster.** On a cluster without enforcement they are stored and ignored. Run `verify_isolation.py`.
- **Compose networks allow outbound traffic.** The networks in the Compose files are ordinary bridge networks. A container on them can connect to the internet.
- **The worker mounts the whole runs volume read-write.** It can read and change every run folder on it.
- **Services that hold data are trusted.** The API and the test interface mount the prepared data, which includes the held-back months of uploaded datasets. Code in those services limits tests to the research months. The file system does not.
- **The MCP token guards one route.** It does not protect `POST /tests`. On the development stack, any local process can call the test interface on port 8001.
- **Administrators are trusted.** A cluster administrator can read Secrets and volumes. Anyone who can push to `main` can release when the release workflow is enabled.

## Next

- [Deploy](deploy.html)
- [Configuration](configuration.html)
- [Ledger tables](ledger.html)
