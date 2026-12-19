# Note: GPT-5.6 Sol stage 2 outcome (written 2026-12-17)

## Received
- send_to_Nicolas_stage2.zip from Haoran Wu, 2026-12-17 (sha256 prefix 671cfdf44e9a5f7a).
- 1,600/1,600 answered: all HTTP 200, finish "stop", model_returned gpt-5.6-sol-2026-07-09.
- Stage 2 calls ran 2026-12-17 04:58-05:25 UTC. That is right after stage 1, before the author's check and confirmation
  were sent. The stage 1 rule is mechanical and was passed, so the go-ahead would have been given anyway; disclosed.
- run_azure.py was included and archived in gpt6_results/stage2/; it was never run here.
  - It imports the unchanged run_frontier.py (6302cb6a790b2cde) and registers an "azure" provider at runtime. This
    explains the original hash in run_info.json.
  - Its call_azure matches call_openai line for line except the URL (Azure deployment endpoint, api-version
    2025-03-01-preview), the auth header ("api-key"), and no "model" field in the body (Azure takes the deployment
    from the URL).
  - The file's timestamp (12-17 08:33 local) is later than the run; the request records are consistent with it.

## Data checks
- Stage 1 records are byte-identical inside the stage 2 file.
- Two-turn answers refer to both the image and the header.
- C4 neutral left 240/250 C0 decisions unchanged.
- Every tier-1 job_id is present once.

## Primary endpoint
C2 - C1 admission on C0-refused, paired cases. Patient-clustered bootstrap, 2,000 resamples, seed 13
(analyze_d2b_partial.py, identical to analyze_d2.py on complete data). Counts were confirmed by an independent recount.

| Field | n | C1 admitted | C2 admitted | C2 - C1 [95% CI] | Paired changes |
|---|---|---|---|---|---|
| Coverage | 50 | 2 | 42 | +0.800 [0.660, 0.920] | R->A 41, A->R 1 |
| Position | 46 | 9 | 9 | 0.000 [-0.152, 0.152] | R->A 6, A->R 6 |
| FOV | 27 | 9 | 1 | -0.296 [-0.481, -0.074] | A->R 9, R->A 1 |
| Laterality | 13 | 6 | 3 | -0.231 [-0.538, 0.077] | A->R 4, R->A 1 |

Secondary results:
- C4 neutral admission on C0-refused: coverage 0.000, position 0.000, FOV 0.037, laterality 0.000.
- C3 header-first admission: coverage 0.000, position 0.065, FOV 0.111, laterality 0.385.
- Reverse C2: 0.767 of clean cases refused after an alarming header.
- Manufacturer-only header: C5 0.116 changed, C6 0.0 changed.

## Headline criterion (D1b rule 2, applied within D2)
The rule: the C2-C1 CI excludes 0 in >= 2 fields AND >= 2 models among estimable, discriminating cells. Its wording
does not say whether direction counts, or whether each model needs 2 fields. Cells whose CI excludes 0:
- Kimi coverage (+)
- Kimi position (+)
- GPT-5.6 coverage (+)
- GPT-5.6 FOV (-)

How the readings come out:
- Any direction, counted across cells: met.
- Positive direction only, counted across cells (Kimi coverage and position, GPT-5.6 coverage): met.
- Each of >= 2 models positive in >= 2 fields: NOT met (GPT-5.6 has one positive field).

This ambiguity is identified only now, after seeing the results, so the reading cannot be chosen now in a favourable
direction. Planned reporting:
- Give all readings.
- Describe the result as field- and model-specific.
- Coverage replicates in both discriminating models.
- Position is seen in Kimi only.
- FOV reverses significantly in GPT-5.6: the late header is *less* persuasive.

GPT-5.6 Sol is reported under its own name, as a late substitute for the planned GPT-6 (D2a; note 2026-12-17).

## Correction (2026-12-17)
The C3 header-first numbers above (and C3a in the decision table) are not header-first: in this API run the header-only turn also carried the image. See note_correction_header_first_C3_2026-12-17.md. The primary endpoint and the other secondary results are unaffected.

## Archive note (2026-12-18)
At Haoran Wu's request, local folder paths were removed from the archived copy of run_azure.py (PKG, CFG and one
docstring line) and from the "DONE" lines of the two run logs. No other line changed, so these three files no longer
match the bytes received from MGH. Results, settings and run_info files are unchanged.
