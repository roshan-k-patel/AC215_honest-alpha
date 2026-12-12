# Research workspace frontend

The browser at `/` implements upload, preparation, queued investigation, candidate evidence, reserved-data validation and export. Static HTML/CSS/JavaScript ships in the FastAPI image; there is no frontend build step or external JavaScript dependency.

Use `make ms4-up` from the repository root and open http://127.0.0.1:18770. See [workspace usage](../ms4/README.md), [application design](../ms4/design.md), [API endpoints](../../src/api/README.md) and [testing](../ms4/testing.md).

## User flow

- Upload CSV or a standard ZIP bundle with optional dictionary/hypotheses. Validation errors preserve the form; conflicting research inputs preserve the existing dataset.
- Review row counts, candidates, the chronological split and earlier looks at the same research family.
- Launch the controlled worker and follow saved progress. Mode and model are explicit; deterministic mode does not imply a real-model result.
- Inspect every candidate's disposition, saved pipeline stages, activity, original claim, statistical ledger and model usage. Missing, failed and completed states remain distinct.
- Freeze valid final findings and evaluate reserved data once. Display the separate validation result and frozen receipt. The button is unavailable after access is reserved or completed.
- Export the original research record together with `holdout_validation`. Historical stage wording describes the research decision; the separate validation panel shows the final-check outcome.

History and reload use server records. Repeated launch requests reuse their request ID. Polling retains open events and keyboard focus. Missing records, invalid uploads and malformed transcript lines have visible states. Views support responsive layouts, keyboard tabs and reduced motion.

## Integration

`create_app()` configures `QueueLauncher` when run queues are enabled. The browser submits a registered dataset hash and request ID to `POST /runs`, then reads the run, activity, stages and tests. Statistical calls use the controlled worker's MCP connection; the browser does not receive provider credentials or prepared data rows.

Validation uses GET/POST `/runs/{id}/holdout`. PostgreSQL is authoritative for the one-shot reservation and completion. The [holdout contract](../holdout.md) describes eligibility, replay, failures and service closure.

The benchmark Evaluation and Experiments views consume the maintained scorer's outcomes and paired comparisons. They keep models/configurations, invalid coverage, false-claim rates and detection separate. Neither a benchmark score nor a completed research run is a trading recommendation.
