# The Evidence Story

[Open the new MS4 deck](../Honest-Alpha-MS4-The-Evidence-Story.pptx) · [Presenter script](Presenter-Script.md) · [Criteria and Q&A](Coverage-and-QA.md) · [Next sweep proposal](Next-Sweep.md)

![Presentation cover](preview.png)

**20 slides: 18-slide narrative, two Q&A appendices. Planned time: 14:00. No live demo: slides 4–8 walk through a saved investigation with screenshots from the deployed app.** This is a separate presentation; the original `Honest-Alpha-MS4.pptx` and its script are preserved.

The talk begins with the researcher and the hidden cost of search, shows the product and acceptance walkthrough, explains our custom harness and actual GCP architecture, then uses benchmark evidence to motivate the next evaluation.

## Sources and reproduction

The deck contains native editable text, diagrams, tables and two charts with embedded data workbooks. Native speaker notes carry the speaking cues and source links. `build-deck.mjs` contains the authoring source and uses the bundled `@oai/artifact-tool` library plus presentation skill helpers. Set `PRESENTATIONS_SKILL_DIR`, `REPO_ROOT`, and optionally `DECK_BUILD_DIR`; make the artifact package available in Node's module resolution. Run from the repository root. The builder emits a draft and slide PNGs to the build directory; the delivered file additionally passed the presentation finalizer, which adds portable chart workbooks. No dependency installation or model credential is required to recalculate the experiment evidence.

```sh
python3 docs/ms4/evidence-story/analyze_results.py
```

`experiment-records.json` contains only the fields needed to reproduce the presentation's descriptive comparison, including invalid attempts and repeat identifiers. It records the SHA-256 of the original local experiment results and the original plan. `experiment-summary.json` is checked against those records. The raw run folders remain in the original local experiment directory; this compact extract is not a substitute for the full research archive.

`report.png` is the actual application screenshot used in the deck. Cover art comes from the repository's original product artwork. The earlier wireframe is in `docs/images/`. All slide renders were visually reviewed. Package, layout, fonts, notes and embedded chart references passed the finalizer. PowerPoint opened the exported deck; further native inspection was interrupted by the desktop-control connection, so cross-application behavior is not asserted beyond those checks.

## Evidence freshness

The targeted receipt suite passed **44 tests** during this presentation task. GKE inspection found one healthy node and all four workloads running. The HTTPS walkthrough has two successful end-to-end checks from the immediately preceding gateway deployment work. The 86.22% coverage figure is explicitly the submitted baseline, not a new exact-head calculation. No paid model calls were made for this deck, and the public demo's mode was not changed.

## December 9 additions

Slide 14 (originally slide 10) shows the MS3 Weights & Biases settings study (chart exported from W&B run `factorial-screen`; numbers from `docs/ms3-experiment-log.md` and `evidence/ms3/confirm/analysis.md`). Slide 18 (originally slide 14) maps Patrick's MS3 feedback to MS4 work and the MS5 plan. Both were edited directly in the PowerPoint, so `build-deck.mjs` no longer regenerates the delivered file exactly.

### Chronology and presentation clarifications

The W&B screen ran after the design freeze. Earlier development selected ten hypotheses and conditional re-testing; the screen explains those controls and informs the next iteration. The slides and notes briefly identify fixed model replies in the demo, API replica testing on one GKE node, and the four shared seed blocks behind the descriptive MS4 comparison. The expanded tier table and feedback-to-MS4 close remain unchanged.

### Talk track

Every slide's speaker notes, and the matching sections of `Presenter-Script.md`, now have two parts: a few key points to glance at, and a conversational script to read verbatim, split across three speakers with handoffs at slides 9 and 13.

### Screenshot walkthrough instead of a live demo

Slides 4–7 are screenshots of the deployed GKE app, captured read-only (no investigation launched, no holdout opened): prepared dataset `df33aabb…`, the test ledger for `r-2525d8561266`, and the evidence trail and holdout receipt of saved investigation `r-898be5602aff`. Slide 8 lists the passing GitHub Actions jobs from run 48330943163 and what the browser test asserts.
