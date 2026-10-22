# Milestone 2 demo and team preparation

**Branch:** `feat/ms2-demo`

**Application baseline:** `88250ffc22e76c8b80b80e4282e37f3d890927a8`

**Course:** Advanced Practical Data Science

This branch packages the presentation, a repeatable walkthrough, sample inputs,
recorded real-model evidence, and preparation material for every team member.

**On Saul's presenting laptop:** open Docker Desktop, then double-click
**Demo.command** in the repository. Open **http://127.0.0.1:18767** in Chrome Work.
See the [laptop instructions](ON_THIS_LAPTOP.md) for the exact startup and recovery.

## Read in this order

1. **Everyone:** [Four-minute demo script](DEMO_SCRIPT.md): the exact actions,
   spoken explanation and fallback for the presentation.
2. **Presenter/operator:** [Runbook](RUNBOOK.md) for setup, then rehearse the script.
3. **Present:** [Six-slide deck](../slides/milestone2.html), [PDF](../slides/milestone2.pdf), [presenter notes](../slides/presenter-notes.md). Download/open the HTML in
   Chrome; GitHub's file view displays source. Arrow keys navigate, N shows notes,
   O opens the slide index. Every slide is part of the presentation.
4. **Prepare for questions:** [Team guide](TEAM_GUIDE.md), then the linked code.
   [Verification](VERIFICATION.md) and the [bundle manifest](manifest.json)
   document the actual checks and saved evidence.

Watch the [four-minute narrated walkthrough](recordings/index.html), then check
the [rubric mapping](RUBRIC_CHECKLIST.md). The recording has spoken narration, a written
transcript and a link to the actual model-generated code and execution log.

The [first-principles value audit](VALUE_AUDIT.md) is optional background for
later product and evaluation work. Its proposals are not additional Milestone 2
demo requirements.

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
