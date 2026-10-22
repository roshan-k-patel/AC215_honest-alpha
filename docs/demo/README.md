# Milestone 2 demo and team preparation

**Branch:** `feat/ms2-demo`

**Application baseline:** `88250ffc22e76c8b80b80e4282e37f3d890927a8`

**Course:** Advanced Practical Data Science

This branch packages the presentation, a repeatable walkthrough, sample inputs,
recorded real-model evidence, and preparation material for every team member.

## Read in this order

1. **Everyone:** [Team guide](TEAM_GUIDE.md), including the Q&A questions. Be able
   to explain the whole project, then open the linked implementation files.
2. **Presenter/operator:** [Runbook](RUNBOOK.md), then rehearse all three demo steps.
3. **Present:** [Five-slide deck](../slides/milestone2.html). Download/open it in
   Chrome; GitHub's file view displays source. Arrow keys navigate, N shows notes,
   O opens the three optional Q&A slides.
4. **Check the evidence:** [Verification](VERIFICATION.md) and [bundle manifest](manifest.json).

Watch the [93-second narrated walkthrough](recordings/index.html), then check
the [rubric mapping](RUBRIC_CHECKLIST.md). The recording has spoken narration, a written
transcript and a link to the actual model-generated code and execution log.

Read the [first-principles value audit](VALUE_AUDIT.md) before making claims about
scientific confidence or harness improvement. It includes reproducible stress
probes, the distinction between planted-identity recovery and useful prediction,
and the decisions needed for a defensible product.

## Commands from the repository root

```sh
python scripts/demo.py check       # offline: validate bundle hashes and headline numbers
python scripts/demo.py stage       # load original recorded runs into ignored data/runs/
python scripts/demo.py doctor      # read-only: app/recorded-evidence prerequisites
python scripts/demo.py rehearse    # real upload + counted tests + recorded run visibility
python scripts/demo.py rehearse --retrieval  # also live embeddings and source retrieval
python scripts/demo.py agent --retrieval     # fresh real model + ingest/query, using the built baseline image
python scripts/demo.py doctor --full        # additionally require canonical suite and model key
```

`rehearse` writes a report to `data/demo/rehearsal.json`. It uses the real local
API and Postgres, adds demo test rows, and never resets the database. Repeating it
checks duplicates against the existing family rather than assuming a clean count.
`--retrieval` may incur embedding API charges. `agent` launches a fresh real coding
agent in Docker, may incur model API charges, and writes a new run directory and
`data/demo/agent.json`. It inherits an existing `OPENAI_API_KEY`/`LLM_API_KEY` in
memory or uses `LLM_API_KEY` in the existing private secrets file. It never writes
a credential file. It does not produce a benchmark holdout verdict for a user upload.

Ports are read from `.env`, with `--api-url` / `--ti-url` overrides. Default secrets
location is `../secrets/honest-alpha.env`; `doctor --secrets-file <existing-path>`
checks a different private file without printing it.

## What is included and what stays external

Included: synthetic upload CSV/dictionary/hypotheses, slides and source, generated
analysis scripts and original logs, three recorded run folders (including the
fresh rehearsal run), the canonical v2 scorecard, a browser walkthrough recording,
retrieval examples, and setup/recovery instructions.

External: Docker, uv, API credentials, and authenticated DVC access for a **fresh
canonical benchmark execution**. Keys and the private suite/returns never enter
Git. The upload/counting/recorded-run/retrieval demonstration can run without
fetching the canonical suite. The full benchmark command requires that suite.

## Evidence labels

- **Live in the rehearsal:** browser upload and preparation, two fresh real
  coding-agent investigations, independent counted-test calls, and a new query
  over real embeddings in Postgres. See [verification](VERIFICATION.md).
- **Recorded when replayed:** saved user-upload model runs and the benchmark
  verdict. Staging preserves their IDs, bytes and original metadata. It does not
  create a new model run or re-score the benchmark.
- **Planned:** connected controlled harness, mandatory counted execution,
  protected product validation, evidence memo, and the UI analysis button.

The older user-upload recording has `code_commit=null` in its original metadata. A dated
local verification recorded checkout `36d0672`; the missing field stays missing.
The v2 recording itself records `36d0672`. The application code on this branch
starts from `88250ff`. Do not describe old model calls as having run at the new
branch commit.
