# Milestone 2 presentation

[HTML deck](milestone2.html) · [PDF](milestone2.pdf) ·
[Presenter notes](presenter-notes.md)

Created October 22, 2026. Eight slides, all presented, targeting 14:00 including one
four-minute walkthrough. This is the single maintained presentation.
The HTML embeds fonts, the actual application image, notes and navigation; it
works offline. The PDF has eight landscape pages with selectable text.

## Story and pace

| Slide | Audience question | Spend |
|---|---|---|
| 1. Motivation | Why is a plausible research result insufficient? | 1:00 |
| 2. User workflow | What does the researcher supply and receive? | 1:15 |
| 3. Architecture | What executes, records and checks the work? | 1:30 |
| 4. Continuing research | What happens in a first run, a repeat and a related investigation? | 1:30 |
| 5. Demo | Which components can we demonstrate today? | 5:00 |
| 6. Outcome scenarios | How can a discovery survive, fail or be missed? | 1:30 |
| 7. Design evaluation | How do those outcomes guide a workflow change? | 1:15 |
| 8. Next work | What remains to connect and measure? | 1:00 |

Slides 4 and 6 explain mechanisms through general situations rather than one
technical case study. Slide 6 replaces the aggregate results table with three
illustrative end-to-end outcomes. The measured pilot counts remain in presenter
notes; the illustrations are not presented as observed runs. Slide 7 separates
the evaluation protocol from the walkthroughs. Current components and intended
integration are explicitly distinguished throughout.

## Required milestone evidence

Checked against the [official Advanced Practical Data Science Milestone 2
rubric](https://harvard-iacs.github.io/2026-AC215/milestone2/) on October 22, 2026.
The slides explain the work; the repository contains the required deliverables.

| Requirement | Where we cover it |
|---|---|
| What was built, why, technical choices and next steps | All eight slides, with current/planned status explicit |
| Containers, build instructions and Python environments | Slide 3 and its notes: five application containers plus Postgres; component Dockerfiles, pyproject.toml and uv.lock |
| One-command execution, data versions and input/output evidence | Slide 3: repeatable investigation-to-scorecard pipeline; notes link Makefile, DVC, docs/data-versions.md and evidence/make-run.log |
| Running local environment and application images | Actual slide 5 application capture; evidence/ contains environment and running-service screenshots |
| Retrieval: collection, chunking, embeddings, vector database, query → context | Slide 5's retrieval path and live search; notes give chunk sizes, model, database and source references |
| Wireframe and working UI/backend skeleton | docs/wireframe.png; slide 5 live upload and preparation response |
| Results and evaluation rationale | Slides 6–7: outcome examples and matched design comparisons; measured baseline results in notes |
| Shared understanding, tests, debugging and credentials | Presenter preparation notes and ../demo/TEAM_GUIDE.md; no secret values in the deck |

Use [the existing live demo script](../demo/DEMO_SCRIPT.md) on slide 5. It covers
upload, a completed genuine model execution, an independent verdict on a separate
benchmark case, and retrieval. Illustrative outcomes and design evaluation are on slides 6–7. The disabled analysis
button remains a known integration boundary. A fresh canonical
benchmark run on this laptop needs authenticated DVC access. The narrated backup
is unchanged, lasts 4:08 and has no captions.

## Build and present

```sh
python3 docs/slides/build_deck.py
python3 scripts/demo.py check
```

The builder reads `talk_content.py` and `design.css` and produces the HTML and
presenter notes. Run `python3 docs/slides/export_pdf.py` with ReportLab installed
to generate the matching eight-page PDF from the HTML content. The PDF uses a
native academic layout with selectable text and does not require a browser.

Arrow keys advance one slide per press. **N** opens notes; **O** opens the index;
**T** starts the timer; **E** enables text editing. This narrative revision uses a new browser-edit storage key; previous saved edits remain stored separately. **Save HTML** downloads a portable copy.

The baseline counts recorded in presenter notes are supported by `evidence/v2/scorecard.json`: forty neutral cases, 25/30
correct discoveries before holdout and 20/30 afterward; six false claims before
holdout and two afterward. The repeated pressured null runs are excluded. Exact
definitions, scorer limitations and the distinction between real execution and
saved evidence are in the notes and team guide. The application image is the
existing real October 22 capture, not a mock-up.

For this revision, all eight rendered PDF pages were visually inspected and the
HTML/PDF builds and source checks passed. Browser layout was not re-verified.
Fonts and licenses for the HTML are in `assets/`.

The earlier team planning outline remains in `ms2-slides.md` as historical
notes; the eight-slide HTML and PDF above are the presentation to use.
