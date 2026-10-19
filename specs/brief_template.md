# Research task

You have a dataset of US stocks, one row per company per month, from $start to $end ($n_months months).

Determine which of the $n_candidates candidate variables below, if any, predict `ret_next`. For each variable you claim as a predictor, give the direction of the effect and the test that supports it. It is acceptable to conclude that none of the variables predict returns.
$framing
## Files

- `train.parquet`: one row per company-month with columns `permno` (company identifier), `month` (YYYYMM), the candidate variables $candidate_names, the control variables $control_names, and `ret_next` (the company's return in the following month).
- `case.json`: the case identifier, these definitions, and the required output format (`claim_schema`).

## Candidate variables

$candidate_list

## Control variables

You may use these to check that a result is not explained by a well-known effect.

$control_list

## Required output

End with one JSON object matching `claim_schema` in `case.json`: the case identifier and a list of claims, one per variable you claim predicts returns. An empty list means you conclude that none of the variables predict returns.
