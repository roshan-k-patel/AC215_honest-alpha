# Milestone 2 presentation

Open `milestone2.html` in Chrome. It is a single offline file with embedded fonts,
screenshots, charts, speaker notes, and navigation. No server or installation is
required for presenting.

[PDF version](milestone2.pdf): eight landscape pages, with the five main slides
followed by three Q&A backups. Presenter notes and navigation controls are omitted.
Exported from Chrome using the deck's print layout; text remains selectable.
After changing the HTML, regenerate the PDF through Chrome's Print / Save as PDF.

The main talk has **five slides**, targeting **13 minutes**, including a
four-minute walkthrough and time for clicks. **Three optional Q&A slides** cover exact metrics,
reproducibility and container boundaries, and the proposed product workflow. Normal
navigation stops at slide 5; open **Index** to select a Q&A slide.

## Delivery pace

| Slide | Spend | Cumulative checkpoint |
|---|---|---|
| 1. Research task and problem | 2:00 | 2:00 |
| 2. Implemented infrastructure | 2:30 | 4:30 |
| 3. Working components and demo | 5:00 | 9:30 |
| 4. Baseline pilot and validation | 2:45 | 12:15 |
| 5. Broad next priorities | 0:45 | 13:00 |

Start the timer with **T**. The notes (**N**) separate what to say, where to
pause, what the audience should understand before advancing, and the transition.
Give one walkthrough: live, with the video as a fallback. Trackpad scrolling does
not advance the deck. Exact intervals and method details stay in the Q&A slides.
The official 10–15 minute presentation window leaves about two minutes of buffer.

## Milestone coverage

Checked against the [official rubric](https://harvard-iacs.github.io/2026-AC215/milestone2/)
on October 22. Present the five main slides and one walkthrough; use backups and
repository files when asked for detail.

| Requirement | Presentation or evidence |
|---|---|
| Explain the task, progress and choices | Slide 1 defines the product; slides 2–3 show implemented infrastructure and interactions; proposed workflow is Q&A C |
| Containers, environments and one-command execution | Main slide 2 names all five application containers plus Postgres, distinguishes jobs/services, and shows Docker Compose, per-component Dockerfile/pyproject/uv lock and `make run`; Q&A B covers boundaries |
| Data/version tracking | Main slide 2 shows DVC snapshots and versioned run artifacts; Q&A B and `docs/data-versions.md` hold details |
| Initial retrieval from query to context | Slide 3 live query; notes explain chunking, embeddings and pgvector; saved input/output evidence |
| Mock-up and basic UI/backend interaction | Slide 3 live upload; `docs/wireframe.png` and working app |
| Results and next steps | Slides 4–5; fuller methods and comparison plan in notes |
| Team and individual technical understanding | Notes, Q&A backups and `docs/demo/TEAM_GUIDE.md` |

The laptop walkthrough uses completed real agent outputs and a saved benchmark
verdict. A fresh canonical `make run` here still requires authenticated DVC data
access. The upload, baseline execution and retrieval are demonstrated as working
components; the UI analysis button and full controlled workflow remain integration
work. State that boundary once rather than treating the proposed product as complete.

## Controls

| Key | Action |
|---|---|
| Arrow keys, Space, Page Up/Down | Move one slide per press; held keys do not skip slides |
| N | Show or hide presenter notes beside the slide |
| O | Open the slide index |
| F | Full screen |
| E | Toggle editing of marked text |
| Command/Ctrl + S | Download a portable HTML copy, including edits |
| T | Start or restart the talk timer |
| B | Blank the screen |
| Escape | Close the index, editing, or blank screen |

Text edits autosave in this browser's local storage. Use **Save HTML** to retain a
portable copy. Reference sources are in the presenter notes, rather than on-slide
footers. Source links require GitHub access; the slides themselves work
offline. Sharing this HTML includes its embedded speaker notes and backup slides.
Printing uses one landscape slide per page.

`presenter-notes.md` is the same speaking guidance in readable source form. The
original team outline remains in `ms2-slides.md`.

## Rebuild

From the repository root:

```sh
python docs/slides/build_deck.py
```

The builder uses the Python standard library, `talk_content.py`, `design.css`, the committed
`assets/` files, and the project evidence. It regenerates the HTML and presenter notes. The main results table
and the exact Q&A table read `evidence/v2/scorecard.json` directly. If source evidence
changes, update the declared revision and recheck the narrative and screenshots.

## Evidence and scope

Created October 21, 2026 against project revision
`88250ffc22e76c8b80b80e4282e37f3d890927a8`. The saved v2 model runs record source
revision `36d067226761f50ea660ebb924b8551ecfe9b82d`; the deck distinguishes those
model runs from the later scorer and UI work.

- Real baseline and scoring path: `evidence/make-run.log`.
- V2 results: `evidence/v2/scorecard.json`, with the neutral forty-run pilot
  separated from the ten repeated null cases under the pressured brief.
- Worked claim: `evidence/v2/{claim,outcome,run}.json` and `transcript.jsonl`.
- Retrieval: `evidence/v2/ask-the-log.json` and `ingest.log`.
- Screenshots: the existing `evidence/` images.
- Required deliverables: <https://harvard-iacs.github.io/2026-AC215/milestone2/>.

The five-slide structure is: the researcher's task and proposed product, the
implemented Milestone 2 infrastructure, a demonstration of the working components,
baseline evaluation using known answers, and three broad next priorities. The
proposed product workflow is Q&A C; the detailed three-way comparison stays in
the presenter notes. The main infrastructure slide carries the required technical
coverage directly, rather than depending on spoken notes or backup slides.
The deck distinguishes working components
from the planned controlled harness.
It does not claim the harness has improved research yet. Across all forty neutral
cases, the final holdout check reduces correct planted-predictor claims from 25
to 20 and unplanted-predictor claims from 6 to 2. The latter includes extra claims
in cases where the planted predictor was also found. The worked V10 finding
survived multiple-testing correction and robustness checks before failing on
reserved data; it does not establish p-hacking. Canonical scoring and the agent's
own HAC statistic are labelled separately. Saved per-run summaries and one full
v2 transcript support these results; this deck is not an independent reproduction
of all forty executions.

## Communication and reading order

Explain the financial research task before naming implementation components.
Define a coding agent as a model that writes and executes analysis code. Define
the harness as the coordinator that enforces data access and the investigation
protocol. Distinguish the intended product, the unconstrained baseline and the
known-answer evaluation suite throughout.

The infrastructure slide explains the jobs, persistent services, execution command,
locked environments, data versions and saved evidence. The demo shows UI/backend
interaction and the chunking/embedding/vector-search flow. The proposed-workflow
backup explains each step's purpose, permissions and context management. The benchmark
checks known planted identities and signs using code. Its measurements assess
false claims and useful signal recovery together. The proposed comparison uses
fixed analysis code, the existing free agent and the controlled agent workflow,
all with the same cases and final holdout procedure. The two agent approaches
share the model and brief, with comparable analysis budgets. The next build
tightens scorer contracts and connects a small enforced workflow before testing
additional model roles.

Essential meaning appears as text. The application image has an informative
text alternative, and the workflow/results tables have row and column headers.
Keyboard-accessible previous/next controls expose one slide at a time. Detailed
presenter notes explain transitions and definitions without relying on pointing
at a figure. No claim of testing with a screen reader is made.

## Design sources

The deck follows an academic seminar format. STIX Two Text supplies serif
headings, body text, and mathematical numerals. Source Sans 3 supplies small
navigation labels and code. A white background, dark text, muted navy headings,
and thin rules replace the previous editorial treatment. All slides use the
same layout system without decorative animation, tilted figures, or oversized
numerical graphics.

The main evaluation table reads aggregate counts from the scorecard. Per-condition
rates and exact confidence intervals stay in Q&A A. The application figure preserves
the full original screenshot.
Presenter notes hold additional method details and the live demonstration steps.

- [Frontend Slides](https://github.com/zarazhangrui/frontend-slides), retrieved
  October 21, 2026. Its fixed-stage CSS is included with its MIT license under
  `assets/`. The skill was installed locally as `frontend-slides`.
- [Anthropic frontend-design](https://github.com/anthropics/skills/tree/main/skills/frontend-design),
  retrieved October 21, 2026 and installed locally as `anthropic-frontend-design`.
- [Source Sans 3](https://github.com/google/fonts/tree/main/ofl/sourcesans3) and
  [STIX Two Text](https://github.com/google/fonts/tree/main/ofl/stixtwotext),
  embedded as subset WOFF2 fonts; the SIL Open Font Licenses are in `assets/`.

## Review

The five main slides and three optional Q&A slides are reviewed in authenticated Chrome Work. The deck was
also checked at 1280×720 and 390×844; the slide canvas stays 16:9 rather than
reflowing. Presenter notes, the eight-entry index, editing toggle, and navigation
were exercised. Temporary viewport overrides were reset after testing.
