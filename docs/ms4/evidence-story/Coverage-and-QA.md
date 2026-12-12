# MS4 coverage and team preparation

Presentation: **Honest-Alpha-MS4-The-Evidence-Story.pptx**, a new deck preserving the previous presentation. Slides 1–18 form the 14:00 narrative, with no live demo: slides 4–8 walk through a saved investigation using screenshots from the deployed app. Slides 19–20 support Q&A. Native speaker notes contain the script cues and sources.

## Criteria mapping

| MS4 requirement | Deck | Repository evidence |
|---|---|---|
| Problem, user and product value | 1–3 | `docs/ms4/README.md`, `evaluation.md` |
| UI wireframes and primary flows | 3–4, 14 | `docs/images/wireframe-screens-1-2.png`, `docs/ms4/design.md` |
| Solution and technical architecture | 5–7 | `docs/ms4/design.md`, `deploy/kubernetes/`, `deploy/https-gateway/` |
| Data flow and request sequence | 6, 7 | Design document's data-flow and sequence diagrams |
| API contracts | 6, 15 | `docs/ms4/design.md`, live `/docs` |
| Code organization | 5, 15 | `src/api`, `src/harness`, `src/test_interface`, `src/generator`, `src/scorer` |
| Connected usable frontend | 3–4 | `src/api/api/static/workspace.*`, browser test screenshots |
| Loading, empty and error states | 3–7 screenshots, 12 | `tests/e2e/workflow.spec.cjs`, API upload tests |
| Containers and one-command local startup | 7, 15 notes | `make ms4-up`, `compose.ms4.yaml`, `docs/ms4/README.md` |
| Build, lint and tests on push/PR | 4, 8 | `.github/workflows/ms4.yml`, `scripts/check_ms4.sh` |
| Unit, integration and system tests | 8 | PyTest, real PostgreSQL, Playwright in Compose and kind |
| At least 50% API/backend coverage | 8 | Historical submitted run: 86.22%; configured gates: 70% |
| Test documentation and reproduction | 8 notes | `docs/ms4/testing.md` |
| milestone4 branch and commit | This delivery | Commit hash in GitHub; Canvas submission is a separate action |
| 15-minute team presentation with individual Q&A | Timed script | 14:00 speaking plan leaves 1:00 for transitions |

Course source: [MS4 assignment](https://harvard-iacs.github.io/2026-AC215/milestone4/), reviewed December 9. Full cloud scaling and deploy-on-merge are described there as MS5 work. The course page lists a December 1 submission deadline; this deck is subsequent presentation preparation and does not change the original submission date or Canvas record.

## Patrick-specific mapping

- **Architecture as the technical anchor:** slides 9–11 connect model choices, service boundaries and actual GCP deployment. [December 4 meeting](https://notes.wisprflow.ai/shared/z7-evVRU2wUpRb9uenCq2BBg2_aEH5FHGoIbNO-lXsw).
- **Why agentic, why a custom harness, why cloud:** slides 9 and 11, with explicit answers in notes. Vendor models and OpenHands are distinguished from our contribution. [November 17 meeting](https://notes.wisprflow.ai/shared/OTa4_uNGslkVxpg964jKq9jUlSBOjNdQGLGcgNwgbDw).
- **Automatic unit and acceptance tests:** slides 8 and 12. Slide 8 shows the acceptance test right after the screenshot walkthrough of the same flow.
- **Expand experimentation and explain the evaluation before the conclusion:** slides 13–17 define the benchmark, show the W&B settings study and the controlled comparison, explain failures and propose a targeted sweep.
- **Multiple nodes and CD encouraged:** slides 11 and 18 set out current evidence and the MS5 plan. Current inspection found one node. API 1→2→1 replica evidence does not prove multi-node operation. The main-branch release workflow exists, but a successful automatic GKE release has not been verified in this task.
- **Audience unfamiliar with the product:** the narrative starts with the researcher's problem. The six-minute video advice from December 4 applies to MS5; this MS4 presentation uses the written 15-minute format.

## High-value questions every teammate should answer

| Question | Answer to lead with |
|---|---|
| What did you build rather than buy? | The seven-stage controlled harness, enforced test accounting and verified receipts, bounded decisions, one-shot validation, evidence UI and benchmark machinery. Models, MCP SDK, LiteLLM, FastAPI and PostgreSQL are dependencies. |
| Why not a deterministic script? | A fixed test list can be scripted. Models choose hypotheses and follow-ups in an open-ended search. Code still owns ordering, caps, statistics and publication rules. |
| Why not prompt the agent to be careful? | The instructed baseline is strong and sometimes wins. Software adds externally enforced accounting, controlled data access and inspectable durable evidence. It does not guarantee superior detection. |
| What does Kubernetes add today? | Service discovery, probes, pod replacement, persistent volumes and controlled deployment. The current system has one node and one worker. API replica consistency has been tested. |
| Why Cloud Run as well as GKE? | Cloud Run supplies a normal HTTPS entry point and privately forwards to the existing GKE application. It does not move the research worker or ledger out of Kubernetes. |
| Can you honestly say CD works? | The workflow is implemented for main after both validation jobs. The current demo was manually deployed; successful automatic cloud release remains to be verified. |
| Is the walkthrough really using an LLM? | The deployed app uses fixed model replies with real statistics and services. The experiment slides use recorded real GPT-4.1-mini calls. |
| Does 86.22% coverage apply to today's exact branch? | It is the preserved submitted-run baseline. Current gates are 70%. Do not call it a freshly recomputed current total. |
| Can a copied predictor pass holdout? | Yes, marginal replication can preserve borrowed signal. It does not prove a separate contribution. |
| What happens to a committed test when a response is malformed? | Receipt integrity checks stop publication without automatic replay. The committed ledger look remains. 44 targeted tests passed in this presentation task. |
| Are tiers 7 and 8 implemented? | No. The deck proposes a versioned regime-change tier and a larger-search-family tier. Existing IDs 0–6 already make seven tiers. |
| Are these results statistically decisive? | The newer study has only four shared seed blocks. Its on/off ablation is descriptive. The older registered primary superiority claim was not confirmed. |
| Why did the model change from Claude (MS3) to GPT-4.1-mini (MS4)? | The MS4 study is a smaller, cheaper, targeted ablation of the conditional check, run through OpenRouter. The MS3 registered study used Opus and Haiku; results are never pooled across models. |
| What did MS3 feedback ask for, and did you do it? | Slide 18 maps each MS3 comment to its MS4 answer: intervals and denominators, the W&B settings study (slide 14), the failure breakdown (slide 16), the holdout, the evidence report and CI. |
| What remains before a two-node demonstration? | Storage that supports the intended placement, explicit scheduling and repeated consistency/isolation/restart checks across nodes. Adding a second node alone is insufficient. |

## Verification performed for this deck

- Read current MS4 assignment and both relevant Patrick meeting transcripts.
- Read actual harness stage definitions, API/design docs, current CI config, saved experiment plan/records and earlier confirmation/sweep reports.
- Recomputed experiment counts from compact records; script asserts agreement with the committed summary.
- Ran `uv run --project src/harness --frozen pytest -q src/harness/tests/test_receipt_integrity.py`: **44 passed**.
- Read-only GKE inspection: one Ready node, API/worker/test-interface/PostgreSQL healthy; private internal load balancer behind HTTPS gateway.
- Available OpenAI credentials were detected by variable name only; no key was printed, committed or used for paid calls. Existing evaluations were sufficient for a stronger, more honest narrative than a last-minute unregistered run.

Before presenting, pre-open the public HTTPS app and a saved run, enter the operator code privately, and open a successful CI run plus its artifacts. Keep the saved-run screenshot as fallback. Recheck cloud health shortly before the meeting. The team should rehearse the shared answers, not rely on a single person to explain infrastructure or statistics.
