# Honest Alpha

Honest Alpha helps a quantitative researcher investigate candidate return predictors and inspect the evidence behind each finding. It records the proposed hypotheses, test specifications, statistical results and final decisions. Shared research accounting raises the significance hurdle as more tests are tried on the same return panel.

The workspace supports upload → preparation → queued investigation → findings → optional reserved-data validation. Opening reserved data freezes the findings and closes further research through the application services for that return-panel/team family. Validation supports persistence of an association; it does not establish causality or recommend a trade.

## Run the application

Install Docker with Compose v2, then run:

```sh
make ms4-up
```

Open **http://127.0.0.1:18770/workspace.html**. The frontend and API share that address; the landing page is at `/`, the docs are at `/docs` and the interactive API reference is at `/api-reference`. Use **Start with a dataset → Use the synthetic sample dataset → Prepare dataset → Start investigation**. A completed investigation with valid findings offers **Freeze findings and evaluate holdout**.

The default uses deterministic model responses with real preparation, statistics and PostgreSQL accounting. It needs no model key, private market data or manual configuration. The interface labels this mode. Startup applies the additive database migration before launching the application, including on an existing local volume. `make ms4-down` stops services and retains their data.

For real model execution, use the [live-model setup](docs/ms4/README.md#real-model-mode). Credentials stay outside Git and the browser. The stack binds to loopback and is intended for trusted local use.

## Product documentation

- [Workspace setup and usage](docs/ms4/README.md)
- [Application design, data flow and API contracts](docs/ms4/design.md)
- [Reserved-data policy, persistence and recovery](docs/holdout.md)
- [Tests, coverage and CI](docs/ms4/testing.md)
- [Kubernetes deployment, scaling and recovery](deploy/kubernetes/README.md)
- [Evaluation method and interpretation](docs/ms4/evaluation.md)
- [Data versions and service mounts](docs/data-versions.md)
- [Documentation index](docs/README.md)

![Workspace with a separate reserved-data validation result](docs/images/holdout-validation.png)

## Components

| Location | Responsibility |
|---|---|
| [src/api](src/api/README.md) | Uploads, preparation, workspace, queue publication, history, validation and export |
| [src/harness](src/harness/README.md) | Fixed sequence of hypothesis, design, execution, audit, robustness, conditional checks and claims |
| [src/test_interface](src/test_interface/README.md) | REST/MCP statistical service, repeat handling, shared counts and append-only records |
| [src/generator](src/generator/README.md) | Input validation, chronological preparation and reproducible planted-signal evaluation suites |
| [src/scorer](src/scorer/README.md) | Benchmark scoring against planted truth and paired comparison records |
| [src/baseline](src/baseline/README.md) | Reference agent for evaluation |
| `db/` | PostgreSQL schema, application-role permissions and additive migrations |
| `tests/e2e/` | Browser and container workflow checks |

The research worker receives metadata and tool results; it has no prepared-data mount or database credentials. The API and statistical service enforce the local workflow. Administrators and scripts with direct data access remain outside that application boundary.

## Validate changes

```sh
make ms4-up
TEST_DATABASE_URL=postgresql://app:local-demo-app@localhost:15432/honest_alpha make ms4-check
make ms4-e2e
```

Host test tools are `uv`, Python, Node.js/npm and Docker. CI enforces at least 70% line coverage for each deployed backend package and for all backend code combined, including reference-agent adapters. It exercises the browser workflow in Compose and Kubernetes. Browser tests open the sample's reserved data, so run them against a dedicated verification environment; see the [testing instructions](docs/ms4/testing.md).

The [generator](src/generator/README.md), [suite tools](scripts/README.md) and [scorer](src/scorer/README.md) provide reproducible benchmark evaluation. Model quality is assessed separately from software correctness. A passing build or deterministic demonstration does not establish predictive accuracy.

## Development

Use `make help` for service and evaluation commands. `compose.yaml` supports the configurable service workflow; `compose.ms4.yaml` supplies the self-contained local application. [Contribution rules](CONTRIBUTING.md) cover review, dependency ownership, data and secrets. Releases identify a full commit SHA. The configured deployment workflow tests and deploys merges to `main`; cloud identity and infrastructure must be provisioned before enabling a release.
