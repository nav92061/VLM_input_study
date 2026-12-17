#!/bin/bash
# Protocol D1 hosted-model run on Modal. Resumes from any results_*.jsonl passed in prior/ ; stops itself before the
# container limit so outputs are always harvested. Patients run in case-ID order (D1b rule 3).
set -u
mkdir -p out
[ -d prior ] && cp prior/results_*.jsonl out/ 2>/dev/null
tar -xf renders.tar
MODELS="nvidia/nemotron-3.5-super-vl-120b-a12b,moonshotai/kimi-k3.1-pro,mistralai/mistral-large-4-1t-a52b"
timeout ${RUN_SECONDS:-80000} python run_d1.py jobs.json out "$MODELS" ${WORKERS:-3} > out/run_d1.log 2>&1
echo "exit $?" >> out/run_d1.log
for f in out/results_*.jsonl; do echo "$f $(wc -l < $f)"; done | tee -a out/run_d1.log
