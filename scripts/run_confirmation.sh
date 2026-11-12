#!/usr/bin/env bash
# Run the confirmation arms of docs/ms3-confirmation-plan.md, section 6.
#
#   scripts/run_confirmation.sh opus-primary | opus-rest | opus-disciplined | opus-counting | opus-second | haiku
#
# Every arm records the commit of the tag ms3-design-frozen. The stack must be up (make up) and
# serving every suite (SUITE_VERSION=v3_all in .env). Nothing here scores a run: the plan scores
# only after every arm has finished. No arm is launched once the tracked Anthropic spend reaches
# the plan's ceiling. The harness settings come from specs/*.env, written out in full.
set -u
cd "$(dirname "$0")/.."
COMMIT=$(git rev-parse ms3-design-frozen)
CEILING=${CEILING:-165}
JOBS=${JOBS:-4}
LISTS=data/confirm
FROZEN=$(grep -v '^#' specs/harness_frozen.env | xargs)
COUNTING=$(grep -v '^#' specs/harness_counting_only.env | xargs)

spend_ok() {  # Anthropic spend so far, from every run.json on this machine
  python3 - "$CEILING" <<'PY'
import glob, json, sys
total = 0.0
for p in glob.glob("data/runs/r-*/run.json") + glob.glob("data/dryrun/**/run.json", recursive=True):
    try:
        d = json.load(open(p))
    except Exception:
        continue
    if str(d.get("model_id", "")).startswith("anthropic/"):
        total += ((d.get("usage") or {}).get("cost_usd") or 0)
print(f"Anthropic spend so far ${total:.2f} (ceiling ${float(sys.argv[1]):.0f})")
sys.exit(0 if total < float(sys.argv[1]) else 1)
PY
}

arm() {  # arm <model> <make target> <tag> <suite> <cases file or -> <framing> <env string>
  local model=$1 target=$2 tag=$3 suite=$4 cases=$5 framing=$6 extra=$7
  spend_ok || { echo "ceiling reached: $tag on $suite not launched"; return 1; }
  local sel=()
  [ "$cases" != "-" ] && sel=(--cases-file "$cases")
  # RETRY=1: relaunch, once, the cases whose earlier attempt did not finish (infrastructure failures)
  [ -n "${RETRY:-}" ] && sel+=(--retry-failed)
  echo "=== $tag $suite $(TZ=America/New_York date +%H:%M)"
  env $extra LLM_MODEL="$model" LLM_BASE_URL= BRIEFS_ROOT=data/briefs_extra/disciplined \
    caffeinate -is python3 scripts/suite_run.py --suite "data/suite/$suite" --arm "$target" --tag "$tag" \
      --framing "$framing" --jobs "$JOBS" --commit "$COMMIT" ${sel[@]+"${sel[@]}"} 2>&1 | grep -E "failed|finished"
}

OPUS=anthropic/claude-opus-5-5
HAIKU=anthropic/claude-haiku-5-5
case "${1:-}" in
  opus-primary)      # the 160 primary cases, both primary arms, one suite at a time, the two arms side by side
    for s in v3_null v3_holdout v3_signal; do
      arm $OPUS baseline opfree   $s $LISTS/$s-primary.txt neutral "X=1" &
      arm $OPUS harness  opfrozen $s $LISTS/$s-primary.txt neutral "$FROZEN" &
      wait
    done ;;
  opus-rest)         # the 120 planted cases in tiers 1 to 3
    for s in v3_holdout v3_signal; do
      arm $OPUS baseline opfree   $s $LISTS/$s-rest.txt neutral "X=1" &
      arm $OPUS harness  opfrozen $s $LISTS/$s-rest.txt neutral "$FROZEN" &
      wait
    done ;;
  opus-disciplined)  # the free agent given the pipeline's rules in its brief, all 280 cases
    for s in v3_null v3_holdout v3_signal; do arm $OPUS baseline opdisc $s - disciplined "X=1"; done ;;
  opus-counting)     # the pipeline with counting alone, padding cases only
    for s in v3_holdout v3_signal; do arm $OPUS harness opcount $s $LISTS/$s-padding.txt neutral "$COUNTING"; done ;;
  opus-second)       # a second run of both primary arms on the 160 primary cases
    for s in v3_null v3_holdout v3_signal; do
      arm $OPUS baseline opfree2   $s $LISTS/$s-primary.txt neutral "X=1" &
      arm $OPUS harness  opfrozen2 $s $LISTS/$s-primary.txt neutral "$FROZEN" &
      wait
    done ;;
  haiku)             # four arms on all 280 cases
    for s in v3_null v3_holdout v3_signal; do
      arm $HAIKU harness  hkfrozen $s - neutral "$FROZEN"
      arm $HAIKU baseline hkfree   $s - neutral "X=1"
      arm $HAIKU harness  hkcount  $s - neutral "$COUNTING"
      arm $HAIKU baseline hkdisc   $s - disciplined "X=1"
    done ;;
  *) echo "usage: $0 opus-primary | opus-rest | opus-disciplined | opus-counting | opus-second | haiku"; exit 64 ;;
esac
echo "=== phase ${1} done $(TZ=America/New_York date +%H:%M)"
