# Design notes

- `system-design.pdf` — the design: product (research pipeline), evaluation (planted suite as regression test), rules, architecture and containers, data and versioning, scale, screens, course components by milestone, ownership, milestones, risks.
- `enforcement-and-interfaces.pdf` — the five rules and what enforces each; the files that pass between steps and their fields; how the test count spans runs.
- `evaluation-suite.pdf` — how one planted-signal case is built, run and scored, and how scorecards work as a regression test. The suite-generation spec (Brandon) governs generator details where they differ.
- `ms2-spec.pdf` — the Milestone 2 build specification: deliverables, repository, containers, one-command run, interfaces, ownership, timeline.
- `slides/ms2-slides.md` — the milestone 2 talk, slide by slide, with the images under `slides/figures/`; the deck itself is a Slides artifact on claude.ai (link in the README).
- `retrieval-flow.md` — retrieval over the run log: the flow, the worked example on the pilot runs, limits.
- `architecture.png`, `wireframe.png` — the system figure and the four-screen mock-up from the design note, as images.

Generator and evaluation suite (Brandon, Markdown):

- `suite-generation-spec.md`: how the suite is built (governs generator details).
- `eval-datasheet.md`: what the evaluation contains, measures and does not measure; versioning; limitations.
- `data-versions.md`: data versions, which container mounts what, DVC remote.
- `ms2-generator-plan.md`: decisions and progress log.
- `project-context.md`: background and the research-mode direction.
- `test-interface-proposal.md`: test interface design with the counting rules and the 21 Oct decisions; built in `src/test_interface`.
- `scorer-proposal.md`: scorer design and decisions; built in `src/scorer`.

Schemas (`schemas/`): `case.schema.json` (what the agent is given), `upload_manifest.schema.json` (what the API writes on upload), `claim.schema.json` (run output), `spec.schema.json` and `result.schema.json` (test interface request and response), `outcome.schema.json` (scorer verdict), `comparability_key.schema.json` (which eval runs may be compared). `src/generator/tests/test_schemas.py` validates real generator output against them.

Sources (`.tex`) are kept in the team's shared folder; PDFs here are regenerated from them.
