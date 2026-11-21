# Milestone 3: speaker script and likely questions

The deck: https://claude.ai/artifact/2zCM5xZM1JTQcDrwSRDMVp (21 slides).
The guide to the system and the numbers: `docs/slides/ms3-readme.md`.

The script is about 2280 words, which is close to 15 minutes at a normal speaking pace (about 150
words a minute). The times on the slides add up to 14:30. That is at the limit of the slot, so
slide 9 (the files) or slide 3 (the five problems) is the one to shorten if a rehearsal runs long.
Each slide's speaker notes in the deck carry the same text. It follows the structure Patrick asked
for on the checkpoint call:

| Patrick's structure | Slides | Time |
|---|---|---|
| Narrative introduction, about 1 minute | 1 to 3 | 1:30 |
| The user and the UI, about 1 minute | 4 | 0:50 |
| The experiments, the deployment, the evaluation framework, the interfaces, the logging, about 10 minutes | 5 to 19 | 10:05 |
| Future work, about 30 seconds | 20 | 0:40 |
| Milestone and statistics wrap-up, about 2 minutes | 21 | 1:25 |

A suggested split of speakers, so that each person presents what they will be asked about:
Saul takes slides 1 to 4 and 20, Roshan takes 5 to 12, Brandon takes 13 to 19 and 21.

Three things to keep the same in every sentence:

- Name the harness and the model with every number. "OpenHands with Opus", "our harness with Opus".
- Say "our harness" for what we built and "OpenHands" for the baseline.
- Say "practice datasets" and "new datasets". The new ones are the held-out test.

---

## Part A. The script

### 1. Cover (0:20)

We are group 69, and this is Honest Alpha. An AI agent doing research can try test after test and
report only the one that worked. We built a harness that counts every test in code, and we compared
it with off-the-shelf agents. Up front: our harness kept a complete test count in every run, cut
false findings on our hardest datasets, and cost less. A prompt with our rules helps too. The cost
of the rules is fewer real signals found.

### 2. Try enough ideas and one will look real by luck (0:40)

Here is the problem in one picture. An agent tests ten ideas on data where nothing predicts
anything. Nine fall below the usual pass mark. One lands above it by luck. With ten tries that
happens about 40 percent of the time, and that figure is a calculation. The report then says "V7
predicts returns" and never mentions the other nine. We saw this in milestone 2: an agent ran 25
tests in 91 seconds and corrected for 10. The fix is old: count every test and raise the pass mark.
It works only if every test is counted. And counting is one of five problems.

### 3. Five problems with asking an agent, and what we built for each (0:30)

Each problem maps to a part of what we built, and each has a number behind it. One is the count.
Two: nothing is remembered between sessions, so our log keeps one count per dataset across runs.
Three: the agent sees the data before it has an idea, so in our harness the model writes its ideas
first and never sees the numbers. Four: a variable that copies a real signal looks like a second
finding, and our re-test step halves those claims. Five: all you get is a report, so we write every
test to a log that cannot be edited. Every fix lives outside the model.

### 4. Upload a table, get findings with every test counted (0:50)

The user is a quant researcher with a table of firms by month. They want to know which variables
predict next month's return. This is our console, showing a dataset we uploaded for this demo. It
has eight candidate variables. We built it so that gross profitability is real and operating margin
is a look-alike copy of it. One command ran our harness on it. The first run counted 14 tests and
claimed one variable, V3, which is gross profitability. The copy cleared the pass mark on its own
and the re-test step dropped it. The second run added no tests: all 14 came back from the log. A
run took 17 seconds and a fifth of a cent. The console shows the upload, the count and the log, and
a run is started from the command line today.

### 5. Three ways to set up the same model (0:45)

This is the comparison the whole talk rests on. We take one model and set it up three ways. Setup 1
is OpenHands, an off-the-shelf agent, with no rules. It reads the data, writes its own code and
hands back a report. Setup 2 is the same thing with 139 words added to the task: our three rules in
plain words. Nothing checks that it follows them. Setup 3 is the same model inside our harness. The
rules are code. The model never sees the numbers. It asks a test service for each test, and that
service counts and logs the test before it answers. Grey, amber and violet mean these three setups
on every slide.

### 6. What is off the shelf, and what we built (0:35)

To be exact about our contribution. The models are bought in: Opus, Haiku and gpt-6.1-sol through
their APIs. We train no weights. OpenHands is our main baseline. Claude Code and Codex CLI are
extra baselines on the practice datasets only. What we built is on the right: the harness, the test
service, which is also an MCP server, the log, the test datasets, the scorer and the console, with
over 400 automated tests. The main test is setup 1 against setup 3. Setups 2 and 3 differ in more
than enforcement, so that comparison is a prompt against our whole workflow.

### 7. Test datasets where we know the right answer (0:40)

Every setup is graded the same way. On real data nobody knows the right answer, so we build
datasets where we do. We take real firm data, shuffle the returns so nothing predicts them, and
plant an effect of known size on a variable chosen at random, or plant nothing. There are three
kinds. Nothing to find: any finding is false. One real signal: did the run find it? And a real
signal with a copy of it. The copy adds nothing once the real signal is known, so claiming it is a
false finding. There are 60 practice datasets for tuning and 280 new ones held out for one final
test.

### 8. Seven fixed steps, each passing a file to the next (0:50)

Inside our harness. Seven steps in a fixed order set by plain code. Purple steps are a model call.
Amber steps are code. In step one the model reads what each variable measures and writes up to ten
ideas, each with a direction and a reason. It sees no numbers, here or later. It then writes one
test per idea, and the plan is locked. Code sends each test to the test service. The model reviews
the results that passed and can drop one, and it cannot bring back one that failed. It picks extra
checks from a fixed list. Code re-tests each finding with the others held fixed, and code writes
the answer from the log.

### 9. The seven files of one run, and what each holds (0:30)

Each step leaves one file, and together they are the record of a run. These come from the same demo
run, with the numbers rounded. The ideas file holds a variable, a direction and a reason. The plan
holds one test per idea and a hash that locks it. The results hold each statistic with the count
and the pass mark. Then the review, the extra checks and the re-test, where operating margin is
dropped. The answer copies its numbers from the log.

### 10. The interfaces: what crosses each boundary (0:40)

Each step writes one file with a JSON schema. A model answer that breaks its schema gets one repair
attempt, then the run stops. The test service refuses a variable or a month outside the allowed
list, and it writes the test to the log before it replies. The answer may only carry numbers that
match a logged result. So the model makes the research choices, and code makes every decision that
touches the count. The fourth row is new: the same test service is now an MCP server, the standard
Patrick suggested. It is the same code, count and log. No agent has run the benchmark through it
yet.

### 11. Every test is recorded, and the pass mark rises (0:35)

The log. This is the console's test count screen for one uploaded dataset. The stepped line is the
pass mark: 1.96 for one test, 2.24 after two, 2.77 after nine. Four runs touched this dataset and
they share one counter. A repeated test returns the stored result and is not counted again. The
application can add rows and cannot change or delete them, and one command proves that. Transcripts
are also stored in a vector database, so a person can search past runs from the console.

### 12. Our harness and the console run on Google Cloud (0:45)

Deployment. One script copies only the code each image needs, Cloud Build builds the images,
Artifact Registry stores them tagged with the git commit, and Cloud Run runs them. Our harness is a
private Cloud Run job with three containers: the harness, the test service and the log. The console
is a public Cloud Run service, and it cannot start a run. We verified the job on three practice
datasets: the test counts, statistics and answers matched the laptop, and the log refused an
attempt to change a row. One limit today: the cloud log lasts for one run. The benchmark itself was
run on our machines.

### 13. Tuning: we change the harness, one setting at a time (0:40)

We train no weights, so what we tune is the harness, on the 60 practice datasets. The loop: run the
starting settings, change one setting or one prompt, rerun the same 60 with the same model and
code, and compare dataset by dataset. A change is kept only if it meets a rule written before the
run. Four of the seven settings mattered. Five ideas found half as many signals as ten. Counting a
result in either direction found one more signal. The re-test step took copy claims from 6 of 10 to
1. A neutral review wording found three more signals with no new false finding.

### 14. Weights & Biases: every setup is tracked the same way (0:35)

All of this is tracked in Weights & Biases. One W&B run is one setup: one harness, one model, one
set of datasets. There are 100 runs, and the baselines sit beside our harness. Each run records its
settings and its results. After scoring, a script uploads totals only, and it refuses anything
taken from the answers. On screen is our report for Opus on the 280 new datasets: the three setups,
on copy claims, empty data, signals found and cost.

### 15. Weights & Biases: what the settings study told us (0:35)

The same report holds the settings study: 32 setups of our harness on Haiku in a balanced design,
so each bar averages 16 setups that differ in one setting. Left: with ten ideas the harness finds
66 percent of real signals, with five it finds 33 percent. Right: with the re-test step on, the
copy is claimed in 19 percent of copy datasets, and with it off, 44 percent. No other setting moved
false findings. So the locked design has ten ideas and the re-test step on.

### 16. The final test: 280 new datasets, run once (0:30)

The practice datasets chose our settings, so their results flatter us. For a fair test we locked
the settings, the prompts and the analysis script under a git tag. We wrote down one main test in
advance: on the 40 copy datasets, does our harness claim the copy less often than OpenHands, with
the same model. Then every setup ran all 280 new datasets once, and nothing was scored until all
had finished.

### 17. 280 new datasets: the rules cut copy claims (1:05)

The results. Each bar is a count of datasets. Left, copy claims, the main test. Against OpenHands
with no rules, our harness cut copy claims from 15 to 6 with Haiku, p = 0.004, which is confirmed.
With Opus it cut them from 11 to 7, p = 0.125, so by our own rule that is not confirmed. The prompt
setup claimed the fewest copies on both models: 1 and 3. Middle, empty datasets: the three setups
are level. Right, the cost of the rules: with Opus, OpenHands finds 111 of 120 real signals, the
prompt setup 89, our harness 94. After the scorer re-tests each finding on the months kept back,
OpenHands is left with false findings on 6 datasets of 280, and our harness on 2.

### 18. What our harness adds, in numbers (0:45)

Here is what our harness adds, in six numbers. A complete test count in all 280 runs with each
model. With the prompt, Opus wrote a count in 264 runs and Haiku in 11, and nothing checks those.
Copy claims with Haiku fell from 15 to 6. The model-call cost is 30 percent lower with Opus and
half with Haiku. Bottom row, each part doing its job. The same runs replayed with a fixed pass mark
give 47 false findings on empty data where the rising pass mark gives 9. The re-test step halves
copy claims. And on practice datasets the drop in copy claims holds for three models from two
vendors. Only our harness enforces the count outside the model.

### 19. Advantages and disadvantages of each setup (0:35)

Side by side, for Opus on the new datasets. OpenHands with no rules finds the most signals and
claims the most copies, and in most runs nobody knows how many tests it ran. The prompt setup
claims the fewest copies with nothing to build. Its count rests on trust and it has the highest
model-call cost. Our harness has the enforced count and the lowest model-call cost. It finds fewer
signals than no rules, still claims some copies, and is more to build and run.

### 20. Next: four priorities (0:40)

Four priorities. A sharper test: 120 to 170 copy datasets so a 10-point gap can be confirmed, and
harder cases with two overlapping signals. More real signals: tests written by code, and a re-test
on the kept-back months inside the run. Third, extend MCP, as Patrick suggested. Today the counted
test is an MCP tool. Next our harness calls it through MCP, and then the rules themselves become
tools that any agent must use: register ideas first, re-test, submit the answer. The JSON files
stay, because they are the record of a run. And milestone 4: tests and CI, a lasting log on Cloud
SQL, and the front end on our harness's runs.

### 21. What we delivered, and the statistics behind it (1:25)

To wrap up. On the left is what milestone 3 delivered. Our own harness: seven fixed steps, a test
service and a log that cannot be edited, in separate containers. An evaluation framework: 60
practice and 280 held-out datasets with known answers, and a scorer. 100 tracked runs in Weights &
Biases. The console on Google Cloud, and our harness as a private cloud job. The test service as an
MCP server. Over 5,500 runs, 36,000 logged tests and over 400 automated tests, for about 170
dollars of model calls. On the right, the statistics. Copy claims with Haiku: 6 against 15, which
is clear. With Opus: our harness minus OpenHands is minus 10 points, with an interval from minus 21
to plus 1, which could be chance. Forty copy datasets gave about a one in five chance of confirming
a gap that size, so more copy datasets come first. The loss of real signals is clear: 14 points
with Opus. And the prompt setup did better than our harness on copies, on both models. So, in one
line. Our harness gives an enforced record of every test, fewer copy claims than an agent with no
rules, and the lowest model-call cost. A prompt with the rules also helps. The cost of the rules is
fewer real signals found. Thank you.

---

## Part B. Questions Patrick is likely to ask

This part is also a PDF to hand round: `docs/slides/ms3-likely-questions.pdf`.

Each answer is short enough to say in about 30 seconds. The slide to show is in brackets.

### On the contribution

**1. "What here is yours, and what is off the shelf?"** [slide 6]
The models and OpenHands are off the shelf, and so are Claude Code and Codex CLI. We wrote the
harness in `src/harness`, the test service, the append-only log, the dataset generator, the scorer,
the API and the console. Every result names its harness and its model.

**2. "An off-the-shelf model in an off-the-shelf harness is a gray area. Is that what this is?"** [slide 6]
That combination is our baseline only. The thing we are graded on is setup 3: the same model inside
a harness we wrote, where code fixes the order of the steps, the model never sees the data, and a
separate service counts every test. Setups 1 and 2 exist so that setup 3 has something fair to be
compared with.

**3. "Is your harness built on OpenHands?"** [slide 6]
No. It shares no code with OpenHands. It is our own Python package, `src/harness`, with its own
prompts, schemas and test service. OpenHands appears in the project only as a baseline. On the
checkpoint call this came across as "sort of", and that was wrong.

**4. "Did you run an open-weight model?"**
No. The call notes say one ran, and that is a mistake in the notes. Every run so far uses Opus 5.5,
Haiku 5.5 or gpt-6.1-sol. An open model is in the next steps, first as a fourth model in the same
harness and then fine-tuned for the review step.

**5. "Which models ran in which harness?"** [slide 6]
Opus and Haiku ran in OpenHands and in our harness on both sets of datasets. gpt-6.1-sol ran in
both on the practice datasets only. Claude Code ran Opus and Haiku, and Codex CLI ran gpt-6.1-sol,
on the practice datasets, each with no rules and with the rules in the prompt.

### On the harness and its interfaces

**6. "Why custom JSON and not a standard like MCP?"** [slide 10]
We have both now. The steps inside our harness pass JSON files with schemas, and the harness calls
the test service over one HTTP call. Since the checkpoint we also made the test service an MCP
server, with the official MCP library. It has three tools: run one counted test, list the
datasets, and get the count for a dataset. The test tool takes the same request and returns the
same reply as the HTTP call, and both paths share one count and one log. It can require a secret
token on every request. What it does not have yet is an agent using it on the benchmark, and it is
not deployed to the cloud.

**7. "What does MCP buy you?"** [slide 10]
An agent we did not write can use the counted test with no custom code and no shell. That makes a
new experiment possible: OpenHands or Claude Code with our test service as their only way to run a
test. That would test enforcement on its own, which the comparison of setups 2 and 3 does not.

**8. "If you are moving to MCP, why keep the JSON files?"** [slides 9, 20]
They do different jobs. MCP is how a tool is announced and called. The files are the record of a
run: one per step, each checked against a schema, and enough to replay the run. An MCP message is
JSON with a JSON schema too, so the request and reply formats carry over unchanged. The plan is to
extend MCP in three stages: the counted test as a tool, which is done; our harness calling it
through MCP; then the rules themselves as tools any agent must use, such as registering ideas first.

**9. "Does the model really write its ideas without seeing the data?"** [slides 8, 9]
It sees the task and what each variable measures, for example "market leverage: total liabilities
divided by market value of equity". It sees no values, no returns and no test results, at that step
or any later one. So an idea is a variable, a direction and an economic reason. On the benchmark
the planted effect sits on a variable chosen at random, so the definitions do not give the answer
away.

**10. "Walk me through the separation of concerns."** [slide 10]
The model chooses the ideas, drops results in review and picks extra checks. Code sets the order of
the steps, the limits, what clears the pass mark and the final answer. The harness container holds
the model key and no data. The test service holds the data and runs the statistics. The log is a
Postgres database where the application role can insert and cannot update or delete. The scorer
runs after the run and is the only part that reads the true answers.

**11. "What stops the model from cheating inside your harness?"**
It has no way to compute anything. It never receives the returns. Its only route to a number is the
test service, which logs the test first. The answer file is written by code, and every statistic in
it must match a logged result. What the model can still do is choose poor ideas or drop a real
result in review, and that shows up as fewer signals found.

**12. "What happens when the model returns something malformed?"**
The answer is checked against the step's schema. It gets one repair attempt that quotes the error.
A second failure stops the run with no answer, and the scorer counts that as no valid answer.

### On logging and retrieval

**13. "What exactly do you log, and how do you know it cannot be edited?"** [slide 11]
One row per test: the dataset, the variable, the kind of test, the statistic, the count so far and
the pass mark, written before the result goes back. Events and runs have their own tables. The
application's database role has insert permission only. `make db-check` tries an update and a
delete as that role and both are refused. The same check ran on Cloud Run.

**14. "How does the count carry across runs?"**
The count is keyed on the dataset's return data and the team. A new run, a new session or a
re-upload of the same table lands on the same counter. A repeated test returns the stored result
and adds nothing to the count. This holds wherever the log persists, which today means our
machines. On Cloud Run the log lasts for one run until we move it to Cloud SQL.

**15. "Where is the RAG, and what is it for?"** [slide 11]
Run transcripts are cut into chunks, embedded and stored in Postgres with pgvector. A person asks a
question in the console and gets the nearest steps with their run. It is a tool for people who
review runs. The harness does not consult it during a run. If we ever feed past results back into
a run, that has to go through the count like any other look at the data.

### On the cloud deployment

**16. "Is the harness deployed to the cloud, or does it run locally?"** [slide 12]
Both exist. The harness runs as a private Cloud Run job with three containers per task: the
harness, the test service and the log. We ran three practice datasets there with gpt-6.1-sol and
the locked settings, and the test counts, statistics and answers matched the laptop runs. The
5,500 benchmark runs were made on our machines with Docker Compose.

**17. "What is not done on the cloud side?"**
Three things. The cloud log lasts for one task, so it needs Cloud SQL to carry the count. The job
shares a service account with the console and should get its own. And the scorer stays local on
purpose, because it reads the true answers.

**18. "Why can the public console not start a run?"**
A run spends a model key, and an uploaded file is untrusted input that could carry hidden
instructions. So the public service reads and displays. Runs are started by an account with
permission on the project.

**19. "How are the data and the images versioned?"**
The test datasets are built by DVC stages from a base table and a secret seed, and stored in a
Cloud Storage bucket as the DVC remote. Each set has a build id. Images are tagged with the git
commit. The locked design is the git tag `ms3-design-frozen`.

### On the experiments and Weights & Biases

**20. "What do you track in W&B, and how?"** [slides 14, 15]
One run per setup: its settings as config and its scored totals as summary. 100 runs: 42 setups of
our harness from tuning, 18 setup summaries that put the baselines beside our harness, 21
scorecards, 17 paired comparisons, the final test and the settings study. A script uploads after scoring and refuses
any payload that contains a dataset's answer.

**21. "What did you conclude from it?"** [slide 15]
Two settings moved the results. Ten ideas against five doubled the real signals found, 66 percent
against 33. The re-test step cut copy claims from 44 percent to 19 with no loss of signals. The
other five settings did not move false findings.

**22. "Why did you not use a W&B sweep?"**
The settings study is a fixed, balanced design of 32 setups decided in advance, so that each
setting can be read off as a matched comparison. A sweep agent picks the next setup as it goes,
which suits a search for the best score. We logged each setup of the fixed design as its own run.

**23. "You have no training. What is your training setup?"** [slide 13]
The harness is what we fit. The 60 practice datasets act as train and validation data, the settings
and prompts are the parameters, and the 280 new datasets are the test set. Each change was one
setting or one prompt, judged by a rule written before the run.

### On the evaluation and the results

**24. "How do you know the held-out test is clean?"** [slide 16]
No person or agent had run or read the 280 new datasets before the design was locked. The plan, the main test and the analysis script were committed
before the tag. Each setup ran once and nothing was scored until all had finished. The script's
output was committed unedited.

**25. "Your main test failed on Opus. Why should I believe the harness helps?"** [slides 17, 21]
On Opus we cannot claim it, and we say so. The gap is 10 points in our favour with an interval from
minus 21 to plus 1. Forty copy datasets gave about a one in five chance of confirming a gap that
size. The same test on Haiku is clear, 6 against 15. On the practice datasets our harness claims
far fewer copies with all three models, and those are the datasets we tuned on. The next step is a
set with 120 to 170 copy datasets.

**26. "The prompt did better than your harness on copies. Why build a harness?"** [slides 18, 19]
For false findings alone, a prompt is enough, and that is one of our results. The harness is for
what a prompt cannot give. The count is enforced and complete in all 280 runs. With the prompt,
Haiku reported a count in 11 of 280 runs. The model never sees the data. Every number traces to a
logged test. The count carries across runs. And it costs less per dataset.

**27. "Why does your harness find fewer real signals?"**
Two reasons, from what we see so far. It gets one test per idea and a pass mark that rises with
every test, so a faint signal can miss a bar that an uncounted agent never faces. And the re-test
and review steps sometimes drop a real signal. The fixes we will try are tests written by code from the idea, and a
re-test on the months kept back inside the run.

**28. "Is a copy really an error? It does predict returns."**
It predicts returns only through the real signal. Once the real signal is in the model the copy
adds nothing, so a report that lists both overstates what was found. That is why the scorer counts
a claimed copy as a false finding. We agree the case is harder to explain than an empty dataset,
which is why slide 7 defines it.

**29. "Does a result on synthetic data say anything about real data?"**
It says how each setup behaves when the truth is known, which cannot be measured on real data. The
datasets start from real firm data, and the returns are shuffled and rebuilt with a known effect.
It does not tell us how many real-world signals exist.

**30. "Why OpenHands as the baseline and not the vendors' own tools?"** [slide 6]
OpenHands is open source, runs any model and is easy to pin to a version. We then ran Claude Code
and Codex CLI on the practice datasets to check. With no rules they claimed the copy about as
often as OpenHands: 7, 5 and 8 of 10 with Opus, Haiku and GPT, against 8, 7 and 8. With the rules
in the prompt they claimed none.

**31. "How much did this cost, and are you leaning on top-tier API keys?"**
About 170 dollars of model calls for over 5,500 runs. Haiku costs a fifth of a cent per dataset in
our harness and shows the same pattern as Opus, and the settings study and the demo run on it. The
vendor baselines ran on subscriptions. Our harness is the cheapest of the three setups on every model, because the
model writes short structured answers and code does the statistics.

### Questions aimed at one person

**Roshan, platform.**

- *"Show me how one test travels through the system."* The harness posts a request to the test
  service. The service checks the variable and months against the dataset's allowed list, runs the
  test, inserts a row in the log with the new count and pass mark, and only then replies.
- *"What does the cloud job need to become production-ready?"* Cloud SQL for a lasting log, its
  own service account, and a second secret so it can run Claude models as well as GPT.
- *"How do secrets stay out of the repo and the images?"* They live in one file outside the repo.
  The build script copies only the code each image needs. On the cloud the model key is in Secret
  Manager and is read at run time.

**Brandon, research core.**

- *"Why Bonferroni for the pass mark?"* It is simple, it needs only the count, and it is
  conservative, which suits a tool whose job is to prevent false findings. The pass mark is the
  two-sided 5 percent level divided by the number of tests so far.
- *"Why is the re-test step code and not a model step?"* It is a mechanical check with a fixed
  rule: test each finding with the others held fixed and drop it if nothing is left. Making it code
  means it runs the same way every time, and its tests are counted like any other.
- *"What is the paired test you use?"* An exact McNemar test on datasets where the two setups
  disagree, with the same model and the same datasets on both sides.

**Saul, front end.**

- *"What can a user do in the console today?"* See the benchmark, open any stored run step by
  step, upload a dataset, see its test count and pass mark, and search past runs.
- *"What can they not do yet?"* Start a run from the browser. That is milestone 4, together with
  the React front end on our harness's runs.
- *"How would a first-time user understand a result?"* A run opens step by step, and the test
  count screen shows the pass mark rising with each test.

---

## Part C. What to have open while recording

- The deck, in present mode.
- A terminal in the repo with `make up` already running, to show `make demo-upload` if there is
  time after the talk. It takes about a minute.
- The W&B report: https://forge.coreweave.com/wandb/rpatel9/honest-alpha (Reports, "Honest Alpha:
  the setups side by side, and what tuning showed").
- The live console: https://honest-alpha-api-3ihzh7kaia-uc.a.run.app/console.html
