# MS4 Q&A appendix

Use the bold opening sentence for the short answer; follow the links if asked to go deeper. This is preparation for individual understanding, not a substitute for it. [One-minute findings](findings.md) · [demo cases](demo-cases.md) · [full results](live-evaluation.md).

## Contribution and architecture

### What did the team build, and what is off the shelf?

**Our contribution is the controlled research workflow, external statistical accounting, evidence trail and evaluation of those controls.** The seven stages govern what information reaches each model role, constrain test execution, and derive final claims from recorded statistics. The model, LiteLLM, MCP SDK, FastAPI, PostgreSQL and Docker are dependencies. OpenHands is a comparison baseline, not the implementation of our custom seven-stage harness. We did not train or fine-tune model weights. [Design](design.md)

### What changed for MS4 if the frontend and harness already existed?

**The work connects and hardens the existing pieces.** The branch adds the reproducible local queue/workspace path, actual MCP calls, model pinning, explicit failed/interrupted states, candidate dispositions, attribution cautions and real-model evidence. The method's stages and statistical thresholds remain. The 349 tests are the total suite, not 349 newly authored tests. [Changes and rationale](findings.md#what-already-existed-and-what-this-branch-adds)

### Why MCP? Does it improve the statistical test?

**MCP standardizes tool discovery and invocation; it does not make the statistics more valid.** The client discovers `run_test`, `list_datasets`, `get_test_count` and `get_interface_settings`, reads policy, executes tests and checks identity/count responses. PostgreSQL and the test service enforce accounting. REST remains available for compatibility; the MS4 worker defaults to MCP and does not silently fall back when it fails. [MCP client](../../src/harness/harness/mcp_ti.py)

### Can the model inspect the raw dataset or bypass the count?

**The controlled application worker gets metadata and test results, not a raw-data mount or database credentials.** It reaches the test service over the permitted network; the service computes and records results. This is a trusted single-host deployment with enforced application boundaries, not a claim of arbitrary-code sandbox security. Host-side benchmark orchestration is also trusted. The test service mounts prepared data including reserved files and enforces allowed dates; there is no physically separate holdout vault. [Design and trust boundaries](design.md)

## Counting and failure behavior

### What exactly counts as a statistical look?

**For a new accepted test specification, each tested variable adds one look.** The service canonicalizes the specification and hashes it. Within the same family, an identical specification returns the saved result and adds zero looks, while retaining a ledger row. Changes to the test specification, such as dates or conditioning variables, can create new tests. Invalid requests are recorded as rejections rather than successful statistical looks. Calls, rows and counted looks are different quantities. [Service implementation](../../src/test_interface/test_interface/service.py)

### Does a new session reset the count?

**Not for uploaded research data in the same research family.** Its family is based on the return-panel identity and team, so the count persists across sessions and relevant reuploads. Synthetic evaluation families instead use run and case identity to isolate matched benchmark runs. Do not describe isolated evaluation runs as sharing a user's production family. [Service implementation](../../src/test_interface/test_interface/service.py)

### What is the hurdle, and does Bonferroni solve every research bias?

**The service applies a two-sided Bonferroni hurdle using its recorded family count, and claims are checked against the final count.** The model does not choose that threshold. Accounting reduces the scope for unrecorded multiple testing inside the controlled workflow, but it does not by itself establish validity under every adaptive search process, misspecified test, data leak or confounded predictor. Nor does statistical significance establish causality. This PR does not claim a general theorem of error control for arbitrary agent behavior. [Design](design.md), [evaluation limits](live-evaluation.md)

### What happens when a model response or a ledger write fails?

**The system stops rather than creating a valid claim from incomplete evidence.** Model output gets one schema-repair opportunity. The saved failure example exhausted it before any tests. The service withholds a result if logging fails; final accounting problems also prevent a valid claim. Tests exercise those distinct cases. [Failure example](demo-cases.md#3-a-real-schema-failure), [MCP tests](../../src/harness/tests/test_mcp_pipeline.py)

### Why not automatically restart an interrupted investigation?

**Some tests may already have been counted, so replay could silently change the research process.** The worker preserves artifacts and marks interrupted work invalid instead of replaying it. A user can explicitly launch another investigation; family accounting carries prior looks forward. A retry of the same queue request is distinct from a new investigation. [Worker](../../src/harness/harness/worker.py), [queue tests](../../src/api/tests/test_queue.py)

## Scientific interpretation

### Did the harness improve accuracy?

**This study shows a tradeoff, not universal superiority.** Within the evidence-audit arms, conditional testing produced 3/24 structurally false-claim cases versus 8/24 without it, while retaining 26/32 genuine variables versus 32/32. The targeted comparison is small, synthetic and uses one model. Earlier registered OpenHands comparisons are separate; the Opus primary comparison was inconclusive. [Figures](findings.md#what-the-experiments-say), [earlier evaluation](evaluation.md)

### Why is the audit prompt variant not the default?

**It did not improve any completed paired claim set.** All 23 completed current-versus-variant pairs matched. The apparent 24-versus-26 genuine-variable gap comes entirely from one current-arm hypothesis-schema failure before audit. Crediting audit wording for a failure in an earlier stage would be unsupported. [Full report](live-evaluation.md)

### Why can the conditional stage drop a genuine signal?

**Strongly correlated predictors may provide too little separable information for this procedure to retain both.** Backward elimination can retain a copy or lose one of two genuine contributors. At correlation 0.99, both conditional arms retained both genuine predictors in 0/4 overlap cases. Rejection is not proof of zero effect. The new median monthly rank-regression R-squared diagnostic flags high overlap at 0.9; it is not a new rejection rule. [Concrete example](demo-cases.md#2-a-high-overlap-result-with-a-missed-genuine-signal)

### Why can a false structural claim pass later replication?

**A copied predictor can remain associated with returns because it tracks the genuine source.** Marginal replication supports persistence of an association; it does not distinguish which correlated predictor has its own structural effect. Synthetic truth makes that distinction observable in our evaluation. It is generally harder with real market data. [Later-window results](live-evaluation.md)

### Have we implemented final holdout validation in the application?

**No: the workspace reserves later months, but the user-facing workflow does not automatically run the production holdout scorer.** The UI reports “Not run.” The experiment separately checked frozen claims on later synthetic months without returning those observations to the model. It reused the original test/direction and research-final hurdle. This is descriptive marginal replication, not a governed final application validation workflow. [Scope](README.md#scope-and-limitations)

### Were there 126 independent successful experiments?

**No. There were 126 attempts, with pilots, repeats, abstentions and a failure reported separately.** Eighteen anonymous-definition pilot runs abstained, eighteen amended pilots ran, then 72 primary confirmation attempts and eighteen repeats followed. The 24 primary cases per arm reuse four independent seed blocks across six conditions. The single failure remains in denominators. None of this should be presented as 126 independent successful full-stage runs. [Accounting table](findings.md#study-accounting-and-uncertainty)

### How confident are the conclusions? Did repeats prove reproducibility?

**The evidence is useful but narrow.** Within each cell there are four seeds; even zero observed failures out of four permits an upper 95% Wilson bound near 49%. All eighteen repeat pairs matched claims and counted totals, but that does not establish deterministic model behavior. We preserved prompts, code identifiers, receipts, stages and transcripts so readers can audit the observed outputs. Re-executing model calls may produce different outputs. [Study summary](evidence/live-evaluation-summary.json)

### Did the model see the answers? Was confirmation used for tuning?

**The model received meaningful candidate definitions and research results, not the synthetic truth or future-period outcomes.** The initial pilot's anonymous labels caused abstention, so definitions were amended before confirmation. Confirmation used fresh seeds; the variant was not promoted and thresholds were not tuned on those outcomes. Future method changes motivated by these results require fresh evaluation cases. [Frozen plan](live-evaluation-plan.md)

## Verification, demo and next steps

### What do the tests and real browser run prove?

**They support software integration and recorded failure behavior, not broad scientific validity.** Recorded validation has 349 backend tests with real PostgreSQL integration, three browser/system tests and 82.60–95.51% backend coverage. The separate real-model browser run verifies the queue, model, MCP and evidence path. It is one example, not an accuracy estimate. Fault-injection tests are not full infrastructure chaos tests. [Validation receipt](evidence/validation-summary.json), [testing](testing.md)

### Does the default demo use a real model?

**The default uses fixed, labeled model responses and real preparation, computation and persistence.** It works without credentials or paid calls. The live overlay uses the configured provider; saved live receipts document actual OpenRouter calls. Label each mode and distinguish viewing a historical record from executing a new investigation. [Demo guide](demo-cases.md)

### What did the real runs cost?

**Recorded study usage was $0.2777408, plus $0.0031852 for the separate browser run: $0.280926 total.** These are recorded usage costs, not a promise about future provider pricing. No key is included in the evidence. [Study accounting](findings.md#study-accounting-and-uncertainty)

### What is the next extension, and why is it separate?

**First expand evaluation of the fixed baseline; then consider a governed application holdout workflow.** Alternative overlap handling, constrained generated tests and fine-tuning each ask a different research or engineering question. Keeping separate branches and fresh evaluation data preserves an interpretable baseline. They are not implemented in this PR. Patrick's explicit MS4 emphasis was robustness, contribution and clear evaluation; not every idea in the meeting was a required extension. [Feedback mapping](findings.md#feedback-requirements-and-our-decisions)

### Are we finished with the course milestone?

**The implementation and review artifacts are prepared; submitting and presenting remain separate actions.** Use the final reviewed commit SHA for Canvas, verify assignment status there, and be ready to explain the system individually. Neither a green CI run nor this document guarantees full credit. [Rubric mapping](rubric.md)
