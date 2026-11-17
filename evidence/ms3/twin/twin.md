## Exploratory: correlated real signals (a new tier; its owner has not reviewed it)

This file is the twin section of the output of `scripts/confirm_analysis.py`, run with `evidence/ms3/twin/arms.json`. Only the heading above is reworded. The registered output in `evidence/ms3/confirm/` is unchanged by that run.

Each case has two real signals that are correlated with each other. This tier is new and its owner has not reviewed it. Nothing in this section is part of the registered analysis above.

### anthropic/claude-opus-5-5

| Arm | Valid runs | Found both | Found one | Found neither | Signals found | With a false claim |
|---|---|---|---|---|---|---|
| Free agent | 20 | 20 | 0 | 0 | 40 of 40 | 2 |
| Pipeline, counting only | 20 | 17 | 3 | 0 | 37 of 40 | 5 |
| Frozen design | 20 | 13 | 7 | 0 | 33 of 40 | 0 |

| Comparison | Cases | Frozen | Other arm | Difference | 95% interval | Changed (frozen only / other only) | McNemar p |
|---|---|---|---|---|---|---|---|
| twin_detection_free_agent: cases with every planted signal found, cases with two real signals, against free agent | 20 | 65.0% | 100.0% | -35.0% | -56.7% to -11.7% | 0 / 7 | 0.016 |
| twin_false_claim_free_agent: false claims, cases with two real signals, against free agent | 20 | 0.0% | 10.0% | -10.0% | -30.1% to +7.6% | 0 / 2 | 0.500 |
| twin_detection_counting_only: cases with every planted signal found, cases with two real signals, against pipeline, counting only | 20 | 65.0% | 85.0% | -20.0% | -43.9% to +7.2% | 2 / 6 | 0.289 |
| twin_false_claim_counting_only: false claims, cases with two real signals, against pipeline, counting only | 20 | 0.0% | 25.0% | -25.0% | -46.9% to -3.8% | 0 / 5 | 0.062 |

