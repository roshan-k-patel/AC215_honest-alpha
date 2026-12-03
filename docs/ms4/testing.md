# Testing and reproducibility

## Backend checks

With the local application running:

```sh
TEST_DATABASE_URL=postgresql://app:local-demo-app@localhost:15432/honest_alpha make ms4-check
```

`scripts/check_ms4.sh` checks JavaScript syntax, fatal Python lint issues, and all seven backend suites. The five deployed packages each require **at least 70% line coverage**; the combined backend including the two reference-agent adapters also requires 70%. `TEST_DATABASE_URL` enables real PostgreSQL integration; these tests are skipped if it is absent. CI always supplies it. Test tools require `uv`, Python, Node.js/npm and Docker. The local application itself requires only Docker/Compose.

JUnit and coverage XML are written under ignored `test-results/`; fresh CI artifacts record results for the tested commit. `coverage-summary.json` records each service's coverage, aggregate coverage, uncovered lines, and functions containing those lines. Deployment contract tests live under `deploy/kubernetes/tests`.

Coverage gaps include API command-line entrypoints and some retrieval/provider-error paths; generator command-line orchestration; scorer database/export error handling; harness live-provider failures and CLI paths; and reference-agent `run_case` execution through external vendor SDKs/CLIs. Reference adapters have lower coverage than deployed services. Unit tests exercise their command construction and parsing, but do not run paid vendor agents. Real-provider and GKE IAM/network integrations require separate acceptance runs; a green software test suite does not establish those integrations work.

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
| Statistical receipts | REST and MCP responses bound to dataset, research family, canonical test, requested variables and controls; finite signed statistics, consistent count/hurdle/repeat state; incomplete final closure state stops publication |
| Holdout adversarial checks | Two independent API file roots racing for access; direct statistical bypass; missing database or failed completion; changed data/metadata; deleted legacy files; denied UPDATE/DELETE |
| Browser/system | Upload → queued research → candidate evidence → freeze/evaluate → closed queue; invalid upload/missing run; restart persistence; historical research versus validation display; direct REST bypass refusal |

The default system tests use deterministic model replies and real production statistics, services, database and containers. Paid model calls are not part of CI. An unscored benchmark `outcome` remains null; user-data validation is a separate `holdout_validation` record.

`src/harness/tests/test_receipt_integrity.py` injects faults after the real service
has committed a test. Invalid responses stop the runner without a claim or replay,
and the original counted look remains in the service ledger. Normal REST/MCP and
same-family repeat tests separately check that valid research still completes.
Two-sided direction selection also requires a two-sided service policy before any
model call. The result schema participates in the recorded schema version.
These checks detect protocol and configuration faults within the trusted service
boundary; they do not authenticate statistics from a compromised service or prove
predictive accuracy. A failed request may already have committed a look: inspect
the authoritative ledger, not only the last verified count in the failed run.

## Continuous integration

`.github/workflows/ms4.yml` builds all application images on push and pull request, runs backend and real-database checks with coverage gates, and executes Chromium system tests in both Compose and Kubernetes. The Kubernetes job additionally scales API replicas and verifies the ledger from both pods. It retains JUnit, coverage, browser and container-log artifacts. Validation needs no model key, private market data or cloud account.

After both jobs pass on a `main` push, a separate deployment job uses configured Google Workload Identity Federation to push commit-tagged images and deploy to GKE. It fails if the required cloud configuration is missing. See the [deployment guide](../../deploy/kubernetes/README.md). This release defaults to deterministic model responses; predictive accuracy and live-model promotion remain separate from software validation. The lint gate targets fatal errors (`E9,F63,F7,F82`), not a repository-wide formatting standard.
