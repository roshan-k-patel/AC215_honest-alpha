# Enhanced evaluation sweep: proposal for the next iteration

This is a proposed evaluation plan, not a completed implementation or a claim that Patrick required particular tier numbers. It follows the observed failure modes in the saved MS4 experiment. No new paid model calls were made while preparing this presentation.

## Resolve the terminology

The released benchmark already has **seven tiers numbered 0–6**. Tiers 0–4 cover nulls, three signal strengths, and a real signal alongside a correlated copy. Exploratory tiers 5–6 contain two genuinely correlated contributors at different strengths. Separately, the earlier **seven-factor** tuning screen ran 32 configurations on 60 development cases. The harness also has seven stages. These counts describe different things.

“Add tiers 7 and 8” would mean **nine total tiers**, not eight. The deck interprets the request as adding two new failure scenarios. If the intended scope is eight total tiers, implement tier 7 first. The November experiment log documents a sanity-label collision in the twin suite; resolve that check and review its statistical calibration before including the twin tiers in a new confirmation.

## Proposed new scenarios

| Proposed tier | Mechanism | What must be measured |
|---|---|---|
| 7: temporal instability | A planted research-period effect weakens, disappears or reverses in later months. Carry the existing small MS4 regime-change experiment into a versioned, independently validated generator. | Research detection and later replication separately. Count inconclusive checks. Do not reclassify a real research-period association as an unplanted false claim merely because its effect changes later. |
| 8: larger search family | Increase candidate count and correlated null blocks. Add repeated investigations in the same return-panel/team family as a distinct protocol stress test. | Probability of any false claim per family, real-signal retention, counted looks, duplicate reuse and post-holdout refusal. Keep statistical calibration and software enforcement results separate. |

Keep the existing copy and twin tiers: they already test the attribution problem. A new tier should add a distinct challenge rather than just rename higher correlation. At very high correlation, individual attribution may be weakly identifiable; a truthful uncertain disposition can be preferable to forced selection.

## Focused sweep before a larger screen

1. Vary **hypothesis/search budget** and **conditional policy** first. Compare the existing bounded elimination with a proposed conservative attribution policy that preserves an ambiguity label when separate effects cannot be identified. This alternative is a research proposal, not implemented behavior.
2. Vary **audit wording** only after the first comparison identifies a useful frontier. The newer experiment's current-audit arm had a schema failure before audit, so its difference from the evidence-audit arm does not isolate wording.
3. Include the **disciplined free-agent baseline** given the same rules in prose, as well as counting-only and current harness baselines. The older registered study did not confirm the primary superiority claim and its disciplined baseline performed strongly.
4. Pin the model endpoint and identifier, prompt/schema hashes, harness parameters, generator build and code commit. Start with the already used GPT-4.1-mini configuration if still available; verify provider availability and pricing before any new call. Do not assume archived model names remain callable.
5. Tune on development seed blocks. Freeze one chosen design and analysis before running untouched confirmation seeds. Preserve all failed attempts and any permitted infrastructure retries with separate run IDs. Do not treat repeated seeds or repeated runs as independent cases.
6. Size the confirmation from the paired effect and block structure. Do not promise significance from the four seed blocks in the existing 24-case experiment. Predeclare multiplicity handling and uncertainty intervals before scoring.
7. Set an explicit spend cap and bounded concurrency before launching. The presentation task did not launch this sweep or modify the public demo to live-model mode.

## Promotion criteria to freeze before execution

Report separately: false-claim cases/families, retained genuine predictors, complete-detection cases, valid/invalid/unscored attempts, later-data checks, model cost, wall time and counted looks. Select acceptable false-claim and detection margins before inspecting confirmation results. Promote only a design that meets the declared joint criterion; lower claim volume alone is not sufficient.

For tier 7, freeze what qualifies as a changed regime and score the research and future periods under their own truth definitions. For tier 8, freeze the family definition and whether the endpoint permits another investigation before or after holdout. Accounting cannot cover external tests the service never sees, or automatically merge partially overlapping panels.

## Evidence that motivates this plan

The new presentation analysis recomputes saved records without model calls:

```sh
python3 docs/ms4/evidence-story/analyze_results.py
```

Conditional on/off arms with the same evidence-audit wording: 24/24 valid in each; false-claim cases 8 to 3; genuine predictors retained 32 to 26 out of 32. In the check-on arm, copy cases still produced 3 false-claim cases out of 8; genuinely overlapping predictors retained 12 of 16; none of 8 research-period predictors passed the descriptive future check in 4 regime-change cases. These are descriptive results with four shared seed blocks.

Sources: `experiment-records.json`, `experiment-summary.json`, `docs/ms3-experiment-log.md`, `specs/suite_v3_twin.yaml`, `evidence/ms3/confirm/analysis.md`. The production user-data holdout and the experiment's later marginal replay are different procedures.
