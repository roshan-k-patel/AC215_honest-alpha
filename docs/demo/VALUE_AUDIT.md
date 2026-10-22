# Does the demo establish useful research? A first-principles audit

Reviewed October 22, 2026, against demo revision
`02072debdd5aa4320f9bad082f425c14c978ef07`. This is a critical assessment and a
proposed direction. The diagnostic probes below do not change the canonical
benchmark results or demonstrate the performance of the unbuilt harness.

## Decision

The project has credible Milestone 2 infrastructure and a useful way to measure
some research-agent behavior. Its central product advantage remains unproven.
Running code, rejecting one finding on holdout, storing transcripts, and
retrieving a passage are useful capabilities. Together they do not yet establish
that this system makes better research decisions or reduces the effort needed
to review them.

The value to build toward is: **delegate an investigation and receive a small,
reproducible evidence package showing the claims, relevant failed attempts,
validation decisions and limits.** The evaluator, data boundaries and decision
record must carry the trust. More model roles and more generated explanation
are not success metrics.

## Rubric first

I re-read the [official Advanced Practical Data Science Milestone 2 rubric](https://harvard-iacs.github.io/2026-AC215/milestone2/)
on October 22. It requires reproducible containerized execution, data/version
tracking, an initial retrieval flow with example input/output, and a minimal
working UI/backend skeleton. Placeholder features beyond that interaction are
acceptable. The existing upload, real model execution, pipeline evidence,
retrieval and containers address those requirements. The missing UI analysis
button is disclosed. A fresh canonical benchmark execution on this laptop still
requires DVC authentication.

This supports presenting an implementation foundation. It does not validate the
scientific confidence claim. The rubric also rewards explaining why the design
is useful, the tradeoffs and the next experiment.

## What each part earns

| Demo component | What it actually establishes | What would establish product value |
|---|---|---|
| Upload and chronological split | The backend accepts a supported panel and separates months | Detect time/availability problems and communicate precisely what was checked |
| Coding agent | The model writes and executes analysis, rather than only interpreting form fields | Better useful findings, adaptation or saved human effort than a fixed statistical pipeline |
| Planted benchmark | Certain variable identities and signs are known; decisions can be scored in code | A metric aligned with the promised research task, stress cases and a fresh final evaluation |
| Holdout replay | A supported claim can fail on reserved observations | Evidence of the workflow's benefit beyond giving an ordinary agent the same final validator |
| Counted-test service | Requests can be persisted, grouped and inspected across runs | Mandatory routing, a well-defined unit of testing, and a valid decision protocol |
| Transcript retrieval | A natural-language query returns recorded source passages | Faster, accurate reconstruction of a decision, compared with structured lookup and ordinary search |
| Proposed role workflow | An application-motivated design is described | A simpler enforced workflow first, then evidence that additional roles improve it |

## New checks and their implications

All numerical probes used synthetic data, temporary fixtures or the prepared
synthetic sample. No new agent model run was used. The scorer and test service
were exercised directly. See [probe code](review/probe.py),
[results](review/probes.json), and [retrieval response](review/retrieval-probe.json).

### 1. We have not justified the agent against a simple alternative

A fixed scan of all five sample candidates, using the existing canonical
equal-weight decile statistic and two-sided Holm correction, selects V2, V3 and
V5. It includes V3, which the agent selected. The agent additionally performs
size-related robustness checks and keeps V3 alone.

That is a potentially useful analysis choice. It is not a controlled comparison:
the scan and agent use different inference/robustness rules, and fewer reported
variables is not inherently better. The scan took about 0.009 seconds **after
data were loaded**; that is not an apples-to-apples runtime comparison with the
agent's entire investigation.

We need an ordinary fixed analysis baseline as well as the free coding agent.
Otherwise the experiment may establish that a known statistical procedure helps,
without establishing why this task needs an agent workflow.

The existing baseline already applies Holm correction in the worked examples.
Its null false-claim result is 1/10 before holdout and 0/10 after holdout. The
small sample leaves substantial uncertainty, but the present example primarily
shows the value of the final validator. It does not show a failure that requires
four model roles. Give the simpler agent the same validator before attributing
an improvement to the larger workflow.

### 2. Hidden months do not establish that a signal was tradable

I added a predictor equal to `ret_next`, then passed that synthetic CSV through
the actual upload/preparation code. It was accepted. The warning concerned
missing variable definitions; there was no future-information warning. Its
canonical training t was about 77 and holdout t about 59.

This deliberately leaked feature is not an investable finding. The probe shows
that a chronological split alone cannot establish when a feature became
available. Real research needs an input contract for observation time, release
time, feature lags and target horizon, plus checks appropriate to the data.
When availability cannot be established, the output must say so.

This is one reason to narrow the product promise to **auditable predictive
research under explicit assumptions**, rather than certified alpha discovery.
Trading costs, implementability and additional exposures are separate checks.

### 3. The benchmark's answer can disagree with the product's question

In the existing scorer fixture, I copied the planted V2 into V1 on both training
and holdout data. Sorting on either column now produces the same strategy. A V1
claim passed holdout (t about 1.93) but was still labelled `false_claim` because
only V2 appears in the planted-identity list.

That is correct **as an exact-identity recovery metric**. It does not establish
that V1 is a false predictive relationship. Correlated proxies can raise the
same issue without being exact copies. The scorer calculates a planted-component
effect, but that number does not determine its detection/false-claim label.

Decide whether the task is identity recovery, useful prediction, or incremental
prediction beyond specified controls. Report identity recovery separately from
predictive validity. Do not interpret every unplanted-variable claim as p-hacking.

Implementation: [claim classification and replay](../../src/scorer/scorer/score.py).

### 4. The scorer needs stronger contracts before it can carry trust

Direct calls to the actual scorer accepted all three of these schema-valid cases:

- A claim containing a completely different `case_id`.
- A claim specifying value weighting and a nonexistent control; replay silently
  used the implemented equal-weight, uncontrolled computation.
- A claim on V999, which was silently omitted from candidate scoring and produced
  zero false claims despite the nonempty submitted claim list.

The first two received a detection in the planted fixture. These probes do not
establish that the published pilot contains such cases. They establish that the
evaluation contract does not reliably reject them.

Before relying on the scorer as a regression gate, validate case/run/data identity,
known and unique candidates, supported settings and a precise executable test
definition. Preserve a distinction between an invalid claim and an empty finding.
The shared schema currently cannot fully describe the agent's inference choices,
such as HAC bandwidth; the canonical replay must be labelled as a specified
alternate analysis until exact-method replay is supported.

Also report completion failures and invalid outputs alongside unconditional
recovery over all assigned cases. Current scorecard rates exclude invalid runs;
conditional accuracy alone can look better when difficult cases fail.

### 5. Counting is a useful record, not yet a confidence guarantee

The counter hashes the whole request, including its variable list. Testing
`[V1, V2]` and then `[V1]` yields counts 2 then 3, although V1's numerical test is
identical. Reordering the entire same request is deduplicated. The correct claim
is whole-request deduplication, not full identification of every repeated test.

More substantially, an increasing Bonferroni-style threshold does not by itself
define a valid open-ended research protocol. If each positive-direction null
statistic is independent standard normal and the user can stop on any current
pass, ten sequential thresholds of `0.05 / (2*k)` give about **7.1%** probability
of at least one pass; twenty give about **8.6%**. These are analytical
counterexamples, not observed rates of our current agent or completed harness.

The service also accepts two monthly observations but applies a normal critical
value. Under the ideal normal-spread null, that statistic has one degree of
freedom: a positive t above 1.96 occurs about **15%** of the time. Choosing the
critical value must account for the inferential assumptions and sample size.

Bonferroni controls a declared family when its component tests have the required
validity; online decisions require an appropriate error-budget rule and
assumptions. See [NIST's method](https://www.itl.nist.gov/div898/handbook/prc/section4/prc473.htm)
and [Tian and Ramdas on online familywise control](https://arxiv.org/html/1910.04900v2).
Freezing a JSON object does not make an adaptively chosen p-value valid.

Define the final acceptance rule before presenting this as statistically
controlled. A practical initial design can let the agent explore training data,
then freeze a small claim packet before one protected, multiplicity-adjusted
confirmation step. Further holdout queries need a separate policy. Training
attempts remain valuable audit information without claiming that their count
alone certifies the finding.

### 6. Retrieval should retrieve the evidence for a decision

The demo's question about which run claimed V3 can be answered from structured
claim records; it does not establish why vector retrieval is necessary. I tried
a more demanding live query: why V2 was rejected after adjusting for size despite
passing its primary test. The five hits contained relevant code, duplicate
command/output passages and a finish message. They did not directly surface the
specific V2 numerical decision evidence in the returned passages.

This is a useful retrieval diagnostic, not a general retrieval benchmark. Keep
the functioning retrieval example for the rubric, but treat it as an inspection
aid. Use exact records for counts, decisions and versions; semantic search can
help locate relevant supporting work. Evaluate source correctness, decision
evidence coverage, duplicate results and scope to the intended run/version.

### 7. A reusable regression suite can become another target to overfit

Running the same forty cases after each prompt change is useful during
development. Selecting the best prompts repeatedly on those cases no longer
provides an untouched final evaluation. Separate development/regression cases
from final held-back seeds and stress cases before making comparative claims.
The holdout within each panel and the held-back evaluation suite protect
different decisions.

## A smaller product that can earn the confidence claim

Proposed initial workflow:

1. **Prepare:** validate the data contract and record unresolved availability or
   quality problems.
2. **Explore:** let one coding agent investigate training data. Retain executed
   code, attempts, failures and resource use. Exploration is legitimate; it need
   not masquerade as confirmation.
3. **Freeze:** commit a precise claim/specification packet and relevant versions
   before opening reserved data.
4. **Validate:** independent code executes supported checks behind the protected
   boundary. Unsupported checks or missing evidence produce an explicit unresolved
   status. Define the statistical decision rule and holdout-use policy.
5. **Report:** a compact table of exploratory, supported, rejected and unresolved
   claims, each linked to executable evidence and relevant failed attempts.

Give each stage the data and tools its task requires. Retain structured state
and retrieve supporting history only when useful. Add separate hypothesis,
design, audit and robustness roles only when a comparison shows their benefit
over this smaller controlled workflow.

## The experiment we actually need

Compare a fixed statistical pipeline, the existing free coding agent, and the
small enforced workflow. Use matched data, comparable compute/test budgets and
the same final validation procedure wherever the research question requires it.

Measure false supported findings, useful recovery, invalid/unfinished runs,
rule violations, cost and latency. Seed cases with nulls, weak signals, useful
proxies, leaked features, duplicate attempts, incorrect supplied hypotheses and
unsupported specifications. Validate these contracts with code. Then ablate
enforcement, context management and any extra roles to isolate what helps.

Review effort matters too: a short claim table with exact evidence should reduce
the work required to assess an outcome. That does not require grading large
volumes of model-written prose as the main evaluation.

## Priorities for the presentation and subsequent build

For the presentation, retain the working upload, genuine code execution, saved
positive/negative evidence, counted-call example and retrieval flow. Explain
their separate scopes. Show what a supported or rejected research decision
would mean, rather than touring containers as the product pitch. Use this audit
to answer what remains uncertain. Do not claim that the current pilot proves a
harness improvement, prevents p-hacking, or establishes tradable alpha.

The next implementation priorities are the scorer's contracts, an agreed
research/validation target, one enforced investigation-to-confirmation path and
a strong simple baseline. More UI polish or additional agent roles does not
resolve those questions.

The official submission uses the `milestone2` branch and a submitted commit hash.
On October 22, its remote head was still `88250ff`; this demonstration and the
persistence fix live on `feat/ms2-demo`. The Canvas-submitted hash was not checked
in this audit. Preserve that distinction when describing submitted work.
