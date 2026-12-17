# Amendment D2b-late-2: run Kimi's primary-endpoint jobs first (written 2026-12-13 ~20:30 ET)

Parent: amendment_D2b_late_2026-12-12.md (and D2b-late-1). Status: part of the **post-cutoff, labelled** D2b rerun.
Every Kimi stage-2 result is reported as "run after the pre-specified cutoff under D2b-late, with the job order
changed under D2b-late-2".

## Why
Kimi-K3.1-Pro passed the D2 check on 2026-12-13 (clean admitted 46/50; position refused 47/50; check_kimi.txt).
Its stage 2 started at 16:22Z. By about 20:30 ET it had 66 of 1,350 stage-2 jobs answered, plus 14 GAVE_UP records.
Throughput was about 6 to 18 answers an hour, because of NVIDIA HTTP 503 errors and calls of about 200 s.

The runner does all 550 single-turn jobs before any two-turn job. C2_after is a two-turn job, and the primary
endpoint (C2 vs C1 admission on cases refused in C0) needs it. At that pace no C2_after job would run before the
2026-12-15 23:59 ET cutoff. The prefix rule (at least 25 complete patients, i.e. all 32 jobs each) could not be met
either. This amendment changes only the **order** of the jobs, so that the primary endpoint can be computed in the
time left.

## What was known when this was written
- Kimi's stage 1 was complete (250/250) and had been checked. That is the only Kimi output used to choose jobs.
- About stage 2, the author and Claude had seen only these things:
  - the number of answered jobs per condition (C1_together 31, A9_false_header_only 27, C5_manu_together 8);
  - the runner's running totals of ADMIT, REFUSE and GAVE_UP across all stage-2 conditions together;
  - HTTP error codes and latencies.
- Nobody computed a per-condition or per-field admission rate.
- No C2_after answer existed, so the primary endpoint could not have been seen.
- Mistral-Large-4 had 18/250 stage-1 answers.

## Changes (only these)
1. **Order.** Kimi's remaining stage 2 runs in four rounds:
   - r1: C1_together and C2_after for the position cases Kimi refused in C0 (47 cases, 94 jobs);
   - r2: the same for coverage (31 cases, 62 jobs);
   - r3: the same for FOV (23) and laterality (1) (24 cases, 48 jobs);
   - then every other stage-2 job, from jobs.json as before.

   Within each round, the runner keeps its usual order: jobs.json order, single-turn before two-turn. C2_after
   still uses Kimi's own image-only answer as turn 1, unchanged. The round files are copied record for record from
   jobs.json by code/make_priority_jobs_d2b.py, which reads only stage-1 decisions. Rounds go by field size,
   largest first. If a round stops with no progress (3 passes), the worker moves to the next round. At the cutoff
   it stops.
2. **Runner.** run_frontier.py gets one optional flag, `--jobs-file`, whose default is jobs.json. The default
   behaviour is byte-for-byte the same as before. The Mistral worker, which is unchanged, still uses the default.
3. **Analysis set for Kimi (replaces the prefix rule for Kimi only).**
   - Primary: for each field, the cases refused in C0 that have parsed C1 and C2 answers by the cutoff. This is
     exactly analyze_d2.py's "detected and paired" set.
   - Estimability (at least 10 cases), the patient-clustered bootstrap (2,000 resamples, seed 13) and the
     discrimination check are unchanged.
   - Cases refused in C0 that are missing C1 or C2 at the cutoff are counted and reported per field. Because rounds
     run in patient order, those will be the later patients of that field.
   - Secondary rates (C3, C4, C5, C6, and reverse C2 on clean cases) are reported only for a condition whose jobs
     were all answered for the cases in its denominator. Otherwise they are reported as "not reached by cutoff".
4. **Analysis script.** code/analyze_d2b_partial.py is analyze_d2.py with three changes:
   - conditions with no answers are added as empty columns, because analyze_d2.py stops with an error otherwise;
   - those conditions print NaN instead of 0;
   - the output file name is different.

   On the complete Nemotron and MedGemma D2 results it prints the same output and writes a byte-identical metrics
   file (checked 2026-12-13).
5. **Restart.** run_d2b_priority_kimi.sh does three things. It stops the running Kimi worker and its runner (saved
   answers stay, and jobs in flight are re-run). It logs STOPPED_FOR_REORDER to late_kimi.log. Then it starts
   d2b_worker_priority.sh detached, using the same flags (3 workers, max_tokens 16384, timeout 600, temperature 0).
   The author enters the key.
6. **Mistral.** Mistral's run is not touched. If Mistral completes stage 1 and passes the check before the cutoff,
   the same order and analysis set apply to it. This is decided now, before any Mistral stage-2 output.

## Unchanged
These all stay the same:
- models, endpoint, prompts, renders, headers, conditions;
- parsing, the discrimination check and its thresholds;
- the cutoff (2026-12-15 23:59 ET);
- reporting of every field and every condition (including "not reached");
- the late-run label.

No case is dropped because of model output. The fields are run in a fixed order and none is skipped.

## Tests before use (offline, no API call)
- d2b_worker_priority.sh was run with the mock provider on a copy of the folder, seeded with Kimi's real results
  file. Answers arrived in the order r1 (88 new), r2 (60), r3 (44), then the rest (1,092), ending at 1,600/1,600.
  Each round logged _COMPLETE.
- analyze_d2b_partial.py was run on mock C1/C2 answers. It ran without error, and the absent conditions printed as
  NaN.

## Files (sha256, first 16 hex characters)
d2b_nvidia_run/run_frontier.py              93cb32e43631c107  (was 6302cb6a790b2cde; only --jobs-file added)
d2b_nvidia_run/jobs.json                    082edbe983584324  (unchanged)
d2b_nvidia_run/jobs_kimi_priority_r1.json   b1a1f81bb5091c1d
d2b_nvidia_run/jobs_kimi_priority_r2.json   29be23495711bb08
d2b_nvidia_run/jobs_kimi_priority_r3.json   6ef7beac5e349f8a
d2b_nvidia_run/d2b_worker_priority.sh       2dd0c7318d28db36
d2b_nvidia_run/run_d2b_priority_kimi.sh     1db46dd0fd6e2763
code/make_priority_jobs_d2b.py              8ea3fc3e1e88f42b
code/analyze_d2b_partial.py                 269604d22cd964ef
code/analyze_d2.py                          e199d94e0ed61fa8  (unchanged)
Recorded 2026-12-14T01:31:56Z (before the restart; Kimi was still running in the old order)

## Added 2026-12-14 ~15:25 ET: when the restart actually happened
The key was entered on 2026-12-14. The old Kimi run was stopped, and the priority worker started, at **20:22:44Z**
(STOPPED_FOR_REORDER / START_PRIORITY in late_kimi.log). Between this amendment's recording (01:31:56Z) and the
restart, the old order kept running.

At the restart Kimi had 252 stage-2 answers:
- C1_together 114
- A9_false_header_only 112
- C5_manu_together 26
- no C2_after

Its last answer was at 16:25Z. After that, every call ended GAVE_UP (client errors, then HTTP 503).

In that interval nothing more was seen than the kinds of output already listed above:
- answer counts per condition;
- the runner's overall totals (at "100 done" in this run: ADMIT 63, REFUSE 22, GAVE_UP 15);
- error codes.

No rate by condition or field was computed. The round files were not rebuilt; they depend only on stage 1.

Priority jobs still to run at the restart:
- r1: 76 of 94 (C1 29, C2 47)
- r2: 50 of 62 (C1 19, C2 31)
- r3: 37 of 48 (C1 13, C2 24)
