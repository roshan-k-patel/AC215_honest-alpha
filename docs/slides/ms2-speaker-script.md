# Milestone 2 talk: speaker script

Three presenters, two handoffs. Brandon opens with the problem and the measurement (slides 1 to 6), Roshan presents what is built (7 to 12), Saul closes with what comes next (13 to 15). Each entry is the spoken text for one slide, about 130 words a minute; the time in the heading is the budget. The same text is in each slide's speaker note in the deck. The appendix slides are for Q&A and have no script; each answers the question in its title.

| Presenter | Slides | Time |
|---|---|---|
| Brandon | 1 to 6 | 5:20 |
| Roshan | 7 to 12 | 4:40 |
| Saul | 13 to 15 | 2:10 |
| Total | 15 slides | 12:10 |

Q&A ownership: Brandon takes the statistics (the bar, the holdout, the suite, the scorer, the pilot numbers, simulated returns); Roshan the platform (containers, interfaces, credentials, data versions, the log and retrieval, model choice and cost); Saul the agent (the prompt, OpenHands, the milestone 3 pipeline, risks on open-weight models). Anyone may answer anything; the owner answers first.

## Brandon

### 1. Honest Alpha (20 s)

Good morning. We are group 69, Honest Alpha: Roshan, Saul and me, Brandon. Our question is on the slide: can software stop an AI research agent from p-hacking, and can we measure whether it worked? The project has two halves. A product that counts every test an agent runs, and a suite of datasets with planted answers that measures whether the counting works. I will take the problem and the measurement, Roshan what we have built, and Saul what comes next.

### 2. A quant who hands data to an AI agent cannot tell a found signal from a fished one (45 s)

Our user is a quant researcher, or a research lead, who runs AI agents on their own return data. Behind them sit the platform lead who signs off on changes and model risk, who needs the audit trail. The pain: an agent tries dozens of variables and specifications in minutes and reports the ones that look best. Nobody outside the agent counts the attempts. On real data the truth is unknown, so a lucky result and a real one look the same. The card on the right is a real run from our evaluation. One script tests all ten candidates, a second reruns the best one fifteen ways, 25 t-statistics in 91 seconds, and then it claims. None of those 25 were counted anywhere outside the agent.

### 3. What the system gives a researcher: every test counted, every run on record, and a log that answers questions (60 s)

What the system gives that researcher. One file in: firm, month, predictors, next month’s return. That path is built. A memo out: the claims that survived, the test and the bar behind each, and everything tried and rejected. That arrives at milestone 3 with the pipeline. Three things make the memo trustworthy. First, every test is counted and the bar rises. This is the multiple-testing correction, enforced: one look needs a t above 1.96, ten looks need 2.81. The count is kept outside the agent, on the data itself, across runs and across people. The door, the log and the cross-run count are built. Second, every run is on record: one id, the model, the brief, prompt and schema versions, the commit, the data fingerprint, the cost, every step, the claim and the verdict. 71 runs today, each with its page. Third, the log answers questions. Every step of every run is indexed by meaning, so “which runs claimed V10” returns the runs and the exact steps. That is built; at milestone 3 the same index spots a disguised repeat of an earlier test.

### 4. The one rule everything serves: every look at the returns is counted, and the bar rises with the count (60 s)

The one rule everything serves. Left, the rule: a two-sided Bonferroni bar on the count of looks. 1.96 for one look, 2.81 for ten, 3.02 for twenty. The free agent judges every result at 1.96, the dashed line. The orange square is a claim from our pilot: recomputed t of 3.64, which clears the bar even at ten looks, and the sealed months read it at minus 0.11. Right, the rule running on our log page: one door for every statistic on returns, one log that no session can edit, and a count after and a bar after on every row. Tests on the same returns share one count across runs and people: two runs on the uploaded dataset, three looks, bar 2.39. A repeat is served from the log and adds nothing. If asked: the family is the return series plus the team, so a colleague next week or a re-upload with an extra column continues the count; the holdout opens once at the end, three looks per dataset, one-sided at 1.65.

### 5. We built the ruler first: datasets with planted answers, so a system can be scored (60 s)

We built the ruler first, because on real data no product claim can be checked. A case looks exactly like a user upload: returns shuffled within each month so nothing real survives, ten real published predictors as candidates, and either nothing planted or one signal of known strength. Suite v2 has four tiers of ten cases. Two numbers per system: how often it claims a signal where there is none, and how often it finds the one that is there. The same suite reruns on every change to a prompt, a schema, the model or the harness, so it is our regression test. The chart is the free agent over 50 runs. As claimed: 10 percent false positives under both briefs, and power of 100, 90 and 60 on the three planted tiers. After the holdout replay: 0 percent, and 70, 80, 50. The dashed caps are what a correct single test would achieve. Ten cases per tier gives wide intervals, so this shows the problem exists and the measurement works. Ranking systems needs the paired comparison at milestone 3.

### 6. What the ruler tells us: four runs, four kinds of verdict, one flow each (75 s)

Four real runs, the same chain every time: brief and data in, a claim out, the scorer checks it against the sealed answer and replays it on the sealed months. One: nothing planted, claim made. The agent ran 25 t-statistics and claimed V10 at t 4.1. The count alone would have let it through; the sealed months read minus 0.1 and dropped it. Two: a signal planted on V9, found at t 5.0, holds at 3.0 on the sealed months. The clean case. Three: the signal on V10 found, plus V2 claimed as a padded extra. Both pass the sealed months, so the padding survives. This is the case the pipeline’s counting is aimed at. Four: the signal on V1 found correctly at 5.6, then lost at the holdout, 0.4 on the sealed months. That is the price of the holdout, counted as power lost. About 80 seconds and 8 cents each, and every run has its own page. Roshan will show what we built around this.

## Roshan

### 7. Where we are: the filled boxes run today, the dashed ones arrive at milestone 3 (45 s)

Thanks, Brandon. This is the only full picture of the system. The filled boxes run today: the generator with two suites, the free agent, the test interface, the scorer, the API with three pages, and Postgres with the log. Five containers from one compose file; make run runs the chain end to end, and the terminal on the right shows the services up and the jobs run once. Dashed is milestone 3: the orchestrator, the four-role harness, the holdout evaluator and the memo. Nothing built changes. The dashed boxes plug into two doors that exist: the test interface, for every test, and the holdout evaluator, for the sealed months.

### 8. What crosses each boundary: a file with a schema, validated on both sides (40 s)

What crosses each boundary is a file with a schema, validated by the writer before writing and by the reader on reading. Seven schemas exist now: case, upload manifest, spec, result, claim, outcome and the comparability key. The dashed arrows are the calls the harness will make through the same files. It reads the case the way the free agent does, sends a spec and gets a result back, and writes the same claim the scorer reads. The formats stay fixed. What the roles write into them, the prompts and the fields, is what gets tuned, and every change is a new comparability key that the suite scores against the previous one before it is kept.

### 9. Containers are not the orchestration. They buy two things the statistics depend on: who can see what, and what cannot be changed (60 s)

At the last check-in we heard that a line of containers is not orchestration. Agreed, and this slide says what the containers are for. A container boundary gives a different view of the files per process, a different network per process, and a pinned environment. That is what two of our rules need: the sealed months and the answer keys must be unreachable from anything that runs model-written code, and the log must be unreachable for editing. What a container does not give is the order of steps, the counting and the bar. Those are ordinary code and would be the same in one process, so the four model roles share one container. Only three boundaries carry a guarantee. The free agent mounts one case read-only on its own network. The scorer is the only container with the answer keys and starts after the agent exits. The test interface is the only route to a statistic on returns, with a database role that can insert and never update or delete. make check runs all five services’ tests and proves the grants.

### 10. Why six containers instead of one: nothing is sent between them. Each process gets its own slice of one disk and its own network (45 s)

So why six containers and not one? Nothing is sent between them: one data directory, mounted differently per container, and the log in Postgres. The agent’s filesystem holds one case and its own run folder, so no code it writes can read the sealed months, the keys, other runs or the database. Two networks: the agent alone with the model endpoint, the services with Postgres. The table lists what each container sees and reaches. One honest gap: today the agent can reach the internet through the host, so it could look up a candidate’s published sign. Milestone 3 adds an allow-list proxy, model endpoint only, proved by a CI test run from inside each container. The pipeline then becomes one more container that mounts nothing, so the two arms differ in their mounts and in nothing else.

### 11. The suite is the versioned data: a build id pins everything that made it (40 s)

Data versioning, which for us is the suite. A build id pins the spec, the base panel, the seed hash, the generator code and the brief template. DVC tracks the raw files, the base panel and both suites in a private bucket, and dvc.lock in git pins the version each commit was built against. To replicate: git clone, dvc pull, make check, make run in smoke mode. With the team seed, make verify rebuilds one case per tier byte for byte. Without it you get a valid suite with a different build id, and the README says so. The figure shows which container mounts which version.

### 12. What the setup already tells us: every run is a labelled example, and the log is searchable (50 s)

What the setup already tells us. Every run leaves a transcript, a claim and the scorer’s verdict, keyed by suite build, model, harness and brief. On a suite case the label is known: which claims were true and which were fished. That is our TF’s phrase, a dataset of p-hacks. Today it is the regression test. At milestone 3 it is the paired comparison, pipeline against free agent on identical cases, and the index that catches repeats. Later it is training data for the audit role. And it is searchable now: 1110 transcript steps embedded in pgvector. The page shows “which runs claimed V10 and what did they run”; each hit is the exact step that wrote the claim, linked to its run. If asked about 71 against 65: 71 is every run the database knows, including interface smoke runs with no transcript; 65 transcripts are embedded. Saul takes it from here.

## Saul

### 13. What milestone 3 adds: the pipeline, a fixed order in which code applies the bar (60 s)

Thanks, Roshan. Milestone 3 adds the pipeline: four model roles in one harness container, run in this fixed order by the orchestrator. Hypothesis, which never sees returns. Design, one spec per idea, hashed before it runs. The test interface, which is built: one call per spec, counted, the bar returned with the result. Audit, which applies the bar that code computed and checks for disguised repeats. Robustness, where each check is a counted test. And the holdout, opened once at the end. A rejected candidate goes back to the start with its failed test still in the log. Audit runs before robustness on purpose: robustness checks are counted tests, so running them on failed candidates would raise the bar for everything else. The number milestone 3 produces: false positive rate and power, pipeline against free agent, on the same v2 cases with the same model and brief, both verdicts.

### 14. How the setup grows: a bigger ruler, a richer log, and a count that knows when a look should raise the bar (40 s)

How the setup grows, in three threads. The ruler: four tiers of ten exist and generation is seconds per case. Next, more cases per tier, tiers with a close relative of the planted variable, several signals and weak signals, and a held-out suite version never tuned on. The log: one row per counted test exists, with every transcript and verdict searchable. Next, the pipeline’s own events, hypotheses, specs, verdicts and the memo, written as a run happens. The count: the family across runs and people exists. Next, the hard cases: a renamed or transformed variable caught by retrieval over earlier specs, and a re-upload with some returns changed, both tuned on cases with seeded history.

### 15. Who built what, and the one number milestone 3 is for (30 s)

Who built what. Brandon the research core: the generator and suite specs, DVC, the scorer, and the statistics in the test interface. Me, the harness: the free agent’s sandbox around OpenHands, the task template, caps and transcripts, the model client. Roshan the platform: the repository, compose, the database and its grants, the test interface service, the API and its pages, retrieval, and the evidence. Milestone 2 is done; nothing on the course list is pending. Milestone 3 is 12 November: the harness, the orchestrator, the holdout evaluator, and the one number the whole project builds toward, the same model on the same cases, with and without the enforced process. Thank you. We are happy to take questions.
