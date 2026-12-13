# Ledger tables

The ledger is a PostgreSQL database. This page lists its tables, what the application may do to each, the indexes that keep the count consistent under concurrency, and what a row in `tests` holds for a counted test, a repeat and a refusal.

## Where the schema lives

| File | What it does |
|---|---|
| `db/01-schema.sql` | Creates the tables and indexes |
| `db/02-grants.sql` | Creates the application role and its privileges |
| `db/04-holdout-results.sql` | Adds `holdout_results`. It is additive and safe to apply to an existing database |

The Postgres image applies the files in `db/` once, on an empty volume. `make ms4-migrate` applies `db/04-holdout-results.sql` to an existing local database.

The schema uses the repository's internal names. A counting group is a `family`, a counted test is a `look`, the bar is the `hurdle`, a dataset is a `case` and the held-back data is the `holdout`.

## Tables

| Table | One row per | Key columns |
|---|---|---|
| `suite_versions` | Benchmark suite version | `suite_version`, `suite_build_id`, `spec_hash`, `panel_hash` |
| `cases` | Dataset, uploaded or benchmark | `case_id`, `dataset_kind` (`eval` or `user`), `dataset_fingerprint`, `return_panel_id`, `suite_version`, `suite_build_id` |
| `datasets` | Upload | `dataset_hash` (SHA-256 of the data CSV), `team_id`, `return_panel_id`, `case_id`, `manifest`, `prepare_manifest` |
| `families` | Counting group | `family_id`, `kind` (`research` or `eval`), `return_panel_id`, `team_id`, `run_id`, `case_id` |
| `runs` | Run | `run_id`, `case_id`, `family_id`, `harness_level`, `brief_framing`, `model_id`, `prompt_version`, `schema_version`, `code_commit`, `status` |
| `tests` | Call to the test interface | See [A row in tests](#a-row-in-tests) |
| `holdout_looks` | Opening of a group's held-back data | `family_id`, `run_id`, `claim_hash`, `seq`, `result` |
| `holdout_results` | Finished held-back check | `holdout_id` (the `holdout_looks` row), `result` |
| `events` | Event a run emitted | `run_id`, `seq`, `kind`, `event`, `event_text` |
| `event_chunks` | Embedded piece of an event, for search | `run_id`, `seq`, `chunk`, `text`, `embedding`, `embed_model` |
| `claims` | Run's final claim | `run_id`, `claim`, `valid` |
| `outcomes` | Candidate of a scored benchmark run | `run_id`, `candidate`, `planted`, `claimed`, `outcome`, `reported_t`, `recomputed_t`, `true_effect_t` |

Notes on single tables:

- **`families`.** For an uploaded dataset the `family_id` is `<return_panel_id>|<team_id>`. The count then carries across runs and across re-uploads of the same returns. For a benchmark dataset it is `<run_id>|<case_id>`, so each benchmark run starts from zero.
- **`cases`.** The table has no column for the kind of benchmark dataset. Answer-key material stays out of the ledger's dataset records.
- **`outcomes`.** Only the scorer writes it, and only for benchmark runs. Uploaded datasets have no answer key and no rows here.
- **`holdout_looks` and `holdout_results`.** The first is written before any held-back row is read. Its `result` holds the frozen claims and the count of tests in the group at that moment. The second is written when the check ends, and its `result.state` must be `completed` or `failed`. Completion is a new row. The first row is never updated.

## What the application role may do

The services connect as the application role. The database owner is used for migrations only.

| Table | Select | Insert | Update | Delete |
|---|---|---|---|---|
| `tests` | yes | yes | no | no |
| `holdout_looks` | yes | yes | no | no |
| `holdout_results` | yes | yes | no | no |
| `events` | yes | yes | no | no |
| `event_chunks` | yes | yes | no | no |
| `suite_versions`, `families`, `outcomes` | yes | yes | no | no |
| `runs`, `datasets`, `cases`, `claims` | yes | yes | yes | no |

The application can add a test and read it. It has no privilege to change or remove one. An attempt fails in the database with a permission error. No table grants delete.

## Indexes that keep the count consistent

| Index | Columns | What it guarantees |
|---|---|---|
| `tests_family_seq` (unique, where `family_seq` is set) | `family_id`, `family_seq` | Two calls in one counting group can never record the same running count |
| `tests_run_index` (unique) | `run_id`, `test_index` | Each call of a run has its own number, refusals included |
| `holdout_family_seq` (unique) | `family_id`, `seq` | A group cannot hold two rows with the same sequence number. The API always writes `seq` 1, so the opening of a group's held-back data is recorded once |
| `events_run_seq` (unique) | `run_id`, `seq` | One event per position in a run |
| `event_chunks_key` (unique) | `run_id`, `seq`, `chunk` | One embedded piece per position |
| `outcomes_run_candidate` (unique) | `run_id`, `candidate` | One verdict per candidate of a run |

The test interface takes a transaction-scoped advisory lock on the counting group for the whole of count, compute and insert. Two concurrent calls in one group therefore run one after the other, and the second sees the count the first left. The unique index on `tests` is the backstop. If two calls ever computed the same count, the second insert would fail and that call would return no result.

A counted row's `family_seq` is the group's count before the call plus the row's `looks`. The sum of `looks` over a group's rows therefore equals its latest `family_seq`, with no gap and no number used twice.

The held-back check takes the same advisory lock. The API inserts the `holdout_looks` row with `seq` 1 and returns the saved row to any later request. Once a group has a row in `holdout_looks`, the test interface refuses every new test in that group.

## A row in tests

The test interface writes one row per call, before it returns the result. If the write fails, the caller gets no result.

| Column | Meaning |
|---|---|
| `id` | Row id |
| `family_id`, `team_id` | The counting group, and the team for an uploaded dataset |
| `run_id`, `case_id` | The run that made the call and the dataset |
| `dataset_fingerprint`, `return_panel_id` | The identity of the data and of its returns |
| `test_index` | The run's call number, refusals included |
| `family_seq` | The group's running count after this call. Null for a repeat or a refusal |
| `spec_hash` | SHA-256 of the request in canonical form, with defaults filled in and `run_id` removed |
| `spec` | The request |
| `result` | The response body. Null for a refusal |
| `status` | `ok` or `rejected` |
| `looks` | Tests counted by this call |
| `repeat_of` | The `id` of the earlier row this call repeats |
| `suite_version`, `suite_build_id` | The benchmark suite of the dataset. Null for an uploaded dataset |
| `code_commit`, `interface_version` | The commit and version of the test interface that wrote the row |
| `created` | Time of the write |

The three kinds of row differ as follows.

| Column | Counted test | Repeat | Refusal |
|---|---|---|---|
| `status` | `ok` | `ok` | `rejected` |
| `looks` | The number of variables in the request | 0 | 0 |
| `family_seq` | The count after the call | null | null |
| `repeat_of` | null | The first `ok` row in the group with the same `spec_hash` | null |
| `spec` | The canonical request | The canonical request | The request as sent without `run_id`, plus `_errors` with the reasons |
| `result` | Statistics, `looks_so_far`, `hurdle` | The stored statistics with the group's current `looks_so_far` and `hurdle` | null |

Details:

- **Counted test.** `result.results` holds one entry per variable with `t_stat`, `signed_t`, `mean_ls_return`, `n_months` and `passes_hurdle`. `result.hurdle` is the two-sided Bonferroni bar at 5% for the count in `result.looks_so_far`.
- **Repeat.** A request whose `spec_hash` matches an earlier `ok` row in the same group is served from that row and counts nothing. `passes_hurdle` is judged again against the bar at the group's current count, so an old result can stop passing as the count grows.
- **Refusal.** A refused request is logged and counts nothing. Examples are a variable outside the dataset's candidate list, months outside the training months, a request past the per-run cap, and any request to a group whose held-back data has been opened. For a refusal `spec_hash` is a hash of the request as sent.

A request that names no known dataset is refused without a row, because every row must reference a dataset.

The schema's design rule is that every log row carries the suite version and the code commit. In `tests` these are the columns `suite_version`, `suite_build_id`, `code_commit` and `interface_version`. The `runs` table also records `code_commit`, and `cases` records the suite version of each benchmark dataset.

## Reading the ledger

You do not need database access to read it. `GET /log` returns the counting groups with their tests, `GET /runs/{run_id}/tests` returns one run's rows, and `GET /datasets/{dataset_hash}/history` returns the count for one uploaded dataset. See [HTTP API](api.html).

## Next

- [Counting rules](counting-rules.html)
- [The held-back check](held-back-check.html)
- [HTTP API](api.html)
