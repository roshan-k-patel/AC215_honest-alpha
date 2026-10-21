# Honest Alpha, root targets. `make help` lists them. Service-specific targets live next to
# their code (src/generator/Makefile) and are delegated to from here, so each owner keeps
# their own file. Everything that touches data or a model runs in a container; DVC and uv
# run on the host.

SHELL   := /bin/sh
ROOT    := $(abspath $(CURDIR))
COMPOSE := docker compose -f $(ROOT)/compose.yaml
export GIT_COMMIT := $(shell git -C $(ROOT) rev-parse HEAD 2>/dev/null)
export UID := $(shell id -u)
export GID := $(shell id -g)
# .env is read by docker compose itself (same directory as compose.yaml); make never loads it,
# so its values reach only the containers compose gives them to.

.DEFAULT_GOAL := help
.PHONY: help env-check config db db-wait db-check db-psql db-reset up down logs \
        image suite sanity verify prepare-demo test check run pull push clean

help:             ## list targets
	@grep -hE '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-14s %s\n", $$1, $$2}'

env-check:        ## .env exists and the required variables are set
	@test -f .env || { echo "no .env: cp .env.example .env and fill it in"; exit 1; }
	@for v in POSTGRES_PASSWORD APP_DB_PASSWORD; do \
	  grep -qE "^$$v=.+" .env || { echo "$$v is empty in .env"; exit 1; }; done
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
up: db            ## every long-running service (more are added as they land)
	$(COMPOSE) up -d
	$(COMPOSE) ps

down:             ## stop everything, keep volumes
	$(COMPOSE) down

logs:             ## follow logs
	$(COMPOSE) logs -f --tail=100

# ---- generator (delegated to src/generator/Makefile)
image:            ## build the generator image
	$(MAKE) -C src/generator image
suite:            ## base panel -> suite v1 -> sanity report (needs ../secrets/suite_seed; ~7 min)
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

# ---- tests and the one-command run
test:             ## unit tests for every service (host, uv)
	$(MAKE) -C src/generator test

check: config test db-check ## what CI runs: compose resolves, tests pass, grants hold

run: env-check    ## the MS2 chain: data -> services -> (baseline, scorer as they land)
	@if [ -f data/suite/v1/suite_manifest.json ]; then echo "suite v1 present"; \
	 elif command -v dvc >/dev/null && dvc pull 2>/dev/null; then echo "suite v1 pulled"; \
	 else echo "no suite v1 locally and dvc pull failed: run make suite (needs the seed) or get bucket access"; fi
	@$(MAKE) --no-print-directory up
	@echo "pending in later PRs: baseline run on the pilot cases, scorer, api runs page"

clean:            ## remove python caches
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
