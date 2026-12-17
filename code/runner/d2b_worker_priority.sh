#!/bin/zsh
# Amendment D2b-late-2 (2026-12-13): stage 2 for one model whose stage 1 is complete and passed the check.
# Runs the primary-endpoint jobs first (C1_together + C2_after on the defect cases refused image-only), one round per
# field group (jobs_<S>_priority_r1/r2/r3.json), then the rest of stage 2 from jobs.json. Same runner flags, same
# cutoff, same stop-on-no-progress rule as d2b_worker.sh; a round that stops without progress moves on to the next.
# Args: MODEL SHORT TIMEOUT. Key comes from the environment.
cd "${0:A:h}"
M=$1; S=$2; T=$3
PROVIDER=${PROVIDER:-nvidia}; PAUSE=${PAUSE:-60}
PY=${PY:-python3}
LOG=late_${S}.log; RES=results_${PROVIDER}_${M//\//_}.jsonl
CUTOFF=$(date -j -f "%Y-%m-%d %H:%M:%S %z" "2026-12-15 23:59:00 -0500" +%s)
echo $$ > worker_${S}.pid
caffeinate -i -w $$ &

count() { local n; n=$(grep -cE '"decision": "(ADMIT|REFUSE|UNPARSED)"' $RES 2>/dev/null); echo ${n:-0}; }

run_until_done() {  # $1 stage label, rest: extra flags. 0 = complete, 1 = no progress, 2 = cutoff
  local ST=$1 stuck=0 before after; shift
  for i in $(seq 1 60); do
    if [ $(date +%s) -ge $CUTOFF ]; then echo "CUTOFF_REACHED $ST $(date -u +%FT%TZ)" >> $LOG; return 2; fi
    before=$(count)
    $PY run_frontier.py --provider $PROVIDER --tier 1 --workers 3 --max-tokens 16384 --timeout $T --model $M "$@" >> $LOG 2>&1 &
    local RP=$!
    while kill -0 $RP 2>/dev/null; do
      if [ $(date +%s) -ge $CUTOFF ]; then kill $RP; echo "CUTOFF_REACHED $ST $(date -u +%FT%TZ)" >> $LOG; return 2; fi
      sleep 5
    done
    if tail -3 $LOG | grep -q "; 0 jobs without a usable answer"; then echo "${ST}_COMPLETE $(date -u +%FT%TZ)" >> $LOG; return 0; fi
    after=$(count)
    if [ $after -le $before ]; then stuck=$((stuck + 1)); else stuck=0; fi
    if [ $stuck -ge 3 ]; then echo "STOPPED_NO_PROGRESS $ST $(date -u +%FT%TZ)" >> $LOG; return 1; fi
    sleep $PAUSE
  done
  return 1
}
convert() { $PY ../code/convert_frontier_to_d2.py $RES jobs.json ../d2_results/results_${S}_d2b.jsonl >> $LOG 2>&1; }

echo "START_PRIORITY $(date -u +%FT%TZ) $M timeout=$T (amendment D2b-late-2)" >> $LOG
for R in r1 r2 r3; do
  run_until_done STAGE2_PRIORITY_$R --jobs-file jobs_${S}_priority_$R.json; rc=$?; convert
  [ $rc -eq 2 ] && break
done
if [ $(date +%s) -lt $CUTOFF ]; then run_until_done STAGE2_REST; convert; fi
echo "END $(date -u +%FT%TZ)" >> $LOG; rm -f worker_${S}.pid
