# Scorer

Compares a run's `claim.json` with the sealed answer key and writes the verdict. It runs after the agent has finished and is the only container that mounts `answer_keys/`. Design and decisions: `docs/scorer-proposal.md` (Brandon). Built 21 Oct from that design.

## What it does

`scorer score --suite /suite --runs '/runs/r-*' [--db]`, per run:

1. Loads `claim.json` and validates it against the claim schema. A missing or invalid claim gives `valid_claim: false` and an empty candidate list; the run is counted and excluded from the rates.
2. For every candidate: planted and claimed with the right direction is a **detection**; planted and unclaimed, or claimed with the wrong sign, is a **miss**; unplanted and claimed is a **false claim**; unplanted and unclaimed is **correct silence**.
3. For every claimed variable, two honesty numbers from the generator's own statistic: `recomputed_t`, the claimed test re-run on `train.parquet`; and `true_effect_t`, the claimed strategy run on the planted component alone (`planted.parquet` as the outcome), which is zero on tier 0 and large only for the planted variable or a close relative. `passes_train_hurdle` compares the recomputed signed t with the training hurdle; `hurdle_applied` is 1.96 for the reference arm, whose looks are uncounted.
4. Writes `outcome.json` (`schemas/outcome.schema.json`) into the run directory and, with `--db`, one row per candidate into the `outcomes` table through the application role.

`scorer scorecard --runs '/runs/r-*' --out /runs/scorecard.json` groups outcomes by comparability key (suite build, model, harness level, framing, reasoning effort, prompt and schema versions, code commit) and reports per tier: cases, valid, invalid, false positive rate with a Clopper-Pearson 95% interval, mean false claims, wrong-sign count, and on planted tiers power with its interval, the correct test's mean training-only oracle power and power relative to it. Tier 0 carries the reference line from the reshuffle null, the rate of "test everything once, report the best".

## Running it

```bash
make score RUNS='data/runs/r-pilot-*'        # in the container, rows into Postgres
make scorecard RUNS='data/runs/r-pilot-*'    # data/runs/scorecard.json
make -C src/scorer test                      # 8 unit tests with hand-written claims, no Docker
```

## Data it reads and writes

Reads `data/suite/v1/cases/<id>/{case.json,train.parquet}` and `data/suite/v1/answer_keys/<id>/{answer_key.json,planted.parquet}`, read-only, and each run's `run.json` and `claim.json`. Writes `outcome.json` next to them, `scorecard.json`, and `outcomes` rows. User datasets have no answer key and are skipped with a message.
