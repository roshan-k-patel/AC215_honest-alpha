# Honest Alpha, milestone 3: what the system is and what the presentation shows

This page explains the project in plain words, for someone preparing or watching the milestone 3
presentation. It says what we built, how we test it, how we change it, what the results are, and
what each slide is there to show.

The deck: https://claude.ai/artifact/2zCM5xZM1JTQcDrwSRDMVp (21 slides).
A glossary at the end maps the plain words used here to the names in the code.

## 1. The problem

A researcher who uses an AI agent to look for variables that predict stock returns has a problem.
The agent can run test after test in seconds and report only the one that worked. Try enough ideas
on any data and one will look good by luck. A report that hides how many ideas were tried cannot be
trusted.

- In one milestone 2 run, an off-the-shelf agent ran 25 tests in 91 seconds. Its report corrected
  for 10 of them.
- When 10 ideas are tested on data with nothing in it and the best one is reported, the chance of
  a false finding is about 40%.

The fix is old and well known: count every test, and raise the pass mark as the count grows. The
hard part is making sure the count is complete. An agent that keeps its own count can leave tests
out, on purpose or by accident.

That is the headline problem. In practice the usual way, giving an agent the data and asking what
predicts returns, has five problems. Each one maps to a part of what we built.

| The problem | What goes wrong | What our system does |
|---|---|---|
| 1. Tests are not counted | The agent tries many ideas and reports the best one. | Counts every test, and raises the pass mark with the count. |
| 2. Nothing is remembered | A new session starts from zero. Tests run last week on the same data are forgotten. | Keeps one count per dataset across runs and sessions. Past runs can be searched. |
| 3. The agent sees the data first | It can look at the results, then write the idea to match. | The model writes its ideas before any test, and never sees the data. |
| 4. A copy looks like a finding | A variable that copies a real signal clears any pass mark. | Re-tests each finding with the others held fixed. |
| 5. The report cannot be checked | You get a write-up, with no record of what was run. | Writes every test to a log that cannot be edited. |

What they share: each one needs something kept outside the model, where the model cannot change it.

## 2. What the software is: two things

**A. A benchmark.** A set of test datasets where we know the right answer, and a scorer. It grades
any combination of a model and a harness: how often it makes a false finding, and how often it
finds the real signal. We use it to compare setups and to check every change we make.

**B. Our own harness.** A harness is the code around a model that decides what it sees and what it
can do. Ours runs a research job in seven fixed steps. The model never sees the returns data. Every
test goes through a separate test service that counts it and writes it to a log before it answers.

The benchmark is how we know whether the harness works. The harness is the thing a user would run
on their own data.

## 3. What is ours and what is off the shelf

| Off the shelf | Built by us |
|---|---|
| The models: Claude Opus 5.5, Claude Haiku 5.5, gpt-6.1-sol, called through their APIs. We train no weights. | Our harness: seven fixed steps around the model |
| OpenHands, an open-source coding agent. Our main baseline. | The test service and the log that cannot be edited |
| Claude Code and Codex CLI, the vendors' own harnesses. Two more baselines. | The test datasets and the scorer |
| | The console and its API |

Every result in the deck names its harness and its model, so our results are never blended with an
off-the-shelf tool's.

## 4. The three setups we compare

Every comparison uses the same model, the same datasets, the same task text and the same scorer.
Only the setup changes.

| Setup | What it is | Who keeps the test count |
|---|---|---|
| 1. No rules | OpenHands running the model. It gets the task, the data files and a shell, and runs any test it likes. | Nobody |
| 2. Rules in the prompt | Exactly setup 1, plus 139 words in the task that state our three rules. Nothing checks that it follows them. | The model itself |
| 3. Rules in code | The same model inside our harness. The rules are built into code. | The test service |

The three rules:

1. Write each idea and its direction before looking at returns. One test per idea.
2. Count every test, including the discarded ones. The pass mark rises with the count.
3. Before reporting more than one variable, re-test each one with the others held fixed.

What each comparison tests:

- **1 against 3** is the main test: does our harness make fewer false findings than an
  off-the-shelf agent?
- **1 against 2** shows what the rules do on their own.
- **2 against 3** shows what enforcing the rules in code adds over asking in a prompt.

Setup 2 is the control a sceptic would ask for. Without it, a win for our harness could come from
the rules alone.

## 5. Our harness: the information layers

Seven steps in a fixed order. Each step writes one file, and the next step reads it. The model
fills in four steps. Plain code does the other three.

| # | Step | Who | What it does | File it writes |
|---|---|---|---|---|
| 1 | Ideas | model | Writes up to 10 ideas from the task alone. Sees no data. | `01_hypotheses.json` |
| 2 | Plan | model | Writes one test per idea. The plan is then locked. | `02_design.json` |
| 3 | Run tests | code | Sends each locked test to the test service. | `03_results.json` |
| 4 | Review | model | Keeps or drops results that passed. Cannot add one that failed. | `04_audit.json` |
| 5 | Extra checks | model | Picks checks from a fixed list. Each one is counted. | `05_robustness.json` |
| 6 | Re-test | code | Re-tests each finding with the others held fixed. A copy of a real signal drops out. | `06_conditional.json` |
| 7 | Answer | code | Writes the findings, copying every number from the log. | `claim.json` |

Who decides what:

- **The model decides** which ideas to test, which results to drop and which extra checks to run.
- **Our code decides** the order of the steps, the limits, what clears the pass mark and the final
  answer.

The interfaces between the parts, and the rule code enforces at each:

| Boundary | What passes | Rule |
|---|---|---|
| Step to step | One JSON file | Checked against a schema. One repair attempt, then the run stops with no answer. |
| Harness to test service | A test request | Refused if it names a variable or months outside the dataset's allowed list. A repeat is free. |
| Test service to harness | The result, the count so far, the pass mark | Written to the log before the reply. If the log write fails, no result comes back. |
| Harness to scorer | The answer file | Every statistic must equal a logged result. Only the scorer reads the true answers. |

Each part runs in its own container and sees only what it needs. The harness container holds the
model key and no data. The test service holds the data and no model key. The log is Postgres, where
the application can add rows and can never change or delete them. The separation comes from which
files each container mounts and which network it is on.

## 6. What the system gives you that a normal model in a normal harness does not

**A complete count and a rising pass mark.** Every test is a row in the log, written before its
result is returned. The pass mark is computed from that count: 1.96 at one test, 2.81 at ten, 3.02
at twenty.

**A count that remembers.** The count belongs to the dataset. It carries over between runs and
re-uploads of the same data. A second run on the same dataset starts where the first one stopped,
even if the first run was weeks ago and in a different session. The model does not have to remember
anything: the log does. Repeating a test that was already run costs nothing and returns the stored
result.

**Search over past runs.** Every run leaves a transcript. Transcripts are cut into chunks, embedded
and stored in a vector database (Postgres with pgvector). A person can ask a question in plain
words, such as "which runs claimed V10 and what did they run", and get back the matching steps with
their run and step number. This is the retrieval feature. Today it is for people, through the
console and the API. The review step of the harness does not consult it yet.

**A record you can check and replay.** One file per step, a transcript, and the log. Because every
test's statistic is saved, we replayed all the stored runs under a different pass-mark rule with no
new model call.

The same list as a table, across the three setups (280 new datasets):

| | 1. OpenHands, no rules | 2. OpenHands, rules in prompt | 3. Our harness |
|---|---|---|---|
| Test count known, of 280 runs (Opus / Haiku) | 37 / 14 | 264 / 11 | 280 / 280 |
| A test can run without being logged | Yes | Yes | No |
| The model can see the returns data | Yes | Yes | No |
| Every number in the answer traced to a logged test | No | No | Yes |
| Can be re-scored later with no model calls | No | No | Yes |
| Cost per dataset (Opus) | $0.098 | $0.110 | $0.068 |

For OpenHands a count is "known" when the model chose to write one in its answer. Neither prompt
asks for that. Where a count was written, some were too low: 12 of 37 on Opus with no rules.

## 7. How it is tested: the evaluation framework

On real data nobody knows the right answer, so a tool like this cannot be graded there. We build
test datasets where we do know it.

How a test dataset is made:

1. Start from real firm data, 1990 to 2019.
2. Shuffle the returns within each month, so nothing predicts them.
3. Plant an effect of known size, a copy of it, or nothing.
4. Hide the answer. The variables are named V1 to V10.

The kinds of dataset:

| Kind | What is in it | What counts as a mistake |
|---|---|---|
| Nothing to find | No variable predicts returns | Any finding |
| One real signal, in three strengths | One planted variable | Missing it, or claiming another |
| A real signal and a copy | The planted variable and a look-alike | Claiming the copy |

The two sets:

- **60 practice datasets.** 20 with nothing to find, 30 with one signal, 10 with a copy. We tuned
  the harness on these. Their numbers flatter us.
- **280 new datasets (the holdout).** 120 with nothing to find, 120 with one signal, 40 with a
  copy. Nobody ran or read them until the design was locked on 12 November. Each setup ran them
  once. This is the fair test.

Inside every dataset there is a second layer of held-out data. A run can only test on the first
70% of months, 1990 to 2010. After the run ends, the scorer re-tests each finding once on the last
30%, 2011 to 2019.

Before the holdout was run we wrote down one main test: on the 40 copy datasets, does our harness
claim the copy less often than OpenHands, on Opus, by a paired test at the 5% level. We also wrote
down what would count against us.

## 8. How we make changes

No weights are trained. What we tune is the harness: its settings and the wording of its prompts.

The loop, on the 60 practice datasets:

1. Run the starting settings on all 60.
2. Change one setting. Run the same 60 again with the same model and code version.
3. Compare dataset by dataset.
4. Keep the change only if it meets a rule written before the run.

We also ran the same settings twice to measure noise. Two of 60 datasets changed, so a difference
of one dataset proves nothing.

The seven settings, where each started and what we tested:

| Setting | Kind of change | Starting value | Tested against | Locked design |
|---|---|---|---|---|
| Ideas allowed | How much it may search | 10 | 5 | 10 |
| Direction rule | A rule our code applies | Predicted direction only | Either direction | Either direction |
| Re-test step | A rule our code applies | Off | On | On |
| Review wording | The wording of a prompt | Doubt an opposite sign | Neutral | Neutral |
| What the review sees | What the model is shown | Every test | The count only | Every test |
| Reason with each idea | What the model must write | Written | Left out | Written |
| Reasoning effort | A model setting | Medium | Low | Medium |

What we never change while tuning: the model's weights, the datasets, how a test is computed, the
pass mark's 5% level, and OpenHands.

### How the experiments shaped the harness

Each layer of the harness is there because a run showed it was needed:

- **The plan step cannot drop an idea.** In the first real runs the model dropped one idea per
  dataset, once the planted variable. Now every idea gets its test.
- **The re-test step exists because counting alone does not remove a copy.** The first real run on
  a copy dataset claimed the copy: its statistic was 4.01 against a pass mark of 2.77. A copy
  carries a real effect second-hand, so it clears a pass mark that only counts tests.
- **Results count in either direction.** Three of the first six real signals we missed had the
  opposite sign to the one the idea predicted. The pass mark already pays for both directions.
- **The review wording is neutral.** When the review was told to doubt a result with the opposite
  sign, it rejected two real signals.
- **A refused test stops the run.** A review of the code found that a refused check was being
  counted as passed.

### Weights & Biases

Every setup run over a whole set of datasets is one tracked run in the W&B project
`rpatel9/honest-alpha` (100 runs).

- **What is tracked for each run:** its settings (the model, the harness, the setup, ideas
  allowed, the direction rule, the re-test step and more) and its results (false findings by kind
  of dataset, real signals found, cost per dataset).
- **How it gets there:** after scoring, a script uploads totals only. It refuses anything taken
  from the true answers. `scripts/log_sweep_wandb.py` uploads the settings of our harness, and
  `scripts/log_setups_wandb.py` uploads one run per setup, model and set of datasets, so the
  baselines sit beside our harness with the same result names.
- **The report:** `scripts/make_wandb_report.py` builds one report with three parts: the three
  setups on the 280 new datasets, the extra baselines on the 60 practice datasets, and the settings
  study.
- **What the settings study showed** (32 matched setups on Haiku, so each figure averages 16 setups
  that differ in one setting):
  - Allowing 10 ideas finds 66% of real signals. Allowing 5 finds 33%.
  - With the re-test step on, the copy is claimed in 19% of copy datasets. With it off, 44%. Real
    signals found barely move: 49% against 50%.
  - The other five settings did not move false findings.

The step-by-step path on the practice datasets, Opus:

| Setup | Copy claimed, of 10 | False finding on empty data, of 20 | Real signals found, of 40 |
|---|---|---|---|
| OpenHands | 8 | 2 | 39 |
| Our harness, starting settings | 6 | 0 | 34 |
| + results count in either direction | 5 | 0 | 35 |
| + re-test step | 1 | 0 | 33 |
| + both | 1 | 0 | 34 |
| + neutral review wording: the locked design | 1 | 0 | 37 |

## 9. Results

### The fair test: 280 new datasets

| | Opus: OpenHands / rules in prompt / our harness | Haiku: same order |
|---|---|---|
| Copy claimed, of 40 | 11 / 1 / 7 | 15 / 3 / 6 |
| False finding on empty data, of 120 | 7 / 10 / 9 | 7 / 9 / 6 |
| Real signals found, of 120 | 111 / 89 / 94 | 114 / 86 / 81 |
| False findings left after the re-test on months kept back, of 280 | 6 / 1 / 2 | 8 / 1 / 1 |
| Cost per dataset | $0.098 / $0.110 / $0.068 | $0.004 / $0.005 / $0.002 |

The main test, OpenHands against our harness on copies: on Opus p = 0.125, so by our own rule it
is not confirmed and could be chance. On Haiku p = 0.004, which is clear.

### What held up

- The re-test step halves copy claims: 14 down to 7 of 40 against our harness with counting alone
  (p = 0.039).
- The rising pass mark works: the same runs with a fixed pass mark make 47 false findings on the
  120 empty datasets. With the rising one, 9.
- Our harness is the cheapest setup on every model.

### What it cost, and what is open

- **Fewer real signals found.** 94 against 111 of 120 on Opus. The rising pass mark is where they
  go: a replay with a fixed pass mark finds 113.
- **Rules in a prompt did as well on accuracy.** On Opus, OpenHands told our rules claimed the copy
  once in 40. So the accuracy comes from the rules. What our code adds is the guarantee: a count
  nobody can skip, a record that cannot be edited, and a lower cost.
- **Practice numbers flattered us.** Copy claims were 1 against 8 of 10 on practice datasets and 7
  against 11 of 40 on new ones.

### More baselines, on the practice datasets

We also ran the vendors' own harnesses, so the baseline does not rest on OpenHands alone.

| 60 practice datasets | Copy claimed, of 10 | False finding on empty data, of 20 | Real signals found, of 40 |
|---|---|---|---|
| **Opus 5.5** | | | |
| OpenHands | 8 | 2 | 39 |
| Claude Code | 7 | 1 | 39 |
| Claude Code + rules | 0 | 1 | 37 |
| Our harness | 1 | 0 | 37 |
| **Haiku 5.5** | | | |
| OpenHands | 7 | 1 | 40 |
| Claude Code | 5 | 0 | 40 |
| Claude Code + rules | 0 | 0 | 31 |
| Our harness | 0 | 0 | 31 |
| **gpt-6.1-sol** | | | |
| OpenHands | 8 | 1 | 39 |
| Codex CLI | 8 | 1 | 39 |
| Codex CLI + rules | 0 | 0 | 28 |
| Our harness | 1 | 0 | 37 |

The vendor harnesses behave like OpenHands. With our rules in its prompt, Claude Code matches our
harness. Codex with the rules also avoids every false finding, and it finds fewer real signals
than our harness on the same model: 28 against 37 of 40 (p = 0.004). Our harness also runs on a
model from another vendor with no changes.

## 10. Where it runs

- **On Google Cloud, public:** the console and its API, as a Cloud Run service with a storage
  bucket. It cannot start a run.
- **On Google Cloud, private:** our harness, as a Cloud Run job with three containers per task: the
  harness, the test service and the log. Only our account can start it. Three practice datasets run
  there gave the same test counts, statistics and answers as on the laptop, and the log refused an
  attempt to change a row.
- **On our machines:** the benchmark's 5,500 runs, through Docker Compose, and the scorer, which
  reads the true answers.

## 11. What the presentation is supposed to show

One question runs through the whole talk: if you let an AI agent search data for signals, which
setup can you trust? The same model is set up in three ways, and every slide belongs to one of
four parts. Each setup keeps one colour on every slide: grey for no rules, amber for rules in the
prompt, violet for our harness.

1. **The three setups.** What we compare, what is ours, and the datasets that grade every setup.
2. **Inside our harness.** The seven steps, the interfaces, the log and the cloud deployment.
3. **Tuning and the final test.** How we changed the harness by experiment, tracked in Weights &
   Biases, and the held-out test.
4. **Results.** The advantages and disadvantages of each setup, with the numbers.

The messages to land:

- **The problem is real.** An agent can try many tests and report the best one, and nobody counts.
- **We built our own harness.** The models and OpenHands are off the shelf. The harness, the test
  service, the log, the datasets, the scorer and the console are ours.
- **We test it fairly.** Three setups on the same model, a design locked before the final test,
  and held-out data at two levels.
- **We change it by experiment.** One change at a time on practice datasets, with a rule written
  before each run.
- **The verdict, stated plainly.** Our harness gives an enforced record of every test, fewer copy
  claims than an agent with no rules, and the lowest model-call cost. A prompt with the rules also
  helps. The cost of the rules is fewer real signals found.

The deck has 21 slides and no appendix. The speaker script, with answers to likely questions, is
`docs/slides/ms3-speaker-script.md`.

Slide by slide:

| # | Slide | What it is there to show | Time |
|---|---|---|---|
| 1 | Cover | The idea, and the findings with their numbers | 0:20 |
| 2 | Try enough ideas and one will look real by luck | The headline problem as one picture, and the fix | 0:40 |
| 3 | Five problems with asking an agent, and what we built for each | Each problem, the part of our system that answers it, and what we measured | 0:30 |
| 4 | Upload a table, get findings with every test counted | The user, with the console showing the demo dataset and its two runs | 0:50 |
| 5 | Three ways to set up the same model | Part 1. The three setups as one picture | 0:45 |
| 6 | What is off the shelf, and what we built | Part 1. Our contribution, and what each comparison tests | 0:35 |
| 7 | Test datasets where we know the right answer | Part 1. The evaluation framework, and why a copy is a false finding | 0:40 |
| 8 | Seven fixed steps, each passing a file to the next | Part 2. Our harness as a diagram | 0:50 |
| 9 | The seven files of one run, and what each holds | Part 2. The file each step writes, with a real excerpt from the demo run | 0:30 |
| 10 | The interfaces: what crosses each boundary | Part 2. The rule our code enforces at each boundary, and the MCP server | 0:40 |
| 11 | Every test is recorded, and the pass mark rises | Part 2. The log, the count that remembers, search for people | 0:35 |
| 12 | Our harness and the console run on Google Cloud | Part 2. The deployment, the verified cloud run, and its limit | 0:45 |
| 13 | Tuning: we change the harness, one setting at a time | Part 3. The tuning loop and the four settings that mattered | 0:40 |
| 14 | Weights & Biases: every setup is tracked the same way | Part 3. What is tracked and how, with the baselines beside our harness | 0:35 |
| 15 | Weights & Biases: what the settings study told us | Part 3. The two matched comparisons behind the locked design | 0:35 |
| 16 | The final test: 280 new datasets, run once | Part 3. The held-out test and the test written down in advance | 0:30 |
| 17 | 280 new datasets: the rules cut copy claims | Part 4. The fair test, as a chart | 1:05 |
| 18 | What our harness adds, in numbers | Part 4. Six measured results, and what only our harness enforces | 0:45 |
| 19 | Advantages and disadvantages of each setup | Part 4. The verdict, setup by setup, Opus on the new datasets | 0:35 |
| 20 | Next: four priorities | Next steps, with the plan to extend MCP and why the JSON files stay | 0:40 |
| 21 | What we delivered, and the statistics behind it | The wrap-up | 1:25 |

This follows the structure Patrick asked for: about one minute of introduction, one minute on the
user and the console, ten minutes on the experiments, the deployment, the evaluation framework, the
harness interfaces and the logging, thirty seconds on what comes next, and two minutes to wrap up.
The Weights & Biases slides show what is tracked, how, and the conclusions drawn.

Points to say out loud, because a listener will ask:

- **"Is this just an off-the-shelf model in an off-the-shelf harness?"** No. The harness, the test
  service and the log are ours. OpenHands, Claude Code and Codex are only baselines.
- **"Couldn't you just put the rules in the prompt?"** For false findings, yes, and we show that. A
  prompt gives no proof that the rules were followed. Our harness does.
- **"Why did the main test fail on Opus?"** 40 copy datasets cannot confirm a 10-point gap. It is
  clear on Haiku. More copy datasets come next.
- **"Which numbers can I trust?"** The 280 new datasets. The practice numbers flatter the harness,
  and we say so on the slide.

## 12. What comes next

1. **Better evaluation.** Two real signals that overlap (20 built, about 100 needed), a signal
   present in only part of the period, and 120 to 170 copy datasets.
2. **Stronger comparisons.** GPT, Claude Code and Codex on the new datasets, and an open model.
3. **A better harness.** Find more real signals: let code write the tests, and re-test on months
   kept back inside the run. The test service is now also an MCP server
   (`src/test_interface/README.md`). The next step there is to run OpenHands and Claude Code through
   it, which tests enforcement on its own.
   Fine-tune a small open model for the review step.
4. **Milestone 4.** Tests and CI, and a lasting log on Cloud SQL for cloud runs.

## 13. Glossary: plain words and the names in the code

| Plain word here | Name in the repo |
|---|---|
| Our harness | The pipeline, harness level d, `src/harness` |
| The locked design | The frozen design, tag `ms3-design-frozen`, `specs/harness_frozen.env` |
| OpenHands, no rules | The free agent, the baseline, harness level a, `src/baseline` |
| Rules in the prompt | The disciplined brief, `specs/brief_disciplined.md` |
| Claude Code, Codex CLI | The vendor baselines, `src/vendor_baseline` |
| Setup | Arm |
| Test | Look |
| Pass mark | Hurdle, bar |
| Test service | Test interface, `src/test_interface` |
| The log | Postgres table `tests`, append-only |
| Practice datasets | Suite `v3_dev`, 60 cases |
| New datasets, the holdout | Suites `v3_holdout`, `v3_null` and `v3_signal`, 280 cases |
| Nothing to find | Tier 0, no-signal |
| One real signal | Tiers 1 to 3, planted |
| A real signal and a copy | Tier 4, padding, decoy |
| Months kept back | The holdout months, the holdout replay |
| Ideas, plan, review, extra checks, re-test | Hypothesis, design, audit, robustness, conditional |
| Re-test step | `net_of_claims`, the conditional check |
| Search over past runs | Retrieval, "ask the log", `GET /ask` |

## 14. Where things are

| What | Where |
|---|---|
| The deck | https://claude.ai/artifact/2zCM5xZM1JTQcDrwSRDMVp |
| The speaker script and likely questions | `docs/slides/ms3-speaker-script.md` |
| The likely questions as a PDF | `docs/slides/ms3-likely-questions.pdf` |
| The upload demo | `demo/README.md` (`make demo-upload`) |
| Every run, result and decision | `docs/ms3-experiment-log.md` |
| The plan written before the final test | `docs/ms3-confirmation-plan.md` |
| The harness and its settings | `src/harness/README.md` |
| The test service, its counting rule and its MCP server | `src/test_interface/README.md` |
| Search over past runs | `docs/retrieval-flow.md` |
| The vendor baselines | `src/vendor_baseline/README.md` |
| Deployment | `docs/deployment.md`, `deploy/cloudrun/harness-job/README.md` |
| Weights & Biases | https://forge.coreweave.com/wandb/rpatel9/honest-alpha |
| The live console | https://honest-alpha-api-3ihzh7kaia-uc.a.run.app/console.html |
