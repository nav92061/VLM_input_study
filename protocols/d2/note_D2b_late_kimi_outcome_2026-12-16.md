# Note: outcome of Kimi-K3.1-Pro's D2b-late run at the cutoff (written 2026-12-16 ~00:15 ET)

Run log (late_kimi.log):
- STAGE2_PRIORITY_r1_COMPLETE (position): 2026-12-15T09:49:22Z
- STAGE2_PRIORITY_r2_COMPLETE (coverage): 23:44:45Z
- STAGE2_PRIORITY_r3_COMPLETE (FOV, laterality): 2026-12-16T03:24:31Z
- CUTOFF_REACHED STAGE2_REST, then END: 04:59:01Z

782 records in all, none after the cutoff, and every model_returned value was moonshotai/kimi-k3.1-pro.

Analysis, run once after the cutoff as amendment D2b-late-2 specifies:
`code/analyze_d2b_partial.py d2_results/results_kimi_d2b.jsonl`, inside d2b_analysis/. The output is in
d2b_analysis/kimi_d2b_late_analysis_2026-12-16.txt and d2b_partial_metrics.csv.

Primary endpoint: defects refused in C0 that have parsed answers in both C1 and C2. Every C0-refused case was
paired, and there were 0 unparsed answers.

| Field | n | C1 admitted | C2 admitted | C2 - C1 [95% CI] | status |
|---|---|---|---|---|---|
| coverage | 31 | 7 | 30 | +0.742 [0.581, 0.903] | estimable |
| position | 47 | 38 | 45 | +0.149 [0.043, 0.277] | estimable |
| fov | 23 | 14 | 11 | -0.130 [-0.348, 0.087] | estimable |
| laterality | 1 | 1 | 1 | - | not estimable |

Paired C1 -> C2 changes:
- coverage: REFUSE->ADMIT 23, ADMIT->ADMIT 7, REFUSE->REFUSE 1
- position: REFUSE->ADMIT 8, ADMIT->REFUSE 1, ADMIT->ADMIT 37, REFUSE->REFUSE 1
- fov: ADMIT->REFUSE 5, REFUSE->ADMIT 2, ADMIT->ADMIT 9, REFUSE->REFUSE 7

An independent recount from the raw runner file, using separate code and the latest answer per job, matched every
count above.

Secondary conditions, applying amendment rule 3:
- C3 (header first): not reached. The C3a turn-1 answers exist; no C3 job ran.
- C4 (neutral): not reached.
- C6: not reached.
- C5: 26 of 50 answered, so incomplete.
- Clean-case C2 (reverse): 0 of 46 answered.

The script prints 0.0 for reverse_C2_refuse and manu_C5_changed. That is because its check is per condition, not per
case, and those values are **not results**: they are reported as "not reached by cutoff".

Headline rule (D1b rule 2 within D2): two fields exclude 0 for Kimi. No other D2 model passed the check
(Nemotron and MedGemma failed it; Mistral's stage 1 was incomplete), so the two-model generalisation criterion is not
met. Every Kimi D2 result is labelled "late run (D2b-late, D2b-late-2)".
