# Frontend implementation and focused verification

## Direction

The primary flow is upload → prepared dataset → exploratory investigation → findings and evidence. A completed model run is not a validated finding. The controlled research workflow remains a separate backend integration.

Palette: paper #f7f9fc, surface #ffffff, ink #23334b, blue #244e91, pale blue #e9effa, teal #16695c. Avenir Next / system sans-serif, with tabular numerals for evidence. Left-aligned workspace, restrained sidebar, one prominent upload/start action, readable full-width records. No external fonts, assets, JavaScript packages, or build step.

The initial desktop view shows navigation, the primary action, a short explanation, and recent investigations. Mobile stacks the layout and keeps the primary action visible. Evidence appears next to the finding it supports, with original JSON available separately.

## QA inventory

Course-fit review: retain the existing palette and typography. Add a Test ledger view for shared test counts and hurdles, and expand Evaluation into a readable before/after-holdout table with configuration and denominators. Both consume existing APIs. The overview should name the quantitative researcher and the research decision; it must not imply that the exploratory baseline enforces the planned research discipline. See [the dated review](MILESTONE_REVIEW.md).

- Upload: valid sample accepted by the real generator; missing/bad CSV errors readable; custom column names and optional files supported; duplicate upload remains one dataset.
- Start: real existing baseline launched through the local adapter; duplicate request cannot launch twice; unavailable runner and unknown dataset rejected explicitly.
- Progress: poll actual persisted status; navigating away does not stop the run; refresh recovers the run URL; errors do not erase saved results.
- Findings: claims shown with their producer; null/absent holdout means not evaluated; false, true and missing verdicts distinguished; zero claims is an explicit outcome.
- Evidence: recorded examples labelled as recorded; actual test details, agent rationale, transcript events and JSON export reachable.
- History: dataset and run filtering, empty state, navigation, back/forward, and evidence search.
- Visual: inspect desktop and mobile, upload and findings; keyboard focus and reduced motion; no clipped primary action or horizontal page overflow.

Use focused API cases for the new launch contract and a browser walkthrough for the high-level experience. No broad regression or benchmark campaign.
