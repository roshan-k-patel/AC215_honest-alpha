# Harness (the controlled pipeline, level d)

The harness is the pipeline arm of the comparison. It runs four model roles and three code steps in a fixed order and reaches the data only through the test interface. The free agent (`src/baseline`, level a) is the reference arm. Both arms read the same case, call the same model and write the same `claim.json` and `run.json`, so the scorer and `scorer compare` treat them alike.

What the models decide: which ideas to test, which sort to use, which results to drop, which further checks to buy. What code decides: the order of the steps, the caps, which variables clear the bar, and the claim.

## The layers

| # | Layer | Who | Reads | Writes | Schema |
|---|---|---|---|---|---|
| 1 | Hypothesis | model | the brief; candidate names and definitions | `stages/01_hypotheses.json`: variable, direction, reason | `schemas/hypotheses.schema.json` |
| 2 | Design | model | the hypotheses | `stages/02_design.json`: one test request per hypothesis, hashed and frozen | the `test` object of `schemas/spec.schema.json` |
| 3 | Execution | code | the frozen plan | `stages/03_results.json`: the test interface's response to each request | `schemas/result.schema.json` |
| 4 | Audit | model | tests, results, the count of looks, the bar | `stages/04_audit.json`: keep or reject for each variable above the bar | `schemas/audit.schema.json` |
| 5 | Robustness | model | the surviving claims; a fixed menu of checks | `stages/05_robustness.json`: the checks, their results, which claims keep their sign | `schemas/robustness.schema.json` |
| 6 | Conditional | code | the claims that survived robustness | `stages/06_conditional.json`: each claim net of all the others, round by round, the decision per claim, the final bar | the `test` object of `schemas/spec.schema.json`, with `net_of` |
| 7 | Claim | code | the survivors and their logged statistics | `claim.json` | `schemas/claim.schema.json` |

Rules that code enforces at each layer:

1. **Hypothesis.** The role's input is built from the brief and the candidate list. No returns, statistics or data rows exist in the process when it is asked. Every variable must be a candidate, none may repeat, and the list is capped by `max_hypotheses`.
2. **Design.** Each test must be on a hypothesised variable with the hypothesised direction, one test per variable, capped by `max_tests`. Each request is hashed and the plan is frozen before any test runs. A plan that changes after the freeze stops the run.
3. **Execution.** Each request is one `POST /tests`. The response carries the statistic, the family's count of looks and the bar at that count. This is the only source of a statistic.
4. **Audit.** Code lists the variables whose logged statistic is above the bar. The role gives each one a verdict. It can reject. It cannot promote: a verdict on a variable below the bar is recorded and ignored.
5. **Robustness.** The role picks checks from a menu: the same sort with 5 groups, the first half of the training months, the second half. Code builds each request and sends it through the test interface, so each check is a counted look. A claim survives if every check keeps the claimed sign.
6. **Conditional.** No model is asked. The stage runs its tests when `net_of_claims` is on and at least two claims are live. Each test is a counted look (`net_of` in the test request, see `src/test_interface/README.md`).
   - **Who is live.** A claim whose own statistic is no longer above the bar after the robustness looks is set aside first. It will fail the final bar, so it is never used as a control.
   - **A round.** Each live claim's own test is run again net of all the other live claims, one request per claim. If every result is above 1.96 in the claimed direction, the stage stops.
   - **Elimination.** Otherwise only the claim with the lowest net statistic is dropped, and the rest are tested again without it. On a tie the claim with the weaker original statistic goes. Two claims that each fail net of the other therefore lose only the weaker one, and a single claim that is left needs no test.
   - **Budget.** The stage adds at most 6 looks. Two claims take 2. Three take 3, then 2 if one is dropped. When another round would pass 6, the elimination stops and every claim that failed the last round is dropped at once; the stage file says so (`budget_ended`). With more than 6 live claims, the 6 with the largest original statistic are tested and the others are dropped untested.
   - **Closed on refusal.** A refused test stops the run closed.
   - **The final bar.** In every case, also when the stage runs no test, it then reads the family's count again and compares each remaining claim's original statistic with the bar after every look of the run. This is the only place the final bar is applied.
7. **Claim.** Code writes the claim from the survivors. Each `t_stat` is copied from the stored response to the planned test. A net-of statistic is never written to the claim.

A role's answer is checked against its schema and against the rules above. An invalid answer gets one repair retry that quotes the reason. A second invalid answer stops the run closed: `status` is `failed`, no `claim.json` is written, and the scorer counts the run as "no valid claim". The same holds for a test interface failure, for the time cap, and for a case the test interface does not serve.

## The baseline parameters

These are the starting point that every variant is compared with. Each one is a CLI flag and an environment variable, and all of them are recorded in `run.json` under `harness_params`.

**`max_hypotheses` = 10** (`--max-hypotheses`, `HARNESS_MAX_HYPOTHESES`). A suite case has 10 candidates, and the baseline lets the role state a direction and a reason for each of them before any data is seen. Every candidate then gets one test that was fixed in advance, and the count does the work: ten looks put the bar at about 2.81. A lower value forces the role to rank its ideas first, which keeps the bar lower (about 2.58 at five looks) at the cost of coverage: a planted variable that is left off the list cannot be found. In the suite the returns are shuffled and the signal is planted on a candidate chosen at random, so the definitions give no basis for ranking and a short list would cap detection near its share of the candidates. `max_hypotheses` = 5 is therefore the first variant to run against this baseline.

**`max_tests` = 10** (`--max-tests`, `HARNESS_MAX_TESTS`). One test per hypothesis is the rule, so this cap binds only when `max_hypotheses` is raised above it. Ten matches the number of candidates in a suite case. With the robustness cap it keeps a run at 14 looks, under the test interface's own cap of 20 looks per run.

**`max_robustness` = 4** (`--max-robustness`, `HARNESS_MAX_ROBUSTNESS`). Four checks cover one claim with every check on the menu, or two claims with two checks each. Each check raises the bar for all claims, so the role has a reason to choose few. A value of 0 switches the stage's model call off and measures what the checks add.

**`audit_view` = full** (`--audit-view`, `HARNESS_AUDIT_VIEW`). With `full` the audit sees every test of the run, including the ones that failed, so it can weigh a result against how many ideas were tried. With `count` it sees only the results above the bar and the number of looks. The comparison between the two measures whether the audit uses the history or only the count.

**`net_of_claims` = off** (`--net-of-claims`, `HARNESS_NET_OF_CLAIMS=1`). The first real run of the harness, on a padding case, claimed a variable that only copies the planted one: its statistic was 4.01 against a bar of 2.77, and both half-sample checks kept the sign. Counting looks cannot remove such a variable, because its effect is real and borrowed. With this parameter on, the conditional stage tests each surviving claim net of all the others together. A copy falls to about zero once the variable it copies is controlled for, and the real predictor keeps most of its strength. The baseline has it off so that the comparison between off and on measures what the stage does to false claims on the padding tier and to power on the other tiers. The stage costs looks (2 for two claims, up to 6 for more), and those looks raise the final bar for every claim.

The stage's own bar is 1.96, the bar of a single test, and it is a constant in the code (`NET_OF_BAR`). A claim reaches the stage only after its plain statistic has cleared the family bar, and that same statistic must still clear the final bar afterwards. The net-of result answers a narrower question: is anything left of this claim once the others are held fixed? The robustness checks answer their question with a sign rule for the same reason. Holding the net-of result to the family bar would drop real predictors that share part of their information with another claim.

Three limits of the stage, measured on synthetic data:

- A copy stays above 1.96 by chance in about 3 runs in 100 at effects of the size the suite plants. The rate rises when the effects are far stronger (about 12 in 100 at a plain statistic of 45), because the control is on normal scores and a little of a very strong effect leaks through.
- The stage only separates a copy from the variable it copies when both were tested and both survived. If the real predictor was never hypothesised, the copy is tested net of nothing that explains it.
- With four or more live claims the budget allows one round. Two claims that are copies of each other then both fail it and are both dropped.

The look budget is checked before a run starts: `max_tests + max_robustness`, plus 6 when `net_of_claims` is on, may be at most 20, the test interface's cap of counted looks per run. Parameters beyond that are refused with a message.

**`direction_rule` = pre_registered** (`--direction-rule`, `HARNESS_DIRECTION_RULE`). The hypothesis states a direction before the data, and under the baseline a result counts only in that direction. This is the strictest reading of "ideas before evidence". Its cost showed in the first full arm: of six planted signals the harness missed, three had an effect above the bar with the opposite sign to the one predicted. The bar from the test interface is two-sided, so it already pays for a result in either direction. The variant `two_sided` uses that: a result counts in either direction for the same single look, the claim takes the sign the data shows, the audit is told that the idea predicted the other sign, and the claim's rationale says so. The stored test interface response is never altered.

**`hypothesis_reason` = on** (`--no-hypothesis-reason`, `HARNESS_HYPOTHESIS_REASON=0`). A hypothesis is `{variable, direction, reason}`. The reason costs output tokens, and until this switch existed nothing had tested whether writing it changes what the pipeline finds. With the switch off the hypothesis is `{variable, direction}`: the schema the role must satisfy has no `reason` field and refuses one, the role is sent `hypothesis_no_reason.md` from the same prompt folder, the audit is given no reasons, and the claim's rationale says that none was asked for. This is the one parameter that changes the structure of the JSON passed between the steps, where the others change its contents or the rules applied to it. Off, it changes both `prompt_version` (another prompt, and the parameter) and `schema_version` (another schema). On, both are what they were before the switch existed.

`net_of_claims` and `direction_rule` are left out of the parameter hash while they are at their defaults, so adding them did not change the hash of the default parameters. That is all it means. The baseline's `prompt_version` and `schema_version` did change on 12 November, when `prompts/audit.md` and `prompts/design.md` were edited and `net_of` was added to `schemas/spec.schema.json`. Runs made before and after those edits are different comparability keys.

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
  stages/05_robustness.json  {input, output, specs, results, decisions, survivors}
  stages/06_conditional.json {input, rounds, specs, results, decisions, dropped, budget_ended, claimed,
                              final_hurdle, skipped_reason}; each decision carries net_signed_t per round
                              and the interface's net_of_coverage and net_of_note
```

Each model stage file holds the exact input the role was given and the answer that was accepted. Transcript kinds are `HarnessRoleEvent`, `HarnessTestEvent` and `HarnessDecisionEvent`.

The test interface accepts run ids of the form `r-<hex>`. Every launch sends its own hex id, derived from the run id and a value unique to the launch, so a run folder that is launched again starts a new evaluation family. `run.json` records both as `run_id` and `test_interface_run_id`. `--interface-run-id` continues an existing family on purpose.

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
