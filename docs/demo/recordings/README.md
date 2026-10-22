# Recorded rehearsal

Open `index.html` through a localhost server for the 91-second browser tour with captions and a written transcript. `walkthrough.mp4` opens offline without captions.

```sh
python -m http.server 18766 --bind 127.0.0.1 --directory docs/demo
# Open http://127.0.0.1:18766/recordings/ in Chrome.
```

The recording contains real page frames from authenticated Chrome Work using `Page.startScreencast`. It crops unused side margins, shortens pauses, and holds completed states. It has no generated app states or narration. It records the app inspection after the model call, not the model's elapsed waiting time. `capture-timing.json` describes the cuts. The original model stdout, transcript, code, claim and provenance are preserved under `../recorded/rehearsal-2026-10-21/`.

`agent-receipt.json` records the actual fresh CLI run and successful ingestion of 14 events into 40 chunks using real embeddings. `service-receipt.json` records the repeated rehearsal after restarting the test service: count remains three and the API independently sees it. The query returned source event 14. The benchmark portion uses separate recorded v2 evidence; its one-case local display is not the canonical forty-case scorecard. The UI calls an unregistered suite build “practice”; the actual build ID is a6dd0b367345fa7f.

The PNGs are direct browser captures. `model-run.html` is a readable saved-evidence page, displaying the original execution log and model-written Python. UTC dates in the run files are October 22; this was October 21 in America/New_York.
