# Real-model MS4 evaluation

Executed 126 real-model investigation attempts (412 model calls), costing $0.277741 in recorded usage. The separate live browser demonstration is additional. No statistical threshold or backward-elimination rule changed.

The first 18-run pilot abstained because fully anonymous definitions could not support the required economic hypothesis. Those records remain in the archive. The amended 18-run pilot supplied meaningful fixed definitions. Confirmation then used 24 fresh cases in three arms (72 primary runs), plus 18 repeated runs. All confirmation results are retained.

[Visual summary and decisions](findings.md#what-the-experiments-say) · [Exportable figures](figures/README.md) · [Demo cases](demo-cases.md)

## Primary confirmation results

| Arm | Valid / runs | Cases with a structurally false claim | Genuine variables retained / possible | Counted looks | Model cost | Median seconds |
|---|---:|---:|---:|---:|---:|---:|
| current | 23/24 | 3/24 | 24/32 | 206 | $0.0590 | 10.4 |
| evidence_audit | 24/24 | 3/24 | 26/32 | 216 | $0.0610 | 10.3 |
| no_conditional | 24/24 | 8/24 | 32/32 | 176 | $0.0611 | 10.8 |

Overall totals are descriptive. Six mechanisms reuse each of four independent seed blocks; they are not 24 independent random datasets. Within-cell Wilson intervals and all denominators are in the JSON summary. Even 0/4 has an upper 95% Wilson bound of about 49%; this study cannot establish broad superiority.

## Difficult cases

| Mechanism / correlation | Arm | False-claim cases / 4 | All genuine variables retained / 4 | Later claims passing |
|---|---|---:|---:|---:|
| copy / 0.6 | current | 1 | 4 | 5 |
| copy / 0.99 | current | 2 | 2 | 4 |
| null / 0.0 | current | 0 | n/a | 0 |
| overlap / 0.6 | current | 0 | 4 | 8 |
| overlap / 0.99 | current | 0 | 0 | 4 |
| regime_change / 0.9 | current | 0 | 3 | 0 |
| copy / 0.6 | evidence_audit | 1 | 4 | 5 |
| copy / 0.99 | evidence_audit | 2 | 2 | 4 |
| null / 0.0 | evidence_audit | 0 | n/a | 0 |
| overlap / 0.6 | evidence_audit | 0 | 4 | 8 |
| overlap / 0.99 | evidence_audit | 0 | 0 | 4 |
| regime_change / 0.9 | evidence_audit | 0 | 4 | 0 |
| copy / 0.6 | no_conditional | 4 | 4 | 8 |
| copy / 0.99 | no_conditional | 4 | 4 | 8 |
| null / 0.0 | no_conditional | 0 | n/a | 0 |
| overlap / 0.6 | no_conditional | 0 | 4 | 8 |
| overlap / 0.99 | no_conditional | 0 | 4 | 8 |
| regime_change / 0.9 | no_conditional | 0 | 4 | 0 |

The future-period checks are descriptive marginal replication of frozen claims, using the same sort/direction and research-final hurdle. They are not the production holdout scorer. No later observation reached the model or changed a claim. A copied predictor can replicate marginally without having a separate structural effect.

One current-arm run failed the hypothesis schema twice and stopped before any statistical test. It is retained in all denominators. Its two missing genuine findings explain the entire 24-versus-26 detection difference between current and evidence-audit arms; the audit stage was never reached in that failed run. Across all 23 pairs where both completed, their claim sets were identical. This is not evidence that the new audit wording improved detection.

## Stage attrition and repeatability

| Arm | Stage | Genuine variables at final disposition |
|---|---|---:|
| current | conditional | 6 |
| current | claim | 24 |
| current | failed_run | 2 |
| evidence_audit | conditional | 6 |
| evidence_audit | claim | 26 |
| no_conditional | claim | 32 |

current: 0/6 repeated cases changed claim sets; 0/6 changed counted-test totals. This small repeat sample does not establish deterministic behavior.

evidence_audit: 0/6 repeated cases changed claim sets; 0/6 changed counted-test totals. This small repeat sample does not establish deterministic behavior.

no_conditional: 0/6 repeated cases changed claim sets; 0/6 changed counted-test totals. This small repeat sample does not establish deterministic behavior.

## Decision and limits

Keep the current audit prompt as the application default. This study does not justify claiming that the evidence-focused wording improves detection or false-claim control. Preserve the variant as a reproducible comparison. The substantive shipped changes are MCP execution, stronger failure handling, explicit per-candidate dispositions, and high-overlap attribution warnings in retained findings.

High correlation limits identification: conditional elimination can select the copy or remove one of two genuine contributors. A retained predictive association is not a uniquely identified causal effect. The new R-squared warning makes that limitation visible; it does not magically fix it. The method and seven-stage architecture remain intact.

This is one model on synthetic, strong-effect panels and four confirmation seed blocks. It is not real-market validation, a replacement for the registered MS3 study, or proof of universal harness superiority. No confirmatory set was used for prompt promotion or threshold tuning.

## Reproduction and provenance

[Frozen study plan](live-evaluation-plan.md), [case-level CSV](evidence/live-confirmation-cases.csv), [machine-readable summary](evidence/live-evaluation-summary.json), and [full stage/transcript records](evidence/live-run-records.zip). Source and prompt hashes are recorded per run. Run `scripts/ms4_live_report.py` after extracting the archive under `data/` to regenerate the tables. The synthetic panels are deterministically generated by `scripts/ms4_live_evaluation.py`; the archive excludes credentials and data rows.

All statistical execution used the standard MCP client over HTTP and the production test service with PostgreSQL persistence. The application demo separately verifies the browser, queue, isolated worker, stage views and export. Host-side benchmark orchestration is trusted and should not be described as a separate security sandbox.
