# Changelog

User-facing changes by milestone, newest first. Each line is one change. Internal refactors and presentation material are left out.

## Milestone 5 (December 2026)

- These docs are served at `/docs`. Each page is also available as Markdown at `/docs/<page>.md`.
- The generated API reference moved from `/docs` to `/api-reference`.
- A landing page is served at `/`.
- The workspace moved from `/` to `/workspace.html`. Old workspace links such as `/#run/<id>` are forwarded to the new address.
- A new page at `/problem.html` describes the problems the method addresses and the benchmark comparison.
- Releases to the Kubernetes cluster run from GitHub Actions on the main branch, with no stored cloud key.
- After each release the deploy job checks `/ready` at the public address.

## Milestone 4 (November to December 2026)

Investigations and results:

- You can start an investigation on an uploaded dataset from the workspace or with `POST /runs`. A queue runs each one through the pipeline.
- Sending the same `request_id` again returns the same run. An interrupted run is marked and is never replayed, because its tests may already be counted.
- The held-back check was added. It freezes a run's claims, records the opening in the ledger before any held-back row is read, and tests each claim once. The counting group is closed to new tests afterwards.
- Lists of investigations show the saved result of the held-back check.
- The workspace was redesigned around candidates, evidence and validation. A run page says what happened to each candidate.
- A finding that was kept as the last remaining candidate now says whether its last check against the other claims passed.
- A finding that overlaps strongly with another predictor carries a warning that its separate effect is not established.
- The pipeline verifies every result it receives from the test interface before it uses it.

Data and interfaces:

- A dataset can be uploaded as one zip that holds `panel.csv` and, optionally, `dictionary.csv` and `hypotheses.yaml`.
- The test interface is also an MCP server, at `/mcp` and over stdio.
- The MCP address is served only when a token is set or the service is declared private.
- The pipeline calls the test interface over MCP.

Operators:

- `make ms4-up` starts the complete local stack with no keys, no `.env` file and no data download. A deterministic stub stands in for the model.
- When `WRITE_ACCESS_TOKEN` is set, every request that changes the workspace needs the operator token. Reads stay public.
- A Kubernetes deployment was added, with persistent storage and checks for scaling and isolation.
- An HTTPS gateway was added in front of the cluster.
- `make ms4-migrate` applies additive database upgrades to an existing local database before the stack starts.
- `make demo-upload` follows one generated dataset through an upload and two investigations.

Benchmark:

- Two vendor coding agents, Claude Code and Codex CLI, were added as reference setups on the development suite.
- The pipeline was run on a third model, gpt-6.1-sol, on the development suite.
- The pipeline can run as a cloud batch job with its own test interface and ledger.

## Milestone 3 (November 2026)

The pipeline:

- The pipeline was added: fixed stages in a fixed order, with every test sent through the test interface.
- A refused test stops a run closed. The run ends with no claim.
- A check was added that tests each surviving claim net of the others and drops a claim whose effect disappears.
- A `two_sided` direction rule was added, which counts a result in either direction. The default stays `pre_registered`. The frozen benchmark design and queued investigations use `two_sided`.
- The test interface accepts `net_of`: a candidate tested net of up to five other candidates. Each such test is counted.

Benchmark:

- New kinds of benchmark dataset were added: a planted signal beside a correlated copy, and two correlated signals.
- The benchmark design was frozen and then run once on 280 fresh datasets, on two models and three setups. See [Benchmark results](benchmark-results.html).
- A third setup was added to the comparison: the free agent with three written rules in its brief.
- A results dashboard was added at `/results.html`, with filters, intervals and a CSV download.
- A replay shows what the pipeline's runs would have claimed with the bar fixed at 1.96.
- An audit of the free agent transcripts reports how many runs stated a test count.

Pages and API:

- The workspace was added as the application's front end.
- The console was added at `/console.html`: one keyboard-driven screen over the same data.
- `GET /datasets/{dataset_hash}/history` returns every counted test on a dataset's returns, run by run.
- `GET /log` takes a `kind` filter for uploaded data or benchmark runs.
- `GET /ask` can be limited to one run with `run`. `GET /ask/index` reports what the search index holds.
- The API can run without Postgres and rebuild its records and search index from files at start.

## Next

- [Overview](index.html)
- [HTTP API](api.html)
- [Benchmark results](benchmark-results.html)
