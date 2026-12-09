# Honest Alpha: arrival, research, review

The product has three distinct experiences. The root URL introduces what Honest Alpha does. The research library helps a returning researcher resume an investigation. A saved report puts the selected candidate, measured evidence and independent validation together in its first desktop viewport.

## Design direction

Reviewed the live public sites on December 9, 2026:
- [Hebbia](https://www.hebbia.com): cinematic architecture and a clear separation between the public introduction and the working product.
- [Harvey](https://www.harvey.ai): strong editorial typography and space around the primary message.
- [Legora](https://legora.com): immersive imagery with a concise value proposition.

Original implementation and artwork, with no copied logos, customer claims, source code or site assets. Mineral blue, white, slate and a restrained brass detail connect the imagery to the evidence view. System Iowan/Baskerville/Palatino serif typography contrasts with Helvetica/Arial controls; no remote fonts or runtime image service.

## Information architecture

- **Home (`#home`, default):** the value proposition, preparation → research → validation sequence, start action and a link to an actual saved report when one exists.
- **Library (`#overview`):** resume an active or completed investigation, then search/filter the research archive. Run completion and validation remain separate.
- **Prepare (`#new`, `#dataset/:hash`):** upload data and optional context, inspect predictors and the research/embargo/holdout split, then launch.
- **Review (`#run/:id`):** retained-candidate selector; large candidate name and rationale; actual signed research/holdout t statistics on a shared zero-centered scale; independent validation and family accounting alongside. Evidence trail, activity and provenance are secondary reading modes in the same report.
- **Research tools:** ledger, record search, benchmarks and experiments in a disclosure menu. Earlier direct console links continue to resolve.

The report does not treat a t statistic as a return or probability. Missing, failed, inconclusive and unperformed validation remain distinct. Demo/model limitations are disclosed above the report. Freezing claims still requires explicit confirmation and closes further research for the family. No accounting, authentication or backend contracts changed.

## Artwork and reproduction

- `static/art/observatory.webp`: original AI-generated architectural image. Prompt: a monumental modernist observatory over a coastal financial city at blue hour, steel/glass/mineral blue/amber light, dark left-side negative space, no people, text, logos or graphs. Generated via the image-generation tool after the CLI model endpoint returned unavailable; compressed locally to WebP.
- `static/art/evidence.webp`: original Blender/Cycles render with optical ring, separated glass layers, porcelain specimens and brass reserved layer. It is decorative, not plotted research data. The landing caption makes that explicit.
- Reproduce the Blender image with `blender -b --python docs/design/render_evidence.py`. Geometry, materials, lights, camera and fixed random seed are in source. Rendered in Blender 5.3.1 at 1400×1000, 48 samples with denoising.

## Review and checks

Isolated local stack: `COMPOSE_PROJECT_NAME=honest-alpha-ui-review MS4_PORT=18790 MS4_DB_PORT=15439 docker compose -f compose.ms4.yaml up --build -d --wait`.

Browser tests: `COMPOSE_PROJECT_NAME=honest-alpha-ui-review MS4_PORT=18790 MS4_DB_PORT=15439 MS4_BASE_URL=http://127.0.0.1:18790 npm run test:e2e`.

Tests exercise actual upload, counted statistical work, holdout cancellation/completion, persistence after restart, refusal to research a closed family, filtering, keyboard candidate/tab selection, inconclusive validation, mobile containment, landing-to-report navigation, art loading and first-viewport evidence/decision placement. A browser-only second-candidate fixture checks selection. Each real upload test positively rescales synthetic returns to create a fresh family; it never reopens an earlier frozen family.

Local development does not change the currently deployed GKE app. Publication is a separate deployment action.
