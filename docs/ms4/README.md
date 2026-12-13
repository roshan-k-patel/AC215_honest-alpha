# Research workspace

A quantitative researcher uploads a monthly firm/predictor/next-return panel, runs a controlled investigation and reviews findings alongside the exact tests and decisions. The output helps decide which predictors deserve further research; it is not a trading recommendation.

## Local startup

```sh
make ms4-up
```

Only Docker with Compose v2 is required to run the application. Open **http://127.0.0.1:18770/workspace.html** (the landing page is at `/`); the docs are at `/docs` and the generated API reference is at `/api-reference`. Startup creates a fresh database or applies the additive holdout-results migration to an existing local database. It does not reset the recorded history. `make ms4-migrate` applies that migration independently.

`make ms4-down` stops services and retains uploads, prepared data, investigations and the database. Use `MS4_PORT` and `MS4_DB_PORT` to override the loopback ports. A separate `COMPOSE_PROJECT_NAME` gets separate data volumes.

## Primary workflow

1. Select **Start with a dataset**. Upload a CSV with optional dictionary/hypotheses, a standard ZIP bundle, or the synthetic sample.
2. Prepare the dataset. Inspect validation errors, candidate definitions, chronological research/embargo/holdout split and prior research-family looks.
3. Start an investigation. Follow its saved progress, stage records and counted tests. Failed and interrupted work is explicit and is not silently replayed.
4. Review each candidate's disposition and the final findings. An untested or rejected candidate is not evidence of no underlying effect.
5. For a completed investigation with valid, nonempty findings, choose **Freeze findings and evaluate holdout**. This opens reserved data once and closes further research calls and launches for that return-panel/team family.
6. Inspect the separate validation result and frozen receipt. Export preserves the original research claim and its separate `holdout_validation` record. Repeated validation requests retrieve the same receipt.

A failed or interrupted reserved-data evaluation consumes access and withholds partial statistics. It must not be automatically rerun. The [holdout policy](../holdout.md) explains eligibility, correction, persistence and operational boundaries.

## Deterministic mode

The default uses fixed model responses with real data preparation, statistical computations, HTTP/MCP calls and PostgreSQL persistence. It needs no credentials and makes no paid model calls. The interface identifies this mode. It demonstrates application behavior, not model accuracy.

## Real-model mode

The live overlay uses the same controlled worker and statistical service. Supply credentials through your shell or a private environment file outside the repository. For OpenRouter, set `LLM_MODEL=openrouter/openai/gpt-4.1-mini`, `LLM_BASE_URL=https://openrouter.ai/api/v1`, and `LLM_API_KEY` privately. For another OpenAI-compatible provider, configure its model and base URL. Anthropic models use `ANTHROPIC_API_KEY` and the `anthropic/` model prefix.

```sh
make ms4-migrate
# Set the provider's model and credentials privately before starting the overlay.
GIT_COMMIT=$(git rev-parse HEAD) docker compose -f compose.ms4.yaml -f compose.ms4.live.yaml up -d --build --wait
```

Only the worker receives provider credentials. The API receives the selected model name. Each queued job pins its model and has an eight-minute harness cap and nine-minute outer worker timeout. Wait for active investigations to finish before changing modes. `make ms4-up` restores deterministic mode while retaining history.

## Scope

The local queue has one worker. Request IDs deduplicate publication; active work found during worker restart is preserved as interrupted, never silently replayed. Research-family counting follows exact return-panel identity plus team; partially overlapping panels are not automatically merged.

The worker has no prepared-data mount, database credentials or database-network membership. The statistical service has the prepared volume but enforces research-month restrictions and shared closure after holdout access. The API owns reserved-data evaluation. This is a trusted local application, not a raw-data sandbox or an authenticated multi-user cloud service.

[Design and contracts](design.md) · [Testing](testing.md) · [Evaluation](evaluation.md) · [Holdout policy](../holdout.md).
