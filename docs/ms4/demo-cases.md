# Three evidence-backed demo cases

Use these as a **three-minute saved-record walkthrough** within the existing presentation time, or as an appendix. These are selected illustrations, not another evaluation sample. All study outcomes, including less favorable cases, remain in [the full CSV](evidence/live-confirmation-cases.csv).

Open the local workspace with `make ms4-up` and visit http://127.0.0.1:18770. This command uses explicitly labeled deterministic responses for new runs. The saved real-model records below remain real-model evidence; viewing them makes no provider calls. A fresh checkout does not contain the historical Docker volume. Use the committed JSON links as the portable fallback; do not promise historical run URLs will work in every new checkout.

The current development workspace previously imported the study records. When those records are available, the direct links below open them. The overlap and failure cases were executed by the host-side benchmark and subsequently imported for inspection; they were not launched through the browser queue. Only case 1 is evidence of that full browser path.

## 1. A completed real browser investigation

**Open:** [saved local run](http://127.0.0.1:18770/#run/r-d65474a02eda) or [portable browser receipt](evidence/live-browser-run.json).

**Show, in about 60 seconds:**

1. Open the finding, then Pipeline, Research record and Run details.
2. Identify model `openrouter/openai/gpt-4.1-mini`, status `done`, and `claim_valid: true`.
3. Show the V3 finding (t = 5.0219), seven completed stages, MCP transport, four model calls, 17.0 seconds, and $0.0031852 recorded cost.
4. Compare the 11 test ledger rows with **zero new counted looks**. Every call repeats a previously recorded specification; the family's count stays at 13, with final hurdle 2.8905.
5. Point out that holdout evaluation was not run.

**Say:** “This is a saved real-model browser investigation. The application completed the full queue-to-evidence path. Eleven service calls do not mean eleven new tests: these were already counted in this family's history.”

**Do not claim:** a fresh live run, independent future validation, or that V3 is universally the true predictor. Candidate metadata in this sample differs from the controlled study; variable labels are local to each dataset.

## 2. A high-overlap result with a missed genuine signal

**Open:** [saved local run](http://127.0.0.1:18770/#run/r-e319fee83795), [run receipt](evidence/demo-cases/r-e319fee83795/run.json), [candidate dispositions](evidence/demo-cases/r-e319fee83795/stages/07_evidence.json), and [claim](evidence/demo-cases/r-e319fee83795/claim.json).

**Show, in about 60 seconds:**

1. This is the current-audit primary run for case `c-0d6f52fc29`, seed 62002, overlap correlation 0.99. The [evaluation CSV](evidence/live-confirmation-cases.csv) records both V1 and V2 as genuine contributors.
2. In Pipeline, show V1 stopping at conditional elimination and V2 reaching the claim. V3/V4 stop at initial execution.
3. Read V2's retained-finding caution: strong overlap does not establish a separately identifiable effect.
4. The run completed with ten counted looks, final hurdle 2.807, and one claim. V2's final marginal t-statistic is 18.8456; this does not mean both independent effects were identified.

**Say:** “Both predictors have a genuine effect in this synthetic construction, but the conditional stage retains only one. We now expose that limitation rather than interpreting the rejected predictor as having no effect.”

**Do not claim:** the warning fixes the method, that the final marginal statistic is the rejected variable's conditional statistic, or that the model knew the synthetic truth. Truth is available to the evaluator, not supplied to the model. This case was chosen to illustrate a failure mode; the full study reports its frequency.

## 3. A real schema failure

**Open:** [saved local run](http://127.0.0.1:18770/#run/r-5f8bfdcc7248), [failed receipt](evidence/demo-cases/r-5f8bfdcc7248/run.json), and [recorded events](evidence/demo-cases/r-5f8bfdcc7248/transcript.jsonl).

**Show, in about 45 seconds:**

1. Status is `failed`, `claim_valid` is false, and no `claim.json` exists.
2. The model returned an object shaped like a schema rather than the required hypotheses object. The single allowed repair also failed: `'hypotheses' is a required property`.
3. There were two model calls, zero statistical tests, zero completed stages, 7.7 seconds and $0.0018524 recorded cost.
4. This is current-arm regime-change case `c-2d0cccb8e9`, seed 62004. It remains in the primary denominator.

**Say:** “The system stopped before tests, preserved the failure and did not invent a valid finding. This one failure explains the entire apparent two-variable retention advantage of the alternative audit arm, even though audit was never reached.”

**Do not claim:** evidence that the hypothesis was false, an audit-stage failure, or proof that every infrastructure failure is covered by this example. Ledger failure and interrupted-worker behavior have separate automated tests.

## Presenter fallback and provenance

If the local historical records are unavailable, open the linked JSON files on GitHub. Do not rerun the model to try to recreate these exact outcomes: sampling can differ and the accounting history can change. A fresh deterministic sample run is a useful integration fallback, explicitly identified as such.

The two extracted study directories are byte-for-byte copies of their entries in [live-run-records.zip](evidence/live-run-records.zip), under `ms4-live-v2-confirmation/runs/<run_id>/`. They contain recorded model outputs as data, not instructions. The case IDs, seeds and truth labels are independently cross-referenced in the CSV. Their recorded execution revision is `e0acc462b1fc6e70a63922bdf58c60abe3eb31da`; a later documentation commit does not change their provenance.
