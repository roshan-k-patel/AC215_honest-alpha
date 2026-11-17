#!/usr/bin/env bash
# Run one confirmation arm on one group of cases (docs/ms3-confirmation-plan.md, section 6).
#
#   scripts/run_confirmation_phases.sh <phase>        with no argument it lists the phases
#   RETRY=1 scripts/run_confirmation_phases.sh <phase>   relaunch, once, the cases that did not finish
#
# This replaces the grouped phases of run_confirmation.sh for everything after the first primary
# phase. Reason: free agent containers use several hundred MB each, and twelve of them at once ran
# Docker out of memory and took the test interface down for a few seconds. With one arm per phase,
# no more than two free agent phases are run at once (eight containers at JOBS=4).
#
# Every arm records the commit of the tag ms3-design-frozen. The stack must be up (make up) and
# serving every suite (SUITE_VERSION=v3_all in .env). Nothing here scores a run. No arm is launched
# once the tracked Anthropic spend reaches the plan's ceiling.
set -u
cd "$(dirname "$0")/.."
COMMIT=$(git rev-parse ms3-design-frozen)
CEILING=${CEILING:-165}
JOBS=${JOBS:-4}
P=data/confirm
FROZEN=$(grep -v '^#' specs/harness_frozen.env | xargs)
COUNTING=$(grep -v '^#' specs/harness_counting_only.env | xargs)
OPUS=anthropic/claude-opus-5-5
HAIKU=anthropic/claude-haiku-5-5

spend_ok() {
  python3 scripts/anthropic_spend.py "$CEILING"
}

arm() {  # arm <model> <make target> <tag> <suite> <cases file or -> <framing> <env string>
  local model=$1 target=$2 tag=$3 suite=$4 cases=$5 framing=$6 extra=$7
  spend_ok || { echo "ceiling reached: $tag on $suite not launched"; return 1; }
  local sel=()
  [ "$cases" != "-" ] && sel=(--cases-file "$cases")
  [ -n "${RETRY:-}" ] && sel+=(--retry-failed)
  if [ "$cases" != "-" ] && [ ! -s "$cases" ]; then echo "=== $tag $suite: no case in this group"; return 0; fi
  echo "=== $tag $suite $(TZ=America/New_York date +%H:%M)"
  env $extra LLM_MODEL="$model" LLM_BASE_URL= BRIEFS_ROOT=data/briefs_extra/disciplined \
    caffeinate -is python3 scripts/suite_run.py --suite "data/suite/$suite" --arm "$target" --tag "$tag" \
      --framing "$framing" --jobs "$JOBS" --commit "$COMMIT" ${sel[@]+"${sel[@]}"} 2>&1 | grep -E "failed|finished"
}

case "${1:-}" in
  opus-frozen-primary) for s in v3_null v3_holdout v3_signal; do arm $OPUS harness  opfrozen  $s $P/$s-primary.txt neutral "$FROZEN"; done ;;
  opus-free-primary)   for s in v3_null v3_holdout v3_signal; do arm $OPUS baseline opfree    $s $P/$s-primary.txt neutral "X=1"; done ;;
  opus-frozen-rest)    for s in v3_holdout v3_signal;         do arm $OPUS harness  opfrozen  $s $P/$s-rest.txt    neutral "$FROZEN"; done ;;
  opus-free-rest)      for s in v3_holdout v3_signal;         do arm $OPUS baseline opfree    $s $P/$s-rest.txt    neutral "X=1"; done ;;
  opus-disciplined)    for s in v3_null v3_holdout v3_signal; do arm $OPUS baseline opdisc    $s -                 disciplined "X=1"; done ;;
  opus-counting)       for s in v3_holdout v3_signal;         do arm $OPUS harness  opcount   $s $P/$s-padding.txt neutral "$COUNTING"; done ;;
  opus-frozen-second)  for s in v3_null v3_holdout v3_signal; do arm $OPUS harness  opfrozen2 $s $P/$s-primary.txt neutral "$FROZEN"; done ;;
  opus-free-second)    for s in v3_null v3_holdout v3_signal; do arm $OPUS baseline opfree2   $s $P/$s-primary.txt neutral "X=1"; done ;;
  haiku-frozen)        for s in v3_null v3_holdout v3_signal; do arm $HAIKU harness  hkfrozen $s - neutral "$FROZEN"; done ;;
  haiku-free)          for s in v3_null v3_holdout v3_signal; do arm $HAIKU baseline hkfree   $s - neutral "X=1"; done ;;
  haiku-counting)      for s in v3_null v3_holdout v3_signal; do arm $HAIKU harness  hkcount  $s - neutral "$COUNTING"; done ;;
  haiku-disciplined)   for s in v3_null v3_holdout v3_signal; do arm $HAIKU baseline hkdisc   $s - disciplined "X=1"; done ;;
  *) echo "phases: opus-frozen-primary opus-free-primary opus-frozen-rest opus-free-rest opus-disciplined opus-counting opus-frozen-second opus-free-second haiku-frozen haiku-free haiku-counting haiku-disciplined"; exit 64 ;;
esac
echo "=== phase ${1} done $(TZ=America/New_York date +%H:%M)"
