# Demo operator runbook

The presentation takes 10–15 minutes. Follow the [three-minute demo script](DEMO_SCRIPT.md)
for the onstage sequence; this runbook covers setup and recovery.
The official milestone requires an initial working pipeline, evidence, a minimal
UI/backend skeleton, and one complete retrieval example. A fresh model completion
within the presentation is optional. [Official requirements](https://harvard-iacs.github.io/2026-AC215/milestone2/).

## 1. Get the exact branch

```sh
git clone --branch feat/ms2-demo https://github.com/roshan-k-patel/AC215_honest-alpha.git
cd AC215_honest-alpha
git rev-parse HEAD
python scripts/demo.py check
```

For an existing checkout, first preserve personal changes, then fetch and switch
to `feat/ms2-demo`. Record the commit shown above for the rehearsal. Do not merge
last-minute changes immediately before presenting.

## 2. Set up once, before the meeting

Use Docker Desktop with at least 10 GB of memory, Docker Compose 2.20+ (the project
uses `include`), Python 3.11+ for the helper, make, and uv for the component tests.
The app itself runs in containers.

```sh
cp .env.example .env                 # only if .env does not already exist
mkdir -p ../secrets
# Obtain the team secrets privately; standard file: ../secrets/honest-alpha.env
# Required: POSTGRES_PASSWORD, APP_DB_PASSWORD; LLM_API_KEY for real embeddings/model calls.
# Set LLM_MODEL in .env to the intended exact model ID.
mkdir -p data/uploads data/prepared data/runs
python scripts/demo.py stage
```

Never paste secrets into terminal output, slides, Git or a screen share. The
helper checks presence without printing values. In `.env`, choose unused ports
if 8000/8001/5432 are occupied (`API_PORT`, `TI_PORT`, `POSTGRES_PORT`). Also choose
a separate `COMPOSE_PROJECT_NAME` when running alongside another stack.

Build and start the app using the existing configuration. These commands pass the
host identity and source revision without displaying secret values:

```sh
env UID="$(id -u)" GID="$(id -g)" GIT_COMMIT="$(git rev-parse HEAD)" \
  docker compose --env-file .env --env-file ../secrets/honest-alpha.env --profile jobs build
make up
make check
python scripts/demo.py doctor
python scripts/demo.py rehearse --retrieval
python scripts/demo.py agent --retrieval
```

`make check` runs component tests and database grants. It does not establish
scientific validity. The helper's rehearsal exercises the running API and test
service, not mocked versions. It reports the actual starting count, new looks,
repeat count and final count.

`agent --retrieval` is the complete fresh uploaded-data investigation available
today: it submits the committed sample to preparation, launches the existing
OpenHands baseline in its container, checks the resulting claim, ingests the new
transcript, and checks a real retrieval query. It prints a new run ID and the
exact app link. Expect about one minute for the model; rehearse before presenting.
It can return a different claim or no claims. A valid claim file is a format check,
not a scientific endorsement. The UI button is still disabled, and this command
does not implement the future controlled harness or score arbitrary user uploads.

For a nonstandard private file use `--secrets-file /absolute/existing/file` on
`agent` and `doctor`, and `make SECRETS=/absolute/existing/file ...` for Make
targets. Never display that file. Use the same Compose project and database for
the API and test interface; `rehearse` checks that the API actually sees the count.

For a fresh canonical model/scorer run, install DVC with GCS support and authenticate
the authorized Google account before the meeting:

```sh
gcloud auth application-default login
dvc pull build_suite_v2
# Set SUITE_VERSION=v2 in .env before restarting the services.
make up
python scripts/demo.py doctor --full
make run CASE=data/suite/v2/cases/c-08eeedda59 RUN_ID=r-friday-UNIQUE
```

Use a unique run ID. Never reuse a recorded run's ID. `CASE` and the suite mounted
by the scorer must both be v2. `make run SMOKE=1` uses a stub and must be labelled
as a plumbing check. A model call may take longer or give a different answer from
the recording. A new single-case scorecard is not the canonical forty-case pilot.
DVC permission errors do not mean the source code is broken. Ask the bucket owner
to confirm access if authenticated credentials still fail.

## 3. Put these windows in order

Use the four app tabs and prepared editor view in the [demo script](DEMO_SCRIPT.md).
The benchmark **evaluation** page displays the holdout verdict; the individual
run page does not show its holdout statistic. Keep the deck and spoken recording
ready, with the repo available for questions.

## 4. Live walkthrough

Follow [DEMO_SCRIPT.md](DEMO_SCRIPT.md): upload → completed real agent/code/claim
→ separate saved benchmark verdict → live retrieval → return to the deck.
Complete the model call before presenting. Keep counted-test behavior and
infrastructure for Q&A. This avoids waiting for a model endpoint or adding a
second walkthrough to the talk.

## 5. Fallback and recovery

| Problem | Action |
|---|---|
| Model endpoint slow or unavailable | Use the labelled recorded run and actual execution log. Do not wait through the presentation. |
| Canonical DVC data unavailable | Show the stored v2 verdict/scorecard. Upload, counted tests and recorded-user retrieval still work without the suite. |
| App down | Show committed screenshots in `evidence/`, then `python scripts/demo.py evidence`. This is recorded evidence, not a live app demonstration. |
| Retrieval down or key missing | Use the labelled recording's retrieval segment (1:10 onward), which shows the same earnings-yield question and actual source result. |
| Wrong port | `python scripts/demo.py doctor`; pass `--api-url` and `--ti-url` if overriding .env. Make's API targets also accept `API_URL=...`, TI targets accept `TI_URL=...`. |
| Old UI or missing outcome | Rebuild images and recreate services. A browser refresh does not update container code. |
| Count already above three | Explain existing history and use the report's delta. Do not delete/reset the database to obtain a prettier number. |
| Stage refuses an existing file | Preserve that run and use a separate checkout. The helper deliberately refuses to overwrite it. |
| Same CSV with changed hypotheses | Existing preparation can be reused silently. Use the exact committed files for the demo and disclose this known gap if asked. |

Before Friday, rehearse the complete sequence on the presenting laptop. Keep the
browser zoom readable. Confirm no key or credentials file is visible. Do not run
`make db-reset` or rebuild an entire suite during the meeting.
