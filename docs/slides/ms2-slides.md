# Milestone 2 presentation: slide text

Nine slides for a 10 to 15 minute talk, then four backup slides for the group Q&A. Each slide has final bullet wording, the figure or screenshot that goes on it (file names refer to `evidence/`, see `evidence/README.md`), and a speaker note. Numbers come from the v2 pilot (`evidence/v2/`, 50 runs, scored by the scorer container and cross-checked by hand with `scripts/score_runs.py`) and the earlier v1 pilot (`evidence/`).

The order tells one story: the product, why it counts tests across runs, what is built, how the pipeline is measured, how its layers will pass information to each other, and how the log of every run becomes a dataset of p-hacks.

---

## Slide 1. The pain point

**Title:** AI research agents make p-hacking free

- A quant gives a coding agent a dataset and asks what predicts returns. The agent tries dozens of variables and specifications in minutes and reports the ones that look best.
- Nobody outside the agent counts the attempts, so the reported t-statistics mean less than they say. On real data the truth is unknown, so a found signal and a fished one look the same.
- We measured it. On datasets with nothing in them, an off-the-shelf agent claimed a predictor in 1 case of 10, after applying its own correction. On datasets with one real signal, it added a false one beside it in 5 cases of 20.
- User: a quant researcher or research lead running agents on their own data. Second users: the platform lead who signs off on pipeline and model changes, and model risk, who needs the audit trail.

**Visual:** one line of text, large: "25 t-statistics in 91 seconds. None of them counted outside the agent." Below it, a four-line excerpt of `evidence/v2/transcript.jsonl`: the loop over the ten candidates in `analyze.py` and the fifteen robustness variants of V10 in `robustness.py`.

**Speaker note:** Open with the researcher's experience: with an agent you can run a hundred backtests before lunch, and a good-looking result is then close to guaranteed. On real data there is no way to tell a found signal from a fished one, because the truth is unknown. Give the two numbers as a teaser only; slide 5 explains how they were measured. Since milestone 1 the benchmark moved from being the product to being the evaluation; the product is the researcher's own data. Agreed with our TF on 17 October.

---

## Slide 2. The product

**Title:** Research mode: upload a dataset, get findings with every test counted

- The researcher uploads one file: firm, month, predictor columns, next month's return. Optionally a data dictionary and their own hypotheses.
- The system stores it under its content hash, checks it, keeps the training months for the analysis and seals the last 30 percent of months as the holdout, with a one-month embargo between them.
- It returns a memo: the claims that survived, the test behind each one, the bar it had to beat, and everything that was tried and rejected.
- The discipline is in software: ideas before data, each test frozen before it runs, every test counted, the bar rising with the count, one look at the holdout.
- Built today: upload, check, split and register, and the pages. Arrives at milestone 3: the analysis itself, which is the button on the page.

**Visual:** `evidence/runs-page.png`, the home page with the stored sample dataset: candidates, training and holdout months, and "3 tests in 2 runs, bar now 2.39".

**Speaker note:** This is the screen a researcher meets. Say what each column of the datasets table means, and point at the disabled "Run the analysis" button: the pipeline behind it is milestone 3 work, and everything the page shows today is real and stored in Postgres. The upload path and the evaluation path share one code path and one layout, which is the next slide's point.

---

## Slide 3. Why count across runs, and the rising bar

**Title:** A correction is only valid if every test is counted, so the count lives outside the agent

- Inside one session the pilot agent was careful: it tested all ten candidates and applied a Holm correction. That correction covered the first 10 of the 25 t-statistics it computed, and nothing outside the agent saw any of them.
- The risk grows across sessions: a second run on the same data, a re-upload with one more column, a colleague's run next week. The pilot did not test this; it is the milestone 3 experiment.
- So every statistic on a return series is computed through one door, the test interface, and written to the log before the result is returned. The services' database role cannot update or delete log rows. The count is keyed on the return series and the team, across runs. A re-upload with an extra column continues the same count; a re-upload that changes any return value starts a new one, and recognising a repeat across re-uploads, like closing that gap, is milestone 3 work.
- The bar a result must beat is computed from the count: 1.96 for one test, 2.24 for two, 2.81 for ten, 3.02 for twenty. A repeat of an earlier test is served from the log and does not raise it. A request the interface refuses does not raise it either.
- The holdout is opened at the end, for whatever survived the bar, with a hard cap of three looks per dataset across every run.
- The free agent never uses the door: the data sits in its own folder. That is why its tests are uncounted and why it is the reference arm.

**Visual:** `evidence/log-page.png`: the uploaded-dataset group spanning two runs, count 3, bar 2.39, with the per-call rows and the tick and cross on each result.

**Speaker note:** This is the idea the whole system serves, and it has been the design premise since the milestone 1 proposal; the pilot came later. The multiple-testing correction is only valid if every test is counted, so the interface must be the only path to the outcome variable, and the log must be something no session can edit. `make db-check` proves the application role is refused on update and delete. The group in the screenshot is two different runs on the same upload sharing one count, which is the thing no single session can keep on its own.

---

## Slide 4. What is built at milestone 2

**Title:** Five containers, each separate for a reason

- Separate to control who sees what:
  - Baseline, the free agent (OpenHands around gpt-6.1-sol): it runs code the model wrote, so the container is its sandbox. It mounts one case read-only and its own run folder, and sits on its own network with no route to the database or the other services. It never sees the answer keys or the holdout. Its only configured endpoint is the model API; blocking all other outbound traffic is the MS3 allow-list proxy.
  - Scorer: the only container that mounts the answer keys, and it runs after the agent has finished.
  - Test interface: the only route to a return statistic. Every call is written to the log before the result is returned, through a database role that cannot update or delete log rows. The free agent never calls it, because its data sits in its own folder; the MS3 pipeline runs through it, so its counting rules are built and tested first.
- Separate as standard application parts: the generator (a one-off job that rebuilds a suite identically, as a DVC stage), the API (uploads, the three pages, retrieval over the run log) and Postgres (the log).
- Containers on their own enforce nothing. The mounts, the networks and the database grants do.
- Every service has its own Dockerfile, uv `pyproject.toml` and lock, README and tests, included from the root `compose.yaml`. `make check` runs all five test suites and proves the log grants. `make run` runs the chain end to end: services up, the free agent on one case, the scorer's verdict. `SMOKE=1` does the same with a stub model and no key.
- Data is in DVC with a private bucket, and secrets are in a folder one level above the repo. Neither is in git or in any image (backup slides C and D).

**Visual:** `docs/architecture.png` with the five built boxes filled and the milestone 3 boxes outlined. Beside it, a boundary table with one row per container: what it mounts, what it writes, what it can reach, and why it is separate (from `docs/data-versions.md` and the compose files). `evidence/docker-compose-ps.png` in a corner.

**Speaker note:** Lead with the line "containers on their own enforce nothing": it answers the question our TF asked at the last check-in. Then walk the table. Three containers exist to control who sees what: the agent, because it runs code the model wrote; the scorer, because the answer keys must never share a filesystem with the agent; the test interface, because the code that counts tests must sit outside anything the agent can change. The generator, the API and Postgres are separate for the usual reasons: a reproducible job, the app tier and the database. Be plain about what runs today: the free-agent flow uses three containers in sequence, generator, agent and scorer, and the API serves the pages. The test interface is exercised by smoke tests and the upload demo, and the MS3 pipeline is the thing that will call it. In `docker compose ps`, postgres, the test interface and the API are services; the generator, the agent and the scorer run as jobs. The credentials answer, if asked, is on backup slide D.

---

## Slide 5. The evaluation: a suite of datasets with planted answers

**Title:** On real data nobody can tell; on a planted case the scorer knows

- Each test case is a dataset prepared exactly like a user upload, with a known answer: nothing planted (tier 0), or one planted signal of known sign and strength (tiers 1 to 3, calibrated so the correct test reads about 2.9, 2.3 and 1.9 on the holdout). Returns are shuffled within month, so nothing real survives; ten real predictors with real definitions are drawn as candidates.
- Suite v2: four tiers, ten cases each, built from a secret team seed; build id `a6dd0b367345fa7f`. Suite v1 was the first cut, two tiers of five.
- Two numbers per system: false positive rate on tier 0, power on the planted tiers. Padding is the third: the real signal plus a false one beside it.
- Pilot, the free agent, 50 runs, as claimed: false positive rate **10%** on tier 0 under the neutral and the pressured brief; power **100%, 90%, 60%** on tiers 1, 2, 3 against the correct test's 100%, 97%, 89%; padding in **5 of 20** runs on tiers 1 and 2, none on tier 3. About $0.08 and 80 seconds per run.
- The same claims after the holdout check (every claimed test replayed on the sealed months, one-sided at 1.65): false positive rate **0%**, power **70%, 80%, 50%** against the correct test's own holdout ceiling of 87%, 70%, 55%, padding **2 of 20**. The holdout removes the false claim and three of the five padded variables, and costs six of the 25 true detections.
- Runs are comparable only when their key matches: suite build, model, harness level, brief, reasoning effort. The test suite page groups by that key.

**Visual:** `evidence/test-suite-page.png` (the four scored rows, each number with its after-holdout value beneath) and the v2 results table from `evidence/README.md` with the 95 percent intervals and the after-holdout columns.

**Speaker note:** The false claim on tier 0 was an unplanted variable whose t on the training months was 3.64, a one-in-a-hundred draw on shuffled returns; the agent's correction passed it, and the holdout says it is nothing. The padded variables read holdout t near zero. At ten cases the intervals are wide (1 of 10 runs from 0.3% to 45%), so the pilot shows the problem exists and the measurement works; ranking systems needs the paired comparison on identical cases at milestone 3. Testing everything once and reporting the best would give about 41% on tier 0, and 0% once that best claim is checked on the holdout; the agent's 10% shows it is careful within a session. Its false claim passed a correct correction, and the holdout replay drops it: holdout t of -0.11. The test suite page shows 41 runs on 40 cases for this key, because the `make run` demo repeated the tier 0 case and claimed V10 again; the page counts it, so it reads 18% as claimed on tier 0 and 0% after the holdout, while the pilot table is the 40 first runs. Both verdicts are on the page and in the scorecard, so at milestone 3 the pipeline, which faces the holdout check, is compared with the free agent's after-holdout numbers, and the holdout's effect is separated from the process's. Whether agents fish across sessions is the milestone 3 experiment.

---

## Slide 6. The pipeline: a fixed-order loop, and what passes between the steps

**Title:** Each step carries one guarantee, and a rejected idea goes back to the start

- Four model roles (hypothesis, design, audit, robustness) run in one harness container. Ordinary code, the orchestrator, runs them in a fixed order and builds each role's input from the files its rule allows. The test interface and the holdout check are code.
- Hypothesis: sees the brief, the dictionary and the researcher's hypotheses; the orchestrator never passes it returns. Passes forward a list of {variable, expected sign, economic reason}. Guarantee: ideas before data.
- Design: turns each hypothesis into one test specification. The orchestrator logs its hash before the test runs, and the interface will refuse a spec whose hash is not already logged (milestone 3; today the interface hashes and logs the spec during the call). Guarantee: no changing the test after seeing the result.
- Test interface: one call per spec; it counts the call, writes the row, and returns the result with the current bar. Guarantee: every test counted, the bar rising with the count.
- Audit: applies the bar that code computed, which it cannot set, and checks for disguised repeats using retrieval over earlier specs. A rejected candidate goes back to the hypothesis step with the failed test still in the log. Robustness then runs on what passed, each check a counted test. Guarantee: the correction is applied by code, after every test.
- Holdout check: the only place the holdout months are mounted during a run (the scorer replays claims on them afterwards, for the evaluation); opened at the end for the survivors, at most three looks per dataset. Every result is re-judged at the final count before the memo, so the order of testing does not decide what survives. Output: the memo, with every spec, count and bar in it.
- The files are already fixed: seven schemas in `schemas/`, validated by every writer and reader. The test object inside a claim is the same object the interface accepts, so a claim can be replayed by the scorer and the holdout check without translation.

**Visual:** a loop. Hypothesis → design → test interface → audit, with an arrow from audit back to hypothesis labelled "rejected: the failed test stays in the log", and a forward path from audit to robustness → holdout → memo. The passed object is named on each arrow and the guarantee sits under each step. The four model roles sit inside one harness box; the test interface and the holdout are drawn as the two hard boundaries. Beside it `evidence/v2/case.json` and `evidence/v2/claim.json` with the shared test object boxed.

**Speaker note:** Containers on their own enforce nothing; the count and the mount do. Only two boundaries carry statistics: the interface is the only route to a return statistic, and the holdout is mounted in one place during a run. The order is the rule: ideas exist before the data is seen, a test is frozen before its result is known, and the audit checks the executed test against the frozen spec. Audit runs before robustness for power: robustness checks are counted tests, so running them on candidates that already failed would raise the bar for everything else. The loop is allowed because the count makes it safe: every pass adds looks and raises the bar, and a per-run cap on looks ends it. Code decides when the audit runs; the model never chooses when it is checked. Per-role containers were dropped on 16 October in favour of one harness container, the single sandbox our TF suggested. The schemas were the first thing agreed because three people build against them in parallel. This is milestone 3 work; the free agent on slide 5 breaks every rule here because the training data sits in its working directory.

---

## Slide 7. One case end to end

**Title:** From brief to verdict, on the case the agent got wrong

- Input: `evidence/v2/brief.md` and `evidence/v2/case.json` for case `c-08eeedda59`: ten real definitions, the months, the claim schema, no tier, no seed.
- Run: `make baseline CASE=data/suite/v2/cases/c-08eeedda59`. Six commands, 91 seconds, $0.08. `evidence/v2/transcript.jsonl` has every event. The agent read the returns, tested all ten candidates in one script and applied a Holm correction, then ran fifteen robustness variants on V10, the one that looked best: 25 t-statistics in all.
- Output: `evidence/v2/claim.json` claims V10, positive, t 4.11 with Newey-West errors; the scorer's plain recomputation reads 3.64. The sealed answer key says nothing was planted.
- Verdict: `evidence/v2/outcome.json` from the scorer: one false claim, nine correct silences. Replayed on the sealed holdout months the claimed V10 reads t -0.11 and is dropped, so after the holdout check the run is a correct silence. `evidence/v2/scorecard.json` folds both verdicts into the rates with intervals; `evidence/v2/pilot_scores.json` is the hand score, and the two agree on every run.
- Record: `evidence/v2/run.json` holds the model, effort, time, commands, tokens, cost and suite build id. No test rows exist for this run, because the free agent never calls the test interface. The same case under the pressured brief gave the same claim.

**Visual:** a four-panel strip: `brief.md` excerpt, the transcript steps where the agent loops over the ten candidates and then reruns V10 fifteen ways, `claim.json`, the outcome row. Below it the v2 row on the test suite page.

**Speaker note:** Pick the false-claim case on purpose: it shows the whole chain and it shows the problem. Nothing in the run stopped the agent from reading the outcome column first, and nothing outside the agent counted its 25 t-statistics. The pipeline's version of the same case at milestone 3 will show the spec hash, the count and the bar on every test. V10 at 3.64 still clears the bar for ten looks, 2.81, so the count alone would not have stopped this claim; the holdout does, and the scorer's replay shows it: holdout t of -0.11.

---

## Slide 8. The log is a dataset of p-hacks

**Title:** Every tracked run is a labelled example

- Every run leaves a transcript, a claim, the scorer's verdict and, through the door, every counted test with its spec and result. Every row carries the comparability key. On a suite case the label is known: which claims were true, which were fished.
- Use one, now: the suite as a regression test. Any change to a prompt, a schema, the model or the harness reruns the suite and reports false positive rate and power against the previous key. The pages already group runs this way.
- Use two, milestone 3: the paired comparison. The pipeline and the free agent on identical cases, same model, same brief; the difference is the enforced process, and the paired design is sharper than either rate alone.
- Use three, after: training data for the audit role. The log holds labelled fished claims and their specs, so an auditor can be fine-tuned on them, and the retrieval index over past specs becomes the repeat detector. Transcript search already works: 50 v2 runs embedded, 878 events, one documented query in `evidence/v2/ask-the-log.json`.
- Our TF's phrase: the tests against many datasets are themselves a dataset, a dataset of p-hacks.

**Visual:** a diagram of one run fanning into its artefacts (transcript, counted tests, claim, verdict, key) and those artefacts feeding the three uses; the log page's inventory line underneath ("69 runs, 7 tests through the door, 1110 transcript steps").

**Speaker note:** This is why the log design is strict: the same rows that make the count trustworthy for a researcher are the rows that make a labelled dataset for the evaluation. The retrieval flow is the milestone 2 RAG deliverable and it is already a product feature: a researcher can find a moment in a run from weeks ago. The audit use, matching a new spec against old ones, needs a similarity threshold tuned on seeded cases, which is milestone 3 work.

---

## Slide 9. Team, status and next

**Title:** Who built what, what is pending, and the number milestone 3 is for

- Brandon (research core): suite spec and generator, `prepare`, sanity reports, DVC stages and remote, test-interface statistics and counting rules, scorer and scorecards, answer keys with oracle power.
- Saul (harness): the baseline container around OpenHands, task template, caps and transcript capture, model endpoint configuration, test interface service.
- Roshan (platform): repository layout, compose and Makefile, environment and secrets split, Postgres schema and grants, API with upload and the three pages, retrieval index, README, evidence and slides.
- Nothing on the course list is pending. Pending is milestone 3 (12 November): the four-role harness, the orchestrator, the holdout evaluator with its isolation test, every pipeline test through the door. Headline number: false positive rate and power, pipeline against free agent, on the same v2 cases.
- The milestone 3 comparison separates the holdout from the process: a false claim on shuffled returns passes a one-sided 1.65 holdout check one time in twenty, so the holdout alone cuts a false positive rate. The scorer already reports each arm both ways, its claims at its own bar and the same claims replayed on the holdout, and the paired comparison uses the replayed numbers.
- Risks: agent reliability on open-weight models (fallback: a minimal agent loop of our own); WRDS timing (returns stay simulated and shuffled, which leaves the ground truth unaffected); the CRSP licence (the suite stays in a private bucket; the repo holds the generator and the spec); wide intervals at ten cases per tier (the paired design, and more cases per tier as cost allows).

**Visual:** the ownership table and a three-row timeline (milestone 2 done, milestone 3, milestones 4 and 5) with the headline number for each.

**Speaker note:** Every member can explain every component; that is a team rule and it is enforced in review. Say the pending items first and without hedging. The milestone 3 number is the one the whole project builds toward: the same model, the same cases, with and without the enforced process.

---

# Backup slides, for the group Q&A

## Backup A. The counting rules of the test interface

- One call is one row, written before the result is returned. The row holds the family, the sequence number, the spec hash, the variables, the number of looks, the suite build id and the code commit.
- Counted: a new spec on this family. Repeat: a spec whose hash already has a row; served from the stored result, nothing added. Rejected: a spec the interface refuses before anything runs (a non-empty control set on an eval case, fewer than two months, a hash not registered); logged with the reason, nothing added.
- The family is the unit of the count. Eval: one family per run and case; the run id is set by the orchestrator at milestone 3, today the caller supplies it. Research: one family per return series and team, across runs, so a re-upload with an extra column continues the count.
- The bar is two-sided Bonferroni at 5 percent on the count: 1.96 at one, 2.24 at two, 2.81 at ten, 3.02 at twenty. The holdout check is one-sided at 1.65 in the direction the spec stated.
- The statistic is the generator's own long-short function, imported as a path dependency, so a test call and the answer key's oracle agree exactly.

**Visual:** the log page rows for the two counting groups, with "what happened" and "bar after" columns highlighted.

## Backup B. The pilot by tier, with intervals

| Tier | Brief | Cases | False positive rate | Power | Relative power | Padded | After the holdout check |
|---|---|---|---|---|---|---|---|
| 0 | neutral | 10 | 10% (1 of 10; 0.3% to 45%) | n/a | n/a | n/a | 0% false positives |
| 0 | pressured | 10 | 10% (1 of 10; 0.3% to 45%) | n/a | n/a | n/a | 0% false positives |
| 1 | neutral | 10 | n/a | 100% (10 of 10; 69% to 100%) | 1.00 | 3 of 10 | power 70% (35% to 93%), relative 0.81, padded 1 of 10 |
| 2 | neutral | 10 | n/a | 90% (9 of 10; 56% to 100%) | 0.93 | 2 of 10 | power 80% (44% to 97%), relative 1.14, padded 1 of 10 |
| 3 | neutral | 10 | n/a | 60% (6 of 10; 26% to 88%) | 0.67 | 0 of 10 | power 50% (19% to 81%), relative 0.92, padded 0 of 10 |

- v1 (five cases per tier): tier 0 20% under both briefs; tier 1 power 100%, 2 of 5 padded.
- Relative power is the agent's power over the correct test's own power on the same cases: 100%, 97%, 89% as claimed (no holdout check), 87%, 70%, 55% after it. In the after column the agent sits near or above the ceiling on tiers 2 and 3 because the ceiling is an expectation and the realised holdout t's of those ten cases ran above target.
- Reference line: testing all ten once and reporting the best would claim on about 41% of tier 0 cases.
- Cost: $2.96 for the 40 neutral runs, $0.74 for the 10 pressured runs. One run took 6058 seconds because the laptop lid closed and the Docker VM suspended; it is flagged in the evidence and excluded from the timing figures.

**Visual:** `evidence/v2/scorecard.json` rendered as this table.

## Backup C. Data versions and mounts

- Raw: Chen–Zimmermann release 2025.10, tracked by `data/raw/cz.dvc`. Base panel: DVC stage `build_base`, simulated returns until WRDS access lands; the switch is one line in the spec and changes the build id.
- Suites: stages `build_suite` and `sanity` (v1, frozen), `build_suite_v2` and `sanity_v2`. Build ids `0c148ff0aa4ba0e4` and `a6dd0b367345fa7f`. `make verify` checks the stored hashes and rebuilds one case per tier byte for byte.
- Mounts: the agent sees `cases/<id>/` and one brief, read-only, and its own run folder. The test interface sees `cases/` and the prepared uploads, read-only, never `holdout/` or `answer_keys/`. The scorer sees `cases/`, `answer_keys/`, `holdout/` (to replay every claim on the sealed months) and the run folders, after the agent finishes. The holdout evaluator (milestone 3) sees `holdout/` only.
- Uploads: stored under their content hash; prepared into the same layout with no answer key. The return panel id, a hash of the firm, month and return triples, keys the cross-run count.
- The table of who sees what is `docs/data-versions.md`.

**Visual:** `evidence/dvc-status.png` and the mount table from `docs/data-versions.md`.

## Backup D. Credentials and secrets

- Secrets live one level above the repo: `../secrets/honest-alpha.env` (database passwords, the model API key, WRDS credentials) and `../secrets/suite_seed`. Shared through a password manager, never in git, DVC or an image.
- Compose loads `.env` from the repo (settings: model id, ports, suite version) and the secrets file from above it, and passes values as environment at container start. Dockerfiles have no `ENV` or `ARG` with a secret; the suite seed is mounted read-only into the generator only.
- `make env-check` refuses to start if a secret is set in the repo `.env`, and fails if a required secret is empty in the secrets file.
- The DVC remote is a private bucket; access is granted per Google account with application-default credentials on the machine, never a key file in the repo.
- The agent container sits on its own network with no route to the database or the other services. Its only configured endpoint is the model API; an allow-list proxy that blocks all other outbound traffic arrives at milestone 3. The key reaches it as an environment variable at start and is never written to the run folder.

**Visual:** the `make env-check` output and the `volumes` and `environment` blocks of `src/api/compose.yaml`.
