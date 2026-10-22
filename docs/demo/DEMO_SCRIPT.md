# Milestone 2: four-minute demo

Use this during slide 3. Speak at an unhurried pace and pause after each returned
result. Explain the action and its meaning aloud; the audience should not have
to read the interface. The [video](recordings/index.html) follows this script in
4 minutes 8 seconds. Allow a little extra time for your own clicks.

## Prepare once

Open Docker Desktop, double-click **Demo.command**, then open
**http://127.0.0.1:18767** in Chrome Work. The controls page links all steps,
the actual code, sample files and spoken backup. See [laptop instructions](ON_THIS_LAPTOP.md).
Select the three upload files before presenting. Keep the completed run, code,
benchmark and search tabs open. The model is run before the talk.

| Time | Screen / action |
|---|---|
| 0:00–1:09 | Upload: explain the stock data and three files, click **Upload, check and store**, then explain five candidates and the 9,900/4,350 split. |
| 1:09–2:29 | Open run `r-627c724dc1`; show its completed status, the actual Python, then the V3 finding. |
| 2:29–2:59 | Open `/evaluation_run.html?id=e-05bdf230aea2#cases`: explain the separate saved case, planted **none**, claimed **V10**, **fails holdout**. |
| 2:59–3:47 | Open `/log.html#q`, submit the question below, then explain the returned passage and source reference. |
| 3:47–4:08 | Return to the deck and describe the remaining integration. |

Paste this query exactly:

> which runs claimed earnings_yield V3 and what analysis did they run

## Spoken script

### 00:00 — The research task

Honest Alpha helps a researcher investigate stock data. The question is whether characteristics such as earnings yield can help predict the following month's stock return. We are using a synthetic sample. Each row represents one stock in one month, with its characteristics and the return we want to predict.

### 00:22 — What we upload

I begin at the upload form. I select three files: the stock data, a dictionary explaining the columns, and some proposed hypotheses. The hypotheses are starting ideas for the investigation. I then click Upload, check and store.

### 00:40 — What preparation returns

The app reports that the data is ready. It identifies five candidate predictors, including earnings yield and asset growth. It separates earlier months into nine thousand, nine hundred training rows, and reserves four thousand, three hundred and fifty rows from later months. Those reserved months are the holdout: data kept aside to check findings independently.

### 01:09 — Open the real investigation

Next I open a completed agent run on this same upload. At this milestone, the agent is launched from the command line; the interface's Run analysis button is not connected yet. This real run finished in about fifty-seven seconds and executed four commands. I can inspect both its analysis code and its output.

### 01:35 — Explain the code

Here is the Python the agent wrote and executed. It reads the training data and loops through the five candidate characteristics. For each one, it groups stocks each month, compares subsequent returns for the highest and lowest groups, and checks the uncertainty in that difference. It also checks whether the relationship remains after accounting for company size.

### 02:00 — Explain the finding

The output is a structured finding. It names V three, which the dictionary maps to earnings yield: company earnings relative to market value. The reported direction is positive, meaning higher earnings yield is associated with higher subsequent returns in the training data. This uploaded-data finding has not yet received an independent holdout verdict.

### 02:29 — Explain the benchmark verdict

Now I switch to a separate, saved benchmark example. In these evaluation datasets, we control which relationships are planted, so we know the intended answer. In this case, no predictor was planted. The agent nevertheless claimed V ten. The results table says that claim fails the holdout test. This shows how the evaluation pipeline checks a claim against reserved data and a known answer.

### 02:59 — Ask about the research history

Finally, I open the research history search. The system stores the agent's commands, outputs and messages. I ask: which runs claimed earnings yield, V three, and what analysis did they run? I enter the question and click Search.

### 03:19 — Explain the retrieved evidence

The search returns passages from the original transcripts. One result refers to the run we just inspected, at event fourteen. Its text says the agent created the earnings-yield claim and describes the tests supporting it. The reference links back to that run. Behind this search, transcripts are split into passages and indexed by meaning, so we can retrieve the actual research record.

### 03:47 — Close the walkthrough

That completes the milestone walkthrough: prepare stock data, inspect an agent's executed analysis and finding, check a separate benchmark result, and retrieve the original research record. Connecting these pieces into the controlled analysis workflow is the next integration step.

## Keep the demo moving

When discussing the benchmark, explain that the saved V10 claim already
survived multiple-testing correction and robustness checks. Its failure on
reserved data illustrates independent validation; it does not establish
p-hacking. Slide 4 then shows the full forty-case totals: correct planted claims
25 to 20, unplanted claims 6 to 2. Keep this explanation for the slide so the
walkthrough retains its four-minute pace.

**Already stored** on repeat upload is expected. The upload and query are live;
the completed model run and separate benchmark verdict are saved real executions.
The UI analysis button is disabled. A query's ranking can vary: explain the
relevant passage actually returned. The checked result includes event 14 of
`r-627c724dc1`.

If a step stalls, switch to that chapter of the labelled spoken recording after
about five seconds. Keep `walkthrough.mp4` locally. Keep the test counter and
Docker/DVC details for Q&A; the baseline does not use the counter yet. A fresh
canonical benchmark run needs DVC access; this walkthrough uses its saved result.
See the [team guide](TEAM_GUIDE.md) for questions and the [runbook](RUNBOOK.md) for setup.
