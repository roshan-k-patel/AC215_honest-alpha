# Milestone 2: three-minute demo

Use this during slide 3. One person speaks and operates the demo. The sequence
shows the working pipeline, UI interaction, saved output and a complete live
retrieval example from the [milestone rubric](https://harvard-iacs.github.io/2026-AC215/milestone2/).

## Before presenting

On Saul's laptop, double-click **Demo.command** after opening Docker Desktop,
then open **http://127.0.0.1:18767** in Chrome Work. The controls page links every
step, the actual code and the backup. See [laptop instructions](ON_THIS_LAPTOP.md).

Follow the [runbook](RUNBOOK.md) for setup. Run `python scripts/demo.py doctor`
and `python scripts/demo.py rehearse --retrieval` against the presenting stack.
Have these four app tabs open, using the API origin printed by `doctor`:

1. `/` — upload form. Select `panel.csv`, `dictionary.csv` and `hypotheses.yaml`
   from `src/generator/examples/user_upload/`; leave submission for the demo.
2. `/run.html?id=r-627c724dc1` — completed real agent run on that sample.
3. `/evaluation_run.html?id=e-05bdf230aea2#cases` — separate saved benchmark result;
   position at **Test cases**.
4. `/log.html#q` — position at **Find a moment in a past run**.

Open **the agent's actual Python** from the controls page; its candidate loop
is the brief code example. The same [Python file](recorded/rehearsal-2026-10-21/analyze.py)
and [execution log](recorded/rehearsal-2026-10-21/execution.log) are in the repo.
Open the [spoken recording](recordings/index.html) as a backup.
On Saul's checked laptop the app origin is `http://127.0.0.1:18010`.

## Say and do

| Time | Action | Suggested spoken explanation |
|---|---|---|
| 0:00–0:40 | Submit **Upload, check and store**. Point to the candidates and split. | “We start with a researcher uploading a company-month dataset and optional hypotheses. This is our synthetic sample. The app validates it, stores it and reserves later months for validation. Here we have five candidate predictors, 9,900 training rows and 4,350 holdout rows.” |
| 0:40–1:35 | Switch to the completed run. Show status and command count; briefly switch to the Python loop, then the V3 claim. | “We ran the coding agent on this same sample before the presentation. It wrote and executed Python to investigate the candidates; here is the actual code. The run took about 57 seconds and executed four commands. It returned earnings yield, V3, as a positive finding. That is a training-data finding, without a holdout verdict on this upload. The model, runtime, cost and output are saved with the run.” |
| 1:35–2:05 | Switch to the benchmark's **Test cases** row: planted **none**, claimed **V10**, **fails holdout**. | “Separately, this saved benchmark case has a known answer: no signal was planted. The agent claimed V10, and the independent scorer rejected it on reserved data. That shows the evaluation pipeline working. The next slide covers the broader results.” |
| 2:05–2:50 | Submit the question below in **Question** → **Search**. Point to one relevant passage and its run/event reference. | “We also store searchable transcripts. Here I’m asking which runs claimed earnings yield and what analysis they performed. The query retrieves actual transcript passages with references to the original run and event. This is a live query over the stored research history.” |
| 2:50–3:00 | Return to the deck. | “Those are the working pieces at this milestone. The next integration is connecting the controlled workflow to the interface’s analysis button.” |

Paste this question exactly:

> which runs claimed earnings_yield V3 and what analysis did they run

The checked query returned `r-627c724dc1`, event 14. Ranking can vary; point to
the relevant source actually returned. **Already stored** on repeat upload is
expected. The agent and benchmark are completed real executions; upload and
retrieval run live. The UI analysis button is disabled today.

## Keep the demo moving

If a step stalls for five seconds, switch to its part of the labelled recording
and continue speaking. Keep a locally downloaded `walkthrough.mp4` available;
it has spoken narration and no captions. Do not debug on stage.

Keep the test counter for Q&A: the uploaded dataset has three counted tests,
with repeat/rejected requests adding zero. These were separate service checks;
the baseline agent does not call the counter yet. Keep Docker, DVC and
`make run` openable in the repo for reproducibility questions. The presenting
laptop uses saved canonical benchmark results; a fresh canonical run needs DVC
bucket access. Detailed answers are in the [team guide](TEAM_GUIDE.md).

Checked in Chrome Work on October 22, 2026: upload/split, completed run, benchmark
verdict and live source retrieval.
