# Governed holdout workflow — local product extension

Branch: `feature/governed-holdout`, based on MS4 `d3c715efe74a8b294dadcce6ae9af39628a0db69`. This is an independent extension, not a change to the MS4 submission branch.

## User outcome

A completed local queued investigation with valid, nonempty findings offers **Freeze findings and evaluate holdout**. The page explains before the click that this opens reserved data once and permanently closes new research calls and queue launches in that return-panel/team family. It makes no model calls. The research claim stays unchanged; the separate validation result appears above it and is included in the exported record.

GET `/runs/{run_id}/holdout` returns availability or the saved receipt. POST to the same route freezes and evaluates the claim; retries return the same saved result. Unsupported claims or conflicting snapshots return 409. A failed reservation write never reads the holdout. Failure after reservation withholds partial results and consumes access; no automatic retry. A process crash can leave `reserved`, which also consumes access and is never silently replayed.

## Statistical policy

This is a new, explicit local-product policy, not an invocation of the synthetic benchmark scorer. That scorer requires planted truth that user data do not have. The evaluator reuses `generator.stats.long_short` with each frozen claim's grouping and direction on all reserved months, ignoring its original research dates. Only equal-weight marginal tests are supported. Require at least 12 usable monthly spreads and a finite t-statistic; otherwise mark the individual result inconclusive.

Use one-sided normal-reference Bonferroni alpha .05 across the frozen claims; one batch per research family. With one claim the hurdle is about 1.645. This is distinct from the research-final hurdle, the earlier descriptive future experiment, and the legacy test-service `holdout_cap` metadata. The adapter records one access in the shared `holdout_looks` counter and enforces one batch even if the legacy cap permits more. Passing supports marginal persistence, not causal identification or guaranteed future performance. No truth labels or data rows are sent to the model.

## Persistence and trust boundary

The API already has the prepared data mount. PostgreSQL is authoritative when configured. Before reading reserved rows, it commits a snapshot to the existing append-only `holdout_looks` ledger under the same family advisory lock used by the statistical service. Completion or failure is a separate append-only row in `holdout_results`; no reservation is overwritten. The application role cannot update or delete either table. Only an explicit no-database test configuration uses file receipts.

The snapshot freezes the claim/hash, manifest hash, data fingerprint, revisions, interval, correction policy, threshold and research count at opening. After reserving, the evaluator verifies the combined prepared train/holdout content against that fingerprint, checks boundaries and duplicate rows, and records the holdout file hash. All reservation provenance must match at completion. Results are returned only after the terminal row commits. A database outage never falls back to files or authorizes another look.

The shared reservation closes **REST and MCP statistical calls, including repeats**, plus new queue jobs in that return-panel/team family. Two API instances with independent file roots see the same reservation. Deleting local receipt files, restarting or disabling the feature cannot reopen a recorded family. Refusals are logged with zero additional research looks. The harness refuses a new final claim if closure is detected at its final family-state check. Existing historical evidence remains readable and the original completed claim is preserved.

API evaluation and local queue publication also share an OS lock. Queued, running or uncertain jobs visible in that local queue block opening. This local active-job check is not a distributed job registry; jobs on another host may be interrupted by the shared service closure. The database lock serializes counted computation with reservation, so service calls after closure cannot compute new statistics. Existing request IDs may still retrieve the original investigation. Other families are unaffected.

**Scope:** this is a trusted application boundary, not a sandbox against administrators, scripts with raw data access, or stolen database credentials. The statistical service's prepared-data mount still includes reserved files, though its endpoints allow only research months; the model worker has no prepared-data mount and no holdout tool. Family matching uses exact return-panel identity plus team, not partial overlap between panels. A user who has already examined uploaded source data has not gained a previously unseen sample. Those custody and identity limits remain explicit.

`ENABLE_HOLDOUT=1` enables the action; MS4 Compose in this extension sets it. Other deployments default off. The main MS4 branch still has its original behavior.

## Isolated startup and demo

Use a separate Compose project and ports so the submission workspace is untouched:

```sh
MS4_PORT=18772 MS4_DB_PORT=15434 COMPOSE_PROJECT_NAME=honest-alpha-holdout \
  docker compose -f compose.ms4.yaml up --build -d --wait
```

For a pre-existing extension database, apply the additive migration **before** upgrading the API (empty databases apply it automatically):

```sh
COMPOSE_PROJECT_NAME=honest-alpha-holdout docker compose -f compose.ms4.yaml \
  exec -T postgres psql -U honest -d honest_alpha -v ON_ERROR_STOP=1 \
  < db/04-holdout-results.sql
```

At startup, the API imports legacy file receipts idempotently, including when the holdout button is disabled. Invalid legacy identity or failed database writes prevent startup rather than silently reopening access. A crash between reservation and completion remains reserved; it is not automatically replayed. Existing file receipts can remain for provenance but are no longer authoritative.

Open http://127.0.0.1:18772. Prepare the synthetic sample and launch the deterministic investigation. At completion, click **Freeze findings and evaluate holdout**. Inspect the result and frozen receipt; export the record. Reload to see the same result. Attempt another investigation on that family: it is closed. For a new independent demo, use a genuinely separate dataset or separate disposable Compose project; do not erase real validation history to tune results.

## Validation

The existing tests cover duplicate clicks, restart/replay without reading reserved rows, conflicting snapshots, active-family exclusion, failed reservations, unsupported claims, identity mismatch, same-family reuploads, direction and multiple-claim correction. Added adversarial tests use real PostgreSQL connections and two independent file roots:

| Attempt | Expected and observed result |
|---|---|
| Concurrent evaluations from two API roots | One reservation, one reserved-file read; other caller gets the saved receipt |
| Direct statistical REST/MCP call after opening, including a repeat | Refused; no statistics and no added research looks |
| New research run after opening | Queue refused; direct harness cannot publish a successful claim |
| Database failure or failed completion write | No file fallback; no partial statistics returned; committed reservation stays closed |
| Delete legacy receipt files after migration | Database receipt persists and research remains closed |
| Change reserved returns, predictor values, dates or duplicate rows | Fingerprint/boundary checks fail; access consumed; no candidate results |
| Alter frozen policy, provenance or counter identity | Refused; mismatched counter cannot reserve access |
| Update/delete ledger rows using application credentials | PostgreSQL denies the operation |
| Restart API and worker | Original run, counted history and validation receipt persist |

Validated locally: **372 backend tests** (API 105, test interface 39, harness 99, scorer 28, generator 101), including real PostgreSQL integration; **five browser/system tests**. All package coverage gates pass. The browser workflow uses deterministic model responses and real statistical computation, not a new paid model benchmark.

[Adversarial test evidence](evidence/holdout-adversarial.json) · [Screenshot](evidence/holdout-validation.png) · [Frozen demo receipt](evidence/holdout-demo.json). The demo's V3 holdout t is about 2.165 against about 1.645; this one example demonstrates the workflow, not its accuracy.
