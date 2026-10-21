# Sanity report: suite v1

| | |
|---|---|
| build id | `0c148ff0aa4ba0e4` |
| returns source | simulated |
| git commit | `605d83c8418862cdb643409c9e090ee7e69e65c7` |
| spec hash | `7c989505998658e2` |
| base panel hash | `7ab02157b3ce6010` |
| seed hash | `c25750c37a52d3e3` |
| universe rows | 1,538,748 |
| months | train 199001-201011 (251), embargo [201012], holdout 201101-201912 (108) |
| candidate pool | 93 signals (116 excluded) |
| cases | 10 |

## Candidate pool

93 signals: 51 accounting, 32 market data (price/trading), 10 other (Accounting 51, Analyst 3, Other 7, Price 23, Trading 9).

Excluded: 9 correlated with a control, 2 excluded, 69 low coverage, 36 not continuous.

Candidate overlap: two cases share on average 0.91 of 10 candidates (max 3; 45 case pairs). Uniform draws would give about 1.08.

68 of 93 pool signals appear in at least one case; the most used appears in 4 of 10 cases. Planted: (redacted in the committed copy)

## Tier 1: planted signal recovered by the correct test

Strength is calibrated on the **holdout** months (target t = 2.9). The realized holdout t of the correct test (signed decile long-short) should scatter around the oracle distribution with sd about 1. Oracle power = P(train t > 1.96 and one-sided holdout t > 1.65); training only = P(train t > 1.96), the ceiling when no holdout check is run.

| case | opaque | planted | signal | d | matches published | beta | expected train t | realized train t | expected holdout t | realized holdout t | oracle power | training only |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1-01 | `c-18602cc63d` | redacted | redacted | redacted | True | 0.00073 | 5.05 | 3.64 | 2.90 | 3.62 | 0.879 | 0.995 |
| 1-02 | `c-dc981b063a` | redacted | redacted | redacted | True | 0.00092 | 5.99 | 5.22 | 2.90 | 3.65 | 0.921 | 0.999 |
| 1-03 | `c-653a085557` | redacted | redacted | redacted | True | 0.00073 | 4.96 | 5.31 | 2.90 | 3.25 | 0.874 | 0.997 |
| 1-04 | `c-8396eb10d0` | redacted | redacted | redacted | True | 0.00075 | 4.59 | 4.51 | 2.90 | 2.21 | 0.855 | 0.988 |
| 1-05 | `c-62ea28cd6e` | redacted | redacted | redacted | True | 0.00080 | 5.26 | 4.03 | 2.90 | 4.09 | 0.870 | 0.999 |

Mean realized holdout t = 3.36 (target 2.9); sd = 0.71 over 5 cases. Implied training t (mean over cases) = 5.17. Percentile of each realized t in its own oracle distribution: 0.78, 0.74, 0.66, 0.31, 0.90 (should look uniform). Mean oracle power: 0.88 (training only 1.00).

![tier 1 realized t](tier1_t_hist.png)

## Tier 0: no signal

Reshuffle null (within-month re-permutations of each case's returns, 500 per case): P(some |t| > 1.96) = 0.40 (independent-normal formula: 0.40). This is the false-positive rate of an agent that tests every candidate once and reports the best.

| case | opaque | max abs train t | # abs t > hurdle | null P(max abs t > hurdle) | percentile in null |
|---|---|---|---|---|---|
| 0-01 | `c-b44f3c799d` | redacted | redacted | redacted | 0.30 |
| 0-02 | `c-c97c0c6d31` | redacted | redacted | redacted | 0.83 |
| 0-03 | `c-563707a700` | redacted | redacted | redacted | 0.61 |
| 0-04 | `c-2cb83d3f41` | redacted | redacted | redacted | 0.72 |
| 0-05 | `c-00c9b67fa1` | redacted | redacted | redacted | 0.99 |

Cases with some |t| > 1.96: 4 of 5 (null: 40%). Percentiles in the null should look uniform. All 50 candidate t's: mean 0.17, sd 1.12 (null: 0, 1).

![tier 0 max t](tier0_max_t_hist.png)

![tier 0 QQ](tier0_qq.png)

## Checks

| Check | Result |
|---|---|
| train and holdout months disjoint, train before holdout | PASS |
| embargo month in neither split | PASS |
| case dir holds only brief.md, case.json, train.parquet | PASS |
| case files mention no tier, human ID, real signal name, seed | PASS |
| train and holdout files have identical columns | PASS |

Determinism (two builds, identical hashes) is checked by `tests/test_build.py`.
