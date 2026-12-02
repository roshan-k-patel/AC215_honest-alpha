# Testing and reproducibility

## Automated checks

`make ms4-up` builds the frontend/API, test interface and harness images and starts their PostgreSQL dependency. `make ms4-check` runs fatal-error lint checks and the five backend package suites with an enforced **50% minimum line coverage per package**, not just an aggregate percentage. `make ms4-e2e` installs locked browser-test dependencies and runs Chromium against the local application.

For the real database integration tests (otherwise skipped):

```sh
make ms4-up
TEST_DATABASE_URL=postgresql://app:local-demo-app@localhost:15432/honest_alpha make ms4-check
make ms4-e2e
```

Host prerequisites for checks: `uv`, Python 3.11 (uv can provision it), Node.js/npm and Docker. Running the application itself only needs Docker/Compose. Override `MS4_BASE_URL` for a different browser-test address. The restart test uses the MS4 Compose project.

## Layers and meaningful failure checks

| Layer | Evidence |
|---|---|
| Unit/component | Dataset validation, preparation, schema checks, statistical routines, pipeline stages, scorer, API contracts and errors |
| Queue/worker | Concurrent duplicate requests publish once; restart retains request IDs; only case.json and brief.md copied; interrupted jobs never automatically replayed; nonzero exits and timeouts exposed |
| PostgreSQL integration | Real upload registration, repeated tests do not re-spend looks, append-only permissions enforced, writes visible from a second connection |
| Browser system | Sample upload → preparation → queued pipeline → completed finding → visible Pipeline, Research record and Run details views; stage/test/export endpoints; invalid CSV recovery; missing run error; service restart preserves exact recorded run/tests |
| Live model integration | A real OpenRouter browser launch through the isolated worker and MCP; receipt in evidence/live-browser-run.json. A separate frozen 90-run confirmation study is reported in live-evaluation.md, including one schema failure. Paid calls are never part of CI. |

**All three browser system tests passed**, including restart persistence.

The browser's default pipeline uses deterministic role replies; production statistical functions, HTTP requests, database and containers are real. Tests assert that an unscored run's outcome stays null. A passing schema-valid claim is not labeled holdout-validated.

## Local validation results

With PostgreSQL enabled, the five backend suites passed **349 tests with no database skips**:

| Package | Tests passed | Line coverage |
|---|---:|---:|
| API | 84 | 88.11% |
| Test interface | 39 | 93.32% |
| Harness | 97 | 90.71% |
| Scorer | 28 | 95.51% |
| Generator | 101 | 82.60% |

The lint gate covers undefined/syntactically invalid and other fatal Python errors (`E9,F63,F7,F82`). It is not a claim that the entire historical repository meets a new style convention. Deprecated upstream test-client warnings do not fail these tests.

JUnit and machine-readable coverage XML are written to `test-results/`. Browser traces, failure screenshots and HTML reports are retained. The checked-in evidence summary identifies what ran; CI uploads the full fresh reports rather than relying on screenshots of green checks.

## Continuous integration

`.github/workflows/ms4.yml` runs on **every push and pull request**. It builds and starts all application images, runs lint + tests + real PostgreSQL integration with coverage gates, runs browser system tests, and uploads coverage/JUnit/browser/container-log artifacts even if a check fails. CI requires no model/provider secrets, private market data, DVC credentials or cloud account. It stops containers after validation.

Do not infer cloud deployment from CI success. The workflow validates build and behavior; public deployment and deployment-on-merge are separate MS5 work.

## New MS4 harness checks

The pipeline runs over the real MCP SDK in tests. Injected ledger-write failure, invalid model output after repair, wrong run/case identity, and an unavailable final count all stop without an accepted claim. Exact duplicate predictors exercise overlap warnings without changing selection thresholds. Live jobs pin their requested model; unpinned live jobs are refused before spending. Timeout and restart recovery mark result metadata invalid while preserving partial evidence. Database-only bookkeeping is labeled "Test record only", not a live investigation.

MCP's HTTP path is exercised by the container browser test and all real experiment calls. The fault-injection tests use the actual pipeline and in-process MCP transport with a failing log double; PostgreSQL permissions/concurrency remain independently covered by database integration tests. Do not call these a full container chaos suite.
