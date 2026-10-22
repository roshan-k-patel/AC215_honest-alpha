# Team preparation: what we built and why

Every member should read this and then open the linked code. The rubric assesses
understanding of the entire project, including code assisted by AI. Individual
checks are approximately five minutes with 3–4 questions; repository navigation
is allowed. [Official presentation and grading guidance](https://harvard-iacs.github.io/2026-AC215/milestone2/#tf-presentation--evaluation).

## The explanation everyone should be able to give

A financial researcher uploads historical stock-month data and asks what might
predict returns. A coding agent writes and runs analysis code. Trying many tests
and reporting only the strongest can turn chance patterns into apparent findings.
Our proposed product controls that investigation: specify tests, record attempts,
restrict data access, check surviving findings on reserved months, and retain the
evidence. We evaluate whether those rules help using datasets with known answers.

The product is the investigation of the researcher's data. The benchmark evaluates
that product. The baseline is the unconstrained coding agent against which we
will compare our controlled workflow. These are three distinct things.

## Confirmed implementation and remaining work

| Component | What it does today | Why it exists |
|---|---|---|
| Generator/preparation | Builds benchmark cases; validates and splits user uploads | Reproducible data inputs and known answers for evaluation |
| Baseline | OpenHands writes and runs Python on one training case | Reference behavior and a genuine investigation, not field interpretation |
| Test interface | Computes supported statistics and records/counts requests | Persistent attempts, duplicate suppression and a declared hurdle |
| Scorer | Checks structured claims against hidden planted answers and replays supported tests on holdout | Objective, specified evaluation without grading generated prose |
| API/UI | Upload, preparation, run/results/log pages and retrieval endpoints | Basic user/backend interaction and evidence inspection |
| Postgres + pgvector | Persistent structured logs and transcript embeddings | Exact test history plus source retrieval |

Five application containers plus Postgres infrastructure. API, test interface and
Postgres are services; generator, baseline and scorer are jobs. The baseline does
**not** call the counted-test service. The connected harness, orchestrator,
protected product validation, evidence memo and UI analysis button remain work.

Code map: [Makefile](../../Makefile), [root compose](../../compose.yaml),
[generator](../../src/generator/README.md), [baseline](../../src/baseline/README.md),
[test interface](../../src/test_interface/README.md), [scorer](../../src/scorer/README.md),
[API routes](../../src/api/api/app.py). Read implementation for current behavior;
some older per-service README wording predates the implemented retrieval/pages.

## Data and evaluation

**User input:** firm identifier, month, predictors and next-month return, with an
optional dictionary and hypotheses. Preparation maps names to V1, V2, etc.,
validates the table, and makes a chronological 70/30 split with a one-month embargo.
A user upload has no benchmark answer key. The included sample is fully synthetic.

**Benchmark:** Chen–Zimmermann predictor definitions, currently simulated returns,
within-month shuffling, and known planted variables/signs/strengths. V2 has forty
distinct cases: ten null, ten stronger, ten weaker and ten weakest. Forty neutral
runs plus ten repeated null cases under a pressured brief make fifty runs, not
fifty independent datasets. Hidden answers do not go to the agent.

**Scoring:** a false claim selects an unplanted variable. Power is the fraction of
planted variables claimed with the correct sign. Schema validity only means the
claim has the expected format. The canonical replay uses the supported long-short
statistic and a directional holdout hurdle of 1.65. Its method may differ from the
agent's chosen HAC statistic. Exact-identity scoring can label a correlated proxy
false; the benchmark does not establish profitable trading or truth on all data.

| Neutral v2 result | As claimed | After holdout |
|---|---:|---:|
| Null cases with a false claim | 1/10 | 0/10 |
| Stronger signal detections | 10/10 | 7/10 |
| Weaker signal detections | 9/10 | 8/10 |
| Weakest signal detections | 6/10 | 5/10 |
| True detections, all planted tiers | 25 | 20 |
| Unplanted-predictor claims, all 40 cases | 6 | 2 |
| Extra false claims across the two stronger tiers | 5/20 runs | 2/20 runs |

The main slide uses the totals across all forty neutral cases: 25 of 30 planted
predictors recovered becomes 20 of 30; six unplanted claims become two. Thus the
check removes four false claims and five true detections. The null-only 0/10
does not mean no false claims remain across the full suite. With ten cases,
0/10 still has an exact 95% upper bound about 31%. The pressured brief produces
the same null decisions in this pilot. Do not claim that it proves a pressure
effect or deliberate p-hacking. The local evidence has the per-run summaries
and one complete v2 execution trace, rather than all forty raw runs and datasets.

Worked null case: `c-08eeedda59`, run `r-v2-neutral-c-08eeedda59`. The scorer gives
training t 3.635 and holdout t −0.1146. The agent's own HAC t is 4.114. It tested
ten candidates, used Holm correction and performed robustness checks. The result
supports independent validation; counting alone would not necessarily have
rejected it. Each of the five lost planted detections also falls below the
canonical holdout threshold despite a strong training statistic.
[Measurements](../../evidence/v2/scorecard.json), [worked verdict](../../evidence/v2/outcome.json),
[datasheet](../eval-datasheet.md), [scoring code](../../src/scorer/scorer/score.py).

### Detailed intervals for preparation

The six-slide presentation uses aggregate counts. These per-condition intervals
retain the detailed interpretation from the earlier slides. Each condition has
ten distinct cases. Exact 95% binomial intervals after holdout are:

| Condition | Measure after holdout | Observed | Exact 95% interval |
|---|---|---:|---:|
| No signal | Runs with an unplanted claim / valid runs | 0/10 | 0.0–30.9% |
| Stronger | Correctly signed planted detections / planted signals | 7/10 | 34.8–93.3% |
| Weaker | Correctly signed planted detections / planted signals | 8/10 | 44.4–97.5% |
| Weakest | Correctly signed planted detections / planted signals | 5/10 | 18.7–81.3% |

Intervals come from [the scorecard](../../evidence/v2/scorecard.json), rounded to
one decimal place. The no-signal row measures false-claim rate; the other rows
measure power. Before holdout, a detection credits the planted identity and sign
without requiring the canonical training statistic to pass. Invalid runs would
be excluded from rate denominators and counted separately. All saved pilot runs
have valid claim schemas, which is a format check rather than a quality verdict.

### Planned research protocol

The connected product will prepare data, specify a test before exposing its
result, execute and count attempts, audit and freeze final claims, then validate
on reserved data and report with evidence. Its coordinator is the harness.
Each stage should receive only the data and history it needs. Failed attempts
remain in the research record. These are design goals beyond the current free
baseline; the counted-test service works separately and mandatory routing is
still to be integrated.

## Test counting and enforcement

One candidate variable is one look. Controls add no looks. An identical normalized
specification in a family reuses its stored result and adds zero, even if run ID
or candidate ordering differs. Unsupported requests are rejected and logged with
zero looks where the case is known. A log write failure returns no statistic.

For user uploads the family is exact return-panel fingerprint plus team, spanning
runs/re-uploads with the same returns. For benchmark cases it is run plus case.
Changing a return can start a new family. Approximate-overlap detection is not
implemented. The hurdle is two-sided Bonferroni at 5% using the accumulated count:
about 1.96 for one look, 2.24 for two, 2.39 for three, 2.81 for ten. This does not
by itself guarantee validity under arbitrary adaptive testing or reused holdouts.

The application role cannot update/delete test, event or holdout-look logs.
`make db-check` tests the grants. The baseline mounts one case and its own run
folder, not all previous outcomes. It has no benchmark holdout/key mount and is
on a separate network from backend services. **An outbound model-only allowlist
is not yet enforced.** API preparation can access user holdout files, so the
future agent must not execute in that same process with that access.
[Counting code](../../src/test_interface/test_interface/service.py),
[database transactions](../../src/test_interface/test_interface/log.py),
[grants](../../db/02-grants.sql), [mount table](../data-versions.md).

## Context, retrieval and the future harness

Planned model roles are hypothesis, design, audit and robustness in one harness
container. Ordinary code controls sequence, permitted inputs, tool calls and
thresholds. Hypothesis gets definitions without returns; design freezes the test;
audit receives the specification, result and relevant history; robustness gets
surviving claims and a budget. Prompts alone are not access control.

Retrieval works now over run transcripts. Each event becomes text; long events
split into 1,500-character windows with 200-character overlap. The query and chunks
use `text-embedding-3-small` embeddings (1,536 dimensions), stored in pgvector and
ranked by cosine similarity. Results carry run ID and event number. The original
v2 ingest recorded 878 events and 2,310 chunks from fifty runs. The demo branch
preserves the older eighteen-event user run and the fourteen-event fresh rehearsal
run; the current live-query example uses the fresh run.
The deterministic hashing embedder is a test fallback, not evidence of a real
OpenAI embedding demonstration.

Retrieval finds relevant prior evidence; it does not calculate the exact test
count, validate a finding, or generate a scientific verdict. The semantic repeat
detector and training an auditor are future work. [Retrieval implementation](../../src/api/api/retrieval.py).

## Reproducibility, operations and known limits

Dockerfiles and uv locks define environments. DVC pins the private data outputs;
`dvc.lock` is versioned but the suite and seeds are not in Git. A fresh clone needs
authorized GCS Application Default Credentials and the team bucket access to
reproduce a canonical run. The bundle can display recorded results without that
access. Credentials stay outside the repository and enter at runtime.

`make run` checks/pulls the configured suite, brings services up, runs one baseline
case, scores it, and writes a scorecard. `SMOKE=1` replaces the model with a stub.
`make check` checks configuration, component tests and database grants. It does
not certify the statistical protocol. `make up` uses existing images; rebuild
when code changes. Never show resolved secret-bearing configuration on screen.

Known gaps to discuss honestly: scorer identity/specification validation,
silently reused preparation after changed upload metadata, incomplete UI
comparison keys, approximate overlap detection, mandatory test routing, repeated
holdout protection and outbound filtering. The v2 ingestion helper currently
hardcodes a suite label when registering an unknown run; this demo ingests only
the staged user-upload run. Use the committed scorecard for canonical pilot totals.
A live results page can include additional demonstration runs, so its denominator
need not equal the forty-run pilot. Read the actual source, not old screenshots.

## Questions everyone should be ready to answer

Read the [October 22 value audit](VALUE_AUDIT.md) for the scorer's contract gaps,
future-feature leakage probe, exact-identity metric limitation and statistical
policy decisions. A working demo is evidence of implementation; the controlled
workflow's comparative benefit remains an experiment to perform.

1. **What does the researcher give us and get back?** A company-month panel and
   optional hypotheses; the proposed output is findings plus executed evidence
   and the research record. The full memo workflow is still planned.
2. **Why use an agent rather than a form that fills JSON?** The baseline actually
   writes and executes analysis code. The research process is the object of study.
3. **What is our contribution beyond an ordinary coding agent?** Enforced test,
   context and validation rules. Their benefit remains to be measured.
4. **Why is the benchmark not the product?** Known answers let us evaluate the
   investigation. A researcher's real dataset is the product input.
5. **Why synthetic returns?** Controlled truth supports false-claim/power
   measurement while real-data access is incomplete. It limits external validity.
6. **How do we avoid subjectively grading AI reports?** Structured claims,
   hidden planted identities/signs and canonical replay in code. This evaluates a
   defined task, not every aspect of research quality.
7. **What does the holdout buy us and cost us?** It rejects unstable claims and
   can lose true detections. Our pilot loses five; measure both effects.
8. **What is the next fair comparison?** Fixed analysis code, the existing free
   agent and the controlled agent, using the same cases and final holdout. Match
   model/brief and analysis budgets across the agent approaches. This separates
   what flexible investigation adds from what the workflow adds. Tighten scorer
   case identity, supported settings and faithful replay first; keep development
   and final evaluation cases separate.
9. **Why not reject everything?** Zero power provides no useful discovery.
10. **Where is the complete test count enforced today?** In the test service;
    the baseline bypasses it. Mandatory routing is the next integration.
11. **What is a duplicate and what crosses runs?** Normalized test hash within
    the exact return-panel/team family. Approximate overlap remains work.
12. **What happens if logging fails?** The test service fails closed and returns
    no statistic. Show the transaction and the failure test.
13. **What prevents the agent reading answers?** Current case/run mounts and
    network separation; proposed role-level permissions and protected evaluator
    still need implementation/testing.
14. **Does Docker alone enforce validity?** No. Permissions, mounts and tool paths
    implement particular restrictions. Their completeness needs testing.
15. **Why keep Postgres and pgvector?** Structured persistence/counts and semantic
    source retrieval are different needs housed in the same database.
16. **How does a query become a source passage?** Embed the query, cosine search
    stored chunk vectors, return text plus run/event references.
17. **How would you run and debug a component?** Find its Dockerfile, uv lock,
    compose definition, entrypoint, tests, logs and health endpoint. Explain at
    least one actual failure you investigated, not a hypothetical fix.
18. **How are keys and private data handled?** External secret files/runtime
    variables and authenticated DVC access. Never display plaintext credentials.
19. **What could change a result?** Data/build, model/effort, brief, code, prompts,
    schema and harness version. Compare matched runs and report failures.
20. **What are you personally responsible for?** Brandon: data/statistics/scoring;
    Saul: agent runtime/prompts/tools; Roshan: platform/API/database/app. Then
    explain the neighboring components too.

## Short rehearsal for the whole team

The actual October 21 rehearsal is in [verification](VERIFICATION.md). It found
and fixed a transaction bug: a status read could leave counted tests uncommitted
and invisible to the API. Read the regression test in
`src/test_interface/tests/test_postgres.py` and explain why a second connection
is necessary to detect that failure. The fresh real model run, generated Python,
captured browser walkthrough and exact receipts are included in this branch.

Each person should give the opening explanation, trace one input through the
system, explain one verdict, and answer two questions outside their own component.
Then switch operator: upload, open code/claim/verdict, retrieve a source passage,
and find the relevant implementation file. Verify the actual laptop with the
[runbook](RUNBOOK.md). Do not memorize every identifier or line of syntax.
