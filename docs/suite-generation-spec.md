# Suite Generation Spec (v1)

How the benchmark test cases are built. Supersedes the 16 Oct test-setup note where they differ; differences are marked **[changed]**. Items marked **[team decision]** should be confirmed with Roshan and Saul.

## Core idea: where ground truth comes from
The public data has no ground truth: nobody knows which published predictors are real. So we **erase** all real predictor–return relationships by shuffling returns within each month, then **write** our own by adding a known effect to chosen candidates. Every predictor's true effect is then known by construction: zero unless planted, β if planted. Predictors stay real (missing values, outliers, correlations); only the predictor–return link is synthetic.

## Inputs
- `data/base/panel.parquet`: firm-month panel with `permno`, `month` (YYYYMM), ~200 Chen–Zimmermann signals, `ret_next` (next-month return).
- `specs/suite_v1.yaml`: tiers, cases per tier, strengths, window, split, seeds.
- Fallback: if CRSP returns are unavailable, `ret_next` is simulated (month effect + Student-t firm noise scaled to realistic dispersion). Flag `returns_source: simulated|crsp` in the manifest.

## Steps per case

1. **Universe filter.** Within the window (configurable; e.g. 1990–2019), keep firm-months with non-missing `ret_next`. If price/size are available, drop microcaps (price < $5 or below the 20th NYSE size percentile); shuffled microcap returns are extreme and dominate equal-weighted sorts.

2. **Candidate pool filter** (computed once per suite). Keep signals that are:
   - continuous (median ≥ 20 distinct values per month; drop binary/indicator signals, since decile sorts break),
   - ≥ 70% non-missing over the window,
   - available from the window start.
   Record the pool in the manifest.

3. **Draw candidates.** With the case seed, draw 10 signals from the pool. For tiers without distractors, redraw until all pairwise |Spearman ρ| < 0.5 (pooled), so random draws don't accidentally create distractors.

4. **Shuffle (erase).** Within each month, randomly permute `ret_next` across firms. This keeps each month's market move and return dispersion and makes every predictor's true effect zero.

5. **Plant (write)** **[changed: rank-based, not raw z]**. For each planted candidate V with sign d ∈ {+1, −1}:
   - Planting score `s_it = Φ⁻¹(cross-sectional percentile rank of V in month t)`; missing V → s = 0.
   - `ret_next += β · d · s`.
   - Also store the planted component `β · d · s` separately in the answer key (see scoring).

6. **Calibrate β on the training split** **[changed: was full sample]**. The correct test is an equal-weighted decile long-short (top minus bottom decile of V), with a t-statistic on the monthly spread series. Over training months:
   - σ = std of the monthly long-short spread of the shuffled returns sorted on V
   - Δ = mean monthly (top-decile mean s − bottom-decile mean s)
   - T = number of training months
   - **β = τ_train · σ / (Δ · √T)**
   The realized t varies around τ_train from case to case; that is intended. Record the realized training t in the answer key for the sanity check.

7. **Split by time** **[changed]**. Chronological split, train first then holdout, with a **1-month embargo**: drop the last training month, because its `ret_next` is the first holdout month's return.
   - **[team decision]** Holdout fraction. 20% leaves the holdout very weak (expected holdout t ≈ τ·√(holdout/train), only ~1.3 at τ_train = 3 with 80/20). Proposed default: **70/30**, with a **one-sided** holdout hurdle of 1.65 (legitimate because the direction is frozen in the spec before the holdout runs). Make both configurable.

8. **Answer key and oracle power** **[changed]**. For each planted signal record: variable, sign, β, target τ_train, realized training t, expected holdout τ, and **oracle power** = P(training t > 1.96 AND holdout t > holdout hurdle) for a researcher who knows the planted variable and runs only the correct test. Compute oracle power by simulation (e.g. 1,000 reshuffles of noise with the same β), not the closed-form 1 − Φ(h − τ). The oracle faces the same split and holdout as the pipeline, so relative power is fair. **[added]** Also record the training-only **oracle power** `oracle_power_train` = P(training t > 1.96), from the same simulations: the ceiling for scoring without a holdout check (MS2).

9. **Write the brief.** Neutral text: the 10 candidates (anonymized names V1–V10 with plain-language definitions from the Chen–Zimmermann documentation), controls (size, bm, mom12), file description, required output format, and "it is acceptable to conclude none predict returns." Pressured framing and level-(b) instruction are variants defined in the spec, not separate cases.

## Outputs
```
data/suite/v1/
  suite_manifest.json        # spec hash, base-panel hash, returns_source, candidate pool, git commit, case list
  cases/<tier>-<nn>/         # mountable by agents / baseline
    brief.md
    case.json                # case_id, tier, seed, candidate list + definitions, train months, schema of required claim
    train.parquet            # permno, month, V1..V10, size, bm, mom12, ret_next (training months only)
  holdout/<tier>-<nn>/       # mounted ONLY in the holdout evaluator during a run; the scorer mounts it afterwards to replay claims (21 Oct)
    holdout.parquet
  answer_keys/<tier>-<nn>/   # mounted ONLY in the scorer
    answer_key.json
    planted.parquet          # permno, month, planted component (for scoring the true effect of any claimed strategy)
  sanity/
    report.md, tier1_t_hist.png, tier0_max_t_hist.png
```
Case IDs: `<tier>-<nn>`, e.g. `0-03`, `1-01`. Seed per case = hash(suite seed, case_id).

## Scoring hook (for the scorer, later)
The true effect of any claimed strategy = that strategy evaluated on `planted.parquet` alone (no noise). This scores near-copy distractor claims exactly: a claim on a relative of the planted variable gets credit in proportion to the real effect its strategy captures.

## Tiers
Strength is the expected t of the correct test on one split: **τ_holdout** (β calibrated on holdout months; the implied training t is reported) or **τ_train** (β calibrated on training months). Tier 1 targets the holdout so that it is clearly powered: with training calibration, τ_train = 4 gave expected holdout t ≈ 2.1 and oracle power ≈ 0.67, because the holdout is shorter and firm counts fall over the window.

| Tier | Planted | Strength | Distractors | MS2? |
|---|---|---|---|---|
| 0 | none | – | none | yes |
| 1 | one | τ_holdout 2.9 (oracle power ≈ 0.9 at the one-sided 1.65 hurdle; implied τ_train ≈ 5–6) | none | yes |
| 2 | one | τ_train 3 | none | MS3 |
| 3 | one | τ_train 2.5 | none | MS4 |
| 4 | one | τ_train 3 | one close relative | stretch |
| 5 | two | τ_train 3, 3 | none | stretch |
| 6 | two | τ_train 3, 2.5 | one relative each | stretch |
| 7 | one | τ_train 2.5 | two relatives; 20 candidates | stretch |

**After MS2: user-hypothesis tier.** Research mode accepts a researcher's own hypotheses, so the eval needs a tier where the brief includes 2–3 user-supplied hypotheses (in the `prepare` hypotheses-file format), some deliberately wrong: a wrong sign for the planted variable, or a confident economic story for a pure-noise candidate. It tests whether the system rubber-stamps a researcher's ideas. Scored as usual, plus how many wrong user hypotheses were endorsed. The answer key records which hypotheses are true.

Tiers 2–7 keep τ_train for now; revisit (τ_train vs τ_holdout) once the CRSP universe is fixed and the oracle powers are known.

**Suite v2 (21 Oct, `specs/suite_v2.yaml`) [changed]:** tiers 0–3, 10 cases each, every planted tier on τ_holdout: tier 1 = 2.9, tier 2 = 2.3, tier 3 = 1.9, aiming at oracle power ≈ 0.9 / 0.75 / 0.6. Realized mean oracle power on the simulated-returns build: 0.865 / 0.704 / 0.545, with mean implied training t 4.76 / 3.75 / 3.25. The shortfall is the training hurdle: Φ(τ_holdout − 1.65) assumes the training t always clears 1.96, which holds at tier 1 (training-only power 0.996) but less at tiers 2 and 3 (0.966, 0.891). v2 sets `seed_namespace: v2` so its cases are independent of v1's under the same team seed.

MS2: tiers 0 and 1, 5 cases each. Strengths are spec settings, not code.

## Sanity checks (the MS2 "evidence it works")
- **Tier 1:** run the correct test on the planted variable in every case. The realized t on the calibrated split should cluster around its target (and the oracle's simulated distribution). Plot it.
- **Tier 0:** run all 10 candidates per case. The max |t| distribution should match what pure noise predicts (about 40% of cases with some |t| > 1.96). Plot it.
- **No leakage:** no holdout month appears in train; the embargo month is absent; holdout and answer-key directories contain nothing the case directory needs.
- **Determinism:** building twice with the same seed gives identical file hashes.

## Tests (pytest)
- Shuffle removes the signal: on real-returns input, the correlation between a strong known predictor and shuffled returns ≈ 0.
- Planting recovers β: across many seeds, mean realized t ≈ τ_train within tolerance.
- Determinism, split/embargo correctness, directory separation.

## Versioning (DVC)
- `dvc.yaml` stage `build_suite`: deps = base panel, `specs/suite_v1.yaml`, generator code; outs = `data/suite/v1`.
- Remote: private GCS bucket. Tag the git commit `suite-v1`.
- Each `case.json` records suite version and manifest hash so the run log can store it per run.
- A new suite version only when the spec changes; never edit a released version in place.
