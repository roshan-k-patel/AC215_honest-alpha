# Milestone 2 presentation

[HTML deck](milestone2.html) · [PDF](milestone2.pdf) ·
[Presenter notes](presenter-notes.md)

Created October 22, 2026. Six slides, all presented, targeting 13:30 including one
four-minute walkthrough. This is the single maintained presentation.
The HTML embeds fonts, the actual application image, notes and navigation; it
works offline. The PDF has six landscape pages with selectable text.

## Story and pace

| Slide | Audience question | Spend |
|---|---|---|
| 1. Motivation | What decision does the researcher face, and why is it difficult? | 1:45 |
| 2. User workflow | What work can the researcher delegate, and how does it inform their next decision? | 1:45 |
| 3. Architecture | What are the components, what passes between them, and which data stay separate? | 2:00 |
| 4. Demo | What works today, and what does each output tell us? | 5:00 |
| 5. Evaluation | How do known-answer cases help us judge design choices? | 1:45 |
| 6. Next work | What will we connect, compare and confirm? | 1:15 |

Each slide answers one question. Slide 3 diagrams evaluation data → agent
investigation → independent validation, with test counting and prior research
beneath it. Its two arrows represent the main handoffs, and one sentence states
the container/data boundary. Reproducibility, the current integration boundary,
implementation names and detailed statistical definitions are explained in the
speaking/preparation notes.

Slide 2 labels the connected workflow as the intended experience and states the
user payoff: less manual analysis, clearer evidence for pursuing or rejecting an
idea, and reusable research across investigations. These are product goals, with
their comparative benefit still to be measured. Slides 3–4
identify the integration boundary. Slide 5 labels the saved measurements as the
current free-agent baseline, before mandatory counting or automatic history use.
It treats validation's rejection of both false and true findings as a design
tradeoff. It does not claim that the proposed controls have improved results.

## Required milestone evidence

Checked against the [official Advanced Practical Data Science Milestone 2
rubric](https://harvard-iacs.github.io/2026-AC215/milestone2/) on October 22, 2026.
The slides explain the work; the repository contains the required deliverables.

| Requirement | Where we cover it |
|---|---|
| What was built, why, technical choices and next steps | All six slides, with current/planned status explicit |
| Containers, build instructions and Python environments | Slide 3 and its notes: five application containers plus Postgres; component Dockerfiles, pyproject.toml and uv.lock |
| One-command execution, data versions and input/output evidence | Slide 3: repeatable investigation-to-scorecard pipeline; notes link Makefile, DVC, docs/data-versions.md and evidence/make-run.log |
| Running local environment and application images | Actual slide 4 application capture; evidence/ contains environment and running-service screenshots |
| Retrieval: collection, chunking, embeddings, vector database, query → context | Slide 4's retrieval path and live search; notes give chunk sizes, model, database and source references |
| Wireframe and working UI/backend skeleton | docs/wireframe.png; slide 4 live upload and preparation response |
| Results and evaluation rationale | Slide 5: known answers, code scoring, correct discoveries and false claims; matched design comparisons on slides 5–6 |
| Shared understanding, tests, debugging and credentials | Presenter preparation notes and ../demo/TEAM_GUIDE.md; no secret values in the deck |

Use [the existing live demo script](../demo/DEMO_SCRIPT.md) on slide 4. It covers
upload, a completed genuine model execution, an independent verdict on a separate
benchmark case, and retrieval. Results are on slide 5. The disabled analysis
button remains a known integration boundary. A fresh canonical
benchmark run on this laptop needs authenticated DVC access. The narrated backup
is unchanged, lasts 4:08 and has no captions.

## Build and present

```sh
python3 docs/slides/build_deck.py
python3 scripts/demo.py check
```

The builder reads `talk_content.py` and `design.css` and produces the HTML and
presenter notes. Export `milestone2.pdf` through Chrome's print layout after
source changes, with backgrounds and the authored landscape page size. The print
reading order includes all six slides.

Arrow keys advance one slide per press. **N** opens notes; **O** opens the index;
**T** starts the timer; **E** enables text editing. Browser edits continue using
the approved presentation's storage key. **Save HTML** downloads a portable copy.

Counts are read from `evidence/v2/scorecard.json`: forty neutral cases, 25/30
correct discoveries before holdout and 20/30 afterward; six false claims before
holdout and two afterward. The repeated pressured null runs are excluded. Exact
definitions, scorer limitations and the distinction between real execution and
saved evidence are in the notes and team guide. The application image is the
existing real October 22 capture, not a mock-up.

Review includes all six slides in Chrome Work at 1280×720, a 390×844 fixed-stage
check, navigation/notes/index, and all six rendered PDF pages. Fonts and licenses
are in `assets/`.

The earlier team planning outline remains in `ms2-slides.md` as historical
notes; the six-slide HTML and PDF above are the presentation to use.
