# Feedback and MS4 requirement evidence

Authoritative assignment: [AC215 Milestone 4](https://harvard-iacs.github.io/2026-AC215/milestone4/), [Canvas assignment](https://canvas.harvard.edu/courses/170012/assignments/1067411). This document maps deliverables to requirements; it cannot guarantee a grade.

## Prior feedback addressed

| Feedback source | Requested improvement | MS4 response |
|---|---|---|
| MS1: clarify user, inputs, outputs, scope | Make the product concrete | Quant researcher; incoming panel and optional hypotheses; findings with recorded evidence; one local worker; design doc and sample-driven demo |
| MS2: explain evaluation and value | Explain how success is measured and why it helps | Separate false claims, detection and cost; retain prompted baseline; inconclusive registered result stated explicitly |
| MS3: harder copies, overlapping signals, detection loss | Evaluate conditions where the conditional stage loses valid findings | 320-case component diagnostic plus a frozen real OpenRouter confirmation: 72 primary and 18 repeated runs, stage attrition, later-period checks and all failures retained |
| MS3: shared database, workflow, history and traceability | Connect the product to research accounting | PostgreSQL-backed local stack, queued controlled runs, dataset/family history, stage/test/export links, corrected internal counter ID merge |
| MS3: tests, integration and CI | Demonstrate software quality | Unit/component, real-DB integration, browser system/restart tests, per-package coverage gates, every-push/PR CI |

The harness now actually executes through MCP, including tool discovery, counting-policy retrieval, identity checks and shared persistent counting. The additional tool is read-only settings discovery. Arbitrary model-generated executable tests, a real-market evaluation, and shared cloud deployment remain future work. The new full-model study is synthetic and small; it does not establish universal superiority.

## Required submission evidence

| Requirement | Where to inspect |
|---|---|
| Usable local frontend + backend/model flow | `make ms4-up`, workspace sample flow; optional live overlay and verified real OpenRouter browser workflow |
| Loading, empty and error states | Workspace UI; `tests/e2e/workflow.spec.cjs` |
| Containerized frontend and backend | API image includes workspace assets; Compose builds API, test interface and worker |
| Reproducible one-command startup | `compose.ms4.yaml`, README; no .env needed for deterministic demo |
| Unit / integration / system tests | `scripts/check_ms4.sh`, PostgreSQL tests, Playwright tests |
| ≥50% backend coverage | 82.60%–95.51% across five backend packages; fresh XML reports uploaded by CI |
| CI build, lint and tests on push/PR | `.github/workflows/ms4.yml` |
| Design, architecture, data flow, sequence, contracts | `docs/ms4/design.md` and embedded original wireframes |
| Frontend demonstration evidence | `docs/ms4/evidence/` screenshot and live smoke; presentation demo script |
| Updated project documentation | Root README and `docs/ms4/` |
| 15-minute presentation and questions | `docs/ms4/presentation.md` |
| Branch and immutable submission identifier | `milestone4-saul`; use the final full Git commit SHA, not a moving branch URL alone |

## Submission and presentation responsibilities

Implementation and artifact preparation are handled here as one coherent task. There is no three-person development split. The course still expects the presenting students to understand and answer questions about the submitted work. The script includes the reasoning and limitations needed for that discussion.

Canvas lists December 1, 2026 at 10 p.m. Eastern as the regular deadline, with the assignment available through December 3 at 10 p.m. The prior late-day audit found two days left. Late days do not cancel the weekly meeting requirement in Patrick's November 16 email. Verify submission time against Canvas and preserve the submitted commit hash. No claim of a Canvas submission is made by the repository itself.
