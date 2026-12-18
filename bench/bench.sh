#!/usr/bin/env bash
# Benchmarks base/bazel against $ARM/bazel on one runner (see README.md).
#
# Usage: bench.sh MODE BINDIR WORKSPACE OUTDIR ROUNDS ARM
#   MODE     files: null builds of a workspace with 50k source files, measuring
#                   the handleDiffs span.
#            actions: alternating builds of //a/... and //b/..., measuring the
#                   summed BuildDriverFunction.checkActionConflicts spans.
#   BINDIR   contains base/bazel and ARM/bazel
#   ROUNDS   measured rounds; each starts a fresh server for each binary, and
#            the binary that goes first alternates between rounds
set -u

MODE=$1 BINDIR=$2 WS=$3 OUT=$4 ROUNDS=$5 ARM=$6
HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=${BENCH_ROOT:-$HOME/b}
mkdir -p "$OUT/logs" "$OUT/profiles" "$ROOT"
RES=$OUT/results.tsv
printf 'mode\tround\tstep\tarm\trc\twall_ms\tmetric_ms\n' > "$RES"

case $MODE in
  files) SPAN=handleDiffs ;;
  actions) SPAN=BuildDriverFunction.checkActionConflicts ;;
  *) echo "unknown mode $MODE"; exit 2 ;;
esac

# bz ARM COMMAND...: every binary has its own output base, kept across rounds.
bz() {
  local arm=$1; shift
  (cd "$WS" && "$BINDIR/$arm/bazel" --nohome_rc --nosystem_rc \
    --output_user_root="$ROOT/u-$arm" --output_base="$ROOT/ob-$MODE-$arm" "$@")
}

COMMON=(--color=no --curses=no --noshow_progress --lockfile_mode=off
  --experimental_convenience_symlinks=ignore --repository_cache="$ROOT/repo"
  --spawn_strategy=local --noslim_profile)

# build ROUND STEP ARM TARGETS...: one build; STEP names it in the results.
build() {
  local r=$1 step=$2 arm=$3; shift 3
  local id="${r}_${step}_${arm}"
  local log="$OUT/logs/$id.log" prof="$OUT/profiles/$id.json.gz"
  local t0 t1 rc metric=""
  t0=$(date +%s%N)
  bz "$arm" build "${COMMON[@]}" --profile="$prof" "$@" > "$log" 2>&1
  rc=$?
  t1=$(date +%s%N)
  [[ $rc == 0 ]] && metric=$(python3 -I "$HERE/spans.py" "$prof" "$SPAN")
  printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$MODE" "$r" "$step" "$arm" "$rc" \
    "$(( (t1 - t0) / 1000000 ))" "$metric" >> "$RES"
}

round() {
  local r=$1 arm=$2
  bz "$arm" shutdown > /dev/null 2>&1
  if [[ $MODE == files ]]; then
    # The first null build after the server start creates the checker threads.
    build "$r" warm "$arm" //...
    build "$r" null1 "$arm" //...
    build "$r" null "$arm" //...
  else
    # The first three builds analyze and check both sets in this server. After
    # them nothing changes, so only the stock binary checks again.
    build "$r" warm_a "$arm" //a/...
    build "$r" warm_b "$arm" //b/...
    build "$r" warm_a2 "$arm" //a/...
    build "$r" b "$arm" //b/...
    build "$r" a "$arm" //a/...
  fi
  bz "$arm" shutdown > /dev/null 2>&1
}

# Round 0 fills the output bases (runs the actions) and isn't reported.
for r in $(seq 0 "$ROUNDS"); do
  if (( r % 2 == 0 )); then order=(base "$ARM"); else order=("$ARM" base); fi
  for arm in "${order[@]}"; do
    echo "round $r: $arm"
    round "$r" "$arm"
  done
done
cat "$RES"
