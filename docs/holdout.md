# Reserved-data validation

## User outcome

A completed local queued investigation with valid, nonempty findings offers **Freeze findings and evaluate holdout**. The page explains before the click that this opens reserved data once and permanently closes new research calls and queue launches in that return-panel/team family. It makes no model calls. The research claim stays unchanged; the separate validation result appears above it and is included in the exported record.

GET `/runs/{run_id}/holdout` returns availability or the saved receipt. POST to the same route freezes and evaluates the claim; retries return the same saved result. Unsupported claims or conflicting snapshots return 409. A failed reservation write never reads the holdout. Failure after reservation withholds partial results and consumes access; no automatic retry. A process crash can leave `reserved`, which also consumes access and is never silently replayed.

The investigation list reports agent-proposed findings separately from the number that passed reserved-data validation. GET `/runs` includes a compact `holdout_validation` summary for queued investigations, read from the same authoritative receipts as the detail page. Inconclusive results, failed evaluation, unavailable status and a family frozen for another run remain distinct. A ledger outage does not relabel a previous validation as untested or reuse a local file result. Summaries use one batched ledger read and never reopen reserved data.

## Statistical policy

This is a new, explicit local-product policy, not an invocation of the synthetic benchmark scorer. That scorer requires planted truth that user data do not have. The evaluator reuses `generator.stats.long_short` with each frozen claim's grouping and direction on all reserved months, ignoring its original research dates. Only equal-weight marginal tests are supported. Require at least 12 usable monthly spreads and a finite t-statistic; otherwise mark the individual result inconclusive.

Use one-sided normal-reference Bonferroni alpha .05 across the frozen claims; one batch per research family. With one claim the hurdle is about 1.645. This is distinct from the research-final hurdle and the legacy test-service `holdout_cap` metadata. The adapter records one access in the shared `holdout_looks` counter and enforces one batch even if the legacy cap permits more. Passing supports marginal persistence, not causal identification or guaranteed future performance. No truth labels or data rows are sent to the model.

## Persistence and trust boundary

The API already has the prepared data mount. PostgreSQL is authoritative when configured. Before reading reserved rows, it commits a snapshot to the existing append-only `holdout_looks` ledger under the same family advisory lock used by the statistical service. Completion or failure is a separate append-only row in `holdout_results`; no reservation is overwritten. The application role cannot update or delete either table. Only an explicit no-database test configuration uses file receipts.

The snapshot freezes the claim/hash, manifest hash, data fingerprint, revisions, interval, correction policy, threshold and research count at opening. After reserving, the evaluator verifies the combined prepared train/holdout content against that fingerprint, checks boundaries and duplicate rows, and records the holdout file hash. All reservation provenance must match at completion. Results are returned only after the terminal row commits. A database outage never falls back to files or authorizes another look.

The shared reservation closes **REST and MCP statistical calls, including repeats**, plus new queue jobs in that return-panel/team family. Two API instances with independent file roots see the same reservation. Deleting local receipt files, restarting or disabling the feature cannot reopen a recorded family. Refusals are logged with zero additional research looks. The harness refuses a new final claim if closure is detected at its final family-state check. Existing historical evidence remains readable and the original completed claim is preserved.

API evaluation and local queue publication also share an OS lock. Queued, running or uncertain jobs visible in that local queue block opening. This local active-job check is not a distributed job registry; jobs on another host may be interrupted by the shared service closure. The database lock serializes counted computation with reservation, so service calls after closure cannot compute new statistics. Existing request IDs may still retrieve the original investigation. Other families are unaffected.

**Scope:** this is a trusted application boundary, not a sandbox against administrators, scripts with raw data access, or stolen database credentials. The statistical service's prepared-data mount still includes reserved files, though its endpoints allow only research months; the model worker has no prepared-data mount and no holdout tool. Family matching uses exact return-panel identity plus team, not partial overlap between panels. A user who has already examined uploaded source data has not gained a previously unseen sample. Those custody and identity limits remain explicit.

`ENABLE_HOLDOUT=1` enables the action and is set by `compose.ms4.yaml`. Other deployments default off. Recorded family closure remains enforced even when the button is disabled.

## Startup and upgrades

`make ms4-up` starts PostgreSQL, applies the additive `db/04-holdout-results.sql` migration, and builds/starts the application. This works with fresh and existing local volumes. The migration creates the append-only completion table and grants SELECT/INSERT to the application role; it never deletes data. `make ms4-migrate` applies it independently. Apply the migration as the database owner before starting the upgraded API in another deployment.

At startup, the API imports legacy file receipts idempotently, including when the holdout button is disabled. Invalid legacy identity or failed database writes prevent startup rather than silently reopening access. A crash between reservation and completion remains reserved; it is not automatically replayed. Existing file receipts can remain for provenance but are no longer authoritative.

Open http://127.0.0.1:18770 and complete the [workspace flow](ms4/README.md). The closure is durable: use a genuinely separate dataset or disposable project for an independent new evaluation. Never erase real validation history to tune results.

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

See [testing instructions](ms4/testing.md) for backend/PostgreSQL checks and the full browser workflow. The browser uses deterministic model responses with real statistical computation. It demonstrates behavior, not predictive accuracy.
