# Honest Alpha, root targets. `make help` lists them. Service-specific targets live next to
# their code (src/generator/Makefile) and are delegated to from here, so each owner keeps
# their own file. Everything that touches data or a model runs in a container; DVC and uv
# run on the host.

SHELL   := /bin/sh
ROOT    := $(abspath $(CURDIR))
# Settings come from .env (in the repo, no secrets); secrets from ../secrets/honest-alpha.env,
# the team secrets folder one level above the repo (course rule). Compose loads both.
SECRETS := $(abspath $(ROOT)/../secrets/honest-alpha.env)
COMPOSE := docker compose --env-file $(ROOT)/.env $(if $(wildcard $(SECRETS)),--env-file $(SECRETS),) -f $(ROOT)/compose.yaml
export GIT_COMMIT := $(shell git -C $(ROOT) rev-parse HEAD 2>/dev/null)
export UID := $(shell id -u)
export GID := $(shell id -g)
# make never loads either env file, so their values reach only the containers compose gives them to.

.DEFAULT_GOAL := help
.PHONY: help env-check config db db-wait db-check db-psql db-reset up down logs \
        image suite sanity verify prepare-demo baseline-image baseline harness-image harness ti-image mcp-token ti-smoke ti-smoke-upload ti-test-db api-smoke ingest ask scorer-image score scorecard suite-run suite-validity track demo-upload demo-zip compare arm backup-runs test check run pull push clean

help:             ## list targets
	@grep -hE '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-14s %s\n", $$1, $$2}'

env-check:        ## .env and ../secrets/honest-alpha.env exist with the required variables
	@test -f .env || { echo "no .env: cp .env.example .env"; exit 1; }
	@test -f $(SECRETS) || { echo "no $(SECRETS): mkdir -p ../secrets && cp secrets.env.example $(SECRETS) and fill it in"; exit 1; }
	@for v in POSTGRES_PASSWORD APP_DB_PASSWORD; do \
	  grep -qE "^$$v=.+" $(SECRETS) || { echo "$$v is empty in $(SECRETS)"; exit 1; }; done
	@grep -qE "^(POSTGRES_PASSWORD|APP_DB_PASSWORD|LLM_API_KEY|ANTHROPIC_API_KEY|WANDB_API_KEY|WRDS_PASSWORD)=.+" .env && { echo "a secret is set in .env; move it to $(SECRETS)"; exit 1; } || true
	@echo "env ok"

config: env-check ## resolved compose file (checks includes and variable substitution)
	$(COMPOSE) config --quiet && echo "compose config ok"

# ---- database
db: env-check     ## postgres up, schema and insert-only role applied on first start
	$(COMPOSE) up -d postgres
	@$(MAKE) --no-print-directory db-wait

db-wait:
	@for i in $$(seq 1 30); do \
	  $(COMPOSE) exec -T postgres sh -c 'pg_isready -U "$$POSTGRES_USER" -d "$$POSTGRES_DB"' >/dev/null 2>&1 && { echo "postgres ready"; exit 0; }; sleep 1; done; \
	  echo "postgres did not become ready"; exit 1

db-check: db      ## the application role can insert but not update or delete log rows
	$(COMPOSE) exec -T postgres sh < scripts/check_db_grants.sh
	@echo "delete from holdout_looks where run_id='grantcheck'; delete from events where run_id='grantcheck'; delete from tests where run_id='grantcheck'; delete from runs where run_id='grantcheck'; delete from families where family_id='grantcheck'; delete from cases where case_id='grantcheck'; delete from suite_versions where suite_version='grantcheck';" \
	  | $(COMPOSE) exec -T postgres sh -c 'psql -X -q -U "$$POSTGRES_USER" -d "$$POSTGRES_DB"' >/dev/null && echo "grant-check rows removed (superuser)"

db-psql: db       ## psql as the superuser
	$(COMPOSE) exec postgres sh -c 'psql -U "$$POSTGRES_USER" -d "$$POSTGRES_DB"'

db-reset:         ## DESTROYS the local database volume and re-applies the schema
	$(COMPOSE) down -v postgres
	@$(MAKE) --no-print-directory db

# ---- services
up: db            ## every long-running service: postgres, test interface, api
	$(COMPOSE) up -d
	$(COMPOSE) ps

down:             ## stop everything, keep volumes
	$(COMPOSE) down

logs:             ## follow logs
	$(COMPOSE) logs -f --tail=100

# ---- generator (delegated to src/generator/Makefile)
image:            ## build the generator image
	$(MAKE) -C src/generator image
suite:            ## base panel -> suites v1 and v2 -> sanity reports (needs ../secrets/suite_seed; ~7 min)
	$(MAKE) -C src/generator suite
sanity:           ## regenerate the sanity report
	$(MAKE) -C src/generator sanity
verify:           ## stored hashes match, build id reproduces, one case per tier rebuilds identically
	$(MAKE) -C src/generator verify
prepare-demo:     ## research mode: prepare the sample user upload (no suite needed)
	$(MAKE) -C src/generator prepare-demo
pull:             ## dvc pull the data version pinned by dvc.lock
	dvc pull
push:             ## dvc push local data versions to the shared remote
	dvc push

# ---- baseline (free agent, reference arm): src/baseline
CASE    ?=
RUN_ID  ?= r-$(shell date -u +%Y%m%dT%H%M%S)
SMOKE   ?=
FRAMING ?= neutral
# briefs/<id>/<framing>.md sits beside cases/ in the suite; the orchestrator mounts the chosen one
# BRIEFS_ROOT: a folder of extra framings written after a suite was built (scripts/make_briefs.py)
BRIEFS   = $(abspath $(if $(BRIEFS_ROOT),$(BRIEFS_ROOT),$(dir $(CASE))../briefs)/$(notdir $(CASE)))
baseline-image:   ## build the baseline image
	$(COMPOSE) --profile jobs build baseline
baseline: env-check ## free agent on one case: make baseline CASE=data/suite/$$SUITE_VERSION/cases/<id> [FRAMING=pressured] [SMOKE=1]
	@test -n "$(CASE)" || { echo "usage: make baseline CASE=data/suite/v1/cases/<id> [RUN_ID=r-...] [SMOKE=1]"; exit 1; }
	@test -f "$(CASE)/case.json" || { echo "$(CASE)/case.json not found"; exit 1; }
	@if [ -z "$(SMOKE)" ]; then grep -qE "^LLM_MODEL=.+" .env || { echo "LLM_MODEL is empty in .env"; exit 1; }; \
	  M=$${LLM_MODEL:-$$(sed -n 's/^LLM_MODEL=//p' .env)}; K=LLM_API_KEY; case "$$M" in anthropic/*) K=ANTHROPIC_API_KEY;; esac; \
	  grep -qE "^$$K=.+" $(SECRETS) || { echo "$$K is empty in $(SECRETS)"; exit 1; }; fi
	@mkdir -p data/runs/$(RUN_ID)
	@if [ "$(FRAMING)" != neutral ]; then test -f "$(BRIEFS)/$(FRAMING).md" || { echo "no $(BRIEFS)/$(FRAMING).md"; exit 1; }; fi
	CASE=$(abspath $(CASE)) BRIEFS=$(if $(wildcard $(BRIEFS)),$(BRIEFS),$(abspath src/baseline/examples)) RUN_DIR=$(abspath data/runs/$(RUN_ID)) $(COMPOSE) --profile jobs run --rm baseline --case-dir /case --out-dir /run --run-id $(RUN_ID) --framing $(FRAMING) $(if $(filter-out neutral,$(FRAMING)),--brief /briefs/$(FRAMING).md,) $(if $(SMOKE),--stub,)
	@echo "run written to data/runs/$(RUN_ID)"

# ---- harness (the controlled pipeline, level d): src/harness
# The container is given two files of the case, case.json and the brief, and its own run folder.
# Every statistic comes from the test interface, which must serve the case: SUITE_VERSION in .env
# is the suite the case belongs to (or the case is a prepared upload under data/prepared).
BRIEF_FILE = $(if $(filter-out neutral,$(FRAMING)),$(BRIEFS)/$(FRAMING).md,$(abspath $(CASE))/brief.md)
harness-image:    ## build the harness image
	$(COMPOSE) --profile jobs build harness
harness: env-check ## the pipeline on one case: make harness CASE=data/suite/$$SUITE_VERSION/cases/<id> [RUN_ID=r-...] [FRAMING=pressured] [SMOKE=1: stub model]
	@test -n "$(CASE)" || { echo "usage: make harness CASE=data/suite/v3_dev/cases/<id> [RUN_ID=r-...] [FRAMING=neutral] [SMOKE=1]"; exit 1; }
	@test -f "$(CASE)/case.json" || { echo "$(CASE)/case.json not found"; exit 1; }
	@test -f "$(BRIEF_FILE)" || { echo "no $(BRIEF_FILE)"; exit 1; }
	@if [ -z "$(SMOKE)" ]; then grep -qE "^LLM_MODEL=.+" .env || { echo "LLM_MODEL is empty in .env"; exit 1; }; \
	  M=$${LLM_MODEL:-$$(sed -n 's/^LLM_MODEL=//p' .env)}; K=LLM_API_KEY; case "$$M" in anthropic/*) K=ANTHROPIC_API_KEY;; esac; \
	  grep -qE "^$$K=.+" $(SECRETS) || { echo "$$K is empty in $(SECRETS)"; exit 1; }; fi
	@mkdir -p data/runs/$(RUN_ID)
	@# An arm never starts or restarts the test interface: a restart in mid-arm cuts the runs in flight.
	@# Wait up to two minutes for it: a short outage must cost one wait, never a string of cases.
	@n=0; until curl -sf -m 10 $(TI_URL)/health >/dev/null; do n=$$((n+1)); [ $$n -ge 40 ] && { echo "the test interface is not answering at $(TI_URL): run make up before an arm"; exit 1; }; sleep 3; done
	@if [ -n "$(PROMPTS)" ]; then test -f "$(PROMPTS)/audit.md" || { echo "no role prompts in $(PROMPTS)"; exit 1; }; fi
	CASE=$(abspath $(CASE)) HARNESS_CASE_JSON=$(abspath $(CASE))/case.json HARNESS_BRIEF=$(BRIEF_FILE) RUN_DIR=$(abspath data/runs/$(RUN_ID)) $(if $(PROMPTS),HARNESS_PROMPTS_DIR=$(abspath $(PROMPTS)),) $(COMPOSE) --profile jobs run --rm --no-deps harness --case-dir /case --out-dir /run --run-id $(RUN_ID) --framing $(FRAMING) $(if $(PROMPTS),--prompts-dir /prompts,) $(if $(SMOKE),--stub,)
	@echo "run written to data/runs/$(RUN_ID)"

# ---- test interface: src/test_interface (the only path to a statistic on returns)
TI_URL ?= http://127.0.0.1:$${TI_PORT:-8001}
ti-image:         ## build the test interface image
	$(COMPOSE) build test_interface
mcp-token:        ## create the MCP sign-in token in ../secrets (never printed); agents send it as "Authorization: Bearer <token>"
	@test -f $(SECRETS) || { echo "no $(SECRETS)"; exit 1; }
	@if grep -qE '^TI_MCP_TOKEN=.+' $(SECRETS); then echo "TI_MCP_TOKEN is already set in $(SECRETS). Take that line out first to replace it."; \
	  else printf '\nTI_MCP_TOKEN=%s\n' "$$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')" >> $(SECRETS) && \
	  echo "TI_MCP_TOKEN written to $(SECRETS). Restart the service to apply it: make up"; fi
ti-smoke: db      ## POST the correct test on one eval case and print the counted result
	@$(COMPOSE) up -d test_interface >/dev/null && for i in $$(seq 1 30); do curl -sf $(TI_URL)/health >/dev/null && break; sleep 1; done
	@C=$$(curl -s $(TI_URL)/cases | python3 -c 'import sys,json; cs=json.load(sys.stdin); print(cs[0]["case_id"] if cs else "")'); \
	  test -n "$$C" || { echo "no cases mounted (build or pull the suite first: make suite, or dvc pull)"; exit 1; }; \
	  echo "case $$C"; curl -s -X POST $(TI_URL)/tests -H 'content-type: application/json' \
	  -d "{\"run_id\": \"r-5a0ce\", \"case_id\": \"$$C\", \"variables\": [\"V1\", \"V2\"], \"direction\": \"positive\", \"test\": {\"kind\": \"decile_long_short\"}}" | python3 -m json.tool
ti-smoke-upload: db ## two runs test the prepared sample upload: one counting group spanning runs (the cross-run count)
	@$(COMPOSE) up -d test_interface >/dev/null && for i in $$(seq 1 30); do curl -sf $(TI_URL)/health >/dev/null && break; sleep 1; done
	@U=$$(curl -s $(TI_URL)/cases | python3 -c 'import sys,json; cs=[c["case_id"] for c in json.load(sys.stdin) if c["case_id"].startswith("u-")]; print(cs[0] if cs else "")'); \
	  test -n "$$U" || { echo "no prepared upload mounted (make prepare-demo or make api-smoke first)"; exit 1; }; \
	  echo "dataset $$U"; for spec in 'r-a1b2c3 ["V1", "V2"]' 'r-d4e5f6 ["V3"]'; do set -- $$spec; R=$$1; shift; V="$$*"; \
	  curl -s -X POST $(TI_URL)/tests -H 'content-type: application/json' \
	  -d "{\"run_id\": \"$$R\", \"case_id\": \"$$U\", \"variables\": $$V, \"direction\": \"positive\", \"test\": {\"kind\": \"decile_long_short\"}}" \
	  | python3 -c 'import sys,json; d=json.load(sys.stdin); print(d.get("family_id","rejected"), "| looks so far", d.get("looks_so_far"), "| bar", d.get("hurdle"), d.get("errors",""))'; done
ti-test-db: db    ## the Postgres-backed interface test against the running stack
	@cd src/test_interface && TEST_DATABASE_URL="postgresql://$$(grep '^APP_DB_USER=' ../../.env | cut -d= -f2 | sed 's/^$$/app/'):$$(grep '^APP_DB_PASSWORD=' $(SECRETS) | cut -d= -f2)@127.0.0.1:$$(grep '^POSTGRES_PORT=' ../../.env | cut -d= -f2 | sed 's/^$$/5432/')/$$(grep '^POSTGRES_DB=' ../../.env | cut -d= -f2 | sed 's/^$$/honest_alpha/')" uv run --frozen pytest -q tests/test_postgres.py

# ---- api (research-mode ingress): src/api
API_URL ?= http://127.0.0.1:8000
api-smoke:        ## upload the sample dataset (src/generator/examples/user_upload) to the running api and print the response
	@curl -sS -X POST $(API_URL)/datasets \
	  -F data=@src/generator/examples/user_upload/panel.csv \
	  -F dictionary=@src/generator/examples/user_upload/dictionary.csv \
	  -F hypotheses=@src/generator/examples/user_upload/hypotheses.yaml
	@echo

ingest:           ## embed run transcripts into the log store: make ingest RUNS='r-pilot-*'
	@curl -sS -X POST $(API_URL)/ingest -H 'content-type: application/json' -d '{"runs": "$(if $(RUNS),$(notdir $(RUNS)),r-*)"}' | python3 -m json.tool
Q ?= which runs claimed V10 and what did they run
ask:              ## retrieval over the run log: make ask Q="..." [K=5]
	@curl -sS -G $(API_URL)/ask --data-urlencode "q=$(Q)" --data-urlencode "k=$(or $(K),5)" | python3 -m json.tool

# ---- scorer (claims against the sealed answer keys): src/scorer
RUNS ?= data/runs/r-pilot-*
scorer-image:     ## build the scorer image
	$(COMPOSE) --profile jobs build scorer
score: db         ## outcome.json per run and rows in outcomes: make score RUNS='data/runs/r-pilot-*'
	$(COMPOSE) --profile jobs run --rm scorer score --runs '/runs/$(notdir $(RUNS))' --db
scorecard:        ## scorecards per comparability key -> data/runs/scorecard.json
	$(COMPOSE) --profile jobs run --rm scorer scorecard --runs '/runs/$(notdir $(RUNS))' --out /runs/scorecard.json

# ---- tests and the one-command run
test:             ## unit tests for every service (host, uv)
	$(MAKE) -C src/generator test
	cd src/baseline && uv run --frozen pytest -q
	cd src/harness && uv run --frozen pytest -q
	cd src/test_interface && uv run --frozen pytest -q
	cd src/api && uv run --frozen pytest -q
	cd src/scorer && uv run --frozen pytest -q
	cd src/baseline && uv run --frozen pytest -q $(ROOT)/scripts/test_suite_run.py $(ROOT)/scripts/test_make_briefs.py $(ROOT)/scripts/test_factorial.py $(ROOT)/scripts/test_build_dashboard_data.py
	cd src/scorer && uv run --frozen pytest -q $(ROOT)/scripts/test_suite_validity.py $(ROOT)/scripts/test_factorial_analysis.py $(ROOT)/scripts/test_confirm_analysis.py

# ---- is a built suite a sound test? (scripts/suite_validity.py): no model, no service
SUITES ?= $(SUITE)
suite-validity:   ## null calibration, reference procedures, leakage of built suites: make suite-validity SUITES="data/suite/v3_holdout data/suite/v3_null" [VALIDITY="--pooled --dev data/suite/v3_dev --pass-fail-only"]
	uv run --project src/scorer --frozen python scripts/suite_validity.py $(foreach s,$(SUITES),--suite $(s)) $(VALIDITY)

# ---- one arm over a whole suite (scripts/suite_run.py): several cases at a time, resumable
SUITE  ?= data/suite/$(shell grep -s '^SUITE_VERSION=' .env | cut -d= -f2)
ARM    ?= baseline
JOBS   ?= 4
suite-run: env-check ## one arm on every case: make suite-run SUITE=data/suite/v3_dev ARM=baseline TAG=gpt61 [JOBS=4] [FRAMING=neutral] [LIMIT=n] [SMOKE=1] [RETRY=1]
	@test -n "$(TAG)" || { echo "usage: make suite-run SUITE=data/suite/v3_dev ARM=baseline TAG=<label> [JOBS=4] [LIMIT=n] [SMOKE=1]"; exit 1; }
	python3 scripts/suite_run.py --suite $(SUITE) --arm $(ARM) --tag $(TAG) --jobs $(JOBS) --framing $(FRAMING) $(if $(LIMIT),--limit $(LIMIT),) $(if $(SMOKE),--smoke,) $(if $(RETRY),--retry-failed,)

# ---- research mode on one uploaded dataset, end to end (needs `make up` and a model key)
demo-upload:      ## look at a dataset in pandas, upload it, run the harness on it, read the finding: make demo-upload [SEED=7]
	uv run --project src/generator python demo/run_demo.py $(if $(SEED),--seed $(SEED),)
demo-zip:         ## write the example dataset as one standard zip to upload in the console: make demo-zip [SEED=2026]
	uv run --project src/generator python demo/make_dataset.py --seed $(or $(SEED),2026) --out demo/data --zip demo/data/example-dataset.zip

# ---- experiment tracking and paired comparison (host: wandb is an optional extra of the scorer)
# Settings come from .env (WANDB_PROJECT, WANDB_ENTITY, WANDB_MODE); the scorer reads the key itself.
SCORER_HOST = cd src/scorer && uv run --frozen --extra wandb scorer
WANDB ?= --wandb
track:            ## scorecards per comparability key, one W&B run each: make track RUNS='data/runs/r-v3dev-*' [WANDB=--wandb-offline]
	$(SCORER_HOST) scorecard --suite $(ROOT)/$(SUITE) --runs '$(ROOT)/$(RUNS)' --schemas $(ROOT)/schemas --out $(ROOT)/data/runs/scorecard.json $(WANDB)
compare:          ## variant against baseline on shared cases: make compare BASELINE=<key id> VARIANT=<key id> RUNS='data/runs/r-v3dev-*'
	@test -n "$(BASELINE)" -a -n "$(VARIANT)" || { echo "usage: make compare BASELINE=<12-character key id> VARIANT=<12-character key id> RUNS='data/runs/r-v3dev-*' (ids are printed by make track)"; exit 1; }
	@mkdir -p data/runs/comparisons
	$(SCORER_HOST) compare --baseline $(BASELINE) --variant $(VARIANT) --suite $(ROOT)/$(SUITE) --runs '$(ROOT)/$(RUNS)' --ledger $(ROOT)/data/runs/comparisons.jsonl --out $(ROOT)/data/runs/comparisons/$(BASELINE)-vs-$(VARIANT).json $(WANDB)

# ---- one arm end to end: run every case, score, index for search, track in W&B, archive
arm: env-check    ## run, score, index, track and archive one arm: make arm SUITE=data/suite/v3_dev ARM=harness TAG=<label> [JOBS=4]
	@test -n "$(TAG)" || { echo "usage: make arm SUITE=data/suite/v3_dev ARM=baseline|harness TAG=<label> [JOBS=4]"; exit 1; }
	@$(MAKE) --no-print-directory suite-run SUITE=$(SUITE) ARM=$(ARM) TAG=$(TAG) JOBS=$(JOBS) FRAMING=$(FRAMING) || echo "some cases did not finish; the finished ones are scored"
	@P=$$(python3 scripts/suite_run.py --suite $(SUITE) --arm $(ARM) --tag $(TAG) --print-prefix); \
	  $(MAKE) --no-print-directory score RUNS="data/runs/$$P*" && \
	  $(MAKE) --no-print-directory ingest RUNS="$$P*" && \
	  $(MAKE) --no-print-directory track RUNS="data/runs/$$P*" && \
	  python3 scripts/backup_runs.py
backup-runs:      ## archive every run's record (no data files) and copy it to RUNS_BACKUP_URL when set in .env
	python3 scripts/backup_runs.py

check: config test db-check ## what CI runs: compose resolves, tests pass, grants hold

run: env-check    ## the MS2 chain end to end: suite -> services up -> free agent on one case -> scorer [CASE=...] [SMOKE=1: stub model, no key]
	@V=$$(grep -s '^SUITE_VERSION=' .env | cut -d= -f2); V=$${V:-v1}; if [ -f data/suite/$$V/suite_manifest.json ]; then echo "suite $$V present"; \
	 elif command -v dvc >/dev/null && dvc pull 2>/dev/null; then echo "suite $$V pulled"; \
	 else echo "no suite $$V locally and dvc pull failed: run make suite (needs the seed) or get bucket access"; exit 1; fi
	@$(MAKE) --no-print-directory up
	@V=$$(grep -s '^SUITE_VERSION=' .env | cut -d= -f2); V=$${V:-v1}; R=$(RUN_ID); \
	  C=$(or $(CASE),$$(ls -d data/suite/$$V/cases/*/ | head -1)); C=$${C%/}; \
	  echo "case $$C, run $$R"; \
	  $(MAKE) --no-print-directory baseline CASE=$$C RUN_ID=$$R $(if $(SMOKE),SMOKE=1,) && \
	  $(MAKE) --no-print-directory score RUNS=data/runs/$$R && \
	  $(COMPOSE) --profile jobs run --rm scorer scorecard --runs /runs/$$R --out /runs/$$R/scorecard.json && \
	  echo "claim: data/runs/$$R/claim.json   outcome: data/runs/$$R/outcome.json   scorecard: data/runs/$$R/scorecard.json"
	@a=$$(grep -s '^API_PORT=' .env | cut -d= -f2); t=$$(grep -s '^TI_PORT=' .env | cut -d= -f2); echo "runs page: http://127.0.0.1:$${a:-8000}/   test interface: http://127.0.0.1:$${t:-8001}/health"

clean:            ## remove python caches
	find . -name __pycache__ -type d -prune -exec rm -rf {} +

.PHONY: ms4-up ms4-migrate ms4-down ms4-check ms4-e2e
ms4-migrate:     ## apply additive local database upgrades without resetting history
	docker compose -f compose.ms4.yaml up -d --wait postgres
	docker compose -f compose.ms4.yaml exec -T postgres psql -U honest -d honest_alpha -v ON_ERROR_STOP=1 < db/04-holdout-results.sql
ms4-up: ms4-migrate ## build and start the complete local MS4 demo (no keys or .env)
	docker compose -f compose.ms4.yaml up --build -d --wait
ms4-down:        ## stop MS4 services and retain the research ledger
	docker compose -f compose.ms4.yaml down
ms4-check:       ## lint, all backend tests and >=70% coverage gates
	./scripts/check_ms4.sh
ms4-e2e:         ## browser system tests against the running MS4 stack
	npm ci
	npx playwright install chromium
	npm run test:e2e

.PHONY: docs-site
docs-site:       ## rebuild the public docs (docs/site/*.md) into the pages the API serves at /docs
	uv run --no-project --with markdown==3.7 python scripts/build_docs.py
