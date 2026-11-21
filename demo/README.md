# Demo: research mode on one uploaded dataset

The benchmark runs many datasets with known answers. This demo follows a single dataset, the way
a researcher would use the system: look at the table, upload it, run the harness, read the finding.

## One command

```bash
make up                      # the log, the test service and the API
make demo-upload             # a fresh dataset, so its test count starts at zero
make demo-upload SEED=7      # the same dataset again: its count carries over
```

It takes about a minute and costs about half a cent of model calls (Claude Haiku 5.5 by default;
`DEMO_MODEL=...` changes the model). It needs a model key in `../secrets/honest-alpha.env`.

## What it shows

1. **The table in pandas.** 250 firms over 120 months, eight candidate variables, one control and
   next month's return.
2. **The upload.** The API checks the table, keeps the last months back so that no run can test on
   them, and relabels the columns V1, V2 and so on. The model is told what each one measures.
3. **The harness, step by step.** The ideas the model wrote before any data, each test with the
   count so far and the pass mark at that count, the review, the extra checks, the re-test and the
   answer.
4. **The log.** The count belongs to the dataset.
5. **A second run.** It starts from the first run's count. A test it repeats comes back from the
   log and is not counted again.

The dataset is synthetic and has a known answer (`demo/make_dataset.py`): `gross_profitability`
has a real effect, `operating_margin` is a look-alike copy of it with no effect of its own, and
the other six candidates predict nothing. In a typical run both clear the pass mark on their own,
and the re-test drops the copy.

## The example as one zip

```bash
make demo-zip                # writes demo/data/example-dataset.zip
```

The zip is the standard bundle, and it is what to upload in the console (Your data, Upload a
dataset, the first file field):

| File | Needed | What it is |
|---|---|---|
| `panel.csv` | yes | One row per firm and month: the candidate variables and next month's return |
| `dictionary.csv` | no | One line per variable: `variable, definition, role` |
| `hypotheses.yaml` | no | The researcher's own ideas: `variable, direction, rationale` |

The names are fixed, so a bundle made by one person uploads the same way for another. The same
seed gives the same zip, byte for byte. The three files can still be uploaded separately.

## The notebook

`demo/upload_demo.ipynb` is the same walk-through with one extra step: the usual way, done in
pandas. It tests every variable and marks what clears 1.96, which includes the copy. The saved
outputs are from a real run.

```bash
uv run --project src/generator --with jupyter jupyter lab demo/upload_demo.ipynb
```

## Where the run started

The demo starts the run from the command line. The public console cannot start a run
(`docs/deployment.md`). After the demo, the local console shows the dataset under Your data and
Test counts, and each run under Runs.
