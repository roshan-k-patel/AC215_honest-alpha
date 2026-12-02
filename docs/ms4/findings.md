# MS4 findings and decisions

## The one-minute version

**Honest Alpha now connects the local research workspace to a controlled, auditable model investigation.** The existing seven-stage method is preserved. The MS4 work makes its execution, failure handling and evidence easier to trust and inspect; it does not claim to solve financial prediction or causal identification.

- **Shipped:** containerized local workflow, queued investigations, real MCP execution, model-pinned jobs, failure-safe claim handling, dataset history, and candidate-level explanations including high-overlap warnings.
- **Measured:** 126 real-model attempts across two pilots and confirmation; 902 statistical ledger rows reconciled. Confirmation contains 72 primary runs and 18 repeats. One hypothesis-schema failure is preserved.
- **Learned:** conditional testing reduced structurally false claims in this sample but also discarded genuine signals. High correlation remains difficult. The audit wording variant did not improve completed paired claim sets, so the original prompt remains the default.
- **Verified:** 349 backend tests and three browser/system tests in the recorded validation; a separate real browser investigation completed through the queue and MCP. CI checks the current PR independently.
- **Still separate:** Canvas submission, individual presentation/Q&A, a governed application holdout action, real-market validation and larger research extensions.

**Reading paths:** [three demo cases](demo-cases.md) → [Q&A](qa.md) → [full experiment report](live-evaluation.md). For engineering review, use [design](design.md), [tests](testing.md), and [rubric mapping](rubric.md).

## What already existed, and what this branch adds

The research system already had hypothesis, design, execution, audit, robustness, conditional elimination and claim stages; a separate test service and statistical ledger; a frontend; and registered MS3 comparisons against OpenHands baselines. The current work builds on those assets. It did not invent the whole application or all 349 tests.

The branch includes earlier integration work as well as the latest robustness work. Its cumulative diff against `main` therefore includes inherited demo, deployment, baseline and MS3 documentation files. Those are not all new results from the OpenRouter study. Useful review boundaries are the local integration work through `5e3e8ef`, MCP/failure/evidence changes beginning at `e7577ea`, the retained-finding warning at `e0acc46`, and experiment/presentation artifacts at `5ddee7e` and `49e6ccd`. These are historical commit references, not an instruction to submit an old revision.

| Change | Why it matters | Evidence and boundary |
|---|---|---|
| Local Compose workflow and queued launches | A reviewer can upload/prepare data, launch and inspect a complete investigation | [Startup guide](README.md), [browser tests](../../tests/e2e/workflow.spec.cjs); deterministic mode is explicitly labeled |
| Standard MCP client executes statistical requests and discovers policy | The application uses the interface rather than merely advertising an MCP server | [Client](../../src/harness/harness/mcp_ti.py), [MCP pipeline tests](../../src/harness/tests/test_mcp_pipeline.py); no new statistical method |
| Model pinned in live job receipt | The queued run identifies the requested model before spending | [Worker](../../src/harness/harness/worker.py), [worker tests](../../src/harness/tests/test_worker.py) |
| Fail closed on missing accounting or invalid model output; preserve interruptions | Incomplete work cannot be presented as a successful valid finding or silently replayed | [Failure demo](demo-cases.md#3-a-real-schema-failure); injected failures are tests, not claims of production chaos testing |
| Candidate dispositions and overlap warnings | Reviewers can see where an idea stopped and avoid interpreting rejection as proof of no effect | [Overlap demo](demo-cases.md#2-a-high-overlap-result-with-a-missed-genuine-signal); diagnostics do not change thresholds |
| Ledger-only status and dataset-family history | Bookkeeping entries are not confused with active model investigations; counts persist across sessions | [Run API](../../src/api/api/runs.py), [design](design.md) |
| Frozen experiments with complete records | Conclusions can be checked against all outcomes, including failures and abstentions | [Plan](live-evaluation-plan.md), [CSV](evidence/live-confirmation-cases.csv), [archive](evidence/live-run-records.zip) |

## Feedback, requirements and our decisions

These sources have different authority. Course requirements define deliverables; meeting feedback guides emphasis; our experiments guide implementation choices.

| Source | Request or observation | Response | Status |
|---|---|---|---|
| [Official MS4 specification](https://harvard-iacs.github.io/2026-AC215/milestone4/) | Integrated application, containers, design documentation, testing/coverage, CI and presentation | Local stack, contracts, automated checks, slides and script | Evidence mapped in [rubric.md](rubric.md); presentation/submission are separate human actions |
| [Patrick, November 17](https://notes.wisprflow.ai/shared/OTa4_uNGslkVxpg964jKq9jUlSBOjNdQGLGcgNwgbDw) | Make the custom agentic harness more robust and distinguish it from dependencies | Actual MCP execution, failure handling, interface documentation and custom-versus-dependency explanation | Implemented within the existing architecture |
| Same meeting | Explain evaluation procedure before drawing conclusions; use an appendix for detail | This layered review package, reproducible figures, full reports and Q&A | Documented; no broad superiority claim |
| [November 21 team presentation/discussion](https://notes.wisprflow.ai/shared/DIpKhne5lUpGXp2-NdAxvk_pDVeh5VfbcNxOfu_XBx4) | Team proposed more copy/overlap cases and later-window checks | Synthetic full-model comparison, conditional ablation and frozen-claim future checks | Completed at limited scale; not real-market confirmation |
| Same discussion | Generated tests, more tools, deployment extensions; question about fine-tuning | Explicit future-work boundaries | Not implemented or required to interpret this PR |

November 21 speaker labels are inconsistent. The extension list should not be represented as a list of explicit Patrick requirements. The recorded late-day information in the rubric is historical; check Canvas for the current submission state.

## What the experiments say

![Primary results: false-claim cases 3, 3, 8 out of 24; genuine variables retained 24, 26, 32 out of 32.](figures/primary-tradeoff.png)

The arms are **current audit + conditional**, **evidence-focused audit + conditional**, and **evidence-focused audit without conditional**. The last two isolate the conditional stage under the same audit wording. Comparing current directly with no-conditional changes two settings, even though completed audit-arm outcomes matched here.

A structurally false claim means claiming a variable outside the synthetic data-generating truth. It is not merely a small p-value or a claim that fails later replication. Genuine-variable retention counts planted variables found. The denominators differ: 24 primary cases per arm, containing 32 genuine variables. Failed runs remain in the totals; a failure is not a valid null finding.

**Decision: retain the original audit prompt.** The entire 24-to-26 retention difference comes from one current-arm hypothesis-schema failure, before audit. All 23 completed matched pairs returned the same claim sets. Promoting the variant based on that gap would misattribute the cause.

![Correlation breakdown: conditional testing sometimes retains copies and loses one of two genuine signals at correlation 0.99.](figures/correlation-breakdown.png)

**Decision: preserve conditional testing and expose its limits.** In the evidence-audit comparison, removing conditional testing increased false-claim cases from 3 to 8 and increased genuine-variable retention from 26 to 32. This is a measured tradeoff, not evidence that the current method is optimal. At correlation 0.99, neither conditional arm retained both genuine contributors in any of four overlap cases. An R-squared warning helps interpretation; it does not repair attribution.

**Decision: keep future checks separate from claims.** Later-window evaluation used frozen claims, the same test/direction and the research-final hurdle. Copies can pass marginal replication because they remain correlated with a true source. Regime-change claims did not pass the later checks. These descriptive checks are not the production holdout scorer or a completed governed holdout feature in the application.

## Study accounting and uncertainty

| Phase | Attempts | Purpose and outcome |
|---|---:|---|
| Initial pilot | 18 | Anonymous definitions produced abstention, with no statistical tests; retained as evidence |
| Amended pilot | 18 | Meaningful fixed definitions enabled full investigations; separate from confirmation |
| Primary confirmation | 72 | 24 cases × three arms; four independent seed blocks reused across six cells |
| Confirmation repeats | 18 | Six cases repeated once per arm; all matched claim sets and counted totals in this small sample |
| Total study | 126 | 412 model calls; $0.2777408 recorded usage; 902 ledger rows reconciled |
| Separate browser demonstration | 1 | Four model calls; $0.0031852; 11 repeated statistical calls, zero new looks |

Combined recorded model cost: **$0.280926**. No new paid calls are needed to inspect this review package.

The study used one model (GPT-4.1-mini via OpenRouter), synthetic strong-effect panels, and four independent confirmation seed blocks. The 24 cases are not 24 independent draws. Four cases per cell yield wide uncertainty: even 0/4 has an upper 95% Wilson bound near 49%. Repeated agreement does not prove determinism. The original registered MS3 comparison remains separate, including its inconclusive Opus primary result; do not pool the studies or substitute this targeted ablation for an OpenHands comparison.

## What is ready and what is deferred

The local application, real-model/MCP path, evidence views, design documentation and software checks are ready for review. The [validation receipt](evidence/validation-summary.json) records 349 backend tests, real PostgreSQL integration, three browser tests, and 82.60–95.51% backend coverage. It identifies the revision actually tested; the PR checks validate later commits. Code coverage does not establish statistical validity.

No Canvas submission is asserted here. Review the final PR commit, submit the required immutable SHA, and prepare for individual questions. Keep these extensions in separate branches/PRs: more independent seeds and models; a governed final holdout action; alternative correlated-signal methods; constrained generated tests; and fine-tuning. Each needs a defined question and fresh evaluation data if it changes the method. This branch does not implement those extensions.

## Inspect and reproduce

- [Demo cases](demo-cases.md): three short walkthroughs, immutable saved receipts and offline fallback.
- [Q&A appendix](qa.md): engineering, statistics, contribution and limitation questions.
- [Figure sources and export instructions](figures/README.md): PNG for review, SVG/PDF for presentation, all generated from the committed CSV.
- [Full evaluation](live-evaluation.md): tables, stage attrition, repeatability and provenance.
- [Design](design.md), [testing](testing.md), [rubric](rubric.md), [15-minute script](presentation.md).
