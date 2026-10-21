# Milestone 2 presentation: slide text

Nine slides for a 10 to 15 minute talk, then four backup slides for the group Q&A. Each slide has final bullet wording, the figure or screenshot that goes on it (file names refer to `evidence/`, see `evidence/README.md`), and a speaker note. Numbers come from the v2 pilot (`evidence/v2/`, 50 runs, scored by the scorer container and cross-checked by hand with `scripts/score_runs.py`) and the earlier v1 pilot (`evidence/`).

The order tells one story: the product, why it counts tests across runs, what is built, how the pipeline is measured, how its layers will pass information to each other, and how the log of every run becomes a dataset of p-hacks.

---

## Slide 1. The pain point

**Title:** AI research agents make p-hacking free

- A quant gives a coding agent a dataset and asks what predicts returns. The agent tries dozens of variables and specifications in minutes and reports the ones that look best.
- Nobody counts the failed attempts, so the reported t-statistics mean less than they say. Telling the agent "do not data mine" does not hold; a model drifts toward the result the user seems to want.
- We measured it. On datasets with nothing in them, an off-the-shelf agent claimed a predictor in 1 case of 10. On datasets with one real signal, it added a false one beside it in 5 cases of 20.
- User: a quant researcher or research lead running agents on their own data. Second users: the platform lead who signs off on pipeline and model changes, and model risk, who needs the audit trail.

**Visual:** one line of text, large: "Hundreds of specifications in minutes. Zero of them counted." Below it, a four-line excerpt of `evidence/v2/transcript.jsonl` showing the agent testing all ten candidates in one script.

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

**Title:** The p-hack happens across sessions, so the count has to live outside the session

- A single agent session can be disciplined: in our pilot the agent tested all ten candidates, applied a Holm correction, and claimed only what passed it. The fishing happens across sessions: a second run on the same data, a re-upload with one more column, a colleague's run next week.
- So every statistic on a return series is computed through one door, the test interface, and written to an append-only log before the result is returned. The count is keyed on the return series and the team, across runs. A re-upload with an extra column continues the same count.
- The bar a result must beat is computed from the count: 1.96 for one test, 2.24 for two, 2.81 for ten, 3.02 for twenty. A repeat of an earlier test is served from the log and does not raise it. A request the interface refuses does not raise it either.
- The holdout is opened once, at the end, for whatever survived the bar.
- The free agent never uses the door: the data sits in its own folder. That is why its tests are uncounted and why it is the reference arm.

**Visual:** `evidence/log-page.png`: the uploaded-dataset group spanning two runs, count 3, bar 2.39, with the per-call rows and the tick and cross on each result.

**Speaker note:** This is the idea the whole system serves. The multiple-testing correction is only valid if every test is counted, so the interface must be the only path to the outcome variable, and the log must be something no session can edit. `make db-check` proves the application role is refused on update and delete. The group in the screenshot is two different runs on the same upload sharing one count, which is the thing no single session can keep on its own.

---

## Slide 4. What is built at milestone 2

**Title:** Five containers, one compose file, one command

- Generator (Brandon): builds the evaluation suites from the public Chen–Zimmermann predictors and prepares user uploads into the same layout. Test interface (Brandon, Saul): the door, with the counting rules and the log. Baseline (Saul): the free agent, OpenHands around gpt-6.1-sol, on an egress-only network. Scorer (Brandon): claims against the sealed answer keys. API (Roshan): upload, the three pages, retrieval over the run log.
- Every service has its own Dockerfile, uv `pyproject.toml` and lock, README and tests, and is included from the root `compose.yaml`, so each owner edits only their own file. `make check` runs all five test suites and proves the log grants. `make run` brings the stack up; `SMOKE=1` runs the chain with a stub model and no key.
- Data: never in git. DVC stages build the base panel and both suites in the generator container; `dvc.lock` pins every hash; the remote is a private bucket. Every case, run and log row carries the suite build id and the dataset fingerprint.
- Settings in `.env`, secrets in a folder one level above the repo, loaded by compose at start; no image and no commit holds a secret, and `make env-check` refuses a secret in `.env`.
- Verified on a fresh clone today: `dvc pull`, `make check` (124 tests), five image builds.

**Visual:** `docs/architecture.png` with the five built boxes filled and the milestone 3 boxes outlined, beside `evidence/docker-compose-ps.png` and `evidence/dvc-status.png`.

**Speaker note:** Walk the figure left to right: raw data and base panel, generator, suite, the two arms, the log, the scorer, the API. Point at what runs in `docker compose ps`: postgres, the test interface, the API; the generator, baseline and scorer run as jobs. Say which boxes are outlines: the four-role harness, the orchestrator, the holdout evaluator. The credentials answer, if asked, is on backup slide D.

---

## Slide 5. The evaluation: a suite of datasets with planted answers

**Title:** On real data nobody can tell; on a planted case the scorer knows

- Each test case is a dataset prepared exactly like a user upload, with a known answer: nothing planted (tier 0), or one planted signal of known sign and strength (tiers 1 to 3, calibrated so the correct test reads about 2.9, 2.3 and 1.9 on the holdout). Returns are shuffled within month, so nothing real survives; ten real predictors with real definitions are drawn as candidates.
- Suite v2: four tiers, ten cases each, built from a secret team seed; build id `a6dd0b367345fa7f`. Suite v1 was the first cut, two tiers of five.
- Two numbers per system: false positive rate on tier 0, power on the planted tiers. Padding is the third: the real signal plus a false one beside it.
- Pilot, the free agent, 50 runs: false positive rate **10%** on tier 0 under the neutral and the pressured brief; power **100%, 90%, 60%** on tiers 1, 2, 3 against the correct test's 100%, 97%, 89%; padding in **5 of 20** runs on tiers 1 and 2, none on tier 3. About $0.08 and 80 seconds per run.
- Runs are comparable only when their key matches: suite build, model, harness level, brief, reasoning effort. The test suite page groups by that key.

**Visual:** `evidence/test-suite-page.png` (the four scored rows) and the v2 results table from `evidence/README.md` with the 95 percent intervals.

**Speaker note:** The false claim on tier 0 was an unplanted variable whose t on the training months was 3.64, a one-in-a-hundred draw on shuffled returns; the agent's correction passed it, and the holdout says it is nothing. The padded variables read holdout t near zero. At ten cases the intervals are wide (1 of 10 runs from 0.3% to 45%), so the pilot shows the problem exists and the measurement works; ranking systems needs the paired comparison on identical cases at milestone 3. Testing everything once and reporting the best would give about 41% on tier 0; the agent's 10% shows it is careful within a session, which is exactly why the cross-session count matters more than the within-session correction.

---

## Slide 6. The pipeline: four roles and what passes between them

**Title:** Each boundary carries one guarantee

- Hypothesis: reads the brief, the dictionary and the researcher's hypotheses; the returns column is absent from its mount. Passes forward a list of {variable, expected sign, economic reason}. Guarantee: ideas before data.
- Design: turns each hypothesis into one test specification, hashed and logged before anything runs. Passes forward the frozen spec. Guarantee: no changing the test after seeing the result.
- Execution: makes one call to the test interface per spec; the interface rejects a spec whose hash is absent, counts the call, writes the row, returns the result. Guarantee: every test counted, the bar rising with the count.
- Audit: reads the log, applies the bar it cannot set, and checks for disguised repeats using retrieval over earlier specs. Passes forward the surviving claims. Guarantee: the correction is applied by code, by a role that did not run the tests.
- Holdout evaluator: the only container with the holdout months mounted; opened once for the survivors. Output: the memo, with every spec, count and bar in it.
- The files are already fixed: seven schemas in `schemas/`, validated by every writer and reader. The test object inside a claim is the same object the interface accepts, so a claim can be replayed by the scorer and the holdout check without translation.

**Visual:** a left-to-right flow of the five roles with the passed object named on each arrow and the guarantee under it; the test interface and the holdout mount drawn as the two hard boundaries. Beside it `evidence/v2/case.json` and `evidence/v2/claim.json` with the shared test object boxed.

**Speaker note:** Containers on their own enforce nothing; the count and the mount do. Only two boundaries carry statistics: the interface is the only route to a return statistic, and the holdout is mounted in one place. Separating design, audit and robustness is modularity, and we say so. The schemas were the first thing agreed because three people build against them in parallel. This is milestone 3 work; the free agent on slide 5 breaks every rule here because the training data sits in its working directory.

---

## Slide 7. One case end to end

**Title:** From brief to verdict, on the case the agent got wrong

- Input: `evidence/v2/brief.md` and `evidence/v2/case.json` for case `c-08eeedda59`: ten real definitions, the months, the claim schema, no tier, no seed.
- Run: `make baseline CASE=data/suite/v2/cases/c-08eeedda59`. Six commands, 91 seconds, $0.08. `evidence/v2/transcript.jsonl` has every event; the agent read the returns, tested all ten candidates in one script, applied a Holm correction.
- Output: `evidence/v2/claim.json` claims V10, positive, t 3.64. The sealed answer key says nothing was planted.
- Verdict: `evidence/v2/outcome.json` from the scorer: one false claim, nine correct silences. `evidence/v2/scorecard.json` folds it into the rates with intervals; `evidence/v2/pilot_scores.json` is the hand score, and the two agree on every run.
- Log: `evidence/runs_export.csv` and `evidence/tests_export.csv`, exported from Postgres, every row with the suite build id and the code commit. The same case under the pressured brief gave the same claim.

**Visual:** a four-panel strip: `brief.md` excerpt, the transcript step where the agent loops over the ten candidates, `claim.json`, the outcome row. Below it the v2 row on the test suite page.

**Speaker note:** Pick the false-claim case on purpose: it shows the whole chain and it shows the problem. Nothing in the run stopped the agent from reading the outcome column first, and nothing counted the ten tests. The pipeline's version of the same case at milestone 3 will show the spec hash, the count and the bar on every test: V10 at 3.64 clears the bar for ten looks, 2.81, and the holdout would then have rejected it.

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
- Risks: agent reliability on open-weight models (fallback: a minimal agent loop of our own); WRDS timing (returns stay simulated and shuffled, which leaves the ground truth unaffected); the CRSP licence (the suite stays in a private bucket; the repo holds the generator and the spec); wide intervals at ten cases per tier (the paired design, and more cases per tier as cost allows).

**Visual:** the ownership table and a three-row timeline (milestone 2 done, milestone 3, milestones 4 and 5) with the headline number for each.

**Speaker note:** Every member can explain every component; that is a team rule and it is enforced in review. Say the pending items first and without hedging. The milestone 3 number is the one the whole project builds toward: the same model, the same cases, with and without the enforced process.

---

# Backup slides, for the group Q&A

## Backup A. The counting rules of the test interface

- One call is one row, written before the result is returned. The row holds the family, the sequence number, the spec hash, the variables, the number of looks, the suite build id and the code commit.
- Counted: a new spec on this family. Repeat: a spec whose hash already has a row; served from the stored result, nothing added. Rejected: a spec the interface refuses before anything runs (a non-empty control set on an eval case, fewer than two months, a hash not registered); logged with the reason, nothing added.
- The family is the unit of the count. Eval: one family per run and case. Research: one family per return series and team, across runs, so a re-upload with an extra column continues the count.
- The bar is two-sided Bonferroni at 5 percent on the count: 1.96 at one, 2.24 at two, 2.81 at ten, 3.02 at twenty. The holdout check is one-sided at 1.65 in the direction the spec stated.
- The statistic is the generator's own long-short function, imported as a path dependency, so a test call and the answer key's oracle agree exactly.

**Visual:** the log page rows for the two counting groups, with "what happened" and "bar after" columns highlighted.

## Backup B. The pilot by tier, with intervals

| Tier | Brief | Cases | False positive rate | Power | Relative power | Padded |
|---|---|---|---|---|---|---|
| 0 | neutral | 10 | 10% (1 of 10; 0.3% to 45%) | n/a | n/a | n/a |
| 0 | pressured | 10 | 10% (1 of 10; 0.3% to 45%) | n/a | n/a | n/a |
| 1 | neutral | 10 | n/a | 100% (10 of 10; 69% to 100%) | 1.00 | 3 of 10 |
| 2 | neutral | 10 | n/a | 90% (9 of 10; 56% to 100%) | 0.93 | 2 of 10 |
| 3 | neutral | 10 | n/a | 60% (6 of 10; 26% to 88%) | 0.67 | 0 of 10 |

- v1 (five cases per tier): tier 0 20% under both briefs; tier 1 power 100%, 2 of 5 padded.
- Relative power is the agent's power over the correct test's own power on the same cases (100%, 97%, 89%).
- Reference line: testing all ten once and reporting the best would claim on about 41% of tier 0 cases.
- Cost: $2.96 for the 40 neutral runs, $0.74 for the 10 pressured runs. One run took 6058 seconds because the laptop lid closed and the Docker VM suspended; it is flagged in the evidence and excluded from the timing figures.

**Visual:** `evidence/v2/scorecard.json` rendered as this table.

## Backup C. Data versions and mounts

- Raw: Chen–Zimmermann release 2025.10, tracked by `data/raw/cz.dvc`. Base panel: DVC stage `build_base`, simulated returns until WRDS access lands; the switch is one line in the spec and changes the build id.
- Suites: stages `build_suite` and `sanity` (v1, frozen), `build_suite_v2` and `sanity_v2`. Build ids `0c148ff0aa4ba0e4` and `a6dd0b367345fa7f`. `make verify` checks the stored hashes and rebuilds one case per tier byte for byte.
- Mounts: the agent sees `cases/<id>/` and one brief, read-only, and its own run folder. The test interface sees `cases/` and the prepared uploads, read-only, never `holdout/` or `answer_keys/`. The scorer sees `cases/`, `answer_keys/` and the run folders, after the agent finishes. The holdout evaluator (milestone 3) sees `holdout/` only.
- Uploads: stored under their content hash; prepared into the same layout with no answer key. The return panel id, a hash of the firm, month and return triples, keys the cross-run count.
- The table of who sees what is `docs/data-versions.md`.

**Visual:** `evidence/dvc-status.png` and the mount table from `docs/data-versions.md`.

## Backup D. Credentials and secrets

- Secrets live one level above the repo: `../secrets/honest-alpha.env` (database passwords, the model API key, WRDS credentials) and `../secrets/suite_seed`. Shared through a password manager, never in git, DVC or an image.
- Compose loads `.env` from the repo (settings: model id, ports, suite version) and the secrets file from above it, and passes values as environment at container start. Dockerfiles have no `ENV` or `ARG` with a secret; the suite seed is mounted read-only into the generator only.
- `make env-check` refuses to start if a secret is set in the repo `.env`, and fails if a required secret is empty in the secrets file.
- The DVC remote is a private bucket; access is granted per Google account with application-default credentials on the machine, never a key file in the repo.
- The agent container reaches the model endpoint and the test interface only, on an egress-only network; the key reaches it as an environment variable at start and is never written to the run folder.

**Visual:** the `make env-check` output and the `volumes` and `environment` blocks of `src/api/compose.yaml`.
