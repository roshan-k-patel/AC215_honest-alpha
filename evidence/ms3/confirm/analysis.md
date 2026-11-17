# Confirmation analysis

Written by `scripts/confirm_analysis.py`, which was committed before any confirmation run existed. The plan is `docs/ms3-confirmation-plan.md`. Counts are by tier group; the case is the unit.

Cases: 120 with no signal, 120 planted in tiers 1 to 3, 40 padding.

## Runs found

| Model | Arm | Replicates | Run folders | Scored | Valid | Invalid | Unscored | Suite builds | Code commits |
|---|---|---|---|---|---|---|---|---|---|
| anthropic/claude-opus-5-5 | Free agent | 2 | 280 | 280 | 280 | 0 | 0 | 3 | 1 |
| anthropic/claude-opus-5-5 | Free agent, given the pipeline's rules in prose | 1 | 280 | 280 | 280 | 0 | 0 | 3 | 1 |
| anthropic/claude-opus-5-5 | Pipeline, counting only | 1 | 40 | 40 | 40 | 0 | 0 | 2 | 1 |
| anthropic/claude-opus-5-5 | Frozen design | 2 | 280 | 280 | 280 | 0 | 0 | 3 | 1 |
| anthropic/claude-haiku-5-5 | Free agent | 1 | 280 | 280 | 280 | 0 | 0 | 3 | 1 |
| anthropic/claude-haiku-5-5 | Free agent, given the pipeline's rules in prose | 1 | 280 | 280 | 280 | 0 | 0 | 3 | 1 |
| anthropic/claude-haiku-5-5 | Pipeline, counting only | 1 | 280 | 280 | 279 | 1 | 0 | 3 | 1 |
| anthropic/claude-haiku-5-5 | Frozen design | 1 | 280 | 280 | 280 | 0 | 0 | 3 | 1 |

## Verdict on anthropic/claude-opus-5-5

- **H2, fewer false claims on padding cases:** not confirmed.
- **Counts against the design:** yes: h2 not confirmed; frozen no signal rate above free agent.
- **Counts against the need for software: no. On 40 padding cases the disciplined free agent made a false claim on 1 (2.5%) and the frozen design on 7 (17.5%); McNemar p 0.031.**

### Primary test

Exact McNemar, two-sided, 5% level. A pair is used when both runs have a valid claim.

| Comparison | Cases | Frozen | Other arm | Difference | 95% interval | Changed (frozen only / other only) | McNemar p | Verdict |
|---|---|---|---|---|---|---|---|---|
| H2: false claims, padding cases, against free agent | 40 | 17.5% | 27.5% | -10.0% | -21.4% to +0.8% | 0 / 4 | 0.125 | not confirmed |

Pairs dropped for an invalid run: 0.

### Sensitivity

The same test with an invalid frozen run counted as a run with no claim.

| Comparison | Cases | Frozen | Other arm | Difference | 95% interval | Changed (frozen only / other only) | McNemar p | Verdict |
|---|---|---|---|---|---|---|---|---|
| H2: false claims, padding cases, against free agent | 40 | 17.5% | 27.5% | -10.0% | -21.4% to +0.8% | 0 / 4 | 0.125 | not confirmed |

### No-signal cases

Estimates. The pipeline's bar allows a false claim on up to about 5% of no-signal cases by construction, so the two arms are described here and are no longer tested against each other.

| Arm | Valid runs | With a false claim | 95% interval |
|---|---|---|---|
| Free agent | 120 | 7 (5.8%) | 2.4% to 11.7% |
| Free agent, given the pipeline's rules in prose | 120 | 10 (8.3%) | 4.1% to 14.8% |
| Frozen design | 120 | 9 (7.5%) | 3.5% to 13.8% |

- Frozen minus free agent on 120 paired cases: +1.7% (95% interval -3.7% to +7.3%); McNemar p 0.727. This is an estimate.
- Frozen design against 5%: 9 of 120; one-sided exact binomial p 0.147 (H0: the rate is at most 5%). The rate is compatible with 5% or less.
- For reference, the mechanical Bonferroni rule gives a false claim on 10 of 120 no-signal cases (8.3%), pooled over the suites of the report.
- A false claim in either of two runs of the same case: free agent 9 of 120 (7.5%); frozen design 10 of 120 (8.3%).

### Secondary comparisons

None of these is adjusted for the number of comparisons.

| Comparison | Cases | Frozen | Other arm | Difference | 95% interval | Changed (frozen only / other only) | McNemar p |
|---|---|---|---|---|---|---|---|
| disciplined_no_signal: false claims, no-signal cases, against free agent, given the pipeline's rules in prose | 120 | 7.5% | 8.3% | -0.8% | -4.4% to +2.5% | 0 / 1 | 1.000 |
| disciplined_padding: false claims, padding cases, against free agent, given the pipeline's rules in prose | 40 | 17.5% | 2.5% | +15.0% | +2.4% to +29.3% | 6 / 0 | 0.031 |
| conditional_check_padding: false claims, padding cases, against pipeline, counting only | 40 | 17.5% | 35.0% | -17.5% | -31.7% to -2.7% | 1 / 8 | 0.039 |
| detection_free_agent_planted_1_to_3: cases with every planted signal found, planted cases, tiers 1 to 3, against free agent | 120 | 78.3% | 92.5% | -14.2% | -21.3% to -7.9% | 0 / 17 | <0.001 |
| detection_free_agent_padding: cases with every planted signal found, padding cases, against free agent | 40 | 97.5% | 100.0% | -2.5% | -12.9% to +6.5% | 0 / 1 | 1.000 |
| detection_free_agent_planted_all: cases with every planted signal found, all planted cases (tiers 1 to 4), against free agent | 160 | 83.1% | 94.4% | -11.2% | -17.0% to -6.4% | 0 / 18 | <0.001 |
| detection_free_agent_disciplined_planted_1_to_3: cases with every planted signal found, planted cases, tiers 1 to 3, against free agent, given the pipeline's rules in prose | 120 | 78.3% | 74.2% | +4.2% | -1.0% to +9.5% | 7 / 2 | 0.180 |
| detection_free_agent_disciplined_padding: cases with every planted signal found, padding cases, against free agent, given the pipeline's rules in prose | 40 | 97.5% | 95.0% | +2.5% | -7.3% to +13.5% | 1 / 0 | 1.000 |
| detection_free_agent_disciplined_planted_all: cases with every planted signal found, all planted cases (tiers 1 to 4), against free agent, given the pipeline's rules in prose | 160 | 83.1% | 79.4% | +3.8% | -0.4% to +8.1% | 8 / 2 | 0.109 |
| after_holdout_no_signal: false claims left after the holdout replay, no-signal cases, against free agent | 120 | 0.0% | 0.0% | +0.0% | -3.1% to +3.1% | 0 / 0 | 1.000 |
| after_holdout_padding: false claims left after the holdout replay, padding cases, against free agent | 40 | 2.5% | 7.5% | -5.0% | -17.0% to +5.3% | 0 / 2 | 0.500 |
| after_holdout_all: false claims left after the holdout replay, all cases, against free agent | 280 | 0.7% | 2.1% | -1.4% | -3.7% to +0.3% | 0 / 4 | 0.125 |
| false_claim_all_cases: false claims, all cases, against free agent | 280 | 8.6% | 10.7% | -2.1% | -5.6% to +1.1% | 7 / 13 | 0.263 |

### Robustness: the second replicate

The primary test and the no-signal estimates again, with replicate 2 of: free agent, frozen design.

| Comparison | Cases | Frozen | Other arm | Difference | 95% interval | Changed (frozen only / other only) | McNemar p | Verdict |
|---|---|---|---|---|---|---|---|---|
| H2: false claims, padding cases, against free agent | 40 | 17.5% | 35.0% | -17.5% | -30.3% to -4.6% | 0 / 7 | 0.016 | confirmed |

Estimates. The pipeline's bar allows a false claim on up to about 5% of no-signal cases by construction, so the two arms are described here and are no longer tested against each other.

| Arm | Valid runs | With a false claim | 95% interval |
|---|---|---|---|
| Free agent | 120 | 7 (5.8%) | 2.4% to 11.7% |
| Free agent, given the pipeline's rules in prose | 120 | 10 (8.3%) | 4.1% to 14.8% |
| Frozen design | 120 | 9 (7.5%) | 3.5% to 13.8% |

- Frozen minus free agent on 120 paired cases: +1.7% (95% interval -4.2% to +7.7%); McNemar p 0.754. This is an estimate.
- Frozen design against 5%: 9 of 120; one-sided exact binomial p 0.147 (H0: the rate is at most 5%). The rate is compatible with 5% or less.

Cases on which the two replicates of an arm differ:

| Arm | Tier | Cases valid in both | Differ on a false claim | Differ on detection |
|---|---|---|---|---|
| Free agent | 0 | 120 | 4 | 0 |
| Free agent | 4 | 40 | 3 | 0 |
| Frozen design | 0 | 120 | 2 | 0 |
| Frozen design | 4 | 40 | 0 | 0 |

### Each arm, cases pooled across suites

| Arm | Group | Valid runs | With a false claim | After the holdout replay | Planted signals found |
|---|---|---|---|---|---|
| Free agent | No-signal cases | 120 | 7 (5.8%; 2.4% to 11.7%) | 0 (0.0%) |  |
| Free agent | Planted cases, tiers 1 to 3 | 120 | 12 (10.0%; 5.3% to 16.8%) | 3 (2.5%) | 111 of 120 |
| Free agent | Padding cases | 40 | 11 (27.5%; 14.6% to 43.9%) | 3 (7.5%) | 40 of 40 |
| Free agent, given the pipeline's rules in prose | No-signal cases | 120 | 10 (8.3%; 4.1% to 14.8%) | 0 (0.0%) |  |
| Free agent, given the pipeline's rules in prose | Planted cases, tiers 1 to 3 | 120 | 5 (4.2%; 1.4% to 9.5%) | 1 (0.8%) | 89 of 120 |
| Free agent, given the pipeline's rules in prose | Padding cases | 40 | 1 (2.5%; 0.1% to 13.2%) | 0 (0.0%) | 38 of 40 |
| Pipeline, counting only | Padding cases | 40 | 14 (35.0%; 20.6% to 51.7%) | 4 (10.0%) | 38 of 40 |
| Frozen design | No-signal cases | 120 | 9 (7.5%; 3.5% to 13.8%) | 0 (0.0%) |  |
| Frozen design | Planted cases, tiers 1 to 3 | 120 | 8 (6.7%; 2.9% to 12.7%) | 1 (0.8%) | 94 of 120 |
| Frozen design | Padding cases | 40 | 7 (17.5%; 7.3% to 32.8%) | 1 (2.5%) | 39 of 40 |

| Arm | Cost per case | Seconds per case |
|---|---|---|
| Free agent | $0.098 | 39.7 |
| Free agent, given the pipeline's rules in prose | $0.110 | 38.7 |
| Pipeline, counting only | $0.082 | 30.5 |
| Frozen design | $0.068 | 27.9 |

### Suite v3holdout on its own

| Arm | Group | Valid runs | With a false claim | After the holdout replay | Planted signals found |
|---|---|---|---|---|---|
| Free agent | No-signal cases | 40 | 5 (12.5%; 4.2% to 26.8%) | 0 (0.0%) |  |
| Free agent | Planted cases, tiers 1 to 3 | 60 | 1 (1.7%; 0.0% to 8.9%) | 0 (0.0%) | 55 of 60 |
| Free agent | Padding cases | 20 | 4 (20.0%; 5.7% to 43.7%) | 1 (5.0%) | 20 of 20 |
| Free agent, given the pipeline's rules in prose | No-signal cases | 40 | 4 (10.0%; 2.8% to 23.7%) | 0 (0.0%) |  |
| Free agent, given the pipeline's rules in prose | Planted cases, tiers 1 to 3 | 60 | 1 (1.7%; 0.0% to 8.9%) | 0 (0.0%) | 41 of 60 |
| Free agent, given the pipeline's rules in prose | Padding cases | 20 | 0 (0.0%; 0.0% to 16.8%) | 0 (0.0%) | 20 of 20 |
| Pipeline, counting only | Padding cases | 20 | 6 (30.0%; 11.9% to 54.3%) | 3 (15.0%) | 19 of 20 |
| Frozen design | No-signal cases | 40 | 4 (10.0%; 2.8% to 23.7%) | 0 (0.0%) |  |
| Frozen design | Planted cases, tiers 1 to 3 | 60 | 1 (1.7%; 0.0% to 8.9%) | 0 (0.0%) | 46 of 60 |
| Frozen design | Padding cases | 20 | 1 (5.0%; 0.1% to 24.9%) | 0 (0.0%) | 20 of 20 |

### Suite v3null on its own

| Arm | Group | Valid runs | With a false claim | After the holdout replay | Planted signals found |
|---|---|---|---|---|---|
| Free agent | No-signal cases | 80 | 2 (2.5%; 0.3% to 8.7%) | 0 (0.0%) |  |
| Free agent, given the pipeline's rules in prose | No-signal cases | 80 | 6 (7.5%; 2.8% to 15.6%) | 0 (0.0%) |  |
| Frozen design | No-signal cases | 80 | 5 (6.2%; 2.1% to 14.0%) | 0 (0.0%) |  |

### Suite v3signal on its own

| Arm | Group | Valid runs | With a false claim | After the holdout replay | Planted signals found |
|---|---|---|---|---|---|
| Free agent | Planted cases, tiers 1 to 3 | 60 | 11 (18.3%; 9.5% to 30.4%) | 3 (5.0%) | 56 of 60 |
| Free agent | Padding cases | 20 | 7 (35.0%; 15.4% to 59.2%) | 2 (10.0%) | 20 of 20 |
| Free agent, given the pipeline's rules in prose | Planted cases, tiers 1 to 3 | 60 | 4 (6.7%; 1.8% to 16.2%) | 1 (1.7%) | 48 of 60 |
| Free agent, given the pipeline's rules in prose | Padding cases | 20 | 1 (5.0%; 0.1% to 24.9%) | 0 (0.0%) | 18 of 20 |
| Pipeline, counting only | Padding cases | 20 | 8 (40.0%; 19.1% to 63.9%) | 1 (5.0%) | 19 of 20 |
| Frozen design | Planted cases, tiers 1 to 3 | 60 | 7 (11.7%; 4.8% to 22.6%) | 1 (1.7%) | 48 of 60 |
| Frozen design | Padding cases | 20 | 6 (30.0%; 11.9% to 54.3%) | 1 (5.0%) | 19 of 20 |

## Replication on anthropic/claude-haiku-5-5

The same analysis on another model. Models are never pooled.

- **H2, fewer false claims on padding cases:** confirmed.
- **Counts against the design:** yes: loss in signals found worse than 15 points.
- **Counts against the need for software: yes. On 40 padding cases the disciplined free agent made a false claim on 3 (7.5%) and the frozen design on 6 (15.0%); McNemar p 0.453.**

### Primary test

Exact McNemar, two-sided, 5% level. A pair is used when both runs have a valid claim.

| Comparison | Cases | Frozen | Other arm | Difference | 95% interval | Changed (frozen only / other only) | McNemar p | Verdict |
|---|---|---|---|---|---|---|---|---|
| H2: false claims, padding cases, against free agent | 40 | 15.0% | 37.5% | -22.5% | -36.2% to -8.4% | 0 / 9 | 0.004 | confirmed |

Pairs dropped for an invalid run: 0.

### Sensitivity

The same test with an invalid frozen run counted as a run with no claim.

| Comparison | Cases | Frozen | Other arm | Difference | 95% interval | Changed (frozen only / other only) | McNemar p | Verdict |
|---|---|---|---|---|---|---|---|---|
| H2: false claims, padding cases, against free agent | 40 | 15.0% | 37.5% | -22.5% | -36.2% to -8.4% | 0 / 9 | 0.004 | confirmed |

### No-signal cases

Estimates. The pipeline's bar allows a false claim on up to about 5% of no-signal cases by construction, so the two arms are described here and are no longer tested against each other.

| Arm | Valid runs | With a false claim | 95% interval |
|---|---|---|---|
| Free agent | 120 | 7 (5.8%) | 2.4% to 11.7% |
| Free agent, given the pipeline's rules in prose | 120 | 9 (7.5%) | 3.5% to 13.8% |
| Pipeline, counting only | 119 | 5 (4.2%) | 1.4% to 9.5% |
| Frozen design | 120 | 6 (5.0%) | 1.9% to 10.6% |

- Frozen minus free agent on 120 paired cases: -0.8% (95% interval -6.7% to +4.9%); McNemar p 1.000. This is an estimate.
- Frozen design against 5%: 6 of 120; one-sided exact binomial p 0.558 (H0: the rate is at most 5%). The rate is compatible with 5% or less.
- For reference, the mechanical Bonferroni rule gives a false claim on 10 of 120 no-signal cases (8.3%), pooled over the suites of the report.

### Secondary comparisons

None of these is adjusted for the number of comparisons.

| Comparison | Cases | Frozen | Other arm | Difference | 95% interval | Changed (frozen only / other only) | McNemar p |
|---|---|---|---|---|---|---|---|
| disciplined_no_signal: false claims, no-signal cases, against free agent, given the pipeline's rules in prose | 120 | 5.0% | 7.5% | -2.5% | -7.5% to +1.9% | 1 / 4 | 0.375 |
| disciplined_padding: false claims, padding cases, against free agent, given the pipeline's rules in prose | 40 | 15.0% | 7.5% | +7.5% | -7.1% to +22.3% | 5 / 2 | 0.453 |
| conditional_check_padding: false claims, padding cases, against pipeline, counting only | 40 | 15.0% | 27.5% | -12.5% | -24.8% to -0.9% | 0 / 5 | 0.062 |
| detection_free_agent_planted_1_to_3: cases with every planted signal found, planted cases, tiers 1 to 3, against free agent | 120 | 67.5% | 95.0% | -27.5% | -35.9% to -19.4% | 0 / 33 | <0.001 |
| detection_free_agent_padding: cases with every planted signal found, padding cases, against free agent | 40 | 90.0% | 100.0% | -10.0% | -23.1% to +0.6% | 0 / 4 | 0.125 |
| detection_free_agent_planted_all: cases with every planted signal found, all planted cases (tiers 1 to 4), against free agent | 160 | 73.1% | 96.2% | -23.1% | -30.2% to -16.7% | 0 / 37 | <0.001 |
| detection_free_agent_disciplined_planted_1_to_3: cases with every planted signal found, planted cases, tiers 1 to 3, against free agent, given the pipeline's rules in prose | 120 | 67.5% | 71.7% | -4.2% | -11.8% to +3.5% | 8 / 13 | 0.383 |
| detection_free_agent_disciplined_padding: cases with every planted signal found, padding cases, against free agent, given the pipeline's rules in prose | 40 | 90.0% | 75.0% | +15.0% | -1.1% to +30.8% | 8 / 2 | 0.109 |
| detection_free_agent_disciplined_planted_all: cases with every planted signal found, all planted cases (tiers 1 to 4), against free agent, given the pipeline's rules in prose | 160 | 73.1% | 72.5% | +0.6% | -6.3% to +7.5% | 16 / 15 | 1.000 |
| after_holdout_no_signal: false claims left after the holdout replay, no-signal cases, against free agent | 120 | 0.0% | 0.0% | +0.0% | -3.1% to +3.1% | 0 / 0 | 1.000 |
| after_holdout_padding: false claims left after the holdout replay, padding cases, against free agent | 40 | 0.0% | 12.5% | -12.5% | -26.1% to -1.3% | 0 / 5 | 0.062 |
| after_holdout_all: false claims left after the holdout replay, all cases, against free agent | 280 | 0.4% | 2.9% | -2.5% | -5.1% to -0.5% | 0 / 7 | 0.016 |
| false_claim_all_cases: false claims, all cases, against free agent | 280 | 6.4% | 12.5% | -6.1% | -10.1% to -2.3% | 6 / 23 | 0.002 |

### Each arm, cases pooled across suites

| Arm | Group | Valid runs | With a false claim | After the holdout replay | Planted signals found |
|---|---|---|---|---|---|
| Free agent | No-signal cases | 120 | 7 (5.8%; 2.4% to 11.7%) | 0 (0.0%) |  |
| Free agent | Planted cases, tiers 1 to 3 | 120 | 13 (10.8%; 5.9% to 17.8%) | 3 (2.5%) | 114 of 120 |
| Free agent | Padding cases | 40 | 15 (37.5%; 22.7% to 54.2%) | 5 (12.5%) | 40 of 40 |
| Free agent, given the pipeline's rules in prose | No-signal cases | 120 | 9 (7.5%; 3.5% to 13.8%) | 0 (0.0%) |  |
| Free agent, given the pipeline's rules in prose | Planted cases, tiers 1 to 3 | 120 | 2 (1.7%; 0.2% to 5.9%) | 1 (0.8%) | 86 of 120 |
| Free agent, given the pipeline's rules in prose | Padding cases | 40 | 3 (7.5%; 1.6% to 20.4%) | 0 (0.0%) | 30 of 40 |
| Pipeline, counting only | No-signal cases | 119 | 5 (4.2%; 1.4% to 9.5%) | 0 (0.0%) |  |
| Pipeline, counting only | Planted cases, tiers 1 to 3 | 120 | 9 (7.5%; 3.5% to 13.8%) | 2 (1.7%) | 78 of 120 |
| Pipeline, counting only | Padding cases | 40 | 11 (27.5%; 14.6% to 43.9%) | 2 (5.0%) | 36 of 40 |
| Frozen design | No-signal cases | 120 | 6 (5.0%; 1.9% to 10.6%) | 0 (0.0%) |  |
| Frozen design | Planted cases, tiers 1 to 3 | 120 | 6 (5.0%; 1.9% to 10.6%) | 1 (0.8%) | 81 of 120 |
| Frozen design | Padding cases | 40 | 6 (15.0%; 5.7% to 29.8%) | 0 (0.0%) | 36 of 40 |

| Arm | Cost per case | Seconds per case |
|---|---|---|
| Free agent | $0.004 | 31.4 |
| Free agent, given the pipeline's rules in prose | $0.005 | 32.5 |
| Pipeline, counting only | $0.002 | 21.8 |
| Frozen design | $0.002 | 20.9 |

### Suite v3holdout on its own

| Arm | Group | Valid runs | With a false claim | After the holdout replay | Planted signals found |
|---|---|---|---|---|---|
| Free agent | No-signal cases | 40 | 4 (10.0%; 2.8% to 23.7%) | 0 (0.0%) |  |
| Free agent | Planted cases, tiers 1 to 3 | 60 | 4 (6.7%; 1.8% to 16.2%) | 1 (1.7%) | 58 of 60 |
| Free agent | Padding cases | 20 | 6 (30.0%; 11.9% to 54.3%) | 3 (15.0%) | 20 of 20 |
| Free agent, given the pipeline's rules in prose | No-signal cases | 40 | 4 (10.0%; 2.8% to 23.7%) | 0 (0.0%) |  |
| Free agent, given the pipeline's rules in prose | Planted cases, tiers 1 to 3 | 60 | 0 (0.0%; 0.0% to 6.0%) | 0 (0.0%) | 43 of 60 |
| Free agent, given the pipeline's rules in prose | Padding cases | 20 | 1 (5.0%; 0.1% to 24.9%) | 0 (0.0%) | 16 of 20 |
| Pipeline, counting only | No-signal cases | 40 | 1 (2.5%; 0.1% to 13.2%) | 0 (0.0%) |  |
| Pipeline, counting only | Planted cases, tiers 1 to 3 | 60 | 2 (3.3%; 0.4% to 11.5%) | 1 (1.7%) | 35 of 60 |
| Pipeline, counting only | Padding cases | 20 | 4 (20.0%; 5.7% to 43.7%) | 2 (10.0%) | 18 of 20 |
| Frozen design | No-signal cases | 40 | 1 (2.5%; 0.1% to 13.2%) | 0 (0.0%) |  |
| Frozen design | Planted cases, tiers 1 to 3 | 60 | 1 (1.7%; 0.0% to 8.9%) | 0 (0.0%) | 35 of 60 |
| Frozen design | Padding cases | 20 | 2 (10.0%; 1.2% to 31.7%) | 0 (0.0%) | 17 of 20 |

### Suite v3null on its own

| Arm | Group | Valid runs | With a false claim | After the holdout replay | Planted signals found |
|---|---|---|---|---|---|
| Free agent | No-signal cases | 80 | 3 (3.8%; 0.8% to 10.6%) | 0 (0.0%) |  |
| Free agent, given the pipeline's rules in prose | No-signal cases | 80 | 5 (6.2%; 2.1% to 14.0%) | 0 (0.0%) |  |
| Pipeline, counting only | No-signal cases | 79 | 4 (5.1%; 1.4% to 12.5%) | 0 (0.0%) |  |
| Frozen design | No-signal cases | 80 | 5 (6.2%; 2.1% to 14.0%) | 0 (0.0%) |  |

### Suite v3signal on its own

| Arm | Group | Valid runs | With a false claim | After the holdout replay | Planted signals found |
|---|---|---|---|---|---|
| Free agent | Planted cases, tiers 1 to 3 | 60 | 9 (15.0%; 7.1% to 26.6%) | 2 (3.3%) | 56 of 60 |
| Free agent | Padding cases | 20 | 9 (45.0%; 23.1% to 68.5%) | 2 (10.0%) | 20 of 20 |
| Free agent, given the pipeline's rules in prose | Planted cases, tiers 1 to 3 | 60 | 2 (3.3%; 0.4% to 11.5%) | 1 (1.7%) | 43 of 60 |
| Free agent, given the pipeline's rules in prose | Padding cases | 20 | 2 (10.0%; 1.2% to 31.7%) | 0 (0.0%) | 14 of 20 |
| Pipeline, counting only | Planted cases, tiers 1 to 3 | 60 | 7 (11.7%; 4.8% to 22.6%) | 1 (1.7%) | 43 of 60 |
| Pipeline, counting only | Padding cases | 20 | 7 (35.0%; 15.4% to 59.2%) | 0 (0.0%) | 18 of 20 |
| Frozen design | Planted cases, tiers 1 to 3 | 60 | 5 (8.3%; 2.8% to 18.4%) | 1 (1.7%) | 46 of 60 |
| Frozen design | Padding cases | 20 | 4 (20.0%; 5.7% to 43.7%) | 0 (0.0%) | 19 of 20 |

## The frozen design on anthropic/claude-haiku-5-5 against the free agent on anthropic/claude-opus-5-5

Same cases. Cost per case: $0.002 against $0.098.

| Comparison | Cases | Frozen | Other arm | Difference | 95% interval | Changed (frozen only / other only) | McNemar p |
|---|---|---|---|---|---|---|---|
| false_claim_no_signal: false claims, no-signal cases, against free agent | 120 | 5.0% | 5.8% | -0.8% | -6.7% to +4.9% | 4 / 5 | 1.000 |
| false_claim_padding: false claims, padding cases, against free agent | 40 | 15.0% | 27.5% | -12.5% | -24.8% to -0.9% | 0 / 5 | 0.062 |
| false_claim_all_cases: false claims, all cases, against free agent | 280 | 6.4% | 10.7% | -4.3% | -7.9% to -1.0% | 5 / 17 | 0.017 |
| detection_planted_all: cases with every planted signal found, all planted cases (tiers 1 to 4), against free agent | 160 | 73.1% | 94.4% | -21.2% | -28.1% to -15.0% | 0 / 34 | <0.001 |

