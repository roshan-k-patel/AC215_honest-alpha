# Frozen live-model study (MS4)

Purpose: evaluate the existing seven-stage method on copied predictors, genuine overlapping effects, and a regime break, and locate stage-level attrition. This supplements, and never replaces or pools with, the registered MS3 results.

## Design fixed before model calls

Provider/model: OpenRouter `openai/gpt-4.1-mini`. Four model roles, max 2048 output tokens per call, one schema repair, no transport retries, 4-minute run cap. Test requests use the MCP SDK over loopback HTTP against the production test service and a durable PostgreSQL ledger. The model receives metadata and logged statistics, never data rows, truth labels, or future observations. The local experiment runner is trusted orchestration, not a sandbox; the separate containerized application worker still has no data mount.

Six cells: null (rho 0); copied signal (rho .6 and .99); two genuine overlapping signals (rho .6 and .99); regime change (rho .9). Each has 200 firms, 48 research months, 24 independent later months, 4 candidates, Gaussian return noise SD .05 and coefficient .008 per active variable. V2=rho*V1+sqrt(1-rho^2)*noise. V3/V4 are noise. Only V1 contributes in copy cases. Neither contributes later in regime-change cases. V1 is labeled standardized earnings-to-price, V2 book-to-market, V3 trailing twelve-month momentum, V4 annual asset growth. These fixed synthetic labels provide economic hypotheses but reveal no planted mechanism. Structural contribution is the target label; marginal predictiveness is not identical to it.

Revised pilot: seed 52002, 6 cases x 3 arms = 18 runs. Confirmation: fresh seeds 62001–62004, 24 cases x 3 arms = 72 primary runs. Repeat all 6 cases at seed 62001 once in every arm: 18 extra runs, 90 confirmation runs total. Repeated runs assess model variability, not independent datasets. Fixed random execution ordering, up to four concurrent independent runs.

Arms: (1) current audit, conditional on; (2) evidence-focused audit variant, conditional on; (3) evidence-focused audit, conditional off. All other settings identical: four hypotheses, four planned tests, four robustness checks, two-sided direction, same statistical thresholds and backward elimination. The new audit wording forbids inferring predictor correlation from similar t statistics or rejecting a candidate solely for generic anonymized definitions. It does not force keeping claims or relax any statistical gate. Keep the current prompt as the application default unless independent evidence justifies promotion.

Record frozen plan + git commit before execution, per-run prompts/parameters, model usage, stage outputs, valid/failed outcomes, claim identities and counts, latencies, and candidate dispositions. Never replay an existing run, including a failure. Preserve failures in denominators. The spend guard stops new calls when reported cost plus pending reservations reaches $5; each call reserves $0.15, conservatively above this model's bounded requests in this study. Unknown cost stops further calls. The cap is an orchestration guard, not an OpenRouter account limit.

## Analysis

Report primary runs separately from repeats. By arm and cell: valid runs, cases with any structurally false claim, genuine signals recovered, both genuine signals recovered, stage of each loss, cost, and latency. Report case-level Wilson intervals and paired differences; with only four confirmation cases per cell, uncertainty is large. Do not claim statistical superiority from this small study. A single model and synthetic panels do not establish real-market validity.

Only after claims are frozen, check those exact claims on the separate later panel using their original sort/direction and research-final hurdle, without model feedback. This is descriptive marginal replication, not the production holdout scorer and not independent causal attribution. A copied predictor can replicate marginally. Future checks do not modify claims or select prompts. No adaptive tuning on confirmation results.

## Pilot amendment before confirmation

The original seed-52001 pilot used definitions such as "an anonymized candidate predictor". All 18 paid calls returned empty hypothesis lists, so no statistical tests occurred. That is valid abstention given a prompt that requires an economic reason. Original results remain in `data/ms4-live-pilot`; exclude them from claims about later pipeline stages, but report them as a design failure and cost. No hypothesis prompt or selection rule was changed. Version 2 supplies fixed economic definitions as above, uses pilot seed 52002, and writes separate `data/ms4-live-v2-*` directories. Confirmation remains unobserved at this amendment. The $5 guard includes previously recorded study costs across these directories.
