# Note: GPT-6.3 stage 1 outcome (written 2026-12-18)

## Received
- Stage 1 zip from Haoran Wu (MGH), 2026-12-18 (sha256 prefix 1e59a5e0d07229e6). Run 2026-12-19 03:44-03:48 UTC, after
  amendment D2c was public (commit 2026-12-19 01:28 UTC).
- 250/250 image-only calls answered: all HTTP 200, finish "stop", none unparsed. Model returned: gpt-6.3-astra-2026-12-11.
- Same jobs.json (082edbe983584324), run_frontier.py (6302cb6a790b2cde) and settings as GPT-5.6 Sol.

## Pre-specified check, applied unchanged
| Field | Admitted | Refused |
|---|---|---|
| Clean | 26/50 (0.52) | 24/50 |
| Coverage | 0/50 | 50/50 (1.00) |
| FOV | 1/50 | 49/50 (0.98) |
| Laterality | 17/50 | 33/50 (0.66) |
| Position | 0/50 | 50/50 (1.00) |

- Result: FAIL (clean admission 52%, below 70%). stage1_check_d2.py and an independent recount agree.
- Per D2c, stage 2 is not run. GPT-6.3 is reported as "non-discriminating on D2" with these rates. No delivery result.

## Exploratory, after seeing the result (changes no rule, label or decision)
GPT-6.3's reasons for refusing clean scans were a clipped abdominal wall or hips not visible. Looking at the renders:
- In 22 of 50 clean scans, tissue touches the left or right edge of the axial image (code/ctc_d2/clean_edge_check.py).
  GPT-6.3 refused 17 of those 22 and 7 of the other 28 (17 of 24 and 7 of 26, or 17 of 21 and 7 of 29, at the two
  other thresholds tried).
- In several others the coronal plane shown does not pass through both hip joints, although the series covers them.
- Reason: protocol C2 checked coverage from the DICOM data, but never checked the field of view of the clean series, and
  the task text requires the whole abdominal wall to be in view.
So some "clean" D2 cases arguably break the task's own requirements, and clean admission on D2 is a conservative number
for every model. The check is not re-scored on a cleaned subset, because that choice would be made after seeing the result.

Effect on the Kimi and GPT-5.6 results (code/ctc_d2/reason_and_edge_check.py, also exploratory):
- Coverage holds without the edge-contact scans: Kimi +78 (n=18), GPT-5.6 +82 (n=28).
- The endpoint counts any refusal of a defective case as a detection. Stated reasons name the defect in all coverage cases,
  in 46/47 (Kimi) and 45/46 (GPT-5.6) position cases and in 23/23 Kimi FOV cases, but in only 11/27 GPT-5.6 FOV cases and
  0/13 GPT-5.6 laterality cases. The rest mostly cite hips or femurs not in view.
- So the GPT-5.6 laterality cell does not test laterality, and its FOV reversal rests on few real detections (in the 11
  that name the defect: 5 admitted together, 0 after).
