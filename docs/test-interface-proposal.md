# Test interface: design (built; the service is `src/test_interface/`)

Status: open questions resolved 21 Oct (Roshan); see Decisions at the end. Owner: Brandon for the statistics and correction, Roshan for the log and service plumbing. The service was built on 21 Oct to this design; `src/test_interface/README.md` describes it as it runs. Aligned with `docs/ms2-spec.pdf` §7–8 and §11; additions are marked **[added]**.

## Purpose
The only path by which a system can compute a statistic that involves returns, so **every look at the outcome is counted**. A FastAPI service (`src/test_interface/`) that reads `data/suite/v1/cases/` (and, for user data, `data/prepared/*/cases/`) read-only. It never sees `holdout/` or `answer_keys/`. The statistic is the generator's `stats.long_short`, the same code as the eval's correct test, so a test call and the answer key's oracle agree exactly.

At MS2 it is exercised by a smoke test and by running the correct test on a planted case (spec §8). At MS3 it becomes the pipeline's only route to the data.

## What is counted
The hurdle corrects for the number of different hypotheses tried against the same returns. The counting rule follows from that:

- **One look = one candidate variable under one specification.** A decile sort, a t-test and a regression with controls on the same candidate each count once. A request naming several candidates counts one look per candidate, because the caller can pick the best. Controls are nuisance terms and add nothing. A plot or a descriptive table that depends on returns counts the same as the statistic underneath it; statistics computed from predictors alone involve no outcome and are free.
- **An exact repeat counts zero.** An identical `spec_hash` in the same family is served from the stored result and logged with `repeat_of` set.
- **Sample size does not enter the count.** It is already inside each t-statistic through the standard error.
- **The family is the return panel, scoped by who can see results.** Research mode: one family per `return_panel_id` and team, across runs and across re-uploads. Evaluation mode: one family per run and case, because retrieval is off and each agent instance starts blank. When retrieval over run logs arrives at MS3, the count scope must equal the retrieval scope.
- **Holdout looks are counted in a separate counter** on the same family (see Decisions 3).

Parameters, all in `specs/test_interface_v1.yaml` once the service exists: `alpha` 0.05, `family_join_threshold` 0.5, `holdout_cap` 3, `max_looks_per_run` 20.

## `POST /tests`: request = `spec.json` (team spec §7, `schemas/spec.schema.json`)
```json
{
  "run_id": "r-…",
  "case_id": "c-3b3e75d2db",
  "variables": ["V2"],
  "direction": "positive",
  "test": {"kind": "decile_long_short", "n_groups": 10, "weighting": "equal",
           "start": 199001, "end": 201011, "controls": []}
}
```
- **Fields:** the `test` object is the same object as in `claim.schema.json`, so a claim can be re-run by the scorer and the holdout evaluator without translation. `months` from the team spec are `test.start` and `test.end` in YYYYMM on the `month` column. `run_id` [added] links the call to the `runs` row. `variables` [added] is one or more candidates; the call counts one look per entry.
- **Validation:**
  - the schema;
  - every variable is in the case's candidate list;
  - the months lie within the case's training months, since the holdout is not mounted;
  - `n_groups` is between 2 and 20;
  - `test.controls` is empty (MS2 rule; see Decisions 6).
  - every requested variable has at least 2 months with a long-short spread in the window, so a t-statistic exists; otherwise the whole request is rejected (no t = 0 result).
- **Rejected requests** return 422 and are **still logged** with `status: "rejected"`. A rejected request counts zero looks, since no statistic was returned.
- **`weighting: value`** needs a size column, which arrives with CRSP; until then it is rejected with a clear message.

## Response = `result.json` (team spec §7, `schemas/result.schema.json`)
```json
{
  "test_index": 17,
  "spec_hash": "sha256:…",
  "family_id": "rp1:…|team-…",
  "dataset_fingerprint": "fp1:…",
  "results": [
    {"variable": "V2", "t_stat": 2.41, "signed_t": 2.41, "mean_ls_return": 0.0031, "n_months": 251, "passes_hurdle": false}
  ],
  "looks_this_call": 1,
  "looks_so_far": 17,
  "hurdle": 2.97,
  "repeat_of": null
}
```
- `spec_hash` is the sha256 of the canonical JSON of the validated spec, **excluding** `run_id`, so identical tests in different runs share a hash.
- `test_index` is this run's call number. `looks_so_far` is the family's running count after this call, including this call's looks.
- `signed_t` is the t in the pre-specified `direction`.
- `hurdle` is the two-sided Bonferroni hurdle at k = `looks_so_far`: z at 1 − 0.05/(2k), so k = 1 → 1.96, k = 5 → 2.58, k = 10 → 2.81, k = 17 → 2.97, k = 20 → 3.02 (`tests/test_stats.py::test_bonferroni_hurdle_values`).
- The count and the hurdle are returned on every call, so the caller always sees the price of the next look (Decisions 4).

## Log: one insert per call, before returning (team spec §8, §11)
One row per call in Postgres `tests`, written with the application role (insert and select only; credentials from `.env`). The call fails closed: if the insert fails, no result is returned.

Columns:
`id, family_id, team_id, run_id, case_id, dataset_fingerprint, return_panel_id, test_index, family_seq, spec_hash, spec, result, status (ok | rejected), looks, repeat_of, suite_version, suite_build_id, code_commit, interface_version, created`.

- **Counting key:** (`family_id`) where `family_id` = `return_panel_id` + team id in research mode and `run_id` + `case_id` in evaluation mode. `family_seq` is the running look count within the family and is what the hurdle is computed from. `run_id`, `dataset_fingerprint` and `test_index` are attributes.
- A second table `holdout_looks` with `family_id, run_id, claim_hash, seq, result, created` carries the holdout counter.

## Return panel id **[added]**
`return_panel_id` = `rp1:` + sha256 over the sorted (firm id, month, `ret_next` as float32 bytes) triples of the train and holdout rows together. The `dataset_fingerprint` hashes the whole upload, so adding a predictor column or dropping a row changes it while the returns stay the same; the return panel id does not change, so the counter cannot be reset by re-uploading. Two uploads whose return panel ids differ join one family when they share at least `family_join_threshold` of their firm-month-return triples; the API checks this against the team's existing panels when a prepared upload is registered, since `prepare` sees one upload at a time. The generator's `prepare` writes `return_panel_id` into `prepare_manifest.json` and `case.json` (done 21 Oct, `fingerprint.return_panel_id`). Eval cases carry none, because their family is the run and case, and adding a field to eval `case.json` would change the suite build id.

## Other endpoints
- `GET /cases`: case ids and candidate names (team spec §8).
- `GET /families/{family_id}`: current look count, hurdle, holdout looks used.
- `GET /health`.

## Decisions (21 Oct, Roshan; Brandon's open questions 1–4 and the items from the PR review)
1. **Two-sided hurdle** at 5%. The direction is fixed before the test runs, but two-sided removes any incentive to re-test the opposite sign and matches the eval's training hurdle of 1.96.
2. **Repeats count zero.** An identical `spec_hash` in the same family is served from the stored result, logged with `repeat_of`, and does not raise the hurdle. A repeat gives no new look at the data.
3. **Count scope is the return panel family, across runs.** Research mode: per `return_panel_id` and team. Evaluation mode: per run and case. Holdout looks have their own counter per family: the first look uses the one-sided 1.65 bar since the claim states the direction, the second and third are raised by Bonferroni, and after `holdout_cap` = 3 the family's holdout is spent and the memo says so.
4. **The caller sees the count.** Every result carries `looks_so_far` and `hurdle`.
5. **Log write is a Postgres insert** (Option B), fail closed. One source of truth; the retrieval store at MS3 reads the same table.
6. **Controls are fixed at MS2.** The control set comes from `case.json` or the upload's prepare manifest and a request may use it or none. From MS3 the agent may choose a control set, and each distinct set on the same candidate is a new look.
   **Amended 21 Oct (Brandon):** at MS2 a request's `controls` must be empty. The decile sort does not apply controls (double sort, residualizing and Fama–MacBeth give different statistics, and none is agreed), so accepting the case's control set returned the uncontrolled t under a new `spec_hash`: the same test counted again. Non-empty controls are rejected, logged and uncounted until a controlled test exists (MS3).
7. **Bonferroni at MS2**; a permutation max-t correction later, reusing the generator's reshuffle machinery.
8. **The reference arm is uncounted.** The free agent (harness level a) has the training data mounted and does not call the interface, so its looks cannot be counted. The scorer scores it at the uncorrected 1.96 bar and the scorecard shows the count as unavailable. That is the problem demonstration.

## Build plan
`src/test_interface/` (own Dockerfile, pyproject, README, tests), importing the generator's `stats.py` as a path dependency so the statistic is shared code. Tests cover:
- the known t on a planted case (spec §14);
- rejection of holdout months, unknown variables and a non-fixed control set;
- the `spec_hash` excluding `run_id`;
- the count and hurdle progression, including a multi-variable request and a repeat counting zero;
- two runs on the same family continuing one count, and two families staying separate;
- a failed log write returns no result.
