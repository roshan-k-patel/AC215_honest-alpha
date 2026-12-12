# Application design

## User and primary flow

The primary user is a quantitative researcher evaluating candidate return predictors. Input is a CSV of firm identifiers, monthly dates, numeric predictors and next-month returns, plus an optional dictionary and hypotheses. Output is a research record: candidate findings, directions, stage decisions, counted tests, model usage and a clear holdout-validation status. Scale at this milestone is one local worker and one investigator at a time; queued requests run serially.

The original [wireframe](../wireframe.png), [screens 1–2](../images/wireframe-screens-1-2.png), and [screens 3–4](../images/wireframe-screens-3-4.png) show the earlier design. The implemented workspace keeps that upload/preparation/investigation/review flow, and adds dataset history, a test ledger, pipeline stages and export. The current validation view is shown below.

![Earlier wireframes: upload and preparation](../images/wireframe-screens-1-2.png)

![Earlier wireframes: investigation and results](../images/wireframe-screens-3-4.png)

![Implemented investigation workspace](../images/holdout-validation.png)

1. Investigations: first-use empty state or searchable prior runs.
2. New investigation: sample or CSV upload; optional metadata; validation errors keep the form editable.
3. Dataset: preparation summary, research/embargo/holdout split, prior family looks and launch mode.
4. Run: progress polling, final findings, explicit failed/interrupted states, stage details and source records.
5. Ledger/history: shared research family counts persist across investigations. Export preserves claim, run, tests and the separate reserved-data validation receipt.
6. Validation: freeze the final findings, evaluate reserved months once, and retain the closed-family receipt.

## Solution architecture

```mermaid
flowchart LR
  User[Quantitative researcher] --> UI[Browser workspace]
  UI --> API[FastAPI: upload, launch, review]
  API --> Prep[Generator: validate and prepare]
  API --> DB[(PostgreSQL registry and append-only test ledger)]
  API --> Queue[(Atomic file queue and run artifacts)]
  Queue --> Worker[Controlled harness worker]
  Worker --> Model[Deterministic demo or provider LLM]
  Worker --> TI[Test interface: validate, compute, count]
  TI --> DB
  Prep --> Data[(Prepared research and reserved holdout)]
  Data --> TI
  Worker --> Queue
  Queue --> API
  API --> Validation[Freeze and evaluate reserved data]
  Data --> Validation
  Validation --> DB
```

The browser and API share one origin and container image: static HTML/CSS/JS is shipped with the backend, so there is no second frontend build or CORS setup. PostgreSQL has a separate container. A short initialization container sets the named-volume ownership for non-root services. API and test interface join the database network; the harness does not. The harness and test interface share a second network. The harness can call model providers through ordinary outbound networking.

## Request sequence

```mermaid
sequenceDiagram
  participant B as Browser
  participant A as API
  participant P as Preparation
  participant Q as Shared queue
  participant W as Worker
  participant T as Test interface
  participant D as PostgreSQL
  B->>A: POST /datasets (multipart)
  A->>P: Validate, split, write prepared artifacts
  A->>D: Register dataset, case and research family
  A-->>B: dataset_hash and preparation summary
  B->>A: POST /runs (dataset_hash, request_id)
  A->>Q: Publish metadata-only job atomically
  A-->>B: 202 run_id (same ID on retry)
  W->>Q: Claim queued job and mark running
  W->>T: MCP discovery and counting-policy read
  W->>T: MCP run_test: explicit specification
  T->>D: Count/log test; preserve repeat semantics
  T-->>W: Statistic, spec hash, count and hurdle
  W->>Q: Stages, transcript, claim, result, completion receipt
  B->>A: Poll run, then load stages/tests
  A->>D: Read tests using test_interface_run_id
  A-->>B: Findings with linked evidence and holdout status
  B->>A: POST /runs/{id}/holdout
  A->>D: Commit frozen reservation under family lock
  A->>A: Verify prepared content and evaluate reserved months
  A->>D: Append completion or failure
  A-->>B: Separate validation receipt; family closed
```

## API contracts

| Endpoint | Request | Success | Failure / semantics |
|---|---|---|---|
| `GET /health` | none | service version, registry, DB check | Readiness check |
| `GET /capabilities` | none | launch flag, mode, model, sample flag, explanation | Disabled launch is explicit |
| `POST /datasets` | multipart `data`, optional dictionary/hypotheses/column mappings | 201 prepared dataset; 200 identical existing upload | 422 invalid, 409 conflicting metadata |
| `GET /datasets` | none | prepared dataset records | Used to restore navigation on reload |
| `GET /datasets/{hash}/history` | dataset hash | prior family looks and history | Family follows return panel + team |
| `POST /runs` | `{dataset_hash: 64-hex, request_id: UUID}` | 202 `{run_id, existing}` | 404 unknown dataset, 409 invalid state, 503 launcher disabled; unknown fields rejected |
| `GET /runs` | none | merged file/database records | Internal test counter IDs merged into their investigation |
| `GET /runs/{id}` | run id | run, claim, outcome, launch, table, tests | 404 unknown; missing outcome remains null |
| `GET /runs/{id}/tests` | run id | counter id and counted tests | Uses pipeline counter ID |
| `GET /runs/{id}/stages` | run id | saved stage records | Empty for runs without stage files |
| `GET /runs/{id}/activity` | optional event index | bounded transcript window | Includes malformed-line count |
| `GET /runs/{id}/holdout` | run id | eligibility or saved validation receipt | Unavailable, reserved, completed, failed or family closed |
| `POST /runs/{id}/holdout` | run id | frozen one-shot evaluation receipt | 409 ineligible/conflicting snapshot; 503 unavailable; retry reads saved receipt |
| `GET /runs/{id}/export` | run id | downloadable JSON including `holdout_validation` | Original research claim preserved |

Interactive OpenAPI documentation is available at `/docs`. Statistical test contracts remain in `schemas/spec.schema.json` and `schemas/result.schema.json`; final claims in `schemas/claim.schema.json`.

## Code organization

| Location | Responsibility |
|---|---|
| `src/api/api/static` | Workspace views, loading/empty/error states, stage and finding presentation |
| `src/api/api/app.py`, `workspace.py` | HTTP contracts and capability configuration |
| `src/api/api/uploads.py` | Upload validation and preparation orchestration |
| `src/api/api/queue.py` | Idempotent atomic publication, metadata-only inputs |
| `src/api/api/holdout.py`, `holdout_ledger.py` | Eligibility, frozen evaluation and authoritative append-only reservation/completion |
| `src/api/api/runs.py` | Reconcile investigation IDs with test counter IDs |
| `src/harness/harness/worker.py` | Single consumer, timeout, failure receipts and restart recovery |
| `src/harness/harness/pipeline.py` | Hypothesis → design → tests → audit → robustness → conditional → claim |
| `src/test_interface` | Statistical service, MCP surface, persistent counting |
| `src/generator` | Prepared data and reproducible evaluation generation |
| `src/scorer` | Evaluation truth and independent holdout scoring, separate from discovery |

## Failure handling and deployment boundary

The browser retains a launch request ID through uncertain HTTP failures. API restart does not forget its receipt. A worker failure preserves partial artifacts, exposes failure to the UI and does not silently rerun counted tests. Files are written through temporary files and atomic renames. PostgreSQL denies the application role UPDATE/DELETE on statistical log tables. Integration tests exercise real permissions and cross-connection visibility.

A failed or unavailable model produces a failed investigation rather than a successful empty claim. Model credentials are confined to the worker. Local fixtures are public and limited to loopback access. Production authentication, a distributed queue and operational recovery tooling are deliberately not claimed by this architecture.

## Data flow and trust boundaries

```mermaid
flowchart LR
  Upload[Uploaded CSV] --> Prepare[Validate and chronological split]
  Prepare --> Research[Research rows]
  Prepare --> Reserved[Reserved holdout rows]
  Prepare --> Metadata[Metadata and brief only]
  Metadata --> Harness[Seven-stage harness]
  Research --> Service[Statistical service]
  Harness -->|MCP run_test| Service
  Service -->|Durable log before response| Ledger[(PostgreSQL)]
  Service -->|Statistic, count, hurdle, overlap diagnostic| Harness
  Harness --> Records[Stages, candidate dispositions, final claim]
  Records --> UI[Browser evidence and export]
  Reserved --> Validation[API: frozen reserved-data evaluation]
  Validation --> Ledger
  Validation --> UI
```

The prepared volume contains both research and reserved files. The service enforces allowed training months; this is API-level separation, not a physically separate holdout vault. The worker has no prepared-data or database mount. A rejected conditional test does not establish a zero effect; the API now reports predictor overlap and the browser shows candidate-level attrition.

## MCP integration and original contribution

The controlled worker uses the standard MCP client over Streamable HTTP. It discovers `run_test`, `list_datasets`, `get_test_count`, and the new read-only `get_interface_settings` before running. All stage computations and thresholds are unchanged. The MCP adapter enforces the run/case pair, verifies the counting family, and fails without REST fallback or automatic test replay. Test computation, canonical repeat handling, persistent counting, and result logging still live in the existing service.

The model, LiteLLM, MCP SDK, FastAPI and PostgreSQL are dependencies. Our contribution is the constrained sequence of research decisions, externally counted tests, escalating family hurdle, bounded conditional elimination, durable evidence and evaluation. The [holdout policy](../holdout.md) adds a final frozen check with shared service closure. It preserves the original research claim and statistical selection procedure.
