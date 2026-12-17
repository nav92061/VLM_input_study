#!/bin/zsh
# One D2b model: stage 1 -> check -> stage 2 if discriminating. Args: MODEL SHORT TIMEOUT. Key comes from the environment.
# Same rules as run_d2b_late.sh (amendments D2b-late and D2b-late-1); started detached by run_d2b_resume.sh.
cd "${0:A:h}"
M=$1; S=$2; T=$3
PROVIDER=${PROVIDER:-nvidia}; PAUSE=${PAUSE:-60}
PY=${PY:-python3}
LOG=late_${S}.log; RES=results_${PROVIDER}_${M//\//_}.jsonl
CUTOFF=$(date -j -f "%Y-%m-%d %H:%M:%S %z" "2026-12-15 23:59:00 -0500" +%s)
echo $$ > worker_${S}.pid
caffeinate -i -w $$ &

count() { local n; n=$(grep -cE '"decision": "(ADMIT|REFUSE|UNPARSED)"' $RES 2>/dev/null); echo ${n:-0}; }

run_until_done() {  # $1 stage label, rest: extra flags
  local ST=$1 stuck=0 before after; shift
  for i in $(seq 1 60); do
    if [ $(date +%s) -ge $CUTOFF ]; then echo "CUTOFF_REACHED $ST $(date -u +%FT%TZ)" >> $LOG; return 1; fi
    before=$(count)
    $PY run_frontier.py --provider $PROVIDER --tier 1 --workers 3 --max-tokens 16384 --timeout $T --model $M "$@" >> $LOG 2>&1 &
    local RP=$!
    while kill -0 $RP 2>/dev/null; do
      if [ $(date +%s) -ge $CUTOFF ]; then kill $RP; echo "CUTOFF_REACHED $ST $(date -u +%FT%TZ)" >> $LOG; return 1; fi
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

echo "START $(date -u +%FT%TZ) $M timeout=$T (detached)" >> $LOG
if run_until_done STAGE1 --conditions image_only; then
  convert
  $PY ../code/stage1_check_d2.py ../d2_results/results_${S}_d2b.jsonl > check_${S}.txt 2>&1; cat check_${S}.txt >> $LOG
  if grep -q "discriminating: delivery results interpretable" check_${S}.txt; then
    echo "$S: discriminating -> stage 2" >> $LOG; run_until_done STAGE2; convert
  elif grep -q "NON-DISCRIMINATING" check_${S}.txt; then echo "$S: NON-DISCRIMINATING -> no stage 2 (per protocol)" >> $LOG
  else echo "$S: CHECK FAILED TO RUN, see check_${S}.txt" >> $LOG; fi
fi
echo "END $(date -u +%FT%TZ)" >> $LOG; rm -f worker_${S}.pid
