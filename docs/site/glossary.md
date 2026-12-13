# Glossary

This page defines the terms used across the site, in alphabetical order. Where the code or the API uses a different name, the last column gives it.

## Terms

| Term | Definition | Name in the repo |
|---|---|---|
| Bar | The t-statistic a result must exceed to pass. It is the two-sided Bonferroni critical value at 5% for the number of counted tests in the counting group, so it rises as the count grows. | `hurdle` |
| Candidate | A predictor column of a dataset that may be tested. Candidates are labelled `V1`, `V2` and so on. For an upload, the original column name is kept beside the label. | `candidates`, `variable` |
| Claim | The final output of an investigation: the variables it says predict next month's return, each with a direction, the test behind it and its t-statistic. An empty claim means no predictor was found. | `claim.json`, `claims` |
| Conditional test | A test of one variable net of other variables. When the option is on, the pipeline's conditional stage tests each remaining claim net of all the other remaining claims. While any claim's net statistic is at or below 1.96, it drops the claim with the lowest one and tests the rest again. | `net_of`, `net_of_claims`, stage `conditional` |
| Control | A column of a dataset that is marked as a control. It is listed with the dataset and cannot be tested. The test request also has a `controls` field, which must be empty. | `controls` |
| Counted test | One variable in one new, accepted test request. Repeats and refusals are not counted tests. | look: `looks`, `looks_this_call`, `looks_so_far` |
| Counting group | The set of tests that share one count and one bar. For an upload it is the return panel and the team, across runs and re-uploads. For a benchmark dataset it is one run on one dataset. | family: `family_id` |
| Dataset | One prepared panel of firms and months with candidates, controls and next month's return. Its id starts with `u-` for an upload and `c-` for a benchmark dataset. | case: `case_id`, `case.json` |
| Dataset fingerprint | A content hash of a prepared dataset. Every accepted test result and every row in `tests` carries it. | `dataset_fingerprint` |
| Direction | The sign of the effect, stated in the test request: `positive` or `negative`. The test interface marks a result as passing only in the stated direction. An investigation started from the workspace accepts either sign and reports the sign the data showed. | `direction`, `signed_t` |
| Embargo | The months left out between the training months and the held-back data. The default is one month, because the month just before the held-back data carries a return earned in the first held-back month. | `embargo_months`, `embargo` |
| Evaluation mode | How tests are counted for a benchmark dataset: each run on each dataset has its own counting group. | family kind `eval` |
| Held-back check | A single check of an investigation's claims on the held-back data of an upload. Each claim is tested once in its claimed direction, with a one-sided Bonferroni bar across the claims. Opening the check closes the counting group to new tests. | holdout: `holdout_looks`, `passes_holdout` |
| Held-back data | The last months of a dataset, kept out of the search. The default is the last 30% of months. Tests through the test interface can use the training months only. | holdout: `holdout_frac`, `holdout.parquet` |
| Investigation | One run of the pipeline on one dataset. It has an id that starts with `r-`. The pipeline sends the test interface its own id for each launch, recorded as `test_interface_run_id`. | run: `run_id` |
| Ledger | The append-only log in Postgres. The application's database role can insert rows into `tests`, `holdout_looks` and `events` and read them. It cannot update or delete them. | `tests`, `holdout_looks`, `events` |
| Net of | A test option that removes what other candidates explain. Within each month the tested variable is replaced by the residual of its normal score regressed on the normal scores of the named variables. | `net_of` |
| Pipeline | The fixed sequence of seven stages that runs an investigation: hypothesis, design, execution, audit, robustness, conditional and claim. | harness |
| Receipt | A stored record that a step ran and what it returned. The pipeline treats each reply of the test interface as a receipt and verifies it before use. The held-back check stores one receipt for each counting group. | `receipts.py`, `holdout_results` |
| Refusal | A test request the test interface declines. It returns the reasons, counts zero and is written to the ledger when the dataset exists. | `status` `rejected`, `errors` |
| Repeat | A test request with the same `spec_hash` as an earlier accepted request in the same counting group. The stored result is returned and it counts zero. | `repeat_of`, `spec_hash` |
| Research mode | How tests are counted for an uploaded dataset: every run on the same returns by the same team shares one counting group. | family kind `research` |
| Robustness check | A further counted test on a claim, chosen by the model from a fixed menu: five groups, the first half of the months or the second half. A claim is dropped if any check does not keep the claimed sign. | `five_groups`, `first_half`, `second_half`, `max_robustness` |
| Spec hash | The SHA-256 of a test request in canonical form, without `run_id`. It identifies a test within a counting group. | `spec_hash` |
| Suite | A versioned set of benchmark datasets, built by the generator from a spec file. Each build has its own id. | `suite_version`, `suite_build_id` |
| Test interface | The service that runs every statistical test of the search. The API runs the held-back check. It validates the request, counts it, writes the ledger row and then returns the result. It reads only the training months of a dataset. | `test_interface`, `POST /tests`, `/mcp` |
| Training months | The months a test may use. A request for months outside them is refused. | `train_months` |

## Next

- [How it works](how-it-works.html)
- [Counting rules](counting-rules.html)
- [JSON schemas](schemas.html)
