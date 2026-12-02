# Evaluation: evidence and limitations

## Registered MS3 comparison remains the model-quality evidence

The fresh confirmation suite has 280 cases: 120 null, 120 single-planted and 40 correlated-padding cases. Keep models separate and retain the prompted baseline. For the Opus comparison, padding cases with an unplanted claim were 11/40 for the free agent, 1/40 for the prompted agent and 7/40 for the harness. The registered harness/free comparison was inconclusive: paired p = 0.125; difference −10 percentage points, 95% interval [−21.4, +0.8]. These are not grounds for a claim of universal harness superiority.

Single-planted cases with all planted signals found were 111/120, 89/120 and 94/120 respectively. Mean costs per case were $0.098, $0.110 and $0.068. After the separate holdout check, cases with surviving false claims were 6, 1 and 2 out of 280. These metrics answer different questions: fewer claims can reduce false positives while reducing detection. The results dashboard now displays each selected model and approach separately unless the user explicitly selects combination.

Source artifacts: `src/api/api/static/data/ms3_results.json`, `docs/ms3-confirmation-plan.md`, and the existing MS3 results figures/analysis. The dashboard preserves registered versus exploratory distinctions.

## New MS4 conditional-stage diagnostic

We followed the [fixed plan](evaluation-plan.md) without tuning after seeing results. This is a component-level simulation using the production rank-residual and long-short functions. It is **not the complete backward-elimination pipeline**, does not include LLM choices/audit, and does not estimate real-market performance. The fixed four-look hurdle is used for both the plain and conditional comparators; the production pipeline has adaptive stage/look accounting and a separate conditional-stage bar.

320 synthetic cases = four mechanisms × four correlations × 20 seeds. Each has 200 firms, 48 research months and 24 independent later months. All case/variable statistics, not just selected examples, are in [conditional-cases.csv](evidence/conditional-cases.csv). [conditional-summary.json](evidence/conditional-summary.json) includes case-level Wilson 95% intervals. With only 20 seeds per cell these intervals are wide; this exploratory grid has no family-wide multiplicity correction across the reported cells.

| Mechanism / correlation | Plain result | Conditional result | Later confirmation |
|---|---|---|---|
| Copied predictor, ρ=0.6 | Unplanted copy claimed in 20/20 cases | 1/20; genuine V1 retained in 20/20 | Copy 0/20; V1 retained 20/20 |
| Copied predictor, ρ=0.9 | Unplanted copy claimed in 20/20 | 1/20; genuine V1 retained 20/20 | Copy 0/20; V1 retained 19/20 |
| Copied predictor, ρ=0.99 | Unplanted copy claimed in 20/20 | Copy 0/20; genuine V1 retained only 5/20 | Neither survives in these cases |
| Two genuine signals, ρ=0.6 | Both found in 20/20 | Both found in 20/20 | Both found in 20/20 |
| Two genuine signals, ρ=0.9 | Both found in 20/20 | Both found in 20/20 | Both found in 14/20 |
| Two genuine signals, ρ=0.99 | Both found in 20/20 | Both found in 0/20 | Both found in 0/20 |
| Signal vanishes in later regime, ρ≤0.9 | Both found in all research cases | Both found in all research cases | Both retained in 0/20 for each correlation |

The high-correlation result answers the TF's concern directly. Structural contribution and incremental conditional significance are different targets. Near-collinearity leaves little unique variation, so a conditional failure cannot establish that a predictor was spurious. The user should inspect the reason and tests instead of interpreting rejection as proof of no underlying signal. In future work, evaluate grouped predictors and confidence/stability estimates on a fresh suite before adopting a different rejection policy.

Later confirmation also reduces power: even in the stable overlap mechanism at ρ=0.9, only 14/20 cases retain both signals. The regime-change mechanism illustrates why independent later evidence matters; it does not prove general protection against all market shifts.

## Reproduce

```sh
uv run --project src/test_interface --frozen python scripts/ms4_conditional_diagnostic.py
```

No model API, private data or cloud job is required. Generated outputs overwrite only this diagnostic's CSV/JSON. The live-model smoke is a separate integration check on the bundled synthetic sample; do not pool it into any benchmark.

## Subsequent full-model evidence

The component diagnostic above has now been followed by a separate [frozen real-model study](live-evaluation.md), including 72 primary confirmation runs and 18 repeats over MCP. Keep these results separate from both the component study and the registered MS3 benchmark. The live study confirms an attribution/detection tradeoff at high predictor overlap and does not justify promoting the audit variant.
