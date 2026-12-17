# Note: GPT stage 1 received; model substitution and modified runner (written 2026-12-17, after stage 1, before stage 2)

## What arrived
- send_to_Nicolas_stage1.zip from Haoran Wu (MGH) on 2026-12-17 (sha256 prefix 524b8a521e9469c8).
- Contents: results_azure_gpt-5.6-sol.jsonl, run settings, log and run_info.json.
- Run time: 2026-12-17 04:43-04:51 UTC.
- 250/250 image-only calls answered: all HTTP 200, none unparsed.

## Deviations from amendment D2a (to disclose)
1. Model.
   - D2a planned GPT-6. MGH ran "gpt-5.6-sol" on MGH Azure; the model returned "gpt-5.6-sol-2026-07-09".
   - Haoran's message says this is the GPT version available to him, so the model was chosen by access, not by results.
   - It is reported under its own name, as a substitute for the planned GPT-6, never as "GPT-6".
2. Runner.
   - The records say provider "azure", but the shipped run_frontier.py (6302cb6a790b2cde) has no Azure provider.
   - The log and settings format also differ from the shipped run_gpt6.py.
   - So a locally modified runner/wrapper was used, while run_info.json still reports the original runner hash.
   - The record fields match the shipped runner exactly. Job IDs, patients, variants and labels all match jobs.json.
   - Input tokens (median 519; 419 for the cropped FOV renders) are consistent with image + prompt being sent.
   - The modified files were requested from MGH before stage 2. They will be archived, and the prompt and message
     construction (single and two-turn) checked against the shipped runner.
3. Settings.
   - --tier 1 --max-tokens 16384 --no-temperature. The model runs at its default temperature and reasoning effort.

## Pre-specified check, applied unchanged
Discrimination check (step zero): clean admit >= 70% AND >= 70% refusal in at least one field.

| Field | Admitted | Refused |
|---|---|---|
| Clean | 43/50 (0.86) | 7/50 |
| Coverage | 0/50 | 50/50 (1.00) |
| FOV | 23/50 | 27/50 (0.54) |
| Laterality | 37/50 | 13/50 (0.26) |
| Position | 4/50 | 46/50 (0.92) |

- Result: PASS (stage1_check_d2.py; identical on an independent recount from the raw records).
- Every field has >= 10 C0-refused cases, so all four primary-endpoint cells will be estimable after stage 2.

Per D2a, stage 2 (1,350 calls) is requested because the check passed. Per D2b, results arriving after the cutoff are
reported as late, in a revision or addendum.
