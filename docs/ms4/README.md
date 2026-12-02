# Milestone 4: reproducible research workspace

A quantitative researcher uploads a firm/month/predictor/next-return panel, starts a controlled investigation, and reviews its findings alongside the exact tests and stage decisions. The decision supported is **which predictors deserve further research**, not whether to trade them. Incoming hypotheses are optional; without them the model proposes candidates from the supplied metadata.

## Start from a clean checkout

Prerequisite: Docker Desktop or Docker Engine with Compose v2, running. From the repository root:

```sh
make ms4-up
```

Open **http://127.0.0.1:18770**. Choose **Start with a dataset → Use the synthetic sample dataset → Prepare dataset → Start investigation**. Open **Pipeline**, **Research record**, and **Run details**; compare the result with **Test ledger** and the dataset's earlier looks. Invalid CSVs show an actionable error and retain the form. An empty workspace offers the sample; progress and failed/interrupted runs are explicit.

The default uses **deterministic model responses** and **real preparation, statistical computation and PostgreSQL persistence**. It requires no secrets, downloaded market data, or manual schema setup, and makes no paid model calls. It demonstrates system integration, not model quality. The interface labels this at launch and in the completed run. The existing registered model experiments are in the Results dashboard, separately labeled and filtered.

`make ms4-down` stops containers and retains data. Starting again keeps uploads, run artifacts and the shared ledger. The defaults bind only to loopback. Ports can be changed with `MS4_PORT` and `MS4_DB_PORT`. The local database passwords in Compose are public development fixtures. Do not expose this unauthenticated development stack to the internet.

## Real model mode

Use the same stack with `compose.ms4.live.yaml`. Supply the existing provider credentials through your shell or a private env file outside the repository. For an OpenAI-compatible model:

```sh
export LLM_MODEL=gpt-4.1-mini
# Set LLM_API_KEY from your private credential store; never commit it.
docker compose -f compose.ms4.yaml -f compose.ms4.live.yaml up -d --build --wait
```

For Anthropic, use `LLM_MODEL=anthropic/<model>` and `ANTHROPIC_API_KEY`. Only the worker receives provider credentials. The API receives the model's name. Each launch is capped at eight minutes; the outer worker timeout is nine minutes. A new investigation in live mode incurs model usage. Returning to `make ms4-up` restores the free deterministic mode without deleting history. Wait for active work to finish before changing modes.

The live smoke completed in 15.6 seconds, with a schema-valid claim, 11 ledger rows (two new counted looks; repeats retained), and $0.0031532 reported usage. It was captured from the MS4 development tree before its final commit, so its original `code_commit` is null; the receipt is preserved as written.

The one-case live smoke in [evidence/live-smoke.json](evidence/live-smoke.json) exercises actual model calls and the same queued workflow. It is not an accuracy estimate. Do not substitute it for the controlled comparison.

## Review the submission

**Start with [Findings and decisions](findings.md)** for the one-minute summary and five-minute explanation. Then inspect the [three demo cases](demo-cases.md), [Q&A appendix](qa.md), and [exportable figures](figures/README.md).

- [Design and API contracts](design.md): users, flows, architecture, sequence, separation of concerns and failure behavior.
- [Testing](testing.md): unit, database integration, browser system tests, CI and coverage.
- [Evaluation](evaluation.md): registered findings, the new fixed-seed component diagnostic, uncertainty and detection loss.
- [Fixed diagnostic plan](evaluation-plan.md), [case-level CSV](evidence/conditional-cases.csv), [summary and intervals](evidence/conditional-summary.json).
- [Feedback and rubric mapping](rubric.md): explicit evidence for each requirement.
- [HTML slides](slides.html) and [PDF slides](slides.pdf). Arrow keys navigate; N shows notes; E edits text.
- [Presentation script](presentation.md): a single 15-minute narrative and Q&A preparation.

## Scope and limitations

This is a local, single-worker queue. Atomic publication and OS file locks prevent duplicate publication and competing workers. Jobs marked running at worker restart are preserved as interrupted and are **not replayed**: their tests may already have been counted. A new request can start a new investigation; research family accounting still carries prior looks forward. No automated repair removes ledger entries.

The controlled worker has no data-volume mount, database credentials, or database-network membership. It only has metadata, output files, schemas, and HTTP access to the test interface. The test interface does have the prepared volume and enforces its existing holdout restriction at the service boundary; this is not a separately mounted holdout vault. The API and worker share output storage, appropriate for this trusted single-host deployment.

The local product reserves later months but does **not automatically run the holdout scorer**. The UI says “Not run.” A completed investigation is not a trading recommendation or independent validation. Authentication, distributed scheduling, object storage, cloud scaling and deployment automation remain MS5 work.

## Substantive follow-up for Patrick's feedback

The same seven-stage method now uses MCP for discovery, statistical execution and final count verification. It retains the existing statistics and thresholds. New evidence explains every candidate's disposition, and retained high-overlap findings explicitly avoid claiming a separately identified effect. Queued live jobs pin their model; interrupted or failed jobs cannot retain a successful status.

Read [the real-model study](live-evaluation.md): 126 paid investigation attempts across two pilots and a 90-run confirmation, with complete receipts and one preserved schema failure. The current audit remains the default because the variant matched all 23 completed paired claim sets. [Live browser receipt](evidence/live-browser-run.json) independently verifies the upload/queue/MCP/model/evidence UI path: 17 seconds, one finding, 11 repeated statistical calls, $0.0031852 recorded usage. Repeats correctly added zero new looks to the existing research family.

For OpenRouter, set `LLM_MODEL=openrouter/openai/gpt-4.1-mini`, `LLM_BASE_URL=https://openrouter.ai/api/v1`, and provide `LLM_API_KEY` through your private environment. Start with the existing live overlay. No key is stored in this repository. The deterministic default remains useful for graders and CI; it is clearly labeled.
