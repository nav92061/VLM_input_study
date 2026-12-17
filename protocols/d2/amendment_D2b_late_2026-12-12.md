# Amendment D2b-late: post-cutoff rerun of D2b (written 2026-12-12, before any Kimi or Mistral output on D2)

Parent: protocol_D2b_kimi_mistral.md. Outcome of the original run: note_D2b_outcome_2026-12-11.md (0 of 250
stage-1 jobs answered per model; every call failed client-side before reaching the API, most likely a malformed key).

Status: this is a **post-cutoff, labelled addition**. Any D2b result is reported as "run after the pre-specified
2026-12-08 cutoff under amendment D2b-late", separately from the on-time D2 results, and the on-time record
(Kimi and Mistral: "stage 1 incomplete, 0/250") stays in the paper's history.

What was known when this was written: no D2 output of either model (the failed run produced none). On 2026-12-12 a
one-call text-only test (d2b_nvidia_run/key_check.py; no image, no study data) returned HTTP 200 from both model
IDs with a newly generated key.

## Changes (only these)
1. New cutoff for both stages: **2026-12-15 23:59 ET**. Prefix rule (>= 25 complete patients) unchanged.
2. The failed run's files are moved to d2b_nvidia_run/failed_run_2026-12-06/ (no answers in them) so the rerun
   starts from zero. All 250 stage-1 jobs per model are run from the start.
3. Driver script d2b_nvidia_run/run_d2b_late.sh runs, per model and with one key entry: stage 1 (same flags) until
   complete or cutoff; then the unchanged converter and stage1_check_d2.py; then stage 2 (same flags, no
   --conditions) only if that model's check line says "discriminating". This automates RUN_D2b.md steps 2-4; it
   changes no rule. Fix carried over: the stop-on-no-progress count no longer breaks when there are zero answers.

## Unchanged
Models, endpoint, runner (run_frontier.py 6302cb6a790b2cde), flags, cases, prompts, discrimination check and
thresholds, parsing, analysis (analyze_d2.py inside d2b_analysis/), reporting of every model and field.
