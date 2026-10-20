# Proposal: test interface (not built)

Status: draft. Owner: Brandon (ownership being confirmed with Saul and Roshan). Nothing is built yet except `stats.bonferroni_hurdle`, which is tested. Aligned with `docs/ms2-spec.pdf` §7–8 and §11; additions are marked **[added]**.

## Purpose
The only path by which a system can compute a statistic on a case, so **every test is counted**. A FastAPI service (`src/test_interface/`) that reads `data/suite/v1/cases/` (and, for user data, `data/prepared/*/cases/`) read-only. It never sees `holdout/` or `answer_keys/`. The statistic is the generator's `stats.long_short`, the same code as the eval's correct test, so a test call and the answer key's oracle agree exactly.

At MS2 it is exercised by a smoke test and by running the correct test on a planted case (spec §8). At MS3 it becomes the pipeline's only route to the data.

## `POST /tests`: request = `spec.json` (team spec §7)
```json
{
  "run_id": "r-…",
  "case_id": "c-3b3e75d2db",
  "variable": "V2",
  "direction": "positive",
  "sort": {"buckets": 10, "weighting": "equal"},
  "months": {"start": 199001, "end": 201011},
  "controls": []
}
```
- **Fields:** as in the team spec, with `months` in YYYYMM and the `month` column. `run_id` [added] links the call to Roshan's `runs` row.
- **Validation:**
  - the schema (`schemas/spec.schema.json`);
  - the variable is in the case's candidate list;
  - the months lie within the case's training months, since the holdout is not mounted;
  - `buckets` is between 2 and 20.
- **Rejected requests** return 422 and are **still logged** with `status: "rejected"`, so attempted tests are counted too.
- **`weighting: value`** needs a size column, which arrives with CRSP; until then it is rejected with a clear message.
- **`controls[]`:** the team spec lists it, but a portfolio sort has no standard way to "control". **Open:** either a double sort (sort on the control, then on the variable within control groups), or drop it until Fama–MacBeth. Proposal: reject non-empty `controls` at MS2.

## Response = `result.json` (team spec §7)
```json
{
  "test_index": 17,
  "spec_hash": "sha256:…",
  "t_stat": 2.41,
  "mean_ls_return": 0.0031,
  "n_months": 251,
  "tests_so_far": 17,
  "dataset_fingerprint": "fp1:…",
  "signed_t": 2.41,
  "hurdle": 2.97,
  "passes_hurdle": false
}
```
- `spec_hash` is the sha256 of the canonical JSON of the validated spec, **excluding** `run_id`, so identical tests in different runs share a hash.
- `test_index` is this run's call number. `tests_so_far` counts calls on the same `dataset_fingerprint` **across runs** (see open question 3).
- **[added]** `dataset_fingerprint` comes from `case.json`. `signed_t` is the t in the pre-specified `direction`.
- **[added]** `hurdle` is the Bonferroni hurdle at k = `tests_so_far`: z at 1 − 0.05/(2k), so k = 1 → 1.96, k = 10 → 2.81, k = 17 → 2.97, k = 20 → 3.02 (`tests/test_stats.py::test_bonferroni_hurdle_values`).

## Log: one insert per call, before returning (team spec §8, §11)
A row in `tests` (insert-only grant), with the team spec's fields:
`run_id, test_index, spec_hash, spec, result, created`.

**[added]** `case_id, dataset_fingerprint, status (ok | rejected), suite_version, suite_build_id, code_commit, interface_version`. "Every row carries the suite version and the code commit" (§11).

How the row is written is **the open question for Roshan**:
- **Option A:** append to `data/logs/test_calls.jsonl` (one JSON object per line, same fields) and Roshan's service imports it into Postgres.
  - Pro: no database dependency for the interface; the file doubles as an append-only audit trail.
  - Con: a second copy to keep in sync; counting across runs needs the file or the import to be current.
- **Option B:** insert directly into Postgres `tests` with the application role (insert and select only), with credentials from `.env`.
  - Pro: one source of truth, which is what the insert-only grant is designed for.
  - Con: the service depends on Postgres being up, and tests need a database fixture.

Either way the call fails closed: if the log write fails, no result is returned.

## Other endpoints
- `GET /cases`: case ids and candidate names (team spec §8).
- `GET /health`.

## Open questions
1. **One-sided or two-sided hurdle?** The direction is fixed before the test runs, so one-sided (z at 1 − 0.05/k: 1.645 for k = 1, 2.81 for k = 20 instead of 3.02) is defensible and consistent with the one-sided holdout hurdle (1.65). Arguments for two-sided:
   - Agents can re-test the opposite sign as a new spec; each counts as a test, but two-sided removes the incentive entirely.
   - It matches the eval's training hurdle of 1.96.

   Recommendation: two-sided for MS2; revisit once the log shows whether agents flip directions.
2. **Repeats.** Does an identical `spec_hash` repeated count once or each time? Proposal: each call counts, since repeats are cheap signals of fishing and the log keeps them anyway.
3. **Count scope.** Per run, or per dataset fingerprint across runs? Proposal: per fingerprint, which is what the fingerprint is for. Eval cases have distinct fingerprints, so eval runs don't contaminate each other.
4. **Bonferroni vs permutation.** Bonferroni at MS2; a permutation max-t correction later, reusing the generator's reshuffle machinery.

## Build plan (once confirmed)
`src/test_interface/` (own Dockerfile, pyproject, README, tests), importing the generator's `stats.py` as a path dependency so the statistic is shared code, not a copy. Tests cover:
- the known t on a planted case (spec §14);
- rejection of holdout months and unknown variables;
- the `spec_hash` excluding `run_id`;
- the count and hurdle progression;
- a failed log write returns no result.
