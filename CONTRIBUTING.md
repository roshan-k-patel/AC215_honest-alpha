# Contributing

## Branches

| Branch | Purpose | How changes arrive |
|---|---|---|
| `main` | The last accepted milestone. Protected: no direct pushes, no force-pushes, no deletion. | Pull request from the milestone branch at submission, then a tag (`ms2`, `ms3`, ...). |
| `milestone2` (then `milestone3`, ...) | Integration branch for the milestone in progress. Created from `main`. | Pull requests from work branches. |
| `feat/<thing>` | Short-lived work branches off the milestone branch, one per piece of work. | Opened by whoever does the work; deleted after merge. |

## Team rules

1. Every change reaches `main` and the milestone branch by pull request. Direct pushes go to work branches only.
2. Environment files have one owner. The root `compose.yaml`, `Makefile`, `.env.example`, `secrets.env.example`, `.gitignore`, and every `Dockerfile`, `pyproject.toml` and `uv.lock` are owned by Roshan. A dependency or image change for a service is proposed by PR and merged by the owner, so two people never add conflicting dependencies in parallel.
3. `pyproject.toml` and `uv.lock` are both committed, per service, so every machine gets the same environment. Install with `uv sync`.
4. No secrets in the repository: no key files, no tokens in Dockerfiles (`ENV` and `ARG` persist in the image). Settings come from `.env` (git-ignored, no secrets; template in `.env.example`). Every secret lives in the `secrets/` folder one level above the repo: `../secrets/honest-alpha.env` (passwords, API keys; template in `secrets.env.example`), `../secrets/suite_seed`, and cloud key files, mounted read-only at `/secrets` where a container needs them.
5. Data is never committed. The base panel and suite versions are tracked with DVC in a private GCS bucket (CRSP-derived returns cannot be redistributed); user uploads are stored by content hash. Each container's README states which data version it reads.
6. Every service has a `Dockerfile`, a `pyproject.toml`, a `README.md` and `tests/`, and runs from the root `compose.yaml`. Dockerfiles copy `pyproject.toml` and `uv.lock` before the code, use a multi-stage build onto a slim image, run as a non-root user, and have a `.dockerignore`.
7. `make check` is the gate: the compose file resolves, every service's unit tests pass, and the log grants hold (proven by trying to update and delete as the application role). A commit that fails it does not go in. `make ms4-check` applies fatal lint checks and a coverage floor to backend packages; the MS4 CI workflow also builds the local application and runs browser/system tests.
8. Every member can explain every component. Code that only its author understands is rewritten or documented before it is merged.
