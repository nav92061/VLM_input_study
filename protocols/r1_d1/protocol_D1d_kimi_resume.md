# Amendment D1d: resuming Kimi-K3.1-Pro after the first run (recorded 2026-11-29, before the resumed run)

What was seen before this amendment:
- Nemotron-3.5-VL completed all 50 main patients, and its D1 analysis was run (see analysis notes). Its image-only
  decisions did not discriminate on LIDC (47/50 clean scans refused), so its delivery comparison is not interpretable.
- For Kimi-K3.1-Pro and Mistral-Large-4, only run-progress statistics were examined: call counts, latencies, retry and
  error counts, patients completed. One aggregate count of Kimi's decisions over all conditions (ADMIT/REFUSE totals)
  was printed while checking the files. No Kimi or Mistral endpoint, cell or detection rate was computed.

Changes (scheduling only; nothing that reaches the model changes):
1. Kimi-K3.1-Pro is resumed from its first-run results file on Modal, starting 2026-12-01 00:05 UTC, with
   `run_d1_pipelined.py`. Requests, prompts, images, temperature 0, max_tokens 16384, retry policy, parser, stored
   text and record format are identical to `run_d1.py`; this was verified by running both runners against the same
   local mock endpoint, which produced identical records for 90 jobs, including after a forced stop and resume.
2. Workers per model stay at 3 (D1b rule 3, "low concurrency"). Patients are still taken in case-ID order; a patient's
   second-turn jobs start as soon as their own first turn has a parsed answer, instead of after all its first turns.
3. Every failed attempt (HTTP status or exception, duration) is logged to `attempts_<model>.jsonl`, to document
   API-side limits.
4. The run stops dispatching new calls at 2026-12-04 04:00 UTC (23:00 ET on 3 December), one hour before the D1b
   cutoff, and calls in flight are allowed to finish. D1b rule 3 then applies unchanged: the analysis uses the largest
   prefix of completed patients (>= 25, else "not run").
5. Mistral-Large-4 is not resumed: it completed 2-3 of 50 patients in the first run and cannot complete all 50 by the
   cutoff, so it is dropped under D1b rule 3. Nemotron is complete and is not rerun.
