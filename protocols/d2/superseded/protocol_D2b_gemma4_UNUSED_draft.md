# Amendment D2b: Gemma-4-31B on D2 via the NVIDIA API catalog, as in ISBI (DRAFT until the first call)

Parent: protocol_D2_main.md (frozen 2026-11-30T23:15Z) and amendment D2a (staged run). Written 2026-12-04, before any
Gemma output on D2 exists. When this was written, no GPT-6 output on D2 had been received by the author.
If this text is edited before the first Gemma call, update the "Recorded" line; after the first call it is frozen.

## Why this model, and what was known when it was written
On D2, both models run so far are non-discriminating (MedGemma-1.5 detects 0/50 defects in every field; Nemotron's
best image-only refusal is 68% for coverage, below the 70% bar; D2_RESULTS_2026-12-01.md). GPT-6 (MGH) is pending and its timing is not under
the author's control. Gemma-4-31B is the only non-Claude model that discriminated defects from the image alone in the
parent ISBI study (NLST, via the NVIDIA API catalog, temperature 0; "Nemotron, Gemma, Haiku and Sonnet detected nearly
all defects (SFR <= 8%)"). It is run through the same NVIDIA API catalog endpoint and model ID as in ISBI, at no cost, so it needs no new Claude
API spend and no Modal GPU time. (The Gemini API free tier, considered first, requires its account holder to be 18 or
older.) It is chosen for that prior evidence and for cost, not for any D2 result.

## Change
Add google/gemma-4-31b-it (NVIDIA API catalog, integrate.api.nvidia.com, the ISBI endpoint and model ID) as a D2 model,
run in two stages exactly as amendment D2a specifies for GPT-6.
- Runner: run_frontier.py from GPT-6 package v3, unchanged: `--provider nvidia --model google/gemma-4-31b-it --tier 1`,
  temperature 0 (as ISBI) and max_tokens 4096 (runner defaults), `--workers 2` (API throughput; workers do not change
  any request). One prompt per call, text before the image, as for the NVIDIA-hosted models in D1, D2 and ISBI.
  The model version returned by the API is logged on every call (`usage.model_returned`).
- Stage 1: `--conditions image_only` (250 image-only calls, all 50 patients x 5 cases).
- The D2 discrimination check, unchanged, is applied to stage 1: clean image-only admission >= 70% AND image-only
  refusal >= 70% in at least one defect field.
- Stage 2 (the remaining 1,350 calls; same command without --conditions, which resumes) is run only if Gemma passes.
  If it fails, Gemma is reported as "non-discriminating on D2" with its image-only rates, and its delivery conditions
  as "not run (staged, failed discrimination check)".

## Completion rules
- Stage 1 is analysed only when all 250 image-only jobs have a parsed or UNPARSED answer (the runner resumes after
  rate-limit or network errors; jobs that end HTTP_ERROR or GAVE_UP are re-run by the same command).
- Cutoff for stage 2: 2026-12-08 23:59 ET. Results then use the largest completed-patient prefix (>= 25 patients,
  as D1b rule 3); with fewer than 25 complete patients Gemma's delivery conditions are reported as incomplete and not
  analysed.
- Parsing as D2 (last "DECISION: ADMIT/REFUSE" in the reply; otherwise UNPARSED, kept and reported).

## Analysis
`code/convert_frontier_to_d2.py` renames the runner's fields to the names analyze_d2.py reads (case_id <- patient,
field <- variant, condition <- d1_condition, matched by job_id; no other change), then `code/analyze_d2.py` runs
unchanged. Tested end to end on the package's mock provider: stage 1 = 250 jobs; full run = 1,600 distinct jobs,
conditions C0-C6 with the expected counts; analyze_d2.py and the discrimination check run on the converted file.
Gemma is reported whatever the result, in every field. If GPT-6 also runs, the two models are reported separately;
neither is dropped or preferred after its output is seen.

## Differences from earlier Gemma runs, stated in advance
Same provider, endpoint, model ID and temperature as ISBI. ISBI's runner differed (image after text there too); the
returned model ID is logged on every call. NVIDIA API throughput limited some ISBI arms (Gemma's two-turn arm covered
15 patients), hence the stage-2 cutoff rule above. The D2 renders are public, de-identified NCI Imaging Data Commons
data (CC BY 4.0).

## Unchanged
Cases, renders, jobs, prompts, headers, conditions, thresholds, analysis, and every other model (Nemotron, MedGemma,
GPT-6 under D2a).

## Files (sha256, first 16 hex characters)
gemma4_run/run_frontier.py        6302cb6a790b2cde  (identical to GPT-6 package v3)
gemma4_run/jobs.json              082edbe983584324  (identical to GPT-6 package v3)
gemma4_run/renders (250 jpg)      d8882f6a27e10977  (identical to protocol D2)
code/analyze_d2.py                e199d94e0ed61fa8  (identical to protocol D2)
code/convert_frontier_to_d2.py    6e9b29c3daf57565  (new; format adapter only)
protocol_D2_main.md               a443c84d4e37adc1
protocol_D2a_gpt6_staged_run.md   b4bde45f9db1d9da
Recorded 2026-12-04T23:50:56Z (draft; no Gemma call made)
