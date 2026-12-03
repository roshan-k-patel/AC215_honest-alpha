# Testing and reproducibility

## Backend checks

With the local application running:

```sh
TEST_DATABASE_URL=postgresql://app:local-demo-app@localhost:15432/honest_alpha make ms4-check
```

`scripts/check_ms4.sh` checks JavaScript syntax, fatal Python lint issues, and the five backend suites with **at least 50% line coverage per package**. `TEST_DATABASE_URL` enables real PostgreSQL integration; these tests are skipped if it is absent. Test tools require `uv`, Python, Node.js/npm and Docker. The application itself requires only Docker/Compose.

The combined suite contains 372 backend checks: API 105, statistical service 39, harness 99, scorer 28 and generator 101. JUnit and coverage XML are written under ignored `test-results/`; fresh CI artifacts record results for the tested commit.

## Browser and system checks

Browser tests open the sample's reserved data and permanently close that sample family. Use a fresh disposable project, separate from a database whose research history you need:

```sh
export COMPOSE_PROJECT_NAME=honest-alpha-check
export MS4_PORT=18774
export MS4_DB_PORT=15436
export MS4_BASE_URL=http://127.0.0.1:18774
make ms4-up
TEST_DATABASE_URL=postgresql://app:local-demo-app@localhost:15436/honest_alpha make ms4-check
make ms4-e2e
make ms4-down
```

Use another project name for a later independent run; existing volume history intentionally survives shutdown. Reusing an opened sample is not a fresh evaluation. `make ms4-e2e` installs locked npm dependencies and Chromium, then runs five system tests. The restart check inherits the same Compose project and ports.

## What is exercised

| Layer | Behavior |
|---|---|
| Unit/component | Upload and preparation validation, schema contracts, statistics, pipeline decisions, scorer, API responses and errors |
| Queue/worker | Duplicate publication, metadata-only jobs, pinned models, timeout/nonzero exit, saved failure state and interrupted-job recovery without replay |
| PostgreSQL | Shared counting, repeats, cross-connection visibility, append-only grants, frozen holdout reservations and terminal records |
| MCP | Real protocol and pipeline execution; wrong identities, failed ledger writes, invalid model output, unavailable final count and closed-family handling |
| Holdout adversarial checks | Two independent API file roots racing for access; direct statistical bypass; missing database or failed completion; changed data/metadata; deleted legacy files; denied UPDATE/DELETE |
| Browser/system | Upload → queued research → candidate evidence → freeze/evaluate → closed queue; invalid upload/missing run; restart persistence; historical research versus validation display; direct REST bypass refusal |

The default system tests use deterministic model replies and real production statistics, services, database and containers. Paid model calls are not part of CI. An unscored benchmark `outcome` remains null; user-data validation is a separate `holdout_validation` record.

## Continuous integration

`.github/workflows/ms4.yml` builds all application images on push and pull request, runs backend and real-database checks with coverage gates, and executes Chromium system tests. It retains JUnit, coverage, browser and container-log artifacts on success or failure, then stops the containers. No model key, private market data or cloud account is required.

CI validates software behavior and reproducible startup. It does not establish predictive accuracy, identify unique causal effects, or deploy a public service. The lint gate targets fatal errors (`E9,F63,F7,F82`), not a repository-wide formatting standard.
