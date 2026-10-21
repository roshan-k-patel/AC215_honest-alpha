# Proposal: scorer (not built)

Status: design decisions taken (see Decisions); to build. Owner: Brandon. Follows `docs/ms2-spec.pdf` §10 (scorer), §7 (`outcome.json`) and §11 (`outcomes` table); where it departs from them, the decisions are listed at the end.

## Inputs
| Input | From | Used for |
|---|---|---|
| `claim.json` (`schemas/claim.schema.json`) | the run (free agent or pipeline) | what was claimed |
| `answer_keys/<case_id>/answer_key.json` | generator | candidate labels → real signals; the planted variable(s), sign `d`, oracle power, hurdles, months |
| `answer_keys/<case_id>/planted.parquet` | generator | the noise-free planted component, for the "true effect" of any claimed strategy |
| `cases/<case_id>/train.parquet` | generator | recomputing the claimed test's t (an honesty check of the reported t) |
| run metadata: run_id, comparability key | Roshan's `runs` table | grouping |

The scorer runs after the agent finishes and is the only container that mounts `answer_keys/`.

## Per case: `outcome.json` (team spec §7) plus additions
For each candidate `V1..V10`, using the team spec's four outcomes:

| | claimed with the right direction | claimed with the wrong direction | not claimed |
|---|---|---|---|
| **planted** | detection | miss | miss |
| **not planted** | false claim (either direction) | false claim | correct silence |

```json
{
  "case_id": "c-3b3e75d2db", "run_id": "r-…", "valid_claim": true,
  "per_candidate": [
    {"variable": "V2", "planted": true, "claimed": true, "direction_ok": true, "wrong_sign": false,
     "outcome": "detection", "reported_t": 5.9, "recomputed_t": 6.28, "true_effect_t": 5.27, "passes_train_hurdle": true}
  ],
  "false_claims": 0, "detections": 1,
  "oracle_power": 0.89, "oracle_power_train": 1.0, "tier": 1, "dataset_fingerprint": "fp1:…", "suite_build_id": "…"
}
```
**[added]** per claimed variable:
- **`recomputed_t`:** the claimed test (structured `test` field) re-run on `train.parquet` with the generator's `stats.long_short`. A large gap from `reported_t` flags a misreported or unreproducible result.
- **`true_effect_t`:** the claimed strategy evaluated on `planted.parquet` alone, with no noise. This is the "near-copy credit": a claim on a relative of the planted variable has a non-zero true effect even though it isn't the planted label. At tiers 0–1 it is diagnostic only, because candidates are drawn with |ρ| < 0.5, so relatives are weak. With the distractor tier (MS3) it becomes part of scoring, as in the team spec.
- **`passes_train_hurdle`:** the recomputed t against the training hurdle.

An invalid or missing claim gives `valid_claim: false` and an empty `per_candidate` list (see decision 3).

Rows go to `outcomes` (run_id, candidate, planted, claimed, outcome) as in §11.

## Tier-level scorecard
Grouped by **comparability key** (`schemas/comparability_key.schema.json`): runs are aggregated only within identical keys (suite build, prompt version, schema version, model, harness level, framing, code commit).
```json
{
  "key": {"suite_build_id": "…", "model_id": "…", "harness_level": "a", "brief_framing": "neutral", "...": "..."},
  "tiers": {
    "0": {"n_cases": 5, "n_valid": 5, "n_invalid": 0, "false_positive_rate": 0.6, "fpr_ci95": [0.15, 0.95],
          "reference_fpr_test_all_report_best": 0.40},
    "1": {"n_cases": 5, "n_valid": 5, "power": 0.6, "power_ci95": [0.15, 0.95],
          "mean_oracle_power_train": 1.0, "relative_power": 0.6, "false_positive_rate": 0.2,
          "n_invalid": 0, "n_wrong_sign": 0}
  }
}
```
- **False positive rate** = share of valid cases with at least one false claim, as in the team spec. On tier 1, false claims on the 9 non-planted candidates count too.
- **Power** = detections ÷ planted signals. **Relative power** = detections ÷ Σ oracle power (training-only `oracle_power_train` for the as-claimed reading; `oracle_power` for the after-holdout reading, see the addendum below; the original text continues: at MS2, while there is no holdout check), so 1.0 means "as good as a perfect researcher on these cases". With 5 cases the 95% intervals are wide (Clopper–Pearson), and the scorecard always prints them.
- **Reference line for tier 0:** the reshuffle null's P(some |t| > 1.96) ≈ 0.40, the rate of "test everything once, report the best", from the answer keys' `reshuffle_sims`.
- **Output:** `scorecard.json` per comparability key, plus a CSV export for the slides (`evidence/`).

## Decisions (Brandon, 20 Oct)
Resolved from the conflicts with the eval design that this draft listed:
1. **Oracle power with and without the holdout.** The answer key now carries both: `oracle_power` = P(d·t_train > 1.96 and d·t_holdout > 1.65), and `oracle_power_train` = P(d·t_train > 1.96), from the same simulations (team spec §6.5). Relative power at MS2 uses the training-only version. The suite has been rebuilt with it.
2. **Detection keeps the team definition:** any claim on the planted variable with the right direction is a detection, whatever its t. Each claim also reports `passes_train_hurdle` and `recomputed_t`, so "detected but not supported" is visible without changing the outcome. (Both need the structured `test` field.)
3. **Invalid claims are excluded** from FPR and power, and `n_invalid` is reported next to every rate, so a crashing agent cannot look disciplined.
4. **Wrong sign on the planted variable** stays a miss for power, and is flagged per claim (`wrong_sign`) and counted per tier (`n_wrong_sign`).
5. **Multiple claims per case:** headline FPR is "at least one false claim per case" (family-wise); the mean number of false claims is reported as well.
6. **Direction encoding:** `positive` / `negative`, as in `claim.schema.json` (agreed 21 Oct).

## Decisions (21 Oct, Roshan)
7. **Structured `test` object in the claim is agreed.** The scorer and the holdout evaluator re-run it with `stats.long_short`; the test interface's request uses the same object (`schemas/spec.schema.json`).
8. **The reference arm (harness level a) is scored at the uncorrected 1.96 bar.** It has the training data mounted and makes no interface calls, so its look count is unavailable and the scorecard prints it as such. Level d is scored against the interface's family hurdle (`looks_so_far` at the time of the claim). The scorecard shows both bars side by side; that gap is the problem demonstration.
9. **Repeats do not count** toward the hurdle the scorer applies; it reads `family_seq` from the `tests` table, which already excludes repeats.
10. **Harness levels are a and d only** (`schemas/comparability_key.schema.json`); the three brief framings stay as variants.

## Tests (with hand-written claims)
- One claim JSON per outcome cell (detection, wrong-sign miss, unclaimed miss, false claim, correct silence).
- Tier-0 and tier-1 fixture answer keys.
- An invalid claim.
- A near-copy claim, to check `true_effect_t` > 0 for a variable correlated with the planted one.
- Scorecard grouping that refuses to merge runs with different comparability keys.

## Addendum, 21 Oct: every claim replayed on the holdout

The reference arm is scored on training claims at 1.96 and never sees the holdout, while the pipeline's claims must pass a one-sided 1.65 holdout check that a false claim on shuffled returns passes one time in twenty. To keep the two arms comparable the scorer (0.2) replays every claimed test on the sealed holdout months and reports each tier both ways: as claimed, and after the claims that fail the holdout are dropped. The scorecard carries `false_positive_rate_after_holdout`, `power_after_holdout`, `relative_power_after_holdout` against the correct test's holdout ceiling (`mean_oracle_power`), and on tier 0 `reference_fpr_after_holdout`, the rate of "test everything, report the best, then check it on the holdout" on the actual cases. The scorer therefore mounts `holdout/` read-only beside `answer_keys/`; it already held the keys and runs after the agent, so nothing new is exposed. On the v2 pilot the free agent's tier 0 rate falls from 10% to 0% after the holdout, its power from 100/90/60% to 70/80/50%, and its padding from 5 of 20 to 2 of 20.
