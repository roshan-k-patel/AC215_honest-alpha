# Research task

You have the researcher's dataset, one row per firm per month, from $start to $end ($n_months months).

Determine which of the $n_candidates candidate variables below, if any, predict `ret_next`. For each variable you claim as a predictor, give the direction of the effect and the test that supports it. It is acceptable to conclude that none of the variables predict returns.
$hypotheses
## Files

- `train.parquet`: one row per firm-month with columns `permno` (firm identifier), `month` (YYYYMM), the candidate variables $candidate_names, $control_sentence and `ret_next` (the firm's return in the following month).
- `case.json`: the dataset identifier and fingerprint, these definitions, the researcher's hypotheses, and the required output format (`claim_schema`).

## Candidate variables

$candidate_list
$control_section
## Required output

End with one JSON object matching `claim_schema` in `case.json`: the dataset identifier and a list of claims, one per variable you claim predicts returns. An empty list means you conclude that none of the variables predict returns.
