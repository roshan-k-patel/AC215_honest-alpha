# Project Context and Decisions

Background for anyone (human or agent) joining the project. The team design notes are the PDFs in `docs/` (see `docs/README.md`).

## Origin and positioning
Started from a researcher's frustration: with an AI coding agent you can try hundreds of specifications and hyperparameters, so good backtest results are rarely statistically meaningful, and telling the agent "don't data mine" doesn't work (LLMs drift toward the result the user seems to want).

## Current direction: research mode (17 Oct 2026, approved by our TF)
**The product is research mode.** A researcher uploads a dataset (firm id, month, predictors, next-month return; optionally a data dictionary and their own hypotheses). The pipeline searches it for return predictors with discipline enforced in software: ideas before data, specs frozen before results, every backtest counted, the hurdle raised for the count, one look at the holdout. It reports what survives, with the full test count and audit trail.

**The planted-signal suite is the eval**, in our TF's words "a dataset of p-hacks". Each case is a dataset prepared exactly like a user upload, but with a known answer (nothing, or one planted signal of known strength). It is run as a **regression test on any system change** (inter-stage JSON schema, prompts, model), reporting false positive rate and power. Datasheet: `docs/eval-datasheet.md`.

**Pitch order:**
1. **Problem.** AI research agents make it trivially easy to p-hack; nobody counts the failed attempts.
2. **Product.** Research mode: upload data, get disciplined findings with every test counted.
3. **Proof.** On real data you can't tell whether a rigor tool works, so the eval has planted answers and measures false positive rate and power with and without the discipline. The same eval guards every later change to the pipeline.

Primary user: a quant researcher or research lead using AI agents on their own data. Secondary: the AI/platform lead who validates models and pipeline changes (the eval), and model-risk/compliance (audit trail, replay).

Consequences for the design:
- User datasets and eval cases share one prepared layout (`cases/` = brief + train, `holdout/` separate); eval cases add `answer_keys/`. The generator's `prepare` command produces this layout from a user CSV.
- Every prepared dataset carries a **dataset fingerprint** (content hash of the whole upload) and a **return panel id** (hash of the firm, month and return triples). The test count is keyed on the return panel id and the team, across runs, so a re-upload with an extra column continues the same count. Eval runs count per run and case. Rules in `docs/test-interface-proposal.md`.
- Eval runs are comparable only when their **comparability key** matches (`schemas/comparability_key.schema.json`).

## Harness levels (eval reference points)
Two levels remain (decisions log, 17 and 21 Oct): (d) is the product's research mode; (a) is the reference line the eval compares it against. The former (b) "don't data mine" instruction and (c) one-shot holdout were dropped as separate levels; the instruction survives as a brief framing variant.
- (a) Reference: off-the-shelf coding agent (Claude Code / Codex CLI / OpenHands) with the training split; tests uncounted, scored at the uncorrected 1.96 bar.
- (d) Full pipeline: hypothesis → design (frozen spec) → execution via logged test interface → auditor → robustness → holdout evaluator.
The headline comparison is (a) vs (d). After MS2, an eval tier will add 2–3 user-supplied hypotheses to the brief, some deliberately wrong, to test whether the system rubber-stamps a researcher's ideas.

## Why separate containers
The variable being tested is **enforced process**. Containers are the enforcement mechanism for two conditions the statistics depend on:
1. **The test count is complete.** The multiple-testing correction is valid only if every test is counted, so the test interface is the only path to computing a statistic.
2. **The holdout is untouched.** During a run the holdout split is mounted only in the holdout evaluator; the scorer mounts it after the agent has finished, to replay every claim on it (21 Oct).
Plus: the hypothesis role cannot see returns (ideas before evidence). Separating design/auditor/robustness is modularity and adds no rigor; we concede this openly. Decision of 16 Oct: the four model roles run in one harness container (the single sandbox our TF suggested), and ordinary code, the orchestrator, runs them in a fixed order and builds each role's input from the files its rule allows. The two boundaries that carry statistics stay as containers: the test interface and the holdout evaluator.

**Interfaces between containers.** Each boundary needs: what is passed (a JSON schema), what each container can read and write, and what is logged. Example: Hypothesis → Design passes {variable, expected sign, economic reason}; Design → Execution passes a frozen, hashed spec; Execution → test interface is one call = one logged test.

## Ownership
- **Saul:** frontend (current assignment confirmed by Saul, November 2026); earlier harness work: agent and baseline containers, prompts, tool schemas, model client (validation, rate limiting, retry), retrieval store.
- **Roshan:** platform: orchestrator, job queue, permission enforcement, Postgres log, API, CI/CD. Frontend ownership has moved to Saul.
- **Brandon:** research core: eval suite (spec, generator, datasheet), `prepare` for user datasets, test-interface statistics and correction, holdout evaluator, scorer, oracle power; fine-tuning later.

## Milestones
These are the team's implementation targets, not a complete course rubric. The [10 November course review](frontend/MILESTONE_REVIEW.md) records the official MS3 deployment/integration requirements and MS4 frontend requirements. The team's latest request brings a working frontend demo into the MS3 preparation; it does not make the controlled workflow complete.

- MS2 (Oct 20; delivered as planned plus the scorer and suite v2): generator + eval suites v1 (tiers 0–1, 5 cases per tier) and v2 (tiers 0–3, 10 per tier) + `prepare` for a sample user dataset, test interface with the counting rules and the append-only log, baseline container (the free agent), scorer and scorecards, API with three pages, retrieval over run transcripts. Numbers: free agent on all 50 v2 runs: tier 0 false positive rate 10%, power 100/90/60% at tiers 1/2/3, about $0.08 and 80 s per run. The root README's "Status at milestone 2" is the current list.
- MS3 (Nov 12): the harness container (four model roles in a fixed-order loop), orchestrator, holdout evaluator + isolation test, level (d) running through the test interface. Number: FPR and power at (a) vs (d) on the same v2 cases, each arm scored both at its own bar and with its claims replayed on the holdout (the scorer does this since 21 Oct), so the holdout's effect is separated from the process's.
- MS4 (Dec 1): full front end, model registry, CI, vendor model, fine-tune demo (auditor LoRA).
- MS5 (Dec 11): Kubernetes, write-up, video, showcase.

## Known risks
- Holdout too small to have power (see suite spec step 7).
- LLM priors / test awareness: real variable definitions and dates; a model may notice even the controls don't work on shuffled data.
- CRSP licence: derived returns stay in a private bucket; simulated-returns fallback.
- Budget: caps per job; grid sized from pilot cost per run.
