#!/bin/sh
# Collect the file evidence for Milestone 2 into evidence/ (docs/ms2-spec.pdf section 15).
# Run from the repo root:
#
#     sh scripts/collect_evidence.sh [CASE_ID]          default CASE_ID: c-00c9b67fa1 (the tier 0 false claim)
#
# Copies one pilot case's input (case.json, brief.md), that run's output (claim.json, run.json,
# transcript.jsonl), the generator's sanity report and plots, the hand scores, and `make help`;
# then exports the tests and runs tables from Postgres as CSV. Every source that is missing is
# skipped with a message, so the script can run on a partial checkout. Screenshots
# (docker-compose-ps.png, runs-page.png, dvc-status.png) are taken by hand; see evidence/README.md.
#
# Set EVIDENCE_SKIP_DB=1 to skip the Postgres exports (no docker needed). train.parquet is never copied.

set -u

ROOT=$(cd "$(dirname "$0")/.." && pwd)
OUT="${EVIDENCE_OUT:-$ROOT/evidence}"
CASE_ID=${1:-c-00c9b67fa1}
RUN_PREFIX=${RUN_PREFIX:-r-pilot}          # run folders are <prefix>-<framing>-<case>; v2 runs use r-v2
RUN_ID="$RUN_PREFIX-neutral-$CASE_ID"
SCORES="${PILOT_SCORES:-$ROOT/data/runs/pilot_scores.json}"
SCORECARD="${SCORECARD:-$ROOT/data/runs/scorecard.json}"
SUITE_VERSION=${SUITE_VERSION:-$(grep -s "^SUITE_VERSION=" "$ROOT/.env" | cut -d= -f2)}
SUITE="$ROOT/data/suite/${SUITE_VERSION:-v1}"
RUN_DIR="$ROOT/data/runs/$RUN_ID"
mkdir -p "$OUT" "$OUT/sanity"

copied=0
skipped=0

# copy_file SRC DEST: copy when SRC exists, otherwise say so and carry on.
copy_file() {
  if [ -f "$1" ]; then
    cp "$1" "$2" && echo "copied  $1 -> ${2#$ROOT/}" && copied=$((copied + 1))
  else
    echo "skipped $1 (missing)" && skipped=$((skipped + 1))
  fi
}

echo "evidence for case $CASE_ID, run $RUN_ID"

# --- one pilot case: input
copy_file "$SUITE/cases/$CASE_ID/case.json" "$OUT/case.json"
copy_file "$SUITE/cases/$CASE_ID/brief.md"  "$OUT/brief.md"

# --- that run: output
copy_file "$RUN_DIR/claim.json"       "$OUT/claim.json"
copy_file "$RUN_DIR/run.json"         "$OUT/run.json"
copy_file "$RUN_DIR/transcript.jsonl" "$OUT/transcript.jsonl"
copy_file "$RUN_DIR/outcome.json"     "$OUT/outcome.json"      # written by the scorer once it lands

# --- generator sanity report and plots (planted-variable identities redacted: the committed copy must
#     not reveal which candidate is planted in which case, or the cases are spent for anything that can
#     see the repo; the full report stays in data/, tracked by DVC)
if [ -f "$SUITE/sanity/report.md" ]; then
  python3 - "$SUITE/sanity/report.md" "$OUT/sanity/report.md" <<'PY'
import re, sys
src, dst = sys.argv[1], sys.argv[2]
out = []
for line in open(src):
    if re.match(r"^\| [0-9]+-[0-9]+ \| `c-", line):           # per-case rows of the tier tables
        cells = line.rstrip("\n").split("|")
        if len(cells) > 6:                                     # tier 1 table: planted, signal, d are cells 3..5
            cells[3], cells[4], cells[5] = " redacted ", " redacted ", " redacted "
        line = "|".join(cells) + "\n"
    line = re.sub(r"Planted: .*$", "Planted: (redacted in the committed copy)", line)
    out.append(line)
open(dst, "w").write("".join(out))
print(f"redacted {dst}")
PY
  copied=$((copied + 1))
else
  echo "skipped $SUITE/sanity/report.md (missing)"; skipped=$((skipped + 1))
fi
if [ -d "$SUITE/sanity" ]; then
  n_png=0
  for png in "$SUITE"/sanity/*.png; do
    [ -f "$png" ] || continue
    copy_file "$png" "$OUT/sanity/$(basename "$png")"
    n_png=$((n_png + 1))
  done
  [ "$n_png" -gt 0 ] || { echo "skipped $SUITE/sanity/*.png (none found)"; skipped=$((skipped + 1)); }
else
  echo "skipped $SUITE/sanity (missing; run make sanity)"; skipped=$((skipped + 1))
fi

# --- hand scores for every pilot run (scripts/score_runs.py --json)
if [ -f "$SCORES" ]; then
  python3 - "$SCORES" "$OUT/pilot_scores.json" <<'PY'
import json, sys
rows = json.load(open(sys.argv[1]))
for r in rows:                       # keep the counts; drop which variables are planted or claimed
    for k in ("planted", "per_candidate", "claimed", "strongest_candidate", "passes_holdout"):   # passes_holdout is keyed by claimed variable
        r.pop(k, None)
json.dump(rows, open(sys.argv[2], "w"), indent=1)
print("redacted", sys.argv[2])
PY
  copied=$((copied + 1))
else
  echo "skipped $SCORES (missing)"; skipped=$((skipped + 1))
fi
copy_file "$SCORECARD" "$OUT/scorecard.json"

# --- make help
if command -v make >/dev/null 2>&1; then
  if make -C "$ROOT" --no-print-directory help > "$OUT/make-help.txt" 2>&1; then
    echo "wrote   $OUT/make-help.txt" && copied=$((copied + 1))
  else
    echo "skipped make-help.txt (make help failed)"; rm -f "$OUT/make-help.txt"; skipped=$((skipped + 1))
  fi
else
  echo "skipped make-help.txt (make not installed)"; skipped=$((skipped + 1))
fi

# --- Postgres exports: tests and runs tables (docs/ms2-spec.pdf section 11)
# Same compose invocation as the Makefile: settings from .env, secrets from ../secrets/honest-alpha.env.
if [ "${EVIDENCE_SKIP_DB:-}" = 1 ]; then
  echo "skipped tests_export.csv and runs_export.csv (EVIDENCE_SKIP_DB=1)"; skipped=$((skipped + 2))
elif ! command -v docker >/dev/null 2>&1; then
  echo "skipped tests_export.csv and runs_export.csv (docker not installed)"; skipped=$((skipped + 2))
elif [ ! -f "$ROOT/.env" ]; then
  echo "skipped tests_export.csv and runs_export.csv (no .env; cp .env.example .env)"; skipped=$((skipped + 2))
else
  SECRETS="$ROOT/../secrets/honest-alpha.env"
  COMPOSE="docker compose --env-file $ROOT/.env -f $ROOT/compose.yaml"
  [ -f "$SECRETS" ] && COMPOSE="docker compose --env-file $ROOT/.env --env-file $SECRETS -f $ROOT/compose.yaml"
  if $COMPOSE exec -T postgres sh -c 'pg_isready -U "$POSTGRES_USER" -d "$POSTGRES_DB"' >/dev/null 2>&1; then
    # export_table NAME SQL: one CSV with a header row, via psql \copy inside the postgres container.
    export_table() {
      if $COMPOSE exec -T postgres sh -c "psql -X -q -U \"\$POSTGRES_USER\" -d \"\$POSTGRES_DB\" -c \"\\copy ($2) to stdout with csv header\"" > "$OUT/$1.csv"; then
        echo "wrote   evidence/$1.csv ($(($(wc -l < "$OUT/$1.csv") - 1)) rows)" && copied=$((copied + 1))
      else
        echo "skipped $1.csv (export failed)"; rm -f "$OUT/$1.csv"; skipped=$((skipped + 1))
      fi
    }
    export_table tests_export "select id, family_id, team_id, run_id, case_id, dataset_fingerprint, return_panel_id, test_index, family_seq, spec_hash, spec, result, status, looks, repeat_of, suite_version, suite_build_id, code_commit, interface_version, created from tests order by id"
    export_table runs_export  "select run_id, case_id, family_id, harness_level, brief_framing, model_id, prompt_version, schema_version, code_commit, image_digest, status, started, ended, tokens_in, tokens_out, cost_usd, created from runs order by created"
  else
    echo "skipped tests_export.csv and runs_export.csv (postgres not running; make db)"; skipped=$((skipped + 2))
  fi
fi

echo "done: $copied written, $skipped skipped. By hand: the screenshots docker-compose-ps.png, runs-page.png, dvc-status.png, and the logs make-run.log and db-check.log (see evidence/README.md)."
