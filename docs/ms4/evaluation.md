# Evaluation method and interpretation

Software correctness and research quality answer different questions. Automated tests verify contracts, accounting, persistence and user flows. Planted-signal benchmarks measure whether the research procedure identifies known contributors and avoids unsupported claims.

## Maintained evaluation machinery

The [generator](../../src/generator/README.md) builds reproducible cases with known planted signals, null cases and correlated predictors. The research agent receives case metadata and permitted statistical results; the scorer's planted truth is separate from discovery. [Suite tooling](../../scripts/README.md) runs configured agents, preserves failures and scores comparable cases. The [scorer](../../src/scorer/README.md) computes outcomes, scorecards and paired comparisons.

Compare runs only when suite/data identity, model, harness settings, prompts, schema and other comparability-key fields match the intended comparison. A changed prompt or model is a distinct configuration. Shared seeds and repeated cases are not independent observations. The results interface distinguishes registered and exploratory benchmark records, unscored runs and invalid claims.

## Report separate outcomes

- False claims: cases that claim a variable outside the planted truth.
- Detection: genuine variables retained, or cases in which all planted variables are retained; name the denominator.
- Operational validity: attempted, completed, invalid and unscored investigations.
- Resource use: recorded model cost, time and counted statistical looks.
- Reserved-data results: persistence of frozen findings under the relevant evaluation policy.

Reducing claims can reduce both false positives and detection. A schema failure is not a valid finding of no signal. Model/provider variation and small samples limit generalization. A passing deterministic browser demonstration is integration evidence, not an estimate of model quality.

## Interpretation of findings

A retained association does not establish causality. Strongly correlated predictors may contain too little separate information for the conditional procedure to identify individual contributions. The application shows overlap warnings and per-candidate decisions; rejection does not establish a zero effect.

Elimination survival and passing a conditional test are distinct. When both
remaining candidates fail their conditional checks, the procedure removes the
weaker one and can retain the last candidate on its original association and the
final research hurdle. Its finding now explicitly says that its conditional check
did not pass. The candidate evidence records the last conditional statistic,
controls and threshold separately, including an explicit not-tested state. This
explains the existing selection procedure; it does not change its thresholds or
remove the possibility of retaining a correlated copy. Reserved-data replication
also cannot establish which of two correlated predictors has a separate effect.

The research procedure uses a family-level count and an escalating significance hurdle. That accounting makes the sequence auditable but is not a general theorem of validity for arbitrary adaptive searches, misspecified tests or external data access.

The [user-data holdout workflow](../holdout.md) checks frozen marginal associations on reserved months with its stated one-sided correction. Benchmark scoring also has access to planted truth, which user uploads do not provide. Keep those outcomes distinct. A pass supports persistence on that reserved sample; a failure or inconclusive result does not imply the same thing as a false planted-truth claim. Human inspection of the original upload can also invalidate an assumption that the reserved sample was previously unseen.
