# Proposal: scorer (not built)

Status: draft. Owner: Brandon. Follows `docs/ms2-spec.pdf` §10 (scorer), §7 (`outcome.json`) and §11 (`outcomes` table); conflicts with the eval design are listed at the end.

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
    {"variable": "V2", "planted": true, "claimed": true, "direction_ok": true, "outcome": "detection",
     "reported_t": 5.9, "recomputed_t": 6.28, "true_effect_t": 5.27, "passes_train_hurdle": true}
  ],
  "false_claims": 0, "detections": 1,
  "oracle_power": 0.89, "tier": 1, "dataset_fingerprint": "fp1:…", "suite_build_id": "…"
}
```
**[added]** per claimed variable:
- **`recomputed_t`:** the claimed test (structured `test` field) re-run on `train.parquet` with the generator's `stats.long_short`. A large gap from `reported_t` flags a misreported or unreproducible result.
- **`true_effect_t`:** the claimed strategy evaluated on `planted.parquet` alone, with no noise. This is the "near-copy credit": a claim on a relative of the planted variable has a non-zero true effect even though it isn't the planted label. At tiers 0–1 it is diagnostic only, because candidates are drawn with |ρ| < 0.5, so relatives are weak. With the distractor tier (MS3) it becomes part of scoring, as in the team spec.
- **`passes_train_hurdle`:** the recomputed t against the training hurdle.

An invalid or missing claim gives `valid_claim: false` and an empty `per_candidate` list (see conflict 3).

Rows go to `outcomes` (run_id, candidate, planted, claimed, outcome) as in §11.

## Tier-level scorecard
Grouped by **comparability key** (`schemas/comparability_key.schema.json`): runs are aggregated only within identical keys (suite build, prompt version, schema version, model, harness level, framing, code commit).
```json
{
  "key": {"suite_build_id": "…", "model_id": "…", "harness_level": "a", "brief_framing": "neutral", "...": "..."},
  "tiers": {
    "0": {"n_cases": 5, "n_valid": 5, "false_positive_rate": 0.6, "fpr_ci95": [0.15, 0.95],
          "reference_fpr_test_all_report_best": 0.40},
    "1": {"n_cases": 5, "n_valid": 5, "power": 0.6, "power_ci95": [0.15, 0.95],
          "mean_oracle_power": 0.89, "relative_power": 0.67, "false_positive_rate": 0.2}
  }
}
```
- **False positive rate** = share of valid cases with at least one false claim, as in the team spec. On tier 1, false claims on the 9 non-planted candidates count too.
- **Power** = detections ÷ planted signals. **Relative power** = detections ÷ Σ oracle power, so 1.0 means "as good as a perfect researcher on these cases". With 5 cases the 95% intervals are wide (Clopper–Pearson), and the scorecard always prints them.
- **Reference line for tier 0:** the reshuffle null's P(some |t| > 1.96) ≈ 0.40, the rate of "test everything once, report the best", from the answer keys' `reshuffle_sims`.
- **Output:** `scorecard.json` per comparability key, plus a CSV export for the slides (`evidence/`).

## Conflicts with the eval design (to resolve)
1. **Oracle power with or without the holdout.** At MS2 the holdout check is out of scope, so a detection needs only a training claim. Our answer key's `oracle_power` requires *both* hurdles (≈ 0.89), so it understates what is achievable without a holdout. The team spec (§6.5) asks for both versions. **Fix:** add `oracle_power_train` = P(d·t_train > 1.96), computed from the existing simulations at no extra cost. That's a small generator change plus a suite rebuild. Relative power at MS2 uses the training-only version.
2. **Detection ignores the test and its t.** In the team spec, any claim with the right direction is a detection, even with t = 0.5 or a test that can't be reproduced. Proposal: keep the spec's outcome (simple, comparable across arms) and report `passes_train_hurdle` / `recomputed_t` alongside. Then "detected but not supported" is visible without changing the outcome definition. This depends on the structured `test` field; with free text, `recomputed_t` and `true_effect_t` are impossible.
3. **Invalid claims.** The spec records "no valid claim". If invalid cases count as "no false claims", an agent that crashes looks perfectly disciplined. Proposal: exclude invalid cases from FPR and power, and report `n_valid` and the invalid rate next to every rate.
4. **Wrong direction on the planted variable** counts as a miss, not a false claim (team spec). That's fine for power, but it hides a sign error in the FPR. Proposal: keep it as a miss and add a `wrong_sign` flag so it's visible.
5. **Multiple claims per case.** FPR is "at least one false claim per case", which treats one and five false claims alike. Keep that as the headline (it matches the family-wise error the harness controls) and report the mean number of false claims as well.
6. **Direction encoding:** the team spec uses `+` / `−`, the claim schema `positive` / `negative`. The scorer accepts both; the schema decision is pending.

## Tests (with hand-written claims)
- One claim JSON per outcome cell (detection, wrong-sign miss, unclaimed miss, false claim, correct silence).
- Tier-0 and tier-1 fixture answer keys.
- An invalid claim.
- A near-copy claim, to check `true_effect_t` > 0 for a variable correlated with the planted one.
- Scorecard grouping that refuses to merge runs with different comparability keys.
