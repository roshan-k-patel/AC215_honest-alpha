# Honest Alpha

Honest Alpha runs an AI agent's search for return-predicting signals on a server that counts every statistical test. The t-statistic a result must reach rises with the count. A result that survives gets one check on data held back from the search.

[Live site](https://honest-alpha-api-545275608783.us-central1.run.app) · [Docs](https://honest-alpha-api-545275608783.us-central1.run.app/docs/) · [Quickstart](https://honest-alpha-api-545275608783.us-central1.run.app/docs/quickstart.html) · [For agents](https://honest-alpha-api-545275608783.us-central1.run.app/docs/agents-interface.html)

## Why it exists

An agent can try hundreds of signals and report the one that looks best. The reader cannot tell how many were tried, so a t-statistic of 2 means little. Honest Alpha keeps the count on the server, where the agent cannot change it.

## What it guarantees

- **Every test is counted.** The agent has no access to the data. Its only path to a statistic is one interface, which saves each test before it returns the result.
- **The record is append-only.** The application's database role can add rows to the ledger. It cannot update or delete them.
- **The bar rises with the count.** Code reads the count from the ledger and sets the bar with a two-sided Bonferroni correction at 5%. One test needs 1.96. Ten tests need 2.81.
- **One check on held-back data.** The latest months are kept out of the search. Running the check freezes the findings and closes the dataset to further tests.
- **Every step is logged.** Each model call, test and code decision is in the run's log, and the log can be searched by question.

## Quickstart

You need Docker with Compose v2 and `make`. No API key is needed: a fixed stub stands in for the model, while the data preparation, the tests and the ledger are real.

```bash
make ms4-up
```

Open <http://127.0.0.1:18770/workspace.html>, then:

1. Select **New investigation**, then **Use synthetic data**.
2. Select **Prepare dataset**.
3. Select **Start investigation** and wait for the status to read "Completed".
4. Open **Findings** to see what passed, the number of tests counted and the bar that was applied.

Stop the stack with `make ms4-down`. Your runs and the ledger are kept.

The [quickstart](https://honest-alpha-api-545275608783.us-central1.run.app/docs/quickstart.html) covers each step, the held-back check and the command-line upload. To use a live model, see [Run it locally](https://honest-alpha-api-545275608783.us-central1.run.app/docs/run-locally.html).

## How a run works

Every run goes through the same seven stages. A model decides in four of them. Code decides in the other three.

| # | Stage | Who decides | What happens |
|---|---|---|---|
| 1 | Hypothesis | Model | Names the variables to test and a direction for each, before seeing any result |
| 2 | Design | Model | Sets how each one is tested. Code freezes the plan |
| 3 | Execution | Code | Sends each planned test to the counted interface |
| 4 | Audit | Model | Keeps or rejects each result that cleared the bar |
| 5 | Robustness | Model | Picks further checks from a fixed menu. Each one is counted |
| 6 | Conditional | Code | Tests each remaining claim net of the others |
| 7 | Claim | Code | Applies the final bar and writes the claim from the stored results |

More in [How it works](https://honest-alpha-api-545275608783.us-central1.run.app/docs/how-it-works.html) and [Counting rules](https://honest-alpha-api-545275608783.us-central1.run.app/docs/counting-rules.html).

## Connect your own agent

The counted interface is an MCP server with four tools.

| Tool | What it does | Counted |
|---|---|---|
| `run_test` | Runs one test and returns the statistic, the count and the bar | Yes |
| `list_datasets` | Lists the datasets available to test | No |
| `get_test_count` | Returns the count and the bar for a dataset | No |
| `get_interface_settings` | Returns the limits in force | No |

The development stack (`make up`) serves it at `http://127.0.0.1:8001/mcp`. The hosted site does not expose it. See the [agent guide](https://honest-alpha-api-545275608783.us-central1.run.app/docs/agent-guide.html) and the [MCP tools reference](https://honest-alpha-api-545275608783.us-central1.run.app/docs/mcp-tools.html).

## Evidence

We tested three setups on 280 synthetic datasets with known answers, using two models. The figures below are for the larger model.

| | Free agent | Agent with written rules | Honest Alpha |
|---|---|---|---|
| Runs that state how many tests were run, of 280 | 37 | 264 | Every run |

| 120 datasets with nothing to find | False claims |
|---|---|
| Honest Alpha's runs as they ran, with the bar rising | 9 |
| The same runs replayed with the bar fixed at 1.96 | 47 |

The [benchmark results](https://honest-alpha-api-545275608783.us-central1.run.app/docs/benchmark-results.html) give every figure, including the comparisons the pipeline did not win, and the limits of the study. The [method](https://honest-alpha-api-545275608783.us-central1.run.app/docs/benchmark.html) explains how the datasets were built.

## Repository layout

| Path | What it holds |
|---|---|
| `src/api` | Web app and HTTP API: uploads, data preparation, runs, the held-back check, log search |
| `src/test_interface` | The counted interface (MCP and REST), the count and the ledger writes |
| `src/harness` | The seven-stage pipeline and the worker that runs it |
| `src/generator` | Upload checks, the split into search and held-back months, benchmark datasets |
| `src/scorer`, `src/baseline` | Benchmark scoring and the comparison agents |
| `db/` | Postgres schema, role permissions and upgrades |
| `deploy/` | Kubernetes manifests and deploy scripts |
| `docs/site/` | Source of the docs served at `/docs` |
| `tests/e2e/` | Browser tests |

## Development

```bash
make help        # every command
make ms4-check   # lint, backend tests and coverage (needs the stack's database; see the testing guide)
make ms4-e2e     # browser tests against the running stack
make docs-site   # rebuild the docs after editing docs/site/*.md
```

Merges to `main` are tested and deployed by CI. See the [testing guide](docs/ms4/testing.md), the [deploy guide](https://honest-alpha-api-545275608783.us-central1.run.app/docs/deploy.html) and the [contribution rules](CONTRIBUTING.md).

## Team

Roshan Patel, Brandon Li and Saul Richardson. Built for Harvard AC215.
