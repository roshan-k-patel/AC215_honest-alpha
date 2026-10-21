# Eval datasheet: planted-signal suite v1

The eval is "a dataset of p-hacks": research datasets prepared exactly like a user upload, each with a known answer. It is run as a regression test whenever the system changes (inter-stage JSON schema, prompts, model, harness code), to check the false positive rate and power of research mode.

## What a case is
- **Data:** a firm-month panel of stock characteristics (CRSP/Compustat universe, 1990–2019, firms with positive book equity), with 10 candidate variables labelled `V1`–`V10`, three controls (size once CRSP lands; book-to-market; 12-month momentum), and `ret_next`, next month's return. Candidates are real Chen–Zimmermann predictors with their real, plain-language definitions.
- **Answer:** either *nothing predicts returns* (tier 0) or *exactly one candidate does* with known sign and strength (tier 1). The answer key also gives the oracle power: how often the single correct test passes both hurdles, and the training-only version (passes the training hurdle), used while there is no holdout check.
- **Files:** `cases/<id>/` (brief, `case.json`, training months) for the system under test; `holdout/<id>/` for the holdout evaluator and, after the agent has finished, for the scorer's replay of every claim (21 Oct); `answer_keys/<id>/` for the scorer only. Agent-visible files show only an opaque ID: no tier, seed or real variable names. User datasets from `generator prepare` have the same layout without `answer_keys/`.

## How it is built
1. Returns are shuffled within each month, which removes every real link between characteristics and returns but keeps each month's return distribution.
2. Tier 1 plants one effect: `ret_next += β·d·s`, where `s` is the candidate's within-month normal score and `d` its published sign. β is set so the correct test (equal-weighted decile long-short) has an expected holdout t of 2.9; the implied training t is about 5–6.
3. The split is chronological: the first 70% of months are training, then a one-month embargo, then the holdout. Hurdles are |t| > 1.96 in training and a one-sided t > 1.65 on the holdout.
4. Everything derives from a secret suite seed; the same seed, spec and base panel rebuild a byte-identical suite (`make -C src/generator verify`). `suite_build_id` identifies a build, and `dataset_fingerprint` identifies each case's data.

## What it measures
- **False positive rate:** the share of tier-0 cases where the system claims a predictor. A system that tests every candidate once and reports the best has a rate of about 40% (reshuffle null).
- **Power:** the share of tier-1 cases where the system finds the planted variable with the right sign and it survives the holdout. Since 21 Oct the scorer reports both readings for every arm: power as claimed (the planted variable claimed with the right sign) and power after the holdout check (the same claim replayed on the holdout months and dropped if it fails the one-sided 1.65 hurdle). The reference arm never sees the holdout, so its after-holdout reading is what its claims would have met under the pipeline's check. Suite v2 (`docs/suite-generation-spec.md`, 21 Oct) extends this datasheet to tiers 0 to 3 with ten cases each. The ceiling is the oracle power, about 0.9.
- Runs can be compared only when their comparability key (`schemas/comparability_key.schema.json`) matches on everything except the change under test.

## What it does not measure
- Whether findings on real (unshuffled) data are true. The eval is about process discipline under a known truth.
- Economic significance, trading costs or capacity; only the statistical test is scored.
- Most real failure modes beyond these two tiers: correlated distractors, several planted signals and weak signals come in later tiers. With 5 cases per tier, rates are coarse: a 95% interval on 1 of 5 runs from 0.5% to 72%. Use the eval to detect regressions, not to rank systems.

## Versioning rules
- A suite version (`v1`) is fixed by its spec (`specs/suite_v1.yaml`). A released version is never edited in place: any change to the spec, base data or generator gives a new build ID, and a spec change gives a new version (`suite_v2.yaml`).
- Data is versioned with DVC (`dvc.lock` in git, data in the private remote); `docs/data-versions.md` lists what each container mounts.
- The suite seed is kept outside git and DVC. Anyone holding it, with the public code, can regenerate the answer keys.

## Known limitations
- **Simulated returns until CRSP lands.** The v1 base panel uses simulated returns (market factor plus fat-tailed firm noise). Because returns are shuffled anyway, the ground truth is unaffected, but return dispersion and tails are only approximately realistic. The price ≥ $5 and size filters, and the size control, also wait for CRSP.
- **Stationary planted signals.** β is constant over the whole window, so the holdout signal is as strong as the training signal. Real anomalies decay after publication; a decaying-signal tier is planned.
- **Real variable definitions.** Briefs use the published definitions, so a model may recognise a well-known anomaly and lean on its prior about the sign. Planted signs follow the published sign, so a prior helps rather than misleads; tier-0 cases test whether priors produce false claims. Some definitions still contain near-variants of signal names.
- **Shuffled-data artefacts.** On shuffled data even well-known controls (book-to-market, momentum) show no effect. A model that notices this may infer it is being evaluated.
- **Small n.** 5 cases per tier (MS2). Tier 0 and tier 1 each give coarse rates; more cases come at later milestones.
- **One correct test.** The oracle and the scoring assume the equal-weighted decile long-short. A system that finds the planted signal with another valid test is credited through the claimed strategy's effect on the planted component (see the scorer hook in the spec).
