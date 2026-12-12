# MS4 development record: product, research system, deployment and presentation

**Prepared:** December 9, 2026. Dates and times use America/New_York unless stated otherwise.

**Repository:** [AC215_honest-alpha](https://github.com/roshan-k-patel/AC215_honest-alpha). **Branch:** `milestone4`. **Review snapshot:** `adc652e65f3834bc11528d74d6ffcac12146fa6e`.

This document records the MS4 development work backward from December 9 through the initial December 1 application delivery. It brings together changes made across the development sessions, regardless of which coding assistant helped execute them. It covers the maintained product, historical experiments, tests, deployment, presentation, and the work that follows from them.

The Git history attributes the commits in this reviewed MS4 range to Saul Richardson's configured Git identity. That establishes the recorded author, not which assistant produced an edit or exclusive authorship of the underlying project. Earlier work by collaborators supplied the generator, scorer, research pipeline, statistical service, MCP server, benchmark suites and MS3 studies. This record describes the MS4 integration and extensions without reassigning those foundations.

## 1. Where the project stands at this snapshot

| Area | Result and evidence |
|---|---|
| Product | A browser application for preparing data, running a controlled investigation, inspecting candidates and evidence, and evaluating a frozen finding on reserved months |
| UI | Separate landing page, research library, preparation flow and candidate-centered report; original AI-generated and Blender artwork |
| Backend | FastAPI, asynchronous controlled worker, MCP statistical service, durable counting and PostgreSQL-backed holdout receipts |
| Deployment | GKE application behind a Cloud Run HTTPS gateway, with persistent storage and shared operator access for writes |
| CI | Container builds, lint, backend coverage, PostgreSQL integration and browser acceptance tests in Compose and Kubernetes |
| Evaluation | Historical real-model experiments, a reproducible compact extract for the presentation, explicit false-claim/detection trade-offs and an expanded benchmark design |
| Presentation | A 20-slide PowerPoint and PDF: 18 main slides and two backups, screenshot walkthrough, architecture, testing, research results and next study |
| Presenter support | Every slide has 3–5 outline bullets, a verbatim transcript and sources; matching Markdown script and Q&A material |

### Published links

- [Live HTTPS application](https://honest-alpha-api-545275608783.us-central1.run.app/#home)
- [Research library](https://honest-alpha-api-545275608783.us-central1.run.app/#overview)
- [Upload and preparation](https://honest-alpha-api-545275608783.us-central1.run.app/#new)
- [Latest presentation PDF](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/Honest-Alpha-MS4-The-Evidence-Story.pdf)
- [Latest PowerPoint](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/Honest-Alpha-MS4-The-Evidence-Story.pptx)
- [Presenter script](evidence-story/Presenter-Script.md)
- [Design and API contracts](design.md), [testing guide](testing.md), [evaluation interpretation](evaluation.md), [team access instructions](team-preview.md)

### GitHub publication versus live deployment

A read-only check during this review returned HTTP 200 from `/ready`, `/health` and `/capabilities`. Readiness was true, PostgreSQL was healthy, and `/health` reported application revision `bd47c8fc96045750b713238ae5c8c73bfbc8ef3c`, the December 9 UI redesign. Capabilities identified the controlled deterministic demo, with run launch enabled and write authorization required.

The later presentation and documentation changes are published on `milestone4`. They do not change the running application image. The HTTPS gateway has its own deployment configuration, so the API's reported application revision does not identify the gateway image.

The deployed demo uses fixed model replies with real preparation, statistical computation, MCP calls, persistence and holdout evaluation. Historical real-model experiments are a separate source of evidence. No new investigation or holdout evaluation was launched during this review.

## 2. December 9: presentation, access and product redesign

### 2.1 Presentation reconstruction and refinement

The new **Evidence Story** deck was introduced in `397e49b`, preserving the earlier MS4 deck. It changed the narrative from a feature inventory into an explanation of a researcher's problem: a winning finding is hard to judge without the search that preceded it.

The final sequence at this snapshot is:

1. Introduce the product and the hidden cost of repeated testing.
2. Show the evidence report and explain how the UI evolved around a reviewer's decision.
3. Walk through preparation, counted tests, candidate decisions and one-time validation using screenshots of the deployed application.
4. Show the automated browser acceptance checks that repeat the workflow.
5. Explain model judgment versus enforced software rules, request flow and GCP deployment.
6. Explain tests, coverage and the distinction between software correctness and research quality.
7. Define the expanded benchmark, show the W&B study and the focused newer-model comparison, explain failures and set out the next experiment.
8. Connect MS3 feedback to the resulting work and ask about the MS5 validation gate.
9. Keep UI evolution and API/code ownership detail as two backup slides.

Specific improvements made through the presentation commits:

- Added current GKE and Cloud Run architecture, including private routing, workload responsibilities and persistent storage.
- Made the reasons for an agent, a custom harness and cloud deployment explicit.
- Included software acceptance evidence alongside the product walkthrough.
- Replaced the live browser demo with a screenshot walkthrough to keep the meeting inside the slides. The screenshots cover a prepared dataset, ledger, candidate evidence and saved holdout receipt; they should be understood as a walkthrough of saved evidence rather than a newly executed investigation.
- Included a successful Actions run with both validation and Kubernetes jobs.
- Added direct W&B evidence and the connection between feedback, implemented product behavior and subsequent evaluation.
- Corrected chronology: earlier development selected the design; the larger W&B settings screen came after the freeze.
- Corrected the spoken interpretation of a 33.5-percentage-point improvement, avoiding the misleading phrase “a third more.”
- Explained the conditional re-test before presenting its result, including both fewer false claims and lost genuine predictors.
- Explained where six lost genuine predictors occurred: four in genuine-overlap cases and two in copy cases.
- Distinguished the counts in the two charts: cases containing false claims versus individual genuine predictors retained.
- Retained native editable charts and embedded workbooks while applying text and note changes.
- Added and then refined the full tier table. Slide 13 now presents the **expanded benchmark design** across tiers 0–8. Slide 17 describes what to test next without repeating tier definitions.
- Changed “Appendix” to “Backup” and brought the brief UI evolution explanation into the main product notes.
- Reworked every slide's native notes into **What to cover**, **Verbatim transcript**, and **Sources**. Expanded the main talk track from roughly 1,780 to roughly 2,030 words before the latest targeted edits.
- Preserved a 14–15-minute delivery target. The timestamps are rehearsal targets, not a measured recording of delivery.

The deck and Markdown script were kept synchronized. PowerPoint package/layout checks and visual PDF inspection were performed during these revisions. Recent edits preserved unrelated slide content and concurrent changes, including the screenshot-walkthrough commit `f73aa7e`.

**Maintenance detail:** `evidence-story/build-deck.mjs` is an earlier authoring source and does not reproduce the latest delivered deck exactly. Later changes were made directly to the PowerPoint. The delivered PPTX and matching script are the current presentation artifacts. Some ancillary README phrasing still uses earlier slide/appendix terminology; use the delivered deck and current script for the meeting.

### 2.2 Normal HTTPS access without a tunnel

Commits `1cafed7` and `40c1edf` introduced and documented the HTTPS gateway. Earlier in the sequence, `128125f` documented public access and operator restrictions.

The path is:

```text
Browser
  -> Cloud Run HTTPS endpoint / Nginx gateway
  -> Direct VPC egress
  -> internal GKE load balancer
  -> API/UI, worker, statistical service and PostgreSQL
```

The gateway reuses the existing Cloud Run service and runtime identity. It forwards the browser's authorization header but holds no operator token, provider key or application database credentials. Uploads and research remain application operations in GKE.

The deployment documentation records:

- Public reads and shared operator-authorized writes.
- HTTPS access for uploading data, starting investigations and evaluating holdout without teammate CLI setup.
- A 32 MiB gateway upload limit and 300-second proxy timeout.
- Asynchronous research, so execution does not depend on one long browser request.
- Zero minimum and two maximum gateway instances, with a possible cold start.
- Retention of old Cloud Run revisions and storage for rollback.
- Retirement of the prior public HTTP load balancer after HTTPS verification.
- An optional operator tunnel for diagnostics, rather than normal team use.

Source: [gateway implementation and rollback guide](../../deploy/https-gateway/README.md), [team preview guide](team-preview.md).

### 2.3 Product redesign around arrival, work and review

Commit `bd47c8f` substantially reorganized the experience. The implementation changed HTML, CSS, application JavaScript, visual assets and browser tests, rather than only changing colors.

**Landing page:** a public introduction to the product, a concise value proposition, a start action, the preparation/research/validation sequence, and a link to a saved report when available.

**Research library:** a place to resume investigations and search/filter prior work. Completion of an investigation and validation of its findings remain separate states.

**Preparation:** upload the data and optional context, inspect predictors and chronological research/gap/holdout boundaries, then launch. Existing validation and error handling stay part of the flow.

**Report:** put the selected candidate, measured evidence and decision together in the first desktop viewport. Show the candidate name and rationale, research and holdout statistics on a signed zero-centered scale, validation state and family accounting. Candidate selection changes the evidence shown. Evidence trail, activity and provenance are secondary report modes.

**Research tools:** move ledger, record search, benchmarks and experiments into a disclosure menu while retaining earlier direct routes.

**Interpretation:** distinguish unavailable, unperformed, failed and inconclusive validation. Do not present a t statistic as a return or probability. Preserve the explicit freeze confirmation and durable closure behavior.

**Visual work:** reviewed Hebbia, Harvey and Legora as design references. Created original artwork rather than copying their assets: an AI-generated architectural observatory image and a Blender/Cycles image of layered evidence. The Blender scene is reproducible from [render_evidence.py](../design/render_evidence.py). Artwork is local WebP, with no runtime image service or remote font dependency. Typography, mineral-blue/slate colors and restrained brass details tie the landing experience to the evidence view.

The redesign documentation explicitly records that it did not change research accounting, authentication or backend contracts. Commit `653d274` subsequently made networked browser checks wait for artwork to finish loading.

Sources: [UI redesign record](ui-redesign.md), [workspace.js](../../src/api/api/static/workspace.js), [workspace.css](../../src/api/api/static/workspace.css), [workspace.html](../../src/api/api/static/workspace.html).

## 3. December 8 evening: original deck and GKE explanation

The December 8 work produced the original MS4 PowerPoint (`8455835`), the GCP walkthrough and timed rehearsal script (`530e92e`), a record of verified GKE deployment (`f65ab20`), and clearer architecture/design explanations (`c101f53`).

This established the presentation's infrastructure story: what runs in GKE, how data and requests move, why shared durable evidence matters, and how the application meets MS4 design/testing expectations. The later Evidence Story deck supersedes it for the meeting but leaves [the original deck](Honest-Alpha-MS4.pptx) and [its script](MS4-Presenter-Script.md) available.

Commit timestamps record when work was committed. They do not prove the exact start time of an overnight work session or the precise time of a manual cloud operation.

## 4. December 3: evidence integrity and honest result interpretation

### 4.1 Verify statistical receipts before publishing findings

Commit `895c4d1` added receipt validation to the controlled harness. The model cannot supply an arbitrary statistic or substitute unrelated test evidence and have it accepted as a computed result.

The checks bind evidence to the expected dataset, family, canonical test, variables and controls. They verify finite signed statistics and consistent counts, hurdles and repeat semantics. Invalid or incomplete evidence stops publication. The failure path does not silently replay a test that may already have committed a counted look.

The work also checked the configured service policy for two-sided direction selection and kept schema identity in recorded provenance.

Files: [receipts.py](../../src/harness/harness/receipts.py), [pipeline.py](../../src/harness/harness/pipeline.py), [receipt-integrity tests](../../src/harness/tests/test_receipt_integrity.py).

### 4.2 Separate survival from a passed conditional test

Commit `6441dd6` clarified a subtle interpretation problem. The existing elimination procedure can retain the last remaining candidate even when its own conditional check did not pass. A retained finding therefore must not automatically be described as having passed every conditional check.

The application and evidence records now separate the last conditional statistic, controls, threshold and explicit not-tested state from final retention. This explains the selection behavior without changing its thresholds.

Commit `ec6cdae` added tests for holdout rejection and correlated-copy interpretation. Marginal replication on reserved data does not establish that a candidate contributes independently of a correlated predictor. The product explains this distinction instead of treating every holdout pass as independent discovery.

Sources: [evaluation interpretation](evaluation.md), [conditional-interpretation tests](../../src/harness/tests/test_conditional_interpretation.py), [holdout-interpretation tests](../../src/api/tests/test_holdout_interpretation.py).

### 4.3 Carry validation into the research library

Commit `3273b07` made saved validation visible in investigation lists. Users can distinguish an agent-proposed finding from one that passed reserved-data validation without opening every detail page.

The API reads authoritative saved receipts in a batch. It distinguishes failed, inconclusive, unavailable and frozen-for-another-run states. It does not reopen holdout or silently replace a database failure with a misleading local result.

Files: [runs.py](../../src/api/api/runs.py), [holdout-summary tests](../../src/api/tests/test_holdout_summaries.py), [holdout policy](../holdout.md).

## 5. December 2: persistent holdout, deployment and release checks

### 5.1 One-shot frozen holdout evaluation

Commits `106eb56`, `e3ae0ea` and `fe8a69a` added and integrated the reserved-data workflow. The user freezes a completed, nonempty finding before opening reserved months. The API preserves the original research claim and records validation separately in the UI and export.

Key behavior:

- GET returns eligibility or the saved receipt; POST freezes and evaluates once.
- Duplicate requests retrieve the same receipt.
- A failed reservation cannot read reserved data.
- Failure after reservation consumes access and withholds partial results rather than retrying automatically.
- PostgreSQL commits an append-only reservation before the evaluator reads reserved rows.
- Completion or failure is another append-only record, with no overwrite of the reservation.
- Snapshot provenance includes claim and data fingerprints, intervals, policy and research count.
- Data changes, duplicate rows or conflicting provenance fail the integrity checks.
- A shared family lock coordinates statistical computation with reservation.
- Opening holdout closes REST/MCP research calls, repeats and new queue launches in that family.
- The harness checks closure again before publishing a final claim.
- Historical evidence remains readable; unrelated families remain usable.

The policy evaluates frozen marginal associations with a stated one-sided correction and distinguishes inconclusive results. This is the user-data holdout policy, separate from synthetic scoring that has access to planted truth.

Commit `3a4f2d3` added additive database upgrades to local startup. Existing receipts and volumes survive migration. Legacy file receipts migrate idempotently into the authoritative database record.

Sources: [holdout policy](../holdout.md), [holdout evaluator](../../src/api/api/holdout.py), [ledger adapter](../../src/api/api/holdout_ledger.py), [SQL migration](../../db/04-holdout-results.sql).

### 5.2 Harden the shared application

Commit `5165278` added shared-preparation locking, operator access enforcement and controlled worker shutdown. It covered concurrent preparation, request publication, write access and worker termination rather than relying on one-process assumptions.

The operator code remains in browser memory and is never part of a shareable URL. Graceful worker shutdown finishes bounded work and stops accepting new jobs. Forced interruption preserves evidence and marks uncertain execution for inspection rather than automatically repeating statistics.

Sources: [deployment tests](../../src/api/tests/test_deployment.py), [worker](../../src/harness/harness/worker.py), [worker tests](../../src/harness/tests/test_worker.py).

### 5.3 Kubernetes deployment, scaling and isolation

Commit `713ce0c` introduced the maintained Kubernetes deployment. It includes image build scripts, resource rendering, secret creation, migration/deployment scripts, diagnostic forwarding, configuration tests, and scaling/isolation verification.

The supported topology runs the API/UI, worker, statistical service and PostgreSQL with persistent storage. One dedicated storage node carries prepared data, run artifacts and database volumes. The API supports one-to-two replica checks on that node; the worker remains a singleton.

The checks exercise duplicate publication, saved evidence consistency and family closure across API replicas. Network isolation checks require allowed service paths to succeed and forbidden worker paths to fail. Commit `38872c0` made the replica checks account for append-only refusal receipts correctly: refused operations can add audit rows without adding counted research looks.

The presentation records a one-node GKE deployment and API scaling from one to two and back with a consistent holdout receipt and eleven counted looks. This should not be confused with completed multi-node research execution. Extending placement requires compatible storage, queue coordination and repeated consistency tests.

Source: [Kubernetes deployment guide](../../deploy/kubernetes/README.md).

### 5.4 CI and release gates

Commit `6c307c5` expanded validation and release gates:

- Build and start the full Compose application.
- JavaScript syntax and fatal Python lint checks.
- Unit tests and real PostgreSQL integration.
- At least 70% line coverage for each deployed package, plus an aggregate gate including reference adapters.
- Browser acceptance tests.
- A separate kind/Kubernetes job with persistent storage, browser workflow, scaling and isolation checks.
- Retained JUnit, coverage, browser and container diagnostics.
- A main-branch deployment job after both validation jobs, using configured Google identity federation and commit-tagged images.

The deploy job targets `main`, not every `milestone4` documentation push. A workflow definition is separate from evidence of a successful automatic GKE release.

Sources: [workflow](../../.github/workflows/ms4.yml), [check script](../../scripts/check_ms4.sh), [coverage gate](../../scripts/coverage_gate.py).

### 5.5 Documentation consolidation

Commit `51c0894` reorganized the repository around the maintained application: current setup, design, evaluation, testing and holdout policy. It moved retained wireframes and screenshots into current image locations and removed older presentation assets, task-planning pages and some historical evaluation artifacts from the branch tip.

Those deletions did not erase the Git history. Historical evidence is linked to the commit where it existed below. The December 9 presentation added a compact, reproducible experiment extract back into the maintained documentation.

## 6. December 1 and early December 2: MS4 application and real-model evaluation

### 6.1 Complete the local controlled workflow

Commit `0692ccf` connected the existing research components into a usable local application. It added:

- A metadata-only asynchronous job queue and a controlled worker.
- Stable run identifiers and repeat-safe launch requests.
- Saved stages, transcripts, results and completion/failure state.
- Reconciliation of user-facing investigations with statistical-service identifiers.
- Docker Compose packaging and a one-command local startup.
- A live-model overlay alongside credential-free deterministic mode.
- Initial browser system tests, backend/worker tests and GitHub Actions validation.
- Design, API, testing, evaluation and presentation documentation.

Subsequent fixes pinned the CI runner for Playwright (`a6841a6`) and resolved dataset history against the current research family (`5e3e8ef`).

### 6.2 Connect the controlled harness over MCP

Commit `e7577ea` connected the controlled worker to the existing MCP statistical service using Streamable HTTP. The worker discovers the tools and settings, verifies identity/counting policy and executes through the protocol without silent REST fallback or automatic replay.

The same work strengthened model/provider failure handling, pinned job model configuration, and exposed per-candidate decisions and stage evidence. Blinded candidate definitions were improved after an abstention pilot (`b95481b`). Attribution warnings and retained-finding interpretation were refined in `e0acc46`.

This was an integration of the existing MCP server into the controlled application workflow; it was not the original creation of the project's MCP server.

### 6.3 Run and record real-model experiments

Commits `5ddee7e`, `49e6ccd` and `a65d24d` recorded real-model experiments, browser evidence, machine-readable validation, figures, demo cases and Q&A.

The historical validation snapshot records **126 study attempts, 412 model calls, approximately $0.278 in model cost, 90 confirmation-phase runs and 902 ledger rows**, with ledger counts reconciled. It separately records a real-model browser run with eleven test rows. These are historical study-level totals, not the denominator of the later 24-case-per-arm slide comparison.

Source: [historical validation summary at 49e6ccd](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/49e6ccd/docs/ms4/evidence/validation-summary.json). The historical study scripts and raw archive were subsequently removed from the branch tip during documentation consolidation; retrieve them from history when reproducing that exact study.

The current presentation's compact records compare the evidence-audit and no-conditional arms with the same model and case set:

| Measure | Check off | Check on |
|---|---:|---:|
| Valid primary runs | 24/24 | 24/24 |
| Cases with a false claim | 8/24 | 3/24 |
| Genuine predictors retained | 32/32 | 26/32 |

The newer study used GPT-4.1-mini through OpenRouter. The primary cases share four seed blocks; the overall comparison is descriptive. Separate repeats are not new datasets. The third, current-audit arm had one invalid primary run, so it does not isolate audit wording cleanly.

In the check-on comparison, copy cases still had three false-claim cases out of eight; genuine overlapping predictors retained were twelve of sixteen; eight research-period predictors in changing-relationship cases had zero later passes. That later replay and the production user-data holdout are different evaluation procedures.

Sources: [compact records](evidence-story/experiment-records.json), [summary](evidence-story/experiment-summary.json), [analysis](evidence-story/analyze_results.py), [historical study summary](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/5ddee7e/docs/ms4/evidence/live-evaluation-summary.json).

## 7. Test coverage and what was actually verified

| Layer | Coverage added or strengthened during MS4 | Main evidence |
|---|---|---|
| Queue and worker | Duplicate launches, metadata-only jobs, timeout/failure state, restart recovery and shutdown | `test_queue.py`, `test_worker.py` |
| MCP | Tool discovery, identity/settings checks, real protocol execution and failure handling | `test_mcp_pipeline.py`, test-service MCP tests |
| Receipt integrity | Binding computed evidence to expected tests and stopping publication on invalid receipts | `test_receipt_integrity.py` |
| Holdout unit/API | Freeze, correction, eligibility, conflicting snapshots, retries and explicit failure states | `test_holdout.py` |
| Real PostgreSQL | Concurrent reservations, two API roots, append-only permissions, outages, migration and bypass attempts | `test_holdout_postgres.py` |
| Interpretation | Retention versus conditional pass, overlap limitations and holdout rejection | Conditional/holdout interpretation tests |
| Library summaries | Saved validation distinct from research completion, consistent authoritative receipt reads | `test_holdout_summaries.py` |
| Browser | Upload, preparation, MCP research, candidate evidence, export/ledger equality, holdout and restart | `tests/e2e/workflow.spec.cjs` |
| UI redesign | Library filters, narrow screens, keyboard candidate/tab interaction, inconclusive status, landing/report navigation, image loading and evidence placement | Expanded browser suite |
| Deployment | Rendered manifests, secret/configuration rules, replica consistency and negative network controls | `deploy/kubernetes/tests`, verification scripts |

The historical December 1 snapshot recorded **349 backend tests and three browser tests**. Later additions expanded the suite; those historical counts are not the current test total. The deck's **86.22% coverage** is a preserved submitted-build baseline, not a fresh calculation for every presentation commit. The current code enforces its configured coverage gates in CI.

A separate targeted presentation-preparation check recorded **44 receipt-integrity tests passing**. During this review, GitHub confirmed [Actions run 48330943163](https://github.com/roshan-k-patel/AC215_honest-alpha/actions/runs/48330943163) succeeded at `f6864c2`: both `validate` and `kubernetes` passed; `deploy` was skipped. The new `adc652e` run was still in progress when checked. This document does not claim the newest run has finished.

No new paid model calls or full application tests were launched to write this record. The review used repository/history inspection, GitHub run metadata and read-only live health/capability checks.

## 8. Carry-forward work and decisions

### Research evaluation

The presentation describes an expanded benchmark design through tier 8. The repository's suite definitions provide tiers 0–4 and the exploratory genuine-overlap tiers 5–6. The design extends those scenarios to temporal instability and larger search families. The next study should preserve the distinction between the scenario design, generated cases and measured results.

Use the existing results to guide the work:

- Compare re-test policies that reject borrowed signal while preserving genuine overlap.
- Evaluate false claims and genuine-signal retention together.
- Version the expanded generator/suite and independently validate its cases.
- Resolve the documented twin-suite sanity-label issue before a new confirmation.
- Tune on development seed blocks, freeze design and analysis, and confirm on untouched blocks.
- Include a strong instructed-agent baseline as well as the current harness/counting comparisons.
- Pin model, prompts, schema, code, generator identity and cost limits.
- Track invalid runs and resource use separately from statistical performance.

The detailed working plan is [Next-Sweep.md](evidence-story/Next-Sweep.md). Earlier W&B/MS3 studies inform this plan but are not newly executed MS4 experiments.

### Infrastructure and release

Move beyond one-node storage deliberately: choose shared storage/queue coordination compatible with placement, introduce explicit scheduling, and repeat consistency, closure, restart and isolation checks across nodes. Verify the automatic cloud release path with its required identity and configuration. The current manually deployed healthy app and a passing Kubernetes CI job are different evidence from a successful deploy-on-merge release.

### Product and research mode

Keep the candidate/evidence/decision organization. Preserve visible failed and inconclusive states, validation history and the distinction between research results and reserved-data checks. The real-provider overlay exists for live-model operation; the public deployment currently advertises deterministic mode. A decision to change that mode should include an explicit evaluation and runtime configuration change.

### Presentation and team preparation

Use the current PPTX and Markdown script, rehearse at the intended pace, and let every teammate explain the architecture, tests and experiment trade-off. Keep the wireframe and endpoint slides as backups. The question for Patrick is how a hosted-model project should implement the MS5 retraining/validation gate: a versioned benchmark with preset thresholds on model/prompt changes is the proposed discussion point.

## 9. Attribution and historical boundary

The reviewed range begins after `d76dad8`, the November 21 baseline preceding the first December MS4 application commit. The project already had substantial research and service infrastructure at that boundary. Earlier Roshan-authored work includes the MCP server and guarded endpoint, standard ZIP upload, live-console documentation and MS3 study/presentation work. This record does not claim those components originated during the December MS4 integration.

A single configured Git author across the reviewed range cannot identify which assistant wrote individual lines, reconstruct every local action, or establish sole contribution. The commit-linked record below is the evidence for what was changed and published. Cloud operations and local tests require their own recorded observations, which are identified separately above.

## 10. Complete reverse-chronological commit ledger

The following ledger includes every commit reachable in the reviewed range, including presentation-only changes and intermediate fixes. It records author dates in Eastern Time. Links point to immutable commits.

| Date/time ET | Commit | Change |
|---|---|---|
| 2026-12-09 10:42 | [`adc652e`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/adc652e65f3834bc11528d74d6ffcac12146fa6e) | Frame tier coverage as expanded benchmark design |
| 2026-12-09 10:38 | [`c177daf`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/c177dafc0ba3bc2af8dd378cb43c2fcfa924b5b6) | Focus next-study slide on actions and keep tier definitions on slide 13 |
| 2026-12-09 10:35 | [`69bbdc4`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/69bbdc4f90e0e3fed4500c9dc0e855503c33d604) | Clarify existing and planned benchmark tiers in presenter notes |
| 2026-12-09 10:25 | [`9cc2ed0`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/9cc2ed0a36d3ce6ba9938268a225b0b788275c5e) | Expand MS4 talk track and label Q&A slides as backup |
| 2026-12-09 10:21 | [`4da9731`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/4da97315e86f1dcd394ee148349c07807d8d2480) | Structure every slide note as concise outline and verbatim transcript |
| 2026-12-09 10:16 | [`3d650e1`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/3d650e1addaca78bccc46a44b068961dcdd46777) | Explain the purpose and trade-offs behind MS4 architecture and experiments |
| 2026-12-09 10:14 | [`f73aa7e`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/f73aa7e2dcf1762c46abca19a523056cf1ef97f8) | Replace the live demo with a screenshot walkthrough in the Evidence Story deck |
| 2026-12-09 10:06 | [`27a6914`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/27a6914e262a7f7b924ffcc5b8dd1f9c1671fa49) | Add verbatim talk track to the Evidence Story speaker notes |
| 2026-12-09 10:00 | [`f6864c2`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/f6864c26230949f2fd2548e539b8558c6087bfef) | Correct W&B chronology and clarify MS4 demo evidence |
| 2026-12-09 09:48 | [`880f082`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/880f08203bbe613a884232f187f713b57185c787) | Label new MS4 work and the MS3 study in the Evidence Story deck |
| 2026-12-09 09:39 | [`8487f17`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/8487f175488d04c13abc3da2c3cbf5e871180ee5) | Show every benchmark tier on the Evidence Story tier slide |
| 2026-12-09 09:36 | [`e8e6821`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/e8e6821b7921cb205a2b6ebfc7cfef9583c63938) | Add W&B settings study and since-MS3 close to the Evidence Story deck |
| 2026-12-09 09:33 | [`76b3356`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/76b335602e0c676523d22fd4f3526d22d4b7952f) | Present the Evidence Story deck without qualifiers |
| 2026-12-09 09:29 | [`f8c9916`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/f8c99168af43a8ba655fa5edd2ad7e268de12d34) | Add PDF export of the Evidence Story deck |
| 2026-12-09 09:22 | [`c9d162f`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/c9d162f0dc36465183532eddc39afb5219a5ed09) | Polish Evidence Story deck for the MS4 meeting |
| 2026-12-09 08:50 | [`397e49b`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/397e49b3594ba84c35edc91fda4c4551657dba99) | Add a new evidence-led MS4 presentation and reproducible evaluation narrative |
| 2026-12-09 08:29 | [`40c1edf`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/40c1edf81447d25db88c1a42b581699216a37e30) | Reuse existing Cloud Run identity and document verified HTTPS access |
| 2026-12-09 08:26 | [`1cafed7`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/1cafed7ad10342911d8baf0dd772d27407379f24) | Add Cloud Run HTTPS gateway with private routing to GKE |
| 2026-12-09 08:20 | [`653d274`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/653d274446d47bdbecd33d987d8af2b71c618d99) | Wait for landing artwork to load in networked browser checks |
| 2026-12-09 08:20 | [`128125f`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/128125f8f6c93448ba8161d3afeb8363e36b4a65) | Document public GKE demo link and secure operator access |
| 2026-12-09 08:11 | [`bd47c8f`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/bd47c8fc96045750b713238ae5c8c73bfbc8ef3c) | Redesign research experience around candidates, evidence and validation |
| 2026-12-08 20:43 | [`c101f53`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/c101f53f60ca5a6f06493d133e0ca2b5d9fdea12) | docs(ms4): show current GKE deployment and explain design choices |
| 2026-12-08 20:33 | [`f65ab20`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/f65ab207de41efc0ff9909efeeade043c8203a1c) | Record verified GKE deployment in MS4 presentation |
| 2026-12-08 18:44 | [`530e92e`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/530e92edaa98c9c9201eaf8e27204bc5ce4e2de6) | Add GCP walkthrough and timed MS4 rehearsal script |
| 2026-12-08 18:05 | [`8455835`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/8455835bf7705c738eac342d0258548d3442df6e) | Add Honest Alpha MS4 presentation deck |
| 2026-12-03 19:17 | [`3273b07`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/3273b0748f92e9983646783af8669591bfaf1aad) | Show saved holdout validation in investigation lists |
| 2026-12-03 16:03 | [`ec6cdae`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/ec6cdaec5c36dc5c32c916a7f048fd5b7139c848) | Test holdout rejection and correlated-copy interpretation limits |
| 2026-12-03 16:01 | [`6441dd6`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/6441dd60a6089999b8faace484a39f9cb54e6d47) | Distinguish retained findings from passed conditional checks |
| 2026-12-03 16:00 | [`895c4d1`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/895c4d11549fcc1acdfbdd8cc3a321b220069f62) | Verify statistical receipts before accepting research evidence |
| 2026-12-02 23:38 | [`38872c0`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/38872c07a5ff5dbbcdd694867334786733e6f7ba) | Verify append-only refusal receipts during replica checks |
| 2026-12-02 23:37 | [`6c307c5`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/6c307c56c5684fa0298f490676c07aefdcb3cf13) | Gate releases on backend coverage and Kubernetes system tests |
| 2026-12-02 23:37 | [`713ce0c`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/713ce0cf2ed09251102aa692700e0a56d61d492b) | Add persistent Kubernetes deployment with scaling and isolation checks |
| 2026-12-02 23:31 | [`5165278`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/516527862fda00f547c754fa3237aff411070fd7) | Harden shared preparation, operator access and worker shutdown |
| 2026-12-02 21:36 | [`51c0894`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/51c0894e20eca0ec6dceb3fb348cd8f6975794fe) | Focus repository documentation on the maintained application |
| 2026-12-02 21:32 | [`3a4f2d3`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/3a4f2d3d0858b9374095b8055726c3a8dbd173be) | Apply additive database upgrades before local startup |
| 2026-12-02 21:31 | [`fe8a69a`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/fe8a69a14e2974906979c0dfec2116e464607af5) | Integrate one-shot reserved-data validation |
| 2026-12-02 20:04 | [`e3ae0ea`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/e3ae0eab2fc2fb7e781effcec7dc173d8d7e9187) | Enforce one-shot holdout access in the shared statistical ledger |
| 2026-12-02 19:35 | [`106eb56`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/106eb56e4f92d4e0fac324cf8e94f9d1caaddcef) | Add one-shot frozen holdout validation to the local research workflow |
| 2026-12-02 19:20 | [`d3c715e`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/d3c715efe74a8b294dadcce6ae9af39628a0db69) | Restore required milestone4 submission branch reference |
| 2026-12-02 00:06 | [`a65d24d`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/a65d24df16e25968d90143f34a048fe9b7044554) | Package MS4 findings, reproducible figures, demo cases and Q&A |
| 2026-12-01 23:24 | [`49e6ccd`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/49e6ccd198a30520af55dd9505b48c9399a029e0) | Refresh MS4 entry point and machine-readable validation evidence |
| 2026-12-01 23:21 | [`5ddee7e`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/5ddee7e8865b7d3cc5029ebac8ce4bc502ad91cd) | Record real MS4 experiments, live browser evidence and final presentation |
| 2026-12-01 23:11 | [`e0acc46`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/e0acc462b1fc6e70a63922bdf58c60abe3eb31da) | Expose unresolved predictor attribution in retained findings |
| 2026-12-01 23:09 | [`b95481b`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/b95481b9ca94d0409d9665337e89a569a8bfa864) | Use meaningful blinded candidate definitions after abstention pilot |
| 2026-12-01 23:08 | [`e7577ea`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/e7577eae6512a5aa6b86af5ab8005e843a88f9ff) | Strengthen MS4 harness with MCP execution, failure handling and candidate evidence |
| 2026-12-01 21:51 | [`5e3e8ef`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/5e3e8efaafe4d31614b6397f300b99abcd7a90db) | Resolve dataset history against the current workspace research family |
| 2026-12-01 21:41 | [`a6841a6`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/a6841a6db4dcfb3656c64914aba0d4ce28f616a3) | Pin CI runner to the supported Playwright Ubuntu release |
| 2026-12-01 21:38 | [`e8f9f3b`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/e8f9f3b9b9aa115f57bc8df574f3f22057de0490) | Keep evaluation slide clear of presentation controls |
| 2026-12-01 21:34 | [`0692ccf`](https://github.com/roshan-k-patel/AC215_honest-alpha/commit/0692ccfabd1756f6a84d2ba32d06d022dee7b46c) | Complete MS4 local controlled workflow, validation and evaluation evidence |

**Commits in reviewed range: 49.**

## 11. Complete net file-change inventory

This inventory compares the reviewed snapshot with the pre-MS4 baseline. Added files, modified files, removals and renames are included. A removed path remains available in Git history.

| Status | Path at comparison |
|---|---|
| A | [.coveragerc](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/.coveragerc) |
| A | [.github/workflows/ms4.yml](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/.github/workflows/ms4.yml) |
| M | [.gitignore](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/.gitignore) |
| A | [CONTRIBUTING.md](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/CONTRIBUTING.md) |
| M | [Makefile](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/Makefile) |
| M | [README.md](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/README.md) |
| A | [compose.ms4.live.yaml](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/compose.ms4.live.yaml) |
| A | [compose.ms4.yaml](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/compose.ms4.yaml) |
| A | [db/04-holdout-results.sql](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/db/04-holdout-results.sql) |
| A | [deploy/https-gateway/Dockerfile](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/deploy/https-gateway/Dockerfile) |
| A | [deploy/https-gateway/README.md](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/deploy/https-gateway/README.md) |
| A | [deploy/https-gateway/default.conf.template](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/deploy/https-gateway/default.conf.template) |
| A | [deploy/https-gateway/deploy.sh](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/deploy/https-gateway/deploy.sh) |
| A | [deploy/https-gateway/internal-service.yaml](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/deploy/https-gateway/internal-service.yaml) |
| A | [deploy/kubernetes/Dockerfile.api](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/deploy/kubernetes/Dockerfile.api) |
| A | [deploy/kubernetes/README.md](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/deploy/kubernetes/README.md) |
| A | [deploy/kubernetes/build.sh](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/deploy/kubernetes/build.sh) |
| A | [deploy/kubernetes/create_secrets.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/deploy/kubernetes/create_secrets.py) |
| A | [deploy/kubernetes/deploy.sh](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/deploy/kubernetes/deploy.sh) |
| A | [deploy/kubernetes/forward.sh](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/deploy/kubernetes/forward.sh) |
| A | [deploy/kubernetes/render.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/deploy/kubernetes/render.py) |
| A | [deploy/kubernetes/tests/test_render.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/deploy/kubernetes/tests/test_render.py) |
| A | [deploy/kubernetes/verify_isolation.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/deploy/kubernetes/verify_isolation.py) |
| A | [deploy/kubernetes/verify_scaling.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/deploy/kubernetes/verify_scaling.py) |
| M | [docs/README.md](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/docs/README.md) |
| A | [docs/design/render_evidence.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/docs/design/render_evidence.py) |
| D | [docs/frontend/MILESTONE_REVIEW.md](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/d76dad8/docs/frontend/MILESTONE_REVIEW.md) |
| D | [docs/frontend/PLAN.md](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/d76dad8/docs/frontend/PLAN.md) |
| M | [docs/frontend/README.md](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/docs/frontend/README.md) |
| A | [docs/holdout.md](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/docs/holdout.md) |
| A | [docs/images/holdout-validation.png](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/docs/images/holdout-validation.png) |
| R100 | [docs/slides/figures/wireframe-screens-1-2.png](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/d76dad8/docs/slides/figures/wireframe-screens-1-2.png) → [docs/images/wireframe-screens-1-2.png](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/docs/images/wireframe-screens-1-2.png) |
| R100 | [docs/slides/figures/wireframe-screens-3-4.png](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/d76dad8/docs/slides/figures/wireframe-screens-3-4.png) → [docs/images/wireframe-screens-3-4.png](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/docs/images/wireframe-screens-3-4.png) |
| M | [docs/ms2-generator-plan.md](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/docs/ms2-generator-plan.md) |
| A | [docs/ms4/Honest-Alpha-MS4-The-Evidence-Story.pdf](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/docs/ms4/Honest-Alpha-MS4-The-Evidence-Story.pdf) |
| A | [docs/ms4/Honest-Alpha-MS4-The-Evidence-Story.pptx](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/docs/ms4/Honest-Alpha-MS4-The-Evidence-Story.pptx) |
| A | [docs/ms4/Honest-Alpha-MS4.pptx](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/docs/ms4/Honest-Alpha-MS4.pptx) |
| A | [docs/ms4/MS4-Presenter-Script.md](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/docs/ms4/MS4-Presenter-Script.md) |
| A | [docs/ms4/README.md](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/docs/ms4/README.md) |
| A | [docs/ms4/design.md](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/docs/ms4/design.md) |
| A | [docs/ms4/evaluation.md](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/docs/ms4/evaluation.md) |
| A | [docs/ms4/evidence-story/Coverage-and-QA.md](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/docs/ms4/evidence-story/Coverage-and-QA.md) |
| A | [docs/ms4/evidence-story/Next-Sweep.md](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/docs/ms4/evidence-story/Next-Sweep.md) |
| A | [docs/ms4/evidence-story/Presenter-Script.md](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/docs/ms4/evidence-story/Presenter-Script.md) |
| A | [docs/ms4/evidence-story/README.md](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/docs/ms4/evidence-story/README.md) |
| A | [docs/ms4/evidence-story/analyze_results.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/docs/ms4/evidence-story/analyze_results.py) |
| A | [docs/ms4/evidence-story/build-deck.mjs](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/docs/ms4/evidence-story/build-deck.mjs) |
| A | [docs/ms4/evidence-story/experiment-records.json](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/docs/ms4/evidence-story/experiment-records.json) |
| A | [docs/ms4/evidence-story/experiment-summary.json](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/docs/ms4/evidence-story/experiment-summary.json) |
| A | [docs/ms4/evidence-story/preview.png](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/docs/ms4/evidence-story/preview.png) |
| A | [docs/ms4/evidence-story/report.png](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/docs/ms4/evidence-story/report.png) |
| A | [docs/ms4/team-preview.md](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/docs/ms4/team-preview.md) |
| A | [docs/ms4/testing.md](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/docs/ms4/testing.md) |
| A | [docs/ms4/ui-redesign.md](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/docs/ms4/ui-redesign.md) |
| D | [docs/project-context.md](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/d76dad8/docs/project-context.md) |
| D | [docs/slides/figures/benefit-count.png](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/d76dad8/docs/slides/figures/benefit-count.png) |
| D | [docs/slides/figures/benefit-run.png](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/d76dad8/docs/slides/figures/benefit-run.png) |
| D | [docs/slides/figures/benefit-search.png](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/d76dad8/docs/slides/figures/benefit-search.png) |
| D | [docs/slides/figures/card-brief.png](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/d76dad8/docs/slides/figures/card-brief.png) |
| D | [docs/slides/figures/card-claim.png](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/d76dad8/docs/slides/figures/card-claim.png) |
| D | [docs/slides/figures/card-make-check.png](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/d76dad8/docs/slides/figures/card-make-check.png) |
| D | [docs/slides/figures/card-outcome.png](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/d76dad8/docs/slides/figures/card-outcome.png) |
| D | [docs/slides/figures/card-transcript.png](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/d76dad8/docs/slides/figures/card-transcript.png) |
| D | [docs/slides/figures/chart-hurdle-vs-looks.png](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/d76dad8/docs/slides/figures/chart-hurdle-vs-looks.png) |
| D | [docs/slides/figures/chart-pilot-by-tier.png](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/d76dad8/docs/slides/figures/chart-pilot-by-tier.png) |
| D | [docs/slides/figures/data-versions.body.tex](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/d76dad8/docs/slides/figures/data-versions.body.tex) |
| D | [docs/slides/figures/data-versions.png](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/d76dad8/docs/slides/figures/data-versions.png) |
| D | [docs/slides/figures/interfaces.body.tex](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/d76dad8/docs/slides/figures/interfaces.body.tex) |
| D | [docs/slides/figures/interfaces.png](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/d76dad8/docs/slides/figures/interfaces.png) |
| D | [docs/slides/figures/make_cards.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/d76dad8/docs/slides/figures/make_cards.py) |
| D | [docs/slides/figures/make_charts.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/d76dad8/docs/slides/figures/make_charts.py) |
| D | [docs/slides/figures/ms2-figure.png](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/d76dad8/docs/slides/figures/ms2-figure.png) |
| D | [docs/slides/figures/ms3-figure.png](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/d76dad8/docs/slides/figures/ms3-figure.png) |
| D | [docs/slides/figures/page-ask-the-log-crop.png](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/d76dad8/docs/slides/figures/page-ask-the-log-crop.png) |
| D | [docs/slides/figures/page-ask-the-log.png](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/d76dad8/docs/slides/figures/page-ask-the-log.png) |
| D | [docs/slides/figures/page-log-groups.png](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/d76dad8/docs/slides/figures/page-log-groups.png) |
| D | [docs/slides/figures/page-run.png](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/d76dad8/docs/slides/figures/page-run.png) |
| D | [docs/slides/figures/page-test-suite-run.png](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/d76dad8/docs/slides/figures/page-test-suite-run.png) |
| D | [docs/slides/figures/pipeline-strip.body.tex](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/d76dad8/docs/slides/figures/pipeline-strip.body.tex) |
| D | [docs/slides/figures/pipeline-strip.png](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/d76dad8/docs/slides/figures/pipeline-strip.png) |
| D | [docs/slides/figures/where-we-are.body.tex](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/d76dad8/docs/slides/figures/where-we-are.body.tex) |
| D | [docs/slides/figures/where-we-are.png](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/d76dad8/docs/slides/figures/where-we-are.png) |
| D | [docs/slides/make_questions_pdf.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/d76dad8/docs/slides/make_questions_pdf.py) |
| D | [docs/slides/ms2-slides.md](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/d76dad8/docs/slides/ms2-slides.md) |
| D | [docs/slides/ms2-speaker-script.md](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/d76dad8/docs/slides/ms2-speaker-script.md) |
| D | [docs/slides/ms3-likely-questions.pdf](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/d76dad8/docs/slides/ms3-likely-questions.pdf) |
| D | [docs/slides/ms3-readme.md](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/d76dad8/docs/slides/ms3-readme.md) |
| D | [docs/slides/ms3-speaker-script.md](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/d76dad8/docs/slides/ms3-speaker-script.md) |
| M | [evidence/README.md](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/evidence/README.md) |
| A | [package-lock.json](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/package-lock.json) |
| A | [package.json](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/package.json) |
| A | [playwright.config.cjs](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/playwright.config.cjs) |
| M | [schemas/result.schema.json](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/schemas/result.schema.json) |
| A | [scripts/check_ms4.sh](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/scripts/check_ms4.sh) |
| A | [scripts/coverage_gate.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/scripts/coverage_gate.py) |
| A | [src/.dockerignore](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/.dockerignore) |
| M | [src/api/README.md](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/api/README.md) |
| M | [src/api/api/app.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/api/api/app.py) |
| M | [src/api/api/config.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/api/api/config.py) |
| A | [src/api/api/holdout.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/api/api/holdout.py) |
| A | [src/api/api/holdout_ledger.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/api/api/holdout_ledger.py) |
| A | [src/api/api/queue.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/api/api/queue.py) |
| M | [src/api/api/runs.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/api/api/runs.py) |
| A | [src/api/api/static/art/evidence.webp](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/api/api/static/art/evidence.webp) |
| A | [src/api/api/static/art/observatory.webp](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/api/api/static/art/observatory.webp) |
| M | [src/api/api/static/results.js](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/api/api/static/results.js) |
| M | [src/api/api/static/workspace.css](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/api/api/static/workspace.css) |
| M | [src/api/api/static/workspace.html](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/api/api/static/workspace.html) |
| M | [src/api/api/static/workspace.js](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/api/api/static/workspace.js) |
| M | [src/api/api/uploads.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/api/api/uploads.py) |
| M | [src/api/api/workspace.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/api/api/workspace.py) |
| M | [src/api/tests/test_dataset_history.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/api/tests/test_dataset_history.py) |
| A | [src/api/tests/test_deployment.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/api/tests/test_deployment.py) |
| M | [src/api/tests/test_experiments.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/api/tests/test_experiments.py) |
| A | [src/api/tests/test_holdout.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/api/tests/test_holdout.py) |
| A | [src/api/tests/test_holdout_interpretation.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/api/tests/test_holdout_interpretation.py) |
| A | [src/api/tests/test_holdout_postgres.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/api/tests/test_holdout_postgres.py) |
| A | [src/api/tests/test_holdout_summaries.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/api/tests/test_holdout_summaries.py) |
| A | [src/api/tests/test_queue.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/api/tests/test_queue.py) |
| M | [src/api/tests/test_results_page.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/api/tests/test_results_page.py) |
| M | [src/harness/harness/config.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/harness/harness/config.py) |
| A | [src/harness/harness/mcp_ti.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/harness/harness/mcp_ti.py) |
| M | [src/harness/harness/model.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/harness/harness/model.py) |
| M | [src/harness/harness/pipeline.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/harness/harness/pipeline.py) |
| A | [src/harness/harness/receipts.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/harness/harness/receipts.py) |
| M | [src/harness/harness/run_case.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/harness/harness/run_case.py) |
| A | [src/harness/harness/worker.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/harness/harness/worker.py) |
| M | [src/harness/pyproject.toml](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/harness/pyproject.toml) |
| M | [src/harness/tests/conftest.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/harness/tests/conftest.py) |
| M | [src/harness/tests/test_conditional.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/harness/tests/test_conditional.py) |
| A | [src/harness/tests/test_conditional_interpretation.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/harness/tests/test_conditional_interpretation.py) |
| M | [src/harness/tests/test_hypothesis_reason.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/harness/tests/test_hypothesis_reason.py) |
| A | [src/harness/tests/test_mcp_pipeline.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/harness/tests/test_mcp_pipeline.py) |
| M | [src/harness/tests/test_pipeline.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/harness/tests/test_pipeline.py) |
| A | [src/harness/tests/test_receipt_integrity.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/harness/tests/test_receipt_integrity.py) |
| M | [src/harness/tests/test_review_fixes.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/harness/tests/test_review_fixes.py) |
| A | [src/harness/tests/test_worker.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/harness/tests/test_worker.py) |
| M | [src/harness/uv.lock](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/harness/uv.lock) |
| M | [src/test_interface/test_interface/app.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/test_interface/test_interface/app.py) |
| M | [src/test_interface/test_interface/mcp_server.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/test_interface/test_interface/mcp_server.py) |
| M | [src/test_interface/test_interface/service.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/test_interface/test_interface/service.py) |
| M | [src/test_interface/tests/test_mcp.py](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/src/test_interface/tests/test_mcp.py) |
| A | [tests/e2e/workflow.spec.cjs](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/adc652e/tests/e2e/workflow.spec.cjs) |

Status key: `A` added, `M` modified, `D` deleted, `R…` renamed with similarity score. Binary presentation/image changes are included.
