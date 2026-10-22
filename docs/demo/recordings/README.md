# Narrated demo

Open the player from **http://127.0.0.1:18767/recordings/index.html** after starting
`Demo.command`. The **4 minute 8 second** MP4 also plays offline with sound.
The voice is AI-generated, and there are no captions.

The October 22 revision replaces the 93-second cut with a slower explanation,
about 123 words per minute including pauses. The narration identifies the sample
as **synthetic stock data** and explains every action, returned result and its
meaning. The essential account is understandable without looking at the screen.
The player includes a collapsible transcript and controls to jump to a section.

The visuals are actual Chrome Work captures at 1440 × 810, recorded while
performing the upload, page navigation and history search. Completed states are
held and cuts follow the narration. There are no generated app states or graphic
overlays. This is an edited walkthrough, not an uncut real-time execution.
`capture-timing.json` records chapter timing and capture provenance;
`narration.json` records the exact script, voice settings, timing and validation.

The voice uses Cedar with `gpt-4o-mini-tts-2025-12-15` at API speed 0.94, followed
by pitch-preserving tempo 0.88. Each chapter has a short pause. The final audio
was transcribed back to check the spoken figures and the live/saved boundaries.

The agent example remains original run `r-627c724dc1`: 56.7 seconds, four executed
commands and a V3 earnings-yield claim. Its logs and code are preserved in
`../recorded/rehearsal-2026-10-21/`. It has no uploaded-data holdout verdict. The
benchmark is a separate saved null case in which V10 fails the holdout test.
The query retrieves source event 14 of the uploaded-data run. The one-case local
benchmark display is not the forty-case pilot. The existing agent and service
receipts remain the original rehearsal receipts, rather than new model calls.

The PNGs are direct browser captures. `model-run.html` displays the preserved
execution log and Python. No API key, private returns or benchmark answer key is
included in the video or narration.
