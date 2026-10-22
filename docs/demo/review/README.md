# Diagnostic probes for the October 22 value audit

These probes expose limitations, not expected successes or a new canonical benchmark. They use the current source, existing synthetic test fixtures, an in-memory test log, and temporary upload/fixture directories. They do not alter original runs, the database, or benchmark evidence.

Run from the repository root after preparing the committed sample upload (so `data/prepared/*/cases/u-9ee3fa9cb1/` exists):

```sh
PYTHONPATH=src/test_interface:src/scorer:src/api uv run --frozen --project src/api python docs/demo/review/probe.py
```

This has no model or embedding API calls. It writes the diagnostic result to ignored `data/demo/value-audit/probes.json`. The checked-in receipt was produced against application source at `02072de`; these docs do not fix the demonstrated issues. The fixture is deliberately modified inside a temporary directory for the identical-predictor experiment. Timing of the fixed scan excludes data loading and is not a fair end-to-end runtime comparison with the agent.

`retrieval-probe.json` is a separate saved response from the real local embedding-backed API. The question asks for evidence of V2's rejection after adjusting for size. The five passages are relevant but mainly contain generic code and duplicated command/output; they do not directly surface the specific V2 numerical decision evidence. This single query does not estimate retrieval accuracy in general.

See `../VALUE_AUDIT.md` for assumptions, interpretation and proposed changes.
