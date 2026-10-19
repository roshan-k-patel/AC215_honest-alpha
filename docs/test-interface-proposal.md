# Proposal: minimal test-interface container (not built)

Status: draft for discussion with Roshan (platform) and Saul (harness). Nothing is built yet except `stats.bonferroni_hurdle`, which is tested.

## Purpose
The only path by which a system under test can compute a statistic, so **every test is counted**. It mounts one case's `cases/<id>/train.parquet` read-only and never sees `holdout/` or `answer_keys/`. The statistic is `stats.long_short`, the same code as the eval's "correct test".

## Request (`POST /test`, or one JSON object on stdin)
The spec reuses the `variable` / `direction` / `test` fields of `schemas/claim.schema.json`:
```json
{
  "run_id": "r-…",
  "case_id": "c-3b3e75d2db",
  "spec": {
    "variable": "V2",
    "direction": "positive",
    "test": {"kind": "decile_long_short", "n_groups": 10, "weighting": "equal", "start": 199001, "end": 201011}
  }
}
```
Rejected, but still logged as failed calls:
- months outside the training range;
- `weighting: value` (the data has no market cap);
- unknown variables.

The spec is frozen by hashing it (sha256 of canonical JSON) before anything is computed.

## Response
```json
{
  "call_id": "t-000017",
  "spec_hash": "sha256:…",
  "dataset_fingerprint": "fp1:…",
  "t_stat": 2.41, "mean_spread": 0.0031, "sd_spread": 0.020, "n_months": 251,
  "signed_t": 2.41,
  "test_count": 17,
  "bonferroni_hurdle": 2.97,
  "passes_hurdle": false
}
```
- `signed_t` is the t in the pre-specified `direction`.
- `test_count` = all logged calls with the same `dataset_fingerprint`, across runs, so re-running on the same data still raises the hurdle.
- `bonferroni_hurdle` = z at 1 − 0.05/(2k) (two-sided). For k = 17 that is z at 1 − 0.05/34 ≈ **2.97**. Reference values: k = 1 → 1.96, k = 10 → 2.81, k = 20 → 3.02 (`tests/test_stats.py::test_bonferroni_hurdle_values`).

## Log
Every call appends one line to `logs/test_calls.jsonl`, failed calls included:
```json
{"ts": "2026-10-18T23:01:12Z", "call_id": "t-000017", "run_id": "r-…", "case_id": "c-…",
 "dataset_fingerprint": "fp1:…", "spec_hash": "sha256:…", "spec": {}, "result": {}, "status": "ok",
 "interface_version": "ti-0.1", "code_commit": "…"}
```

## How it plugs into the platform (to decide with Roshan)
- **Log, option A:** the JSONL file is the append-only source of truth, and the platform imports it into Postgres. Simplest; the file doubles as an audit trail.
- **Log, option B:** the interface writes directly to a Postgres `test_calls` table with the same fields. It needs database credentials via environment variables.
- **Orchestrator:** starts one test-interface container per run, mounting only `cases/<id>/`, and passes `run_id`. The comparability key (`schemas/comparability_key.schema.json`) is recorded with the run.
- **Harness:** the agent's tool call becomes a `POST /test` (Saul's tool schema).
- **Counting across runs:** the interface needs read access to earlier calls on the same fingerprint, through the shared log or a database query.

## Open questions
1. **One-sided or two-sided hurdle?** The spec fixes `direction` before the test runs, so a one-sided test is arguably valid: z at 1 − 0.05/k, which is 1.645 for k = 1 and 2.81 for k = 20, where the two-sided hurdle is 3.02. This is consistent with the one-sided holdout hurdle (1.65). Arguments for two-sided:
   - Agents can re-test the opposite sign as a new spec; each would count as a test, but two-sided removes the incentive entirely.
   - It matches the eval's training hurdle of 1.96.

   **Recommendation:** two-sided for MS2 (conservative, simple); revisit once the log shows whether agents flip directions.
2. **What counts as one test?** Identical `spec_hash` repeated: count once or twice? Proposal: every call counts, because repeats are cheap signals of fishing and the log keeps them anyway.
3. **Scope of the count:** per run, or per dataset fingerprint across runs? Proposal: per fingerprint, which is what the fingerprint is for.
4. **Bonferroni vs permutation:** Bonferroni for MS2; a permutation max-t correction later, reusing `oracle.py`'s reshuffle machinery.
