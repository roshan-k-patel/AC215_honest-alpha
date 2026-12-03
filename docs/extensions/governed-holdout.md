# Governed holdout workflow — local product extension

Branch: `feature/governed-holdout`, based on MS4 `d3c715efe74a8b294dadcce6ae9af39628a0db69`. This is an independent extension, not a change to the MS4 submission branch.

## User outcome

A completed local queued investigation with valid, nonempty findings offers **Freeze findings and evaluate holdout**. The page explains before the click that this opens reserved data once and permanently closes new queued research in that return-panel/team family. It makes no model calls. The research claim stays unchanged; the separate validation result appears above it and is included in the exported record.

GET `/runs/{run_id}/holdout` returns availability or the saved receipt. POST to the same route freezes and evaluates the claim; retries return the same saved result. Unsupported claims or conflicting snapshots return 409. A failed reservation write never reads the holdout. Failure after reservation withholds partial results and consumes access; no automatic retry. A process crash can leave `reserved`, which also consumes access and is never silently replayed.

## Statistical policy

This is a new, explicit local-product policy, not an invocation of the synthetic benchmark scorer. That scorer requires planted truth that user data do not have. The evaluator reuses `generator.stats.long_short` with each frozen claim's grouping and direction on all reserved months, ignoring its original research dates. Only equal-weight marginal tests are supported. Require at least 12 usable monthly spreads and a finite t-statistic; otherwise mark the individual result inconclusive.

Use one-sided normal-reference Bonferroni alpha .05 across the frozen claims; one batch per research family. With one claim the hurdle is about 1.645. This is distinct from the research-final hurdle, the earlier descriptive future experiment, and the legacy test-service `holdout_cap` metadata (which this adapter does not spend or modify). Passing supports marginal persistence, not causal identification or guaranteed future performance. No truth labels or data rows are sent to the model.

## Persistence and trust boundary

The API already has the prepared data mount. It owns validation receipts in `/data/validation/<hash(team, return_panel_id)>.json`; the model worker has no mount of this directory. The receipt freezes the claim/hash, manifest hash, data fingerprint, research and evaluator revisions, holdout file hash, dates, threshold, and results. It is atomically replaced with a final receipt; this is a durable local application record, not a database append-only table.

API evaluation and queue publication share an OS lock. Queued, running or uncertain jobs in the same family block opening. Once reserved, new queue jobs in that family are refused, including same-panel reuploads, even if the feature is subsequently disabled. Repeated queue request IDs can still retrieve the original investigation. Other families are unaffected.

**Scope:** governance applies to this trusted local queue, not arbitrary scripts, direct calls to the statistical service, hostile administrators or distributed multi-host clients. Research-service endpoints still only permit research months; they do not expose this validation action via MCP. A user who has already examined the uploaded source data has not gained a magically unseen sample. Further general-purpose enforcement would require authentication, a central authorization boundary and stronger data custody; those are not claimed here.

`ENABLE_HOLDOUT=1` enables the action; MS4 Compose in this extension sets it. Other deployments default off. The main MS4 branch still has its original behavior.

## Isolated startup and demo

Use a separate Compose project and ports so the submission workspace is untouched:

```sh
MS4_PORT=18772 MS4_DB_PORT=15434 COMPOSE_PROJECT_NAME=honest-alpha-holdout \
  docker compose -f compose.ms4.yaml up --build -d --wait
```

Open http://127.0.0.1:18772. Prepare the synthetic sample and launch the deterministic investigation. At completion, click **Freeze findings and evaluate holdout**. Inspect the result and frozen receipt; export the record. Reload to see the same result. Attempt another investigation on that family: it is closed. For a new independent demo, use a genuinely separate dataset or separate disposable Compose project; do not erase real validation history to tune results.

## Validation

The dedicated tests cover concurrent duplicate clicks, restart/idempotent replay without reading reserved rows, changed snapshot refusal, active-family exclusion, failure after reservation, failure to persist before reading, invalid/empty/unsupported claims, identity mismatch, same-family reuploads, negative directions and correction for multiple claims. The browser test covers upload → research → validation → closed queue → restart persistence. The existing backend suites remain required.

The saved browser receipt and screenshot under `evidence/` demonstrate a deterministic-model investigation with **real statistical computation**, not a new paid model benchmark. In the observed sample, V3 passed with holdout t ≈ 2.165 against ≈ 1.645. This one sample is a workflow demonstration, not an accuracy estimate.

Validated locally: **360 backend tests** (API 95, test interface 39, harness 97, scorer 28, generator 101), real PostgreSQL integration enabled; **four browser/system tests** (three workflow/restart tests plus the saved-validation display test). API coverage 88.46%; all existing package coverage gates pass. [Screenshot](evidence/holdout-validation.png), [frozen demo receipt](evidence/holdout-demo.json).
