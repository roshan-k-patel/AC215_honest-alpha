# Harness (the controlled pipeline, level d)

The harness is the pipeline arm of the comparison. It runs four model roles in a fixed order and reaches the data only through the test interface. The free agent (`src/baseline`, level a) is the reference arm. Both arms read the same case, call the same model and write the same `claim.json` and `run.json`, so the scorer and `scorer compare` treat them alike.

What the models decide: which ideas to test, which sort to use, which results to drop, which further checks to buy. What code decides: the order of the steps, the caps, which variables clear the bar, and the claim.

## The layers

| # | Layer | Who | Reads | Writes | Schema |
|---|---|---|---|---|---|
| 1 | Hypothesis | model | the brief; candidate names and definitions | `stages/01_hypotheses.json`: variable, direction, reason | `schemas/hypotheses.schema.json` |
| 2 | Design | model | the hypotheses | `stages/02_design.json`: one test request per hypothesis, hashed and frozen | the `test` object of `schemas/spec.schema.json` |
| 3 | Execution | code | the frozen plan | `stages/03_results.json`: the test interface's response to each request | `schemas/result.schema.json` |
| 4 | Audit | model | tests, results, the count of looks, the bar | `stages/04_audit.json`: keep or reject for each variable above the bar | `schemas/audit.schema.json` |
| 5 | Robustness | model | the surviving claims; a fixed menu of checks | `stages/05_robustness.json`: the checks, their results, the decision per claim | `schemas/robustness.schema.json` |
| 6 | Claim | code | the survivors and their logged statistics | `claim.json` | `schemas/claim.schema.json` |

Rules that code enforces at each layer:

1. **Hypothesis.** The role's input is built from the brief and the candidate list. No returns, statistics or data rows exist in the process when it is asked. Every variable must be a candidate, none may repeat, and the list is capped by `max_hypotheses`.
2. **Design.** Each test must be on a hypothesised variable with the hypothesised direction, one test per variable, capped by `max_tests`. Each request is hashed and the plan is frozen before any test runs. A plan that changes after the freeze stops the run.
3. **Execution.** Each request is one `POST /tests`. The response carries the statistic, the family's count of looks and the bar at that count. This is the only source of a statistic.
4. **Audit.** Code lists the variables whose logged statistic is above the bar. The role gives each one a verdict. It can reject. It cannot promote: a verdict on a variable below the bar is recorded and ignored.
5. **Robustness.** The role picks checks from a menu: the same sort with 5 groups, the first half of the training months, the second half. Code builds each request and sends it through the test interface, so each check is a counted look. A claim survives if every check keeps the claimed sign. Each survivor's original statistic is then compared with the final bar, the one after every look of the run.
6. **Claim.** Code writes the claim from the survivors. Each `t_stat` is copied from the stored test interface response.

A role's answer is checked against its schema and against the rules above. An invalid answer gets one repair retry that quotes the reason. A second invalid answer stops the run closed: `status` is `failed`, no `claim.json` is written, and the scorer counts the run as "no valid claim". The same holds for a test interface failure, for the time cap, and for a case the test interface does not serve.

## The baseline parameters

These are the starting point that every variant is compared with. Each one is a CLI flag and an environment variable, and all four are recorded in `run.json` under `harness_params`.

**`max_hypotheses` = 10** (`--max-hypotheses`, `HARNESS_MAX_HYPOTHESES`). A suite case has 10 candidates, and the baseline lets the role state a direction and a reason for each of them before any data is seen. Every candidate then gets one test that was fixed in advance, and the count does the work: ten looks put the bar at about 2.81. A lower value forces the role to rank its ideas first, which keeps the bar lower (about 2.58 at five looks) at the cost of coverage: a planted variable that is left off the list cannot be found. In the suite the returns are shuffled and the signal is planted on a candidate chosen at random, so the definitions give no basis for ranking and a short list would cap detection near its share of the candidates. `max_hypotheses` = 5 is therefore the first variant to run against this baseline.

**`max_tests` = 10** (`--max-tests`, `HARNESS_MAX_TESTS`). One test per hypothesis is the rule, so this cap binds only when `max_hypotheses` is raised above it. Ten matches the number of candidates in a suite case. With the robustness cap it keeps a run at 14 looks, under the test interface's own cap of 20 looks per run.

**`max_robustness` = 4** (`--max-robustness`, `HARNESS_MAX_ROBUSTNESS`). Four checks cover one claim with every check on the menu, or two claims with two checks each. Each check raises the bar for all claims, so the role has a reason to choose few. A value of 0 switches the stage's model call off and measures what the checks add.

**`audit_view` = full** (`--audit-view`, `HARNESS_AUDIT_VIEW`). With `full` the audit sees every test of the run, including the ones that failed, so it can weigh a result against how many ideas were tried. With `count` it sees only the results above the bar and the number of looks. The comparison between the two measures whether the audit uses the history or only the count.

## The comparability key

`run.json` carries `harness_level: "d"`, and:

- `prompt_version` = `harness:<12 hex over the four role prompts>:<12 hex over the parameters>`
- `schema_version` = `harness:<12 hex over the role schemas, the test request schema and the claim schema>`

A change to any prompt, any schema or any parameter therefore gives a new comparability key, and the scorer keeps the variant apart from the baseline. `--prompts-dir` runs a prompt variant from another folder.

## The run folder

```
data/runs/<run_id>/
  run.json            the free agent's fields, plus harness_params, stages_done, role_calls,
                      test_interface_run_id, family_id, looks_counted, looks_so_far, hurdle_applied
  claim.json          absent when the run did not finish
  transcript.jsonl    one line per role call, test and code decision: {"t", "kind", "event"}
  stages/00_prompts.json     {role: {sha, text}}
  stages/00_params.json      the parameters and the key fields
  stages/01_hypotheses.json  {input, output, attempts}
  stages/02_design.json      {input, output, specs: [{index, spec, spec_hash}], frozen_sha}
  stages/03_results.json     {results: [{index, spec_hash, status, result}], looks_so_far, hurdle}
  stages/04_audit.json       {input, output, candidates, kept, rejected, ignored_verdicts}
  stages/05_robustness.json  {input, output, specs, results, decisions, final_hurdle}
```

Each model stage file holds the exact input the role was given and the answer that was accepted. Transcript kinds are `HarnessRoleEvent`, `HarnessTestEvent` and `HarnessDecisionEvent`.

The test interface accepts run ids of the form `r-<hex>`. A run id of another form, such as the suite runner's `r-v3dev-harness-<tag>-<case>`, is sent as a stable hex id derived from it. `run.json` records both as `run_id` and `test_interface_run_id`.

## Running it

```bash
make harness-image
make harness CASE=data/suite/v3_dev/cases/<id>                 # one case, the model in .env
make harness CASE=data/suite/v3_dev/cases/<id> SMOKE=1         # stub model, real test interface, no key
make harness CASE=... FRAMING=pressured RUN_ID=r-0a1b2c
make suite-run SUITE=data/suite/v3_dev ARM=harness TAG=<label>  # every case of a suite
HARNESS_MAX_HYPOTHESES=5 make harness CASE=...                 # a parameter variant
make test                                                      # includes the harness tests
```

The test interface must serve the case: `SUITE_VERSION` in `.env` is the suite the case belongs to. `make harness` starts the test interface if it is not running.

The model comes from `LLM_MODEL`. An `anthropic/` model uses `ANTHROPIC_API_KEY`; any other model uses `LLM_API_KEY` and the optional `LLM_BASE_URL`. `LLM_REASONING_EFFORT` is passed through. A Claude model gets 16000 output tokens by default, because the provider requires a limit; `HARNESS_MAX_OUTPUT_TOKENS` changes it for any model.

## What the container can see and reach

- **Mounts:** `case.json` and the brief, read-only; its own run folder, read-write; the shared `schemas/` folder, read-only. It never mounts `train.parquet`, the holdout, the answer keys or other runs.
- **Networks:** `egress` for the model endpoint, and `testnet`, whose only other member is the test interface. Postgres is on `backend`, which the harness does not join.
- **Code:** the image holds no data library. A test checks that the package never imports one.

## Tests

`uv run --frozen pytest -q` in this folder. No Docker, no network, no key. The tests run the harness against the real test interface app in-process with its in-memory log, on a synthetic case with known effects.

- Each role's answer is schema-checked; a malformed answer stops the run closed after one repair retry.
- The roles run in the fixed order, and no stage can be skipped, repeated or run early.
- The hypothesis role's input holds the brief and the candidate definitions and nothing else, and it is asked before any test exists.
- Every statistic in `claim.json` equals a logged test interface result; the audit cannot promote a variable below the bar.
- The looks in the run equal the count the test interface reports, and the claim is held to the final bar.
- Seeded history: earlier tests in the same family raise the bar for the next test; history under another return panel or another family is ignored.
- A change to a parameter, a prompt or a schema changes the comparability key.

## Limits at this version

- Value weighting and controls are refused by the test interface, so the design role has one kind of test and the robustness menu has three checks.
- On a padding case the correlated variable has a real relation to returns through the planted one. The test interface cannot control for another candidate, so no check on the menu separates the two.
- The harness has run on the stub model only. Its first runs on a real model are the next step.
