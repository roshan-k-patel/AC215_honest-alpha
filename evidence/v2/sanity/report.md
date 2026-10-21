# Sanity report: suite v2

| | |
|---|---|
| build id | `a6dd0b367345fa7f` |
| returns source | simulated |
| git commit | `083813dd042c38f7d4520426ef1d3273b08e1f9f` |
| spec hash | `4730a686455817e1` |
| base panel hash | `7ab02157b3ce6010` |
| seed hash | `326a61dbe84cc49f` |
| universe rows | 1,538,748 |
| months | train 199001-201011 (251), embargo [201012], holdout 201101-201912 (108) |
| candidate pool | 93 signals (116 excluded) |
| cases | 40 |

## Candidate pool

93 signals: 51 accounting, 32 market data (price/trading), 10 other (Accounting 51, Analyst 3, Other 7, Price 23, Trading 9).

Excluded: 9 correlated with a control, 2 excluded, 69 low coverage, 36 not continuous.

Candidate overlap: two cases share on average 1.10 of 10 candidates (max 4; 780 case pairs). Uniform draws would give about 1.08.

93 of 93 pool signals appear in at least one case; the most used appears in 10 of 40 cases. Planted: (redacted in the committed copy)

## Planted tiers at a glance

| tier | cases | calibrated on | target t | implied train t (mean, range) | oracle power (mean, range) | training only (mean) |
|---|---|---|---|---|---|---|
| 1 | 10 | holdout | 2.9 | 4.76 (4.17-5.51) | 0.865 (0.749-0.920) | 0.996 |
| 2 | 10 | holdout | 2.3 | 3.75 (3.38-4.26) | 0.704 (0.610-0.846) | 0.966 |
| 3 | 10 | holdout | 1.9 | 3.25 (2.70-4.10) | 0.545 (0.397-0.713) | 0.891 |

## Tier 1: planted signal recovered by the correct test

Strength is calibrated on the **holdout** months (target t = 2.9). The realized holdout t of the correct test (signed decile long-short) should scatter around the oracle distribution with sd about 1. Oracle power = P(train t > 1.96 and one-sided holdout t > 1.65); training only = P(train t > 1.96), the ceiling when no holdout check is run.

| case | opaque | planted | signal | d | matches published | beta | expected train t | realized train t | expected holdout t | realized holdout t | oracle power | training only |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1-01 | `c-ec348ba966` | redacted | redacted | redacted | True | 0.00078 | 5.51 | 7.67 | 2.90 | 3.21 | 0.920 | 1.000 |
| 1-02 | `c-464b065cff` | redacted | redacted | redacted | True | 0.00068 | 4.72 | 4.02 | 2.90 | 2.65 | 0.806 | 0.994 |
| 1-03 | `c-6ec1d71ccd` | redacted | redacted | redacted | True | 0.00078 | 4.37 | 4.69 | 2.90 | 3.67 | 0.847 | 0.988 |
| 1-04 | `c-a11f151e27` | redacted | redacted | redacted | True | 0.00066 | 4.17 | 5.02 | 2.90 | 3.01 | 0.749 | 0.989 |
| 1-05 | `c-c83b007fc8` | redacted | redacted | redacted | True | 0.00086 | 4.87 | 4.32 | 2.90 | 0.89 | 0.875 | 0.997 |
| 1-06 | `c-ca5635cd4f` | redacted | redacted | redacted | True | 0.00087 | 4.61 | 4.42 | 2.90 | 2.00 | 0.904 | 0.998 |
| 1-07 | `c-1936e28e9b` | redacted | redacted | redacted | True | 0.00077 | 4.96 | 6.07 | 2.90 | 0.44 | 0.907 | 0.999 |
| 1-08 | `c-282cff878c` | redacted | redacted | redacted | True | 0.00075 | 4.94 | 5.14 | 2.90 | 1.60 | 0.898 | 0.998 |
| 1-09 | `c-1870dc8a0c` | redacted | redacted | redacted | True | 0.00076 | 4.97 | 5.18 | 2.90 | 3.02 | 0.902 | 1.000 |
| 1-10 | `c-84c663f6c6` | redacted | redacted | redacted | True | 0.00073 | 4.49 | 4.95 | 2.90 | 4.78 | 0.843 | 0.994 |

Mean realized holdout t = 2.53 (target 2.9); sd = 1.31 over 10 cases. Implied training t (mean over cases) = 4.76. Percentile of each realized t in its own oracle distribution: 0.56, 0.51, 0.79, 0.69, 0.03, 0.16, 0.00, 0.09, 0.54, 0.97 (should look uniform). Mean oracle power: 0.87 (training only 1.00).

![tier 1 realized t](tier1_t_hist.png)

## Tier 2: planted signal recovered by the correct test

Strength is calibrated on the **holdout** months (target t = 2.3). The realized holdout t of the correct test (signed decile long-short) should scatter around the oracle distribution with sd about 1. Oracle power = P(train t > 1.96 and one-sided holdout t > 1.65); training only = P(train t > 1.96), the ceiling when no holdout check is run.

| case | opaque | planted | signal | d | matches published | beta | expected train t | realized train t | expected holdout t | realized holdout t | oracle power | training only |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2-01 | `c-6dd4769cc4` | redacted | redacted | redacted | True | 0.00055 | 3.56 | 3.60 | 2.30 | 3.36 | 0.610 | 0.929 |
| 2-02 | `c-3927093c5a` | redacted | redacted | redacted | True | 0.00056 | 3.65 | 3.20 | 2.30 | 2.09 | 0.669 | 0.952 |
| 2-03 | `c-ca00b3ccaf` | redacted | redacted | redacted | True | 0.00062 | 3.51 | 3.31 | 2.30 | 2.17 | 0.721 | 0.972 |
| 2-04 | `c-d721e6c8b8` | redacted | redacted | redacted | True | 0.00064 | 4.26 | 4.31 | 2.30 | 3.44 | 0.776 | 0.985 |
| 2-05 | `c-e960859496` | redacted | redacted | redacted | True | 0.00059 | 3.38 | 3.54 | 2.30 | 2.79 | 0.642 | 0.957 |
| 2-06 | `c-10bf08f1ac` | redacted | redacted | redacted | True | 0.00062 | 3.72 | 1.86 | 2.30 | 3.15 | 0.626 | 0.939 |
| 2-07 | `c-7d6b70a9c7` | redacted | redacted | redacted | True | 0.00069 | 4.21 | 5.46 | 2.30 | 2.48 | 0.846 | 0.993 |
| 2-08 | `c-76252f7753` | redacted | redacted | redacted | True | 0.00059 | 3.65 | 4.63 | 2.30 | 2.13 | 0.664 | 0.958 |
| 2-09 | `c-60ba8cbaaf` | redacted | redacted | redacted | True | 0.00064 | 3.81 | 3.09 | 2.30 | 2.06 | 0.757 | 0.983 |
| 2-10 | `c-7b52ba3ab3` | redacted | redacted | redacted | True | 0.00077 | 3.74 | 5.45 | 2.30 | 1.45 | 0.724 | 0.991 |

Mean realized holdout t = 2.51 (target 2.3); sd = 0.65 over 10 cases. Implied training t (mean over cases) = 3.75. Percentile of each realized t in its own oracle distribution: 0.88, 0.47, 0.43, 0.85, 0.77, 0.85, 0.41, 0.47, 0.36, 0.20 (should look uniform). Mean oracle power: 0.70 (training only 0.97).

![tier 2 realized t](tier2_t_hist.png)

## Tier 3: planted signal recovered by the correct test

Strength is calibrated on the **holdout** months (target t = 1.9). The realized holdout t of the correct test (signed decile long-short) should scatter around the oracle distribution with sd about 1. Oracle power = P(train t > 1.96 and one-sided holdout t > 1.65); training only = P(train t > 1.96), the ceiling when no holdout check is run.

| case | opaque | planted | signal | d | matches published | beta | expected train t | realized train t | expected holdout t | realized holdout t | oracle power | training only |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 3-01 | `c-95a0825234` | redacted | redacted | redacted | True | 0.00075 | 3.82 | 5.61 | 1.90 | 2.46 | 0.684 | 0.987 |
| 3-02 | `c-ce962d5f52` | redacted | redacted | redacted | True | 0.00078 | 3.75 | 4.85 | 1.90 | 2.18 | 0.713 | 0.986 |
| 3-03 | `c-4147765c08` | redacted | redacted | redacted | True | 0.00052 | 3.20 | 1.45 | 1.90 | 1.32 | 0.560 | 0.897 |
| 3-04 | `c-1af448f8fb` | redacted | redacted | redacted | True | 0.00055 | 2.93 | 1.39 | 1.90 | 2.63 | 0.477 | 0.825 |
| 3-05 | `c-ac3a61f726` | redacted | redacted | redacted | True | 0.00045 | 2.84 | 4.62 | 1.90 | 2.91 | 0.439 | 0.829 |
| 3-06 | `c-a91dcdc3aa` | redacted | redacted | redacted | True | 0.00075 | 4.10 | 2.59 | 1.90 | 0.32 | 0.699 | 0.984 |
| 3-07 | `c-382409e4ca` | redacted | redacted | redacted | True | 0.00049 | 2.70 | 1.35 | 1.90 | 2.80 | 0.397 | 0.811 |
| 3-08 | `c-5c7b2c6cdd` | redacted | redacted | redacted | True | 0.00048 | 2.90 | 3.50 | 1.90 | 1.08 | 0.440 | 0.809 |
| 3-09 | `c-95f33de1b6` | redacted | redacted | redacted | True | 0.00049 | 3.03 | 5.18 | 1.90 | 2.32 | 0.462 | 0.852 |
| 3-10 | `c-c9f50a897c` | redacted | redacted | redacted | True | 0.00054 | 3.23 | 3.93 | 1.90 | 2.86 | 0.580 | 0.926 |

Mean realized holdout t = 2.09 (target 1.9); sd = 0.88 over 10 cases. Implied training t (mean over cases) = 3.25. Percentile of each realized t in its own oracle distribution: 0.61, 0.46, 0.25, 0.76, 0.88, 0.03, 0.87, 0.25, 0.73, 0.80 (should look uniform). Mean oracle power: 0.55 (training only 0.89).

![tier 3 realized t](tier3_t_hist.png)

## Tier 0: no signal

Reshuffle null (within-month re-permutations of each case's returns, 500 per case): P(some |t| > 1.96) = 0.41 (independent-normal formula: 0.40). This is the false-positive rate of an agent that tests every candidate once and reports the best.

| case | opaque | max abs train t | # abs t > hurdle | null P(max abs t > hurdle) | percentile in null |
|---|---|---|---|---|---|
| 0-01 | `c-d3c9843d92` | redacted | redacted | redacted | 0.77 |
| 0-02 | `c-08eeedda59` | redacted | redacted | redacted | 1.00 |
| 0-03 | `c-b20dd0ad9a` | redacted | redacted | redacted | 0.77 |
| 0-04 | `c-dcaee2c61d` | redacted | redacted | redacted | 0.71 |
| 0-05 | `c-bc2b7d2667` | redacted | redacted | redacted | 0.05 |
| 0-06 | `c-dccbbd42ff` | redacted | redacted | redacted | 0.00 |
| 0-07 | `c-b46795db78` | redacted | redacted | redacted | 0.75 |
| 0-08 | `c-c907b2083b` | redacted | redacted | redacted | 0.42 |
| 0-09 | `c-cf9d220b17` | redacted | redacted | redacted | 0.70 |
| 0-10 | `c-48ac6a4cf5` | redacted | redacted | redacted | 0.15 |

Cases with some |t| > 1.96: 6 of 10 (null: 41%). Percentiles in the null should look uniform. All 100 candidate t's: mean -0.01, sd 1.00 (null: 0, 1).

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
