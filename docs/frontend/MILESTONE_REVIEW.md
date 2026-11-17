# Course and product fit review — 10 November 2026

The frontend fits the team's requested upload → start → review workflow. It is a working local exploratory frontend, not completion of the controlled Honest Alpha product or proof of Milestone 3 readiness. This review compares current course guidance, the supplied November group screenshots, the original wireframe, and this worktree's implementation.

## What is due

[Milestone 3: Integration and Deployment](https://harvard-iacs.github.io/2026-AC215/milestone3/) and its [Canvas assignment](https://canvas.harvard.edu/courses/170012/assignments/1067410) require submission by **12 November, 10 p.m. ET**, on the lowercase `milestone3` branch with the full commit hash submitted on Canvas. The team gives a 15-minute presentation with slides and shared Q&A responsibility. The [8 November announcement](https://edstem.org/us/courses/97373/discussion/8494651) confirms the date.

| Course expectation | Evidence in this checkout / next evidence needed |
|---|---|
| Tracked, reproducible training or documented equivalent | Original benchmark receipts exist. A new prompt/interface/workflow experiment still needs a saved configuration and reproducible evaluation record. |
| Staff-accessible serverless service and redeploy instructions | Local FastAPI works. No deployed endpoint or deployment receipt was established in this review. |
| Automated preprocessing, training and/or evaluation workflow | Generator, baseline and scorer exist; the local launcher only connects preparation to the exploratory baseline. Show the team's integrated workflow execution. |
| Operational logging and access instructions | Local transcripts and launch receipts exist; deployed logging/monitoring evidence is not established. |
| Documented, tested model API | Existing API docs and focused frontend contract checks cover local behavior. Demonstrate that API on the deployed service. |

The README must identify changes since MS2 and reproduction instructions; include running-system evidence. **Frontend polish does not replace these deliverables.**

The separate [MS3 Peer Review](https://canvas.harvard.edu/courses/170012/assignments/1134149) is individual, due **12 November, 10:30 p.m. ET**: complete its linked survey and submit the required completion text on Canvas. Nothing has been submitted by this review.

## How this applies to an agent project

Patrick's [expanded project guidance](https://edstem.org/us/courses/97373/discussion/8311836), endorsed by the course team, explicitly accepts substantive agent workflows and context engineering. It asks for application-motivated decomposition, information flow, decisions and failure handling, evaluated against a simpler baseline on representative cases. It also says milestone details should be adapted with the TF. This supports evaluating prompt/JSON/workflow choices; it is not evidence of a blanket exemption from the MS3 deployment and reproducibility expectations.

The [actual MS2 feedback](https://canvas.harvard.edu/courses/170012/assignments/1067409/submissions/642486) praised the repository, architecture and harness, and identified two improvements: make evaluation criteria/comparisons clearer, and explain the target user's problem and value. The supplied November screenshots align: a simple GUI, explicit JSON exchanged between stages, and experiments that change a parameter and compare FPR/power on the same cases. The small TF-reply image accepts a reasoned starting baseline and suggests more distant variants; that is guidance on experiment design, not a completed experiment.

The product story is: **a quantitative researcher investigating return predictors needs to inspect which claims have evidence beyond adaptive exploration, and retain the record for a research lead's review.** The planted-signal benchmark measures whether a proposed workflow reduces false discoveries without losing real signals. A single unvalidated demo claim does not establish that benefit.

## Frontend fit and changes from this review

The [original wireframe](../wireframe.png) specifies new job, findings/memo, evaluation and run inspection. Current implementation covers CSV preparation, optional dictionary/hypotheses, live exploratory launch/progress, saved findings, source events/search and JSON export. It distinguishes execution completion, a valid claim schema and holdout validation.

This review restores a first-class **Test ledger** using `GET /log`: shared counting groups, counts, hurdles, repeat/rejected calls, and links to available investigations. Interface self-tests are separated. Empty baseline ledger entries explicitly do not imply zero tests. Run details now call rows “interface calls” rather than treating every row as a counted test.

**Evaluation** now shows suite build/version and reasoning effort; run counts versus distinct cases; valid/invalid/unscored coverage; FPR on tier 0 and padding on planted tiers; power before and after holdout; numerators/denominators and source investigations. Missing results stay unavailable. Repeated runs retain their existing weight. No improvement or causal comparison is inferred from unlike groups.

The overview names the user and research decision. No simulated audit, robustness or holdout stages have been added.

## Highest-priority integration work

1. **Obtain the latest shared backend and freeze the browser/API handoff.** The configured Git remote exposed `main`, `milestone2`, `feat/ms2-demo` and `ms2-slides` when checked on 10 November; there was no published `milestone3` branch. This does not establish the state of Roshan's unshared work. The screenshots mention his local folder. Integrate this worktree through the team's PR process once that source is available.
2. **Connect the controlled workflow when its actual records exist.** The current browser sends registered `dataset_hash` and `request_id` to `POST /runs`, then reads run status, claim, outcome, tests and transcript. The backend must supply the durable job/queue, actual stage records, audit/robustness artifacts and user-data holdout evaluation. See [API contracts](../../src/api/README.md) and [workspace integration](README.md#backend-integration). The capability endpoint currently advertises exploratory launches only.
3. **Make experimental variants distinguishable.** Current evaluation grouping uses suite build, model, harness level, brief and reasoning effort. It does not include prompt/interface version, source revision, or experiment ID. Multiple prompt/JSON variants with that same key would be pooled. Backend experiment records must preserve the changed configuration and selected cases before this UI can support a defensible variant comparison. Baseline-vs-pipeline comparison intentionally changes harness while holding the remaining setup/cases fixed. Prompt tuning needs a separate held-out evaluation suite for final confirmation, as proposed in the group screenshots.
4. **Supply deployment and reproducibility evidence for MS3.** Platform work needs the staff-accessible service, redeploy/run commands, job/evaluation records, logs and screenshots. The preview is a local trusted-shell adapter, not a production worker or deployment.
5. **Prepare the explanation and demo.** Show the researcher’s task, a prepared dataset, a saved exploratory result, its unvalidated status, an actual failed-holdout example, the ledger, and evaluation definitions/configuration. Then present the real experiment evidence and deployment separately. All members should explain the JSON boundaries and why each experiment changes a design decision.

## Milestone 4 scope

[Milestone 4](https://harvard-iacs.github.io/2026-AC215/milestone4/) is due **1 December, 10 p.m. ET**. It explicitly adds the full user-facing API/frontend, application design documentation, containerized local startup, CI and automated unit/integration/end-to-end testing. API/backend coverage must reach 50%; that numerical threshold is not mandatory for frontend code. Desktop usability is required; mobile is optional.

The [Lecture 18 tutorial](https://edstem.org/us/courses/97373/lessons/166043/slides/1074297) links the [Cheese App example](https://github.com/dlops-io/cheese-app-v2), which demonstrates FastAPI/frontend separation, saved histories, container startup and API docs. React is the tutorial's choice, not an explicit rubric requirement. Honest Alpha's static frontend fits within the existing API package; its Docker build copies that package. The changed image/Compose stack has not been exercised by this review.

Before claiming MS4 completion, finish actual controlled-workflow integration; record the application/data-flow/sequence diagrams and API summary; establish one-command startup and service packaging with Roshan; and wire meaningful browser user-flow checks into CI. The current manual Chrome walkthrough and focused API tests are narrower evidence.

## Scope of this review

Authenticated Canvas/Ed and the public course rubrics were read on 10 November. The local source and original wireframe were inspected. Newer Messages content was unavailable because read approval was blocked; the supplied screenshots remain the latest team instructions reviewed. No cloud deployment, benchmark campaign, new model run, message or academic submission was performed. Current operation and focused verification are maintained in [the workspace guide](README.md).
