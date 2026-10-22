# Actual demo verification — October 21, 2026

Rehearsed on macOS in authenticated Chrome Work, against local Docker services.
Times in original machine records are UTC on October 22; the local date was
October 21 in America/New_York. Application baseline: `88250ffc22e76c8b80b80e4282e37f3d890927a8`.
The test-interface persistence fix on this branch is described below. Original
model records retain their actual source revision.

**Presentation update — October 22:** the current deck and PDF contain six
presentation slides. The component table was replaced by a diagram of container
boundaries and actual data/artifact flow, with an investigation slide before it.
All six slides were checked in Chrome Work at 1280×720, the diagram was checked
at 390×844, and the PDF was verified as six tagged landscape pages and rendered
for visual review. The index, notes, editing toggle and end-of-deck navigation
were checked. `python scripts/demo.py check` passes with the six-slide guard.
The table below preserves the original rehearsal record and its earlier slide
count; this update changes the presentation, not the recorded model evidence.

## What was actually done

| Demonstration | Verified result | Evidence |
|---|---|---|
| Browser upload | Chose the committed panel, dictionary and hypotheses in Chrome, submitted them and checked the actual UI response | [Recording](recordings/index.html), [screenshot](recordings/upload.png) |
| Preparation | Five candidates; 66 training months / 9,900 rows; one embargo month; 29 reserved months / 4,350 rows | Upload response and live UI |
| Fresh real model, first run | `r-64b5954ed5`: 67.2 seconds, six commands, one V3 claim, about $0.069 | Original ignored local run directory; independent second run preserved below |
| Fresh real model through the published helper | `r-627c724dc1`: 56.7 seconds, four commands, 14 events, one V3 claim, about $0.065; real OpenHands / `gpt-6.1-sol`, medium | [Original run](recorded/rehearsal-2026-10-21/run.json), [claim](recorded/rehearsal-2026-10-21/claim.json), [transcript](recorded/rehearsal-2026-10-21/transcript.jsonl), [actual stdout](recorded/rehearsal-2026-10-21/execution.log) |
| Model-written code | Opened the actual generated Python and its analysis output; no stub | [Analysis](recorded/rehearsal-2026-10-21/analyze.py), [claim writer](recorded/rehearsal-2026-10-21/write_claim.py), [analysis output](recorded/rehearsal-2026-10-21/analysis_results.json) |
| Test service and API persistence | V1/V2 in one run and V3 in another: 0 → 3 looks, hurdle 2.394; reordered duplicate adds zero; V999 rejected with zero looks; API independently reads all rows | Browser log; regression test; [service receipt](recordings/service-receipt.json) |
| Service restart | Restarted the test-interface container; count stayed at 3; repeated calls added zero and the API still read 3 | Service receipt has starting/final count 3 |
| Live retrieval | Fresh transcript ingested as 14 events / 40 chunks using `text-embedding-3-small`; live browser search returns event 14, run `r-627c724dc1`, with source text | [Agent receipt](recordings/agent-receipt.json), [retrieval screenshot](recordings/retrieval.png), recording |
| Saved benchmark verdict | Opened separate original v2 null-case results: V10 falsely claimed; canonical training t 3.635, holdout t −0.1146; fails holdout | [Original outcome](../../evidence/v2/outcome.json), [screenshot](recordings/benchmark.png) |
| Offline deck and evidence | Five main slides + three Q&A backups; sample and recorded evidence checksums; scorecard arithmetic 25 → 20 true detections | `python scripts/demo.py check`; [manifest](manifest.json) |

The fresh user-upload model runs are exploratory. They do **not** have a canonical
holdout verdict, and their tests did **not** flow through the counted interface.
The counted-test demonstration uses separate explicit service calls. The demo
does not establish the effectiveness of the planned controlled harness.

## Bug found by doing the demonstration

The old test service used a cached Postgres connection with autocommit disabled.
A family-status read opened an implicit outer transaction. Subsequent explicit
write transactions became savepoints: the service saw its own counts while the
API saw zero committed test rows. Restarting could lose those uncommitted writes.

The fix uses a connection per thread with autocommit enabled for standalone
reads, while keeping explicit write transactions and advisory locks. The new
Postgres regression reads family status before a test, then checks immediately
through a **second connection**. It also checks a repeated request. The live
helper now requires the independent API to see the count, duplicates and
rejections, so checking only the writer's own response cannot pass the rehearsal.

## Checks run

- `make check`: passed after the fix. Generator 81, baseline 5, test interface 12,
  API 18, scorer 10 tests passed; three Postgres tests skipped in this unit-test
  invocation. Compose resolves and every append-only database grant check passes.
- Explicit real Postgres tests: **2 test-interface tests passed**, including the
  new second-connection persistence regression; **1 API test passed**. These cover
  the three tests skipped by the unit-test invocation. They ran on the original
  local test stack, separate from the browser rehearsal database.
- `python -m unittest discover -s scripts -p test_demo.py -v`: **6 passed**.
  These check preservation of existing runs, complete preflight before staging,
  symlink escape refusal, evidence tampering, local-only endpoints, valid request
  IDs and pre-existing family history.
- `python scripts/demo.py rehearse --retrieval`: passed against the isolated live
  API and test service, including after a test-service restart.
- `python scripts/demo.py agent --retrieval`: passed with the real model and real
  embedding service, using the previously approved existing key in memory. No key
  was written to the repository.

FastAPI/Starlette emitted a dependency deprecation warning during tests. No check
failed because of it. The record includes an OpenHands empty-response warning;
the agent recovered and finished with a schema-valid claim.

## Concrete limits and what to do before presenting

1. **Fresh canonical `make run` not verified on this laptop.** The suite is absent
   and DVC retrieval failed for missing GCS Application Default Credentials. A
   fresh benchmark/scorer run needs authenticated access to the team bucket. Do
   not treat the fresh user-upload model run as that benchmark execution.
2. **The UI analysis button is disabled.** Launch the real baseline with the
   published CLI helper. The controlled role workflow, mandatory test routing,
   protected product validation and final research memo remain future work.
3. **Only a saved benchmark case is staged for the tour.** The local results page
   has one case, not the pilot's forty. Without the suite registered, its build
   can be labelled “practice” by the UI; the preserved v2 build is
   `a6dd0b367345fa7f`. Use the committed scorecard for canonical totals.
4. **Use a dedicated Compose project for the presenting database.** The earlier
   test database contains fixture rows. The browser rehearsal used a new volume
   under `honest-alpha-friday-rehearsal`, leaving the existing volume intact.
   Both the API and test service must use that same project. New ports were
   API 18010, test interface 18011 and Postgres 15433; these are local choices,
   not required defaults. Set the matching values in `.env` on the demo machine.
5. **Retrieval ranking and model outputs can vary.** Show the actual returned
   source and run ID. Keep the labelled recording and original artifacts ready.

The [current narrated browser recording](recordings/index.html) lasts **4 minutes
8 seconds**. The October 22 revision replaces the earlier 93-second cut, uses
new Chrome Work captures, and describes actions, results and interpretations
aloud. It calls the upload synthetic stock data. The voice is AI-generated;
there are no captions. The complete final audio was transcribed back to verify
its numbers and the distinction between live interactions and saved executions.
Video: H.264 1440 × 810; audio: AAC 48 kHz; no subtitle stream. This is an edited
walkthrough after the real agent ran, rather than footage of the model's wait.

## Presenting-laptop startup checked October 22, 2026

`Demo.command` now starts the dedicated stack and serves the controls page at
`http://127.0.0.1:18767`. The approved existing credentials are in the standard
private file outside Git, rather than depending on a temporary file or Codex's
environment. No credential value is in this verification record.

Stopped all three demo services, retained the database volume, then launched
`env -u OPENAI_API_KEY -u LLM_API_KEY ./Demo.command`. All services became healthy;
upload, cross-run count persistence, stored run visibility and real source
retrieval passed. Opened the command through Finder as well; its independently
written startup log confirms the same checks passed.

`env -u OPENAI_API_KEY -u LLM_API_KEY ./Demo.command agent` completed new real run
`r-fdc6e37f41`: 58.9 seconds, five executed commands, one schema-valid V3 claim,
and successful retrieval of its new transcript. It uses the synthetic user
upload and has no benchmark holdout verdict. Original artifacts and the receipt
are local under `data/runs/` and `data/demo/agent.json`.

Chrome Work rehearsal verified the controls links, actual-code view, three-file
upload and returned split, saved benchmark verdict, and live query. The backup
video and slides are served by the same launcher. See [laptop instructions](ON_THIS_LAPTOP.md).
