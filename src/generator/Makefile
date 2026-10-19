# Generator targets. Run from anywhere: `make -C src/generator <target>`. The root Makefile
# (Roshan's) can delegate, e.g.  suite: ; $(MAKE) -C src/generator suite
# Every container step runs in the generator image; DVC runs on the host from the repo root.

ROOT    := $(abspath $(CURDIR)/../..)
COMPOSE := docker compose -f $(CURDIR)/compose.yaml
export GIT_COMMIT := $(shell git -C $(ROOT) rev-parse HEAD 2>/dev/null)
export UID := $(shell id -u)
export GID := $(shell id -g)
# Keep a Mac awake during long runs: on battery it idle-sleeps after a minute and the Docker
# VM stops with it. Does not stop lid-closed sleep. No-op on Linux.
KEEPAWAKE := $(shell command -v caffeinate >/dev/null 2>&1 && echo caffeinate -i)

SAMPLE := $(CURDIR)/examples/user_upload

.PHONY: image suite sanity verify prepare-demo test push pull

image:            ## build the generator image
	$(COMPOSE) build generator

suite: image      ## base panel -> suite -> sanity report (DVC pipeline, each stage in the container)
	cd $(ROOT) && $(KEEPAWAKE) dvc repro

sanity:           ## regenerate the sanity report on the built suite
	cd $(ROOT) && $(COMPOSE) run --rm generator sanity --log-file data/logs/sanity.log

verify:           ## stored hashes match the manifest, build id reproduces, one case per tier rebuilds identically
	cd $(ROOT) && $(KEEPAWAKE) $(COMPOSE) run --rm generator verify --log-file data/logs/verify.log

# Stages the sample as an API upload would (data/uploads/<sha256>/, upload_manifest.json),
# then runs `prepare --upload` on it in the container.
prepare-demo:     ## research mode: prepare the sample user upload
	@H=$$(shasum -a 256 $(SAMPLE)/panel.csv | cut -c1-64); D=$(ROOT)/data/uploads/$$H; \
	rm -rf $$D $(ROOT)/data/prepared/$$H && mkdir -p $$D && \
	cp $(SAMPLE)/panel.csv $$D/data.csv && cp $(SAMPLE)/dictionary.csv $$D/dictionary.csv && \
	cp $(SAMPLE)/hypotheses.yaml $$D/hypotheses.yaml && \
	printf '{"dataset_hash": "%s", "file": "data.csv"}\n' $$H > $$D/upload_manifest.json && \
	echo "staged upload data/uploads/$$H" && \
	cd $(ROOT) && $(COMPOSE) run --rm generator prepare --upload data/uploads/$$H --firm-col firm \
	  --log-file data/logs/prepare_sample.log

test:             ## unit and end-to-end tests on synthetic data (host, uv)
	uv run pytest -q

push:             ## upload data versions to the DVC remote
	cd $(ROOT) && dvc push

pull:             ## fetch the data version pinned by dvc.lock
	cd $(ROOT) && dvc pull
