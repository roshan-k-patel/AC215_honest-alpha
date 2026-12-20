# Honest Alpha on one machine

The application runs on one small virtual machine with Docker Compose. It is the same system
as the Kubernetes deployment in `deploy/kubernetes`, in demo mode: the same four containers,
images, settings, users and read-only filesystems. `tests/test_compose.py` compares
`compose.yaml` with the Kubernetes render and fails when they disagree.

The public address is served by the HTTPS gateway in `deploy/https-gateway`. The gateway
forwards to port 8000 on the machine's private address.

## What runs

| Container | Role | Networks | Data it mounts |
|---|---|---|---|
| `postgres` | The log of counted tests | `backend` | Its database folder |
| `api` | Pages, uploads, the run queue | `backend` | Prepared data, run folders |
| `test-interface` | The only place a test can run | `backend`, `tests` | Prepared data, read-only |
| `worker` | The seven research stages | `tests` | Run folders |

The worker reaches the test interface and nothing else. It mounts no dataset and holds no
database address. The `tests` network has no route out, and a host firewall rule
(`bin/egress-block`) stops every container from opening a connection out of the machine.
That includes the internet and the cloud metadata service.

## How a release reaches the machine

1. A commit lands on `main`.
2. The workflow runs the tests. When they pass, its release job pushes three images tagged
   with the commit.
3. Every two minutes `bin/update` on the machine reads the newest commit of `main`. When all
   three images for that commit exist, it fetches the commit's `schemas/`, `db/` and
   `compose.yaml`, applies the database migration and starts the new containers.
4. `bin/update` then waits for `/ready` and runs `bin/verify`. If either fails, it restores
   the previous release and exits with an error.
5. The release job passes only when the public site reports the commit at `/health`
   (`wait_for_release.sh`).

A release replaces the API container, so the site can return errors for a few seconds.
A running investigation gets up to ten minutes to finish before the worker is replaced.

## Layout on the machine

```
/opt/honest-alpha/
  .env              IMAGE_PREFIX, IMAGE_TAG (the commit in service), BIND_IP
  env/              one file of secrets per container, readable by root only
  release/          compose.yaml, schemas/, db/ and the commit they came from
  bin/              compose, update, verify, fetch-release, ar-login, egress-block
/var/lib/honest-alpha/
  database/  prepared/  runs/
```

Secrets, one file per container so that no container sees another's:

| File | Keys | Read by |
|---|---|---|
| `env/db.env` | `POSTGRES_PASSWORD`, `APP_DB_PASSWORD` | `postgres` |
| `env/runtime.env` | `DATABASE_URL`, `WRITE_ACCESS_TOKEN` | `api` |
| `env/ti.env` | `DATABASE_URL` | `test-interface` |
| `env/model.env` | `LLM_API_KEY` | `worker` |

## Commands

Run these as root on the machine.

```bash
/opt/honest-alpha/bin/compose ps                 # state of the four containers
/opt/honest-alpha/bin/compose logs --tail 50 api # logs
/opt/honest-alpha/bin/verify                     # health and isolation checks, one line each
/opt/honest-alpha/bin/update                     # follow main now
/opt/honest-alpha/bin/update <commit>            # deploy one commit, for example to go back
journalctl -u ha-update.service --since -1h      # what the updater did
systemctl stop ha-update.timer                   # hold the machine on its current release
```

## Setting up a new machine

1. Copy this folder to the machine and run `sudo ./install.sh`.
2. Write `/opt/honest-alpha/.env` and the four files under `env/`.
3. Run `bin/fetch-release <commit>`, then `bin/ar-login` and `bin/compose up -d --wait`.
4. Run `bin/verify`.

The machine needs read access to the image registry and an outbound internet connection for
the host. The containers get none.

## Tests

```bash
uv run --project src/api --frozen pytest -q deploy/machine/tests
```

- `test_compose.py`: the compose file matches the Kubernetes render and keeps the worker separated.
- `test_update.py`: the updater adopts a healthy release and goes back after a failed one.
- `test_release_gate.py`: the release job waits for the public site and no longer deploys to a cluster.
