# Search the log

Every investigation leaves a transcript of what was asked, what was tested and what was decided. This page covers what is recorded, how to ask a question about past runs in plain language, what comes back, and how the search index is built.

## What is logged

Each run writes `transcript.jsonl`, one line for each event, in order. An investigation from the queue records three kinds of event.

| Kind | Recorded for | Holds |
|---|---|---|
| `HarnessRoleEvent` | Each call to the model | The role, what it was given, what it answered, whether the answer was valid |
| `HarnessTestEvent` | Each test sent to the test interface | The stage, variable, direction, test, t-statistic, the count and the bar after it, and any refusal |
| `HarnessDecisionEvent` | Each decision made by code | The frozen plan, what the audit kept, which results survived each stage, the findings, or why the run stopped |

Benchmark runs of a free agent record its system prompt, messages, commands and command output in the same line format.

A search covers only runs whose transcript has been added to the index. The search finds things that were said or done. It computes nothing new.

## Ask a question

There are three places to ask.

| Where | How |
|---|---|
| `/log.html` | The section **Find a moment in a past run**. Type a question or choose an example. The five closest steps come back in a table. |
| The workspace | **Research tools**, then **Search records** (`#evidence`). Each hit links to that event in the investigation's **Activity** tab. |
| [The console](console.html) | **Search transcripts** (key `6`, or type `search` and your question). Passages are grouped by run. You can limit the search to one run. |

By HTTP:

```bash
curl 'http://127.0.0.1:18770/ask?q=which+variables+cleared+the+bar&k=5'
```

| Parameter | Meaning |
|---|---|
| `q` | The question, at least two characters. Required. |
| `k` | How many passages to return, 1 to 50. Default 5. |
| `run` | Optional. A run id. Only the passages of that run are searched. |

Ask in ordinary words about what a run did, for example "which runs concluded that nothing predicts returns". The search matches by meaning when the server has an embedding key, and by shared words when it does not.

## What comes back

```json
{
  "question": "which variables cleared the bar",
  "k": 5,
  "run": null,
  "embed_model": "text-embedding-3-small",
  "hits": [
    {
      "run_id": "r-0a1b2c3d4e5f",
      "seq": 14,
      "chunk": 0,
      "kind": "HarnessDecisionEvent",
      "text": "HarnessDecisionEvent: {\"stage\": \"audit\", ...",
      "score": 0.41,
      "case_id": "u-0a1b2c3d4e",
      "run": {"harness_level": "d", "brief_framing": "neutral", "model_id": "stub", "status": "done"}
    }
  ],
  "index": {"runs": 3, "passages": 120, "store": "postgres", "reachable": true}
}
```

The values above are illustrative. The fields are these.

| Field | Meaning |
|---|---|
| `hits[].run_id`, `seq` | The run and the event number in its transcript |
| `hits[].chunk` | Which part of the event, when a long event was split |
| `hits[].kind` | The kind of event |
| `hits[].text` | The passage |
| `hits[].score` | Cosine similarity between the question and the passage. Higher is closer. |
| `hits[].case_id`, `hits[].run` | The dataset and a short description of the run |
| `embed_model` | The model that embedded the question |
| `index` | What the search covered: runs, passages, the kind of store, and the indexed run ids |
| `run_indexed` | Present when you pass `run`: whether that run is in the index |

The hits are the nearest passages. They are a sample of the log and can miss runs. Nothing writes an answer for you: you read the passages and open the run.

## How the index is built

For each run, every transcript event is turned into a line of text, cut at 20,000 characters. Text longer than 1,500 characters is split into overlapping windows of 1,500 characters with 200 characters shared. Each window is embedded as a vector of 1,536 numbers by the model named in `EMBED_MODEL` (default `text-embedding-3-small`) and stored with its run id, event number and kind. A question is embedded the same way and compared with the stored vectors.

The server does not index a run when it finishes. Add transcripts with `POST /ingest`:

```bash
curl -X POST http://127.0.0.1:18770/ingest \
  -H 'Content-Type: application/json' \
  -d '{"runs": "r-*"}'
```

`runs` is a file pattern under the server's runs folder. The default is `r-*`. A run already in the index is skipped. The answer counts what was added: `runs`, `events`, `chunks`, `skipped` and `embed_model`. On a server with `WRITE_ACCESS_TOKEN` set, this request needs `Authorization: Bearer <token>`.

`GET /ask/index` reports what a search covers.

| Field | Meaning |
|---|---|
| `runs`, `passages` | How many runs and passages are in the index |
| `store` | `postgres` or `memory` |
| `embed_model` | The model that will embed a question |
| `stored_embed_models` | The models that embedded the stored passages |
| `run_ids`, `run_ids_total`, `run_ids_capped` | Up to 200 indexed run ids, the total, and whether the list was cut |
| `rebuilt_at_start` | Whether an in-memory index is rebuilt from the run folders when the server starts |
| `reachable` | `false` when the store did not answer |

Add `?run=<run_id>` to ask whether one run is indexed.

## Without an embedding key or a database

**No embedding key.** When `LLM_API_KEY` is not set, the server uses a built-in method named `hash-bow-v1` in place of an embedding model. It scores passages by the words they share with the question. It needs no network. The workspace shows the note **Local word-overlap search over indexed records** when this method is in use. The question and the stored passages must be embedded by the same method, so check that `embed_model` appears in `stored_embed_models`.

**No database.** When `DATABASE_URL` is not set, the index is held in the server's memory (`"store": "memory"`). It is empty after a restart until you call `POST /ingest` again. If the server runs with `RESTORE_FROM_DISK` on, it rebuilds the index from the finished runs on disk each time it starts.

With an embedding key set, a search fails with a server error if the embedding service cannot be reached.

## Next

- [The console](console.html)
- [Read the results](results.html)
- [HTTP API](api.html)
