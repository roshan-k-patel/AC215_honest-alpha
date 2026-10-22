# Milestone 2 presentation

**New editorial version:** [v2 HTML](milestone2-v2.html), [v2 PDF](milestone2-v2.pdf)
and [v2 presenter notes](presenter-notes-v2.md). See [the v2 guide](README-v2.md)
for its six-slide story and milestone coverage. The original version below is
preserved for comparison.

Open `milestone2.html` in Chrome. It is a single offline file with embedded fonts,
screenshots, charts, speaker notes, and navigation. No server or installation is
required for presenting.

[PDF version](milestone2.pdf): six landscape pages matching the six presentation
slides. Presenter notes and navigation controls are omitted. Text remains
selectable. After editing the source, rebuild the HTML and regenerate the PDF
through Chrome's print layout.

Every slide is part of one continuous talk. Target **13 minutes 30 seconds**, including one
four-minute walkthrough, explanation and time for clicks.

## Delivery pace

| Slide | Spend | Cumulative checkpoint |
|---|---|---|
| 1. Research task and motivation | 1:45 | 1:45 |
| 2. Investigation and design evaluation | 1:45 | 3:30 |
| 3. Research history, testing controls and architecture | 2:00 | 5:30 |
| 4. Working components and demo | 5:00 | 10:30 |
| 5. Do the discoveries hold up? | 1:45 | 12:15 |
| 6. Evaluate design choices and connect the workflow | 1:15 | 13:30 |

Start the timer with **T**. The notes (**N**) separate what to say, where to
pause, what the audience should understand, and the transition. Give one
walkthrough: live, with the narrated video as a fallback. Trackpad scrolling does
not advance the deck. Exact metric definitions, intervals and operational details
are in [the team guide](../demo/TEAM_GUIDE.md). The official 10–15 minute window
leaves about ninety seconds of buffer.

## Milestone coverage

Checked against the [official rubric](https://harvard-iacs.github.io/2026-AC215/milestone2/)
on October 22. The presentation explains the implemented work and technical
choices; repository files hold the full deliverables.

| Requirement | Presentation or evidence |
|---|---|
| Explain the task, progress and choices | Slides 1–2 define the product, investigation and benchmark; slide 3 explains the implemented architecture |
| Containers and environments | Slide 3 explains each responsibility and its data connections, with fixed container environments; the notes map those roles to actual components, Dockerfiles, pyproject.toml and uv.lock |
| One-command pipeline and data versions | Slide 3 explains single-command execution, versioned data and links from findings to analysis/validation; the notes identify make run and DVC, with docs/data-versions.md and evidence/make-run.log |
| Initial retrieval from query to context | Slide 4 live query; on-slide text explains splitting transcripts into passages, indexing by meaning and returning sources; notes identify the embedding model and vector database |
| Mock-up and basic UI/backend interaction | Slide 4 live upload; docs/wireframe.png and the working app |
| Results and next steps | Slides 5–6; fuller methods and comparison plan in the preparation notes |
| Shared technical understanding | Presenter notes and docs/demo/TEAM_GUIDE.md, with links to code and evidence |

The laptop walkthrough uses completed real agent outputs and a saved benchmark
verdict. A fresh canonical make run here requires authenticated DVC data access.
Upload/preparation, baseline execution and retrieval are working components. The
UI analysis button and full controlled workflow remain integration work.
The architecture shows data and artifact flow: transcript ingestion happens
through a separate API call after execution. It does not imply the baseline can
call the API, database or counted-test service.

## Motivation and design evaluation

The opening explains the researcher's review problem: fast exploration produces
convincing findings, but a final report alone does not expose every failed
attempt or establish independent support. The proposed product preserves prior
research, accounts for repeated testing and makes evidence inspectable.

Slide 2 introduces the test cases as an evaluation for design decisions. Slide 3
connects saved history to reuse of related work and explains the accumulated
multiple-testing hurdle. Slide 5 provides the current baseline; slide 6 shows the
planned loop: change prompts/context/tools/evidence format, rerun matched cases,
compare false claims and true recovery alongside cost and review effort, then
confirm promising changes on fresh cases. Record all relevant versions and hold
unmodified conditions fixed. These design comparisons remain planned.

Source review after pulling feat/ms2-demo: service.py canonical_spec/family_for/run,
log.py family transactions/repeat lookup, generator.stats.bonferroni_hurdle,
api.retrieval.ingest_run/ask and schemas/comparability_key.schema.json. Exact
return-panel/team scope keeps user counts across runs/re-uploads. Retrieval can
find related work; it does not identify approximately overlapping datasets or
replace the exact test ledger. Mandatory agent routing and automatic use of
retrieved history are future integration. The baseline results do not measure
the benefit of either feature.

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
offline. Sharing this HTML includes its embedded speaker notes.
Printing uses one landscape slide per page.

`presenter-notes.md` is the same speaking guidance in readable source form. The
original team outline remains in `ms2-slides.md`.

## Rebuild

From the repository root:

```sh
python docs/slides/build_deck.py
```

The builder uses the Python standard library, `talk_content.py`, `design.css`, the committed
`assets/` files, and the project evidence. It regenerates the HTML and presenter notes. The results table
reads `evidence/v2/scorecard.json` directly. If source evidence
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

The six-slide structure is the research task, the investigation and its
benchmark, implemented architecture, working demonstration, baseline results,
and next priorities. The architecture diagram replaces the old component table;
there are no extra slides after the closing. The deck distinguishes working
components from the planned controlled harness.
Slide 5 walks through a question, a controlled experiment and its design
implication. It first explains the known answers, the agent's access to earlier
months and the independent check on later months, then labels the counts in
plain language. The point is the tradeoff between rejecting false claims and
retaining true findings. The notes explain the same sequence aloud before
moving to the next priorities.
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

The investigation slide establishes preparation, agent execution, recorded claims
and independent checking. The architecture diagram describes responsibilities:
build evaluation data, investigate signals, validate findings, work with datasets,
track research attempts and retain evidence. Its labelled connections explain
which information each responsibility receives and preserves. The notes map
those concepts to the actual components and tools. Container environments,
single-command execution and data versions support the explanation. The demo
shows dataset preparation, an executed investigation, a validation result and
recovery of the original supporting record.
The benchmark
checks known planted identities and signs using code. Its measurements assess
false claims and useful signal recovery together. The proposed comparison uses
fixed analysis code, the existing free agent and the controlled agent workflow,
all with the same cases and final holdout procedure. The two agent approaches
share the model and brief, with comparable analysis budgets. The next build
tightens scorer contracts and connects a small enforced workflow before testing
additional model roles.

Essential meaning appears as text. The application image has an informative
text alternative. The architecture has a textual description of its connections;
the results table has row and column headers.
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
rates and exact confidence intervals are in the team preparation guide. The application
figure is a fresh October 22 capture of the running page in Chrome Work, stored as
assets/application-2026-10-22.png. It shows upload/preparation and the current dataset
with three counted tests across twelve runs and a 2.39 hurdle. The original
evidence/runs-page.png is preserved. The new image is displayed at a larger size
so the current page is easier to inspect.
Presenter notes hold additional method details and the live demonstration steps.

- [Frontend Slides](https://github.com/zarazhangrui/frontend-slides), retrieved
  October 21, 2026. Its fixed-stage CSS is included with its MIT license under
  `assets/`. The skill was installed locally as `frontend-slides`.
- [Anthropic frontend-design](https://github.com/anthropics/skills/tree/main/skills/frontend-design),
  retrieved October 21, 2026 and installed locally as `anthropic-frontend-design`.
- [Source Sans 3](https://github.com/google/fonts/tree/main/ofl/sourcesans3) and
  [STIX Two Text](https://github.com/google/fonts/tree/main/ofl/stixtwotext),
  embedded as subset WOFF2 fonts; the SIL Open Font Licenses are in `assets/`.

## Diagram reading order

Slide 3 uses two arrows for the main sequence only: evaluation data → agent
investigation → independent validation. Reserved-data access is stated in one
sentence. The three supporting responsibilities are grouped below without storage
wires or floating connector labels. Their exact data/API/database relationships
remain in the preparation notes. Repeated decorative rules on the investigation
and experiment step lists are removed; table rules still separate headings and
results.

## Review

All six slides are reviewed in authenticated Chrome Work at 1280×720; the
architecture is also checked at 390×844. The slide canvas stays 16:9 rather than
reflowing. Presenter notes, the
six-entry index, editing toggle and navigation are checked. Temporary viewport
overrides are reset after review. The PDF is checked for six pages and rendered
for visual inspection.
