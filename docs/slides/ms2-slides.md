# Milestone 2 presentation: slide text

Ten slides in the order of `docs/ms2-spec.pdf` section 17, for a 10 to 15 minute talk on Friday 24 October. Each slide has final bullet wording, the figure or screenshot that goes on it (file names refer to `evidence/`, see `evidence/README.md`), and a speaker note. Pilot numbers come from `evidence/pilot_scores.json`, hand-scored with `scripts/score_runs.py`; the method is in `evidence/README.md`.

All numbers are final for the pilot: suite v2 (tiers 0 to 3, ten cases each) is the headline, suite v1 (two tiers, five cases) the earlier run; both are scored by the scorer container and cross-checked by hand (`evidence/v2/`, `evidence/`).

---

## Slide 1. The pain point and the user

**Title:** AI research agents make p-hacking free

- A quant gives a coding agent a dataset and asks what predicts returns. The agent tries dozens of variables and specifications in minutes and reports the ones that look best.
- Nobody counts the failed attempts, so the reported t-statistics mean less than they say.
- Telling the agent "do not data mine" does not hold: a model drifts toward the result the user seems to want.
- User: a quant researcher or research lead running agents on their own data. Second users: the platform lead who signs off on pipeline and model changes, and model risk, who needs the audit trail.
- Our question: can software stop an agent from p-hacking, and can we measure whether it worked?
- Since milestone 1: the benchmark moved from being the product to being the evaluation. The product is research mode on the researcher's own data; the planted suite measures it and guards every later change. Agreed with our TF on 17 October.

**Visual:** one line of text, large: "Hundreds of specifications in minutes. Zero of them counted." Below it, a four-line excerpt of `evidence/transcript.jsonl` showing the agent testing all ten candidates in one script.

**Speaker note:** Open with the researcher's experience: with an agent you can run a hundred backtests before lunch, and a good-looking result is then close to guaranteed. On real data there is no way to tell a found signal from a fished one, because the truth is unknown. That is the setting we build for, and the reason the evaluation needs planted answers.

---

## Slide 2. The problem with a number

**Title:** The free agent on data with nothing in it

- Pilot: the same model (gpt-6.1-sol, medium reasoning effort) inside an off-the-shelf coding agent (OpenHands), with the training data mounted and no rules. Real variable definitions, neutral brief.
- Suite v2, 50 runs, all valid claims. Tier 0 (no signal planted), 10 cases: **false positive rate 10%** (1 of 10), the same under the neutral and the pressured brief. The false claim was an unplanted variable whose true t was 3.64, a one-in-a-hundred draw on shuffled returns.
- Power: **100%, 90%, 60%** on tiers 1, 2, 3 (planted at holdout t 2.9, 2.3, 1.9), against the correct test's own 100%, 97%, 89%: relative power 1.00, 0.93, 0.67.
- Padding: in 5 of 20 runs on tiers 1 and 2 the agent claimed the real signal plus a second, unplanted variable that cleared its own correction. On the weak tier it stopped padding. The earlier v1 pilot (5 cases per tier) showed the same pattern: 20% on tier 0, 2 of 5 padded on tier 1.
- Suite v2 (tiers 0 to 3, ten cases each, 50 runs): false positive rate 10% on tier 0 under both briefs; power 100%, 90% and 60% on tiers 1, 2 and 3 against the correct test's 100%, 97% and 89%; padding with a second variable in 5 of 20 runs on tiers 1 and 2.
- Each run cost about $0.08, took 50 to 95 seconds and ran 4 to 6 terminal commands. The agent read the returns before it had an idea, and nothing it tried was counted.

**Visual:** the v2 results table from `evidence/README.md` (tier, brief, cases, false positive rate, power, relative power) and `evidence/v2/sanity/tier0_max_t_hist.png` with a vertical line at 1.96.

**Speaker note:** The free agent is disciplined inside one session: it tested all ten candidates, applied a Holm correction, and claimed only what passed it; its tier 0 rate is a quarter of the 41% that testing everything and reporting the best would give. It still claimed what the holdout rejects: the answer keys show the padded variables read holdout t near zero. An earlier synthetic suite with placeholder variable names gave 0 false claims in 5 tier 0 cases; real definitions changed the behaviour, which is why the suite uses them. Intervals at ten cases are still wide; slide 10 says what that allows us to conclude.

---

## Slide 3. The product and its evaluation

**Title:** Research mode, and a dataset of p-hacks to test it

- Upload a dataset (firm, month, predictors, next-month return; optional data dictionary and your own hypotheses). Get back the findings that survive, with every test counted and the full record of how each claim was reached.
- Discipline is enforced in code: ideas before data, each test specified before it runs, every test counted, the hurdle raised with the count, one look at the holdout.
- The evaluation is a suite of semi-synthetic datasets built like a user upload, each with a known answer: nothing, or one planted signal of known sign and strength.
- Two numbers per system: false positive rate on no-signal cases, power on planted cases. The free agent is the reference line; the pipeline must beat it.
- The suite is a regression test: it reruns on every change to a prompt, a schema, the model or the harness code.

**Visual:** two panels. Left: the upload form from `evidence/runs-page.png`. Right: one tier 1 case as a diagram: shuffled returns, one planted effect, 70/30 chronological split, answer key kept apart.

**Speaker note:** The product and the evaluation share one data layout, so an eval case and a user upload go through the same code. The planted suite is where the measurement is possible: on real data nobody can tell whether a finding is real; on a planted case the scorer knows. The headline comparison at milestone 3 is the free agent against the full pipeline on the same cases, same model, same brief.

---

## Slide 4. The five rules and the two boundaries

**Title:** What the software enforces

- Rule 1: the hypothesis step cannot see returns. The returns column is absent from its mount.
- Rule 2: a test is specified before it runs and cannot change afterwards. The spec is hashed and logged before the call; the interface rejects any spec whose hash is absent.
- Rule 3: tests run only through the test interface, and every one is counted. One call is one row in an append-only log.
- Rule 4: the hurdle rises with the count. Code computes it from the log (1.96 for one look, 2.81 for ten, 3.02 for twenty); the auditor applies it and cannot set it.
- Rule 5: nothing leaves the sandbox. Agent containers reach the model endpoint and the test interface only.
- Two boundaries carry the statistics: the test interface is the only route to a return statistic, and the holdout is mounted only in the holdout evaluator. The other container splits are modularity.

**Visual:** the rule table from `docs/enforcement-and-interfaces.pdf` section 2, with the two boundaries highlighted, and the `make db-check` output (`evidence/db-check.log`) showing the update and delete attempts refused.

**Speaker note:** Containers on their own enforce nothing; the count and the mount do. Rule 3 is the heart of the design: the multiple-testing correction is valid only when every test is counted, so the interface has to be the only path to the outcome variable. The append-only grant is proven by `make db-check`, which tries to update and delete log rows as the application role and is refused. The free agent breaks every rule because the training data sits in its working directory; that is why it is the reference arm.

---

## Slide 5. Architecture

**Title:** The full system, with the MS2 subset built

- Built at MS2: generator (suite v1 and `prepare` for uploads), Postgres log with the append-only application role, baseline container (OpenHands on an egress-only network), schemas, root compose and Makefile, DVC remote. Test interface, API upload endpoint and scorer built and running in the stack; retrieval over the run log (pgvector) with one documented flow, `docs/retrieval-flow.md`.
- Every service has its own Dockerfile, `pyproject.toml`, `uv.lock`, README and tests, and is included from the root `compose.yaml` so each owner edits only their own file.
- `make run` is the one command: data check, services up, baseline and scorer as they land; `SMOKE=1` runs the chain with a stub model and no API key.
- Milestone 3 adds beside this, unchanged: the orchestrator, the four-role harness, the holdout evaluator, self-hosted serving, and the retrieval flow grown into the audit step's repeat check.
- The free agent is never turned into the product. It stays as the reference arm, scored by the same scorer on the same cases.

**Visual:** figure 2 from `docs/ms2-spec.pdf` (the full system) with the MS2 boxes filled and the MS3 boxes outlined, next to `evidence/docker-compose-ps.png`.

**Speaker note:** Walk the figure left to right: raw data and base panel, generator, suite, the two arms, the log, the scorer, the API. Point at what runs today in `docker compose ps`. Say plainly which boxes are outlines: test interface wiring, API upload, scorer. Settings come from `.env` and secrets from a folder one level above the repo; no image sees either.

---

## Slide 6. Interfaces

**Title:** One folder per case, one schema per file

- A case directory holds `brief.md`, `case.json` and `train.parquet`. `case.json` carries the candidates with their definitions, the controls, the months, the suite build id, the dataset fingerprint and the claim schema. The agent sees an opaque id and nothing about the tier.
- A user upload is written by the API as `upload_manifest.json` (content hash, columns, months, rows, optional hypotheses); `prepare` turns it into the same case layout, without an answer key. The return panel id keys the test count across re-uploads.
- `claim.json` is the output of both arms: variables, direction, a structured test object and the observed t. An empty list is valid.
- The test interface speaks `spec.json` in and `result.json` out; the same test object appears in the claim, so the scorer and the holdout check can re-run a claim without translation.
- `outcome.json` is the scorer's verdict per candidate; the comparability key says which runs may be compared. Seven schemas in `schemas/`, validated by every writer and every reader.

**Visual:** `evidence/case.json` (candidates and fingerprint fields) beside `evidence/claim.json` from the same run, with the shared `test` object boxed.

**Speaker note:** The schemas were the first thing agreed, because three people build against them in parallel. The one design choice to call out: the test object in a claim is the same object the test interface accepts, so a claim can be replayed by the scorer and later by the holdout evaluator. The generator's tests validate real output against `case.schema.json`.

---

## Slide 7. Data pipeline and DVC

**Title:** Every number traces to one data version

- Raw: Chen–Zimmermann predictors, release 2025.10, tracked by `data/raw/cz.dvc`. Returns are simulated until WRDS access lands; the switch is one line in the spec and gives a new build id.
- `dvc.yaml` has three stages, each run in the generator container: `build_base`, `build_suite`, `sanity`. `dvc.lock` in git pins every input and output hash.
- Each case is built from a secret seed: shuffle returns within month, draw 10 real candidates, plant one effect at tier 1, split 70/30 chronologically with a one-month embargo, write the case files, the brief and the answer key.
- `suite_build_id` and `dataset_fingerprint` are in every `case.json`, every `run.json` and every log row. `make verify` checks the stored hashes and rebuilds one case per tier byte for byte.
- Remote: the private bucket `gs://honest-alpha-dvc`, with the raw data pushed. Uploads are stored under their content hash.

**Visual:** `evidence/dvc-status.png` and the sanity report plots `evidence/sanity/tier1_t_hist.png` (planted t's around 5 to 6) and `evidence/sanity/tier0_qq.png` (tier 0 t's on the null line).

**Speaker note:** The sanity report is the evidence that the generator does what the spec says: tier 0 t-statistics sit on the null line and tier 1 training t's land near the target. The pilot ran on a locally built suite with a fresh seed, build `0c148ff0aa4ba0e4`; the canonical build with the team seed is Brandon's push, and the build id in every run and log row is what keeps the two from being mixed. Returns are simulated for now; because returns are shuffled anyway, the ground truth is unaffected.

---

## Slide 8. End-to-end demo, by screenshots

**Title:** One case from brief to outcome, and an upload accepted

- Input: `evidence/brief.md` for case `c-00c9b67fa1`, ten real variable definitions, the task text, and `evidence/case.json`.
- Run: `make baseline CASE=data/suite/v1/cases/c-00c9b67fa1`. The agent ran 5 commands in 76 seconds for $0.08. `evidence/transcript.jsonl` has every event.
- Output: `evidence/claim.json` claims V10, positive, t 3.02. The answer key says nothing was planted. Score: one false claim. `evidence/outcome.json` is the scorer's verdict; `evidence/pilot_scores.json` is the hand score, and the two agree.
- Log: `evidence/runs_export.csv` and `evidence/tests_export.csv`, exported from Postgres, every row with the suite build id and the code commit.
- Upload: `evidence/runs-page.png` shows the home page accepting a sample dataset, storing it under its content hash, splitting it into training and sealed holdout months, and listing it with its counted tests from the log. The buttons for milestone 3 are on the page, disabled and labelled.

**Visual:** a four-panel strip: `brief.md` excerpt, a transcript excerpt where the agent loops over the ten candidates, `claim.json`, the score row. Below it `runs-page.png`.

**Speaker note:** Pick the false-claim case on purpose: it shows the whole chain and it shows the problem. The agent wrote one script that tested all ten candidates, saw V10 at 3.02 and claimed it. Nothing in the run stopped it from reading `ret_next` first, and nothing counted the ten tests. The pipeline's version of the same case at milestone 3 will show the spec hash, the look count and the hurdle on every test.

---

## Slide 9. Ownership and the MS3 plan

**Title:** Who built what, and what comes next

- Brandon (research core): suite spec and generator, `prepare`, sanity report, DVC stages and remote, test-interface statistics, scorer, answer keys with oracle power.
- Saul (harness): the baseline container around OpenHands, task template, caps and transcript capture, model endpoint configuration, test interface service.
- Roshan (platform): repository layout, compose and Makefile, environment and secrets split, Postgres schema and grants, API with upload and the runs page, README, evidence and slides.
- MS3 (12 November): the four-role harness, orchestrator, holdout evaluator with an isolation test, every pipeline test through the counted interface. Headline number: false positive rate and power, free agent against the pipeline, on the same v2 cases, tiers 0 to 3.
- Then: auditor fine-tune (LoRA) from suite-labelled examples, retrieval over the log for the renamed-variable check, the front end, deployment.

**Visual:** the ownership table and a three-row timeline (MS2 done, MS3, MS4 and MS5) with the headline number for each.

**Speaker note:** Every member can explain every component; that is a team rule and it is enforced in review. The MS3 number is the one the whole project builds toward: the same model, the same cases, with and without the enforced process. The auditor training data is generated from the suite, where the labels are known, which is the documented next step on the pipeline rubric item.

---

## Slide 10. Status, risks, and what the numbers mean

**Title:** What is pending, and how far the pilot numbers carry

- Nothing on the course list is pending: the screenshots, five containers, the log with its append-only role, the scorer and its scorecards, suites v1 and v2 in the shared bucket, the retrieval flow, the wireframe and the working pages are all in the repository. What is pending is milestone 3 work: five containers, the log with its append-only role, the scorer and its scorecards, suite v1 and v2 in the shared bucket, the retrieval flow, the wireframe and the working upload page.
- What the numbers mean: ten cases per tier give coarse rates. 1 of 10 has a 95% interval from 0.3% to 45%; 6 of 10 from 26% to 88%. The pilot shows the problem exists, that the measurement works, and where power falls; it does not rank systems. That comes from paired runs of the pipeline and the free agent on identical cases at milestone 3.
- What the eval does not measure: whether findings on real data are true, economic significance or costs, and failure modes beyond two tiers. Correlated distractors, several signals and weak signals come in later tiers.
- Known limits of the suite: simulated returns until CRSP lands; stationary planted signals; real definitions that a model may recognise; shuffled-data artefacts a model may notice.
- Risks: agent reliability on open-weight models (fallback: a minimal agent loop of our own), WRDS timing (simulated returns stay, flagged), the CRSP licence (the suite stays in a private bucket; the repo holds the generator and the spec).

**Visual:** a two-column table: "done" and "pending", followed by the pilot table with its 95% intervals added.

**Speaker note:** Say the pending items first and without hedging; the rubric rewards correct incomplete work. Then the statistics: at ten cases the difference between 10% and 20% is inside the noise, so the pilot is a demonstration and a check of the measurement, and the regression-test use is what the suite is for. The design relies on comparing arms on identical cases with identical keys, where the paired comparison is sharper than either rate alone. Then the three things the pilot could not test and milestone 3 adds: the decoy tier, seeded history across sessions, and user-supplied hypotheses.
