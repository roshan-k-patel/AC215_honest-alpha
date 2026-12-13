# Overview

Honest Alpha runs a search for return-predicting signals on a server and keeps a count of every test the search makes. This page says what the server guarantees and points you to the page you need.

## What it is

A language model proposes ideas and chooses checks. Code runs every statistical test through one counted interface and writes each test to a ledger. The t-statistic a result must reach is called the bar. Code raises the bar as the count grows, using a two-sided Bonferroni correction at 5%. A result that survives can be checked once on data that was held back from the search.

## What the server guarantees

- **The ledger is append-only for the application.** The application's database role can insert rows into the test, held-back and event tables. It has no permission to update or delete them.
- **The agent runs in its own container with no data and no route to the database.** The pipeline container mounts no dataset files, holds no database credentials and is not on the database's network. Its only path to a statistic is the test interface.
- **Each test is saved before its result is returned.** The test interface writes the ledger row first. If the write fails, the caller gets an error and no statistic.
- **Code reads the count from the ledger and computes the bar.** The model does not report the count and does not set the bar. The same code decides which results pass.
- **Every step of a run is logged.** Each model call, each test and each code decision is one line in the run's transcript. Once a transcript is added to the search index, you can search it by question. [Search the log](search.html) explains when that happens.

## Start using it

- [Quickstart](quickstart.html): start the local stack and finish one investigation. No keys are needed.
- [How it works](how-it-works.html): the seven stages, the counted interface, the bar, the ledger and the held-back check.
- [Prepare your data](data.html): the file format for a dataset and what preparation checks.

## Connect an agent

- [Interface for agents](agents-interface.html): the whole agent interface on one screen, written for an agent to read.
- [Agent guide](agent-guide.html): how to connect over MCP and plan tests within the count.

The MCP endpoint is not public. A deployed install keeps the test interface inside the cluster. The development stack publishes it on the local machine only.

## Run your own

- [Run it locally](run-locally.html): the local stacks, including the overlay that uses a live model.
- [Configuration](configuration.html): the settings each service reads.
- [Deploy](deploy.html): a hosted install.

## Reference

- [HTTP API](api.html): the routes of the web service.
- [MCP tools](mcp-tools.html): the four tools of the test interface.
- [JSON schemas](schemas.html): the request, result and claim formats.

## Evidence

- [Benchmark method](benchmark.html): how the pipeline was tested on datasets with known answers.
- [Benchmark results](benchmark-results.html): the aggregate figures.

## Next

- [Quickstart](quickstart.html)
- [How it works](how-it-works.html)
- [Interface for agents](agents-interface.html)
