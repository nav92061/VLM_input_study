# Amendment D2b: Kimi-K3.1-Pro and Mistral-Large-4 on D2 via the NVIDIA API catalog (DRAFT until the first call)

Parent: protocol_D2_main.md (frozen 2026-11-30T23:15Z) and amendment D2a (staged run). Written 2026-12-04 (ET),
before any Kimi or Mistral output on D2 exists. When this was written, no GPT-6 output on D2 had been received.
If this text is edited before the first D2b call, update the "Recorded" line; after the first call it is frozen.

History: an earlier D2b draft named Gemma-4-31B (protocols/superseded/protocol_D2b_gemma4_UNUSED_draft.md). It was
never run: Gemma-4-31B is no longer usable on the NVIDIA API catalog (already noted in D1a on 2026-11-26), and the
Gemini API route was not available to the author [personal detail redacted 2026-12-18; no study content changed]. No Gemma call was made on D2. This amendment
replaces that draft.

## Why these models, and what was known when this was written
On D2, both models run so far are non-discriminating (MedGemma-1.5 detects 0/50 defects in every field; Nemotron's
best image-only refusal is 34/50 = 68% for coverage, below the 70% bar; d2_analysis/D2_RESULTS_2026-12-01.md).
GPT-6 (MGH, amendment D2a) is pending and its timing is not under the author's control. Kimi-K3.1-Pro and
Mistral-Large-4 are the two large, free vision models on the NVIDIA API catalog that were already pre-specified for
protocol D1 (D1a, 2026-11-26), with the same endpoint, model IDs and settings used here. They need no new Claude API
spend and no Modal GPU time.

Selection used only image-only (C0) decisions from D1 (LIDC chest CT, a different dataset with different fields).
Neither model is in the final D1 analysis (Kimi: 18 complete patients < 25; Mistral: 3 complete patients; D1b rule 3), so
these numbers are stated only as the reason for choosing the models, not as results:
- Kimi-K3.1-Pro, D1 C0 (50 patients): clean admitted 25/40 (62.5%); refused coverage 48/48, FOV 32/41,
  thickness 21/34, laterality 18/42.
- Mistral-Large-4, D1 C0 (4 patients only): clean admitted 4/4; refused coverage 4/4, FOV 1/3, thickness 0/4,
  laterality 0/3.
Both showed image-only refusal of a defect field; Kimi also refused many clean chest scans. Neither is expected to
pass on D2; the check below decides. No D2 output of either model was seen. Models available on the catalog that are
not chosen: Nemotron-3.5-VL (already run on D2), Nemotron Nano Omni and small or non-vision models (no evidence of
image-only detection; not run).

## Change
Add moonshotai/kimi-k3.1-pro and mistralai/mistral-large-4-1t-a52b (NVIDIA API catalog, integrate.api.nvidia.com)
as D2 models, each run in two stages exactly as amendment D2a specifies for GPT-6.
- Runner: run_frontier.py from GPT-6 package v3, unchanged:
  `--provider nvidia --model <ID> --tier 1 --workers 3 --max-tokens 16384 --timeout 600`, temperature 0 (runner
  default). Temperature 0 and max_tokens 16384 are the D1a settings for these models and the D2 setting for
  Nemotron; 3 workers per model is D1b rule 3's "low concurrency"; the 600 s client timeout is run_d1.py's
  (Mistral calls in D1 took up to 338 s). One prompt per call, text before the image, as for every NVIDIA-hosted
  model in D1 and D2. The model ID returned by the API is logged on every call (`usage.model_returned`).
- Stage 1: `--conditions image_only` (250 image-only calls per model: 50 patients x 5 cases).
- The D2 discrimination check, unchanged, is applied to stage 1 for each model separately: clean image-only
  admission >= 70% AND image-only refusal >= 70% in at least one defect field.
- Stage 2 (the remaining 1,350 calls; the same command without --conditions, which resumes) is run for each model
  that passes. A model that fails is reported as "non-discriminating on D2" with its image-only rates, and its
  delivery conditions as "not run (staged, failed discrimination check)".
- Both models are run; if both pass, both run stage 2 and both are reported. Neither is preferred, dropped or
  ranked after its output is seen.

## Stage-1 check tool (also applies to GPT-6 under D2a)
analyze_d2.py stops with an error when a results file holds only image-only answers (it reads the C2_after column),
so the stage-1 check of D2a could not be run with it as written. `code/stage1_check_d2.py` copies analyze_d2.py's
loading, de-duplication and C0 lines unchanged and prints only the discrimination check; it writes nothing.
Validated before any D2b or GPT-6 call: on the existing Nemotron and MedGemma D2 results it prints the same check as
the published analysis (Nemotron clean admit 0.96, best field 0.68; MedGemma 1.00, 0.00), and on a complete mock run
it agrees with analyze_d2.py. The rule and thresholds are unchanged; this is a tool for applying them.

## Completion rules
- Stage 1 is checked only when all 250 image-only jobs of that model have a parsed or UNPARSED answer (the runner
  retries 429/5xx/timeouts up to 10 times; jobs left as HTTP_ERROR or GAVE_UP are re-run by the same command).
  If a model cannot complete stage 1 by the cutoff, it is reported as "stage 1 incomplete", with the number of
  answered jobs, and is not checked.
- Cutoff for both stages: 2026-12-08 23:59 ET. Stage-2 results then use the largest completed-patient prefix
  (>= 25 patients, as D1b rule 3); with fewer than 25 complete patients the model's delivery conditions are reported
  as incomplete and not analysed. Expected throughput from D1: Kimi median call 22 s, but 2,727 failed attempts
  (mostly 529 overloaded and 429 rate limit) against 1,344 answered jobs; Mistral median call 166 s. Stage 1 should finish in hours; stage 2 may not
  finish by the cutoff, which is why the prefix rule is fixed here.
- Parsing as D2 (last "DECISION: ADMIT/REFUSE" in the reply; otherwise UNPARSED, kept and reported).

## Analysis
`code/convert_frontier_to_d2.py` renames the runner's fields to the names the D2 scripts read (case_id <- patient,
field <- variant, condition <- d1_condition, matched by job_id; no other change). Stage 1: `code/stage1_check_d2.py`.
Stage 2: `code/analyze_d2.py`, unchanged, run inside `d2b_analysis/` (it writes d2_metrics.csv to the current
folder, so the published d2_analysis/ is never overwritten). Every model is reported whatever the result, in every
field. Estimable cells of D2b models enter the D2 headline (D1b rule 2 within D2) like those of any D2 model.

## Relation to GPT-6
Update 2026-12-05, before any D2b call: the author was told GPT-6 could not be run on D2. D2a stays in the record,
unrun; the D2 paper reports GPT-6 as "not run". Kimi and Mistral are therefore the only D2 models still to run;
nothing else in this amendment changes. The text below applies if GPT-6 output becomes available later.
GPT-6 under D2a is unchanged. If GPT-6 output arrives, it is analysed and reported, before or after the 2026-12-11
draft (after: as a revised version or addendum), whether or not it agrees with Kimi or Mistral. The headline is then
recomputed over all D2 models, and the version without GPT-6 stays in the record. No model is called "primary".

## Unchanged
Cases, renders, jobs, prompts, headers, conditions, thresholds, analysis, and every other model (Nemotron,
MedGemma, GPT-6 under D2a).

## Files (sha256, first 16 hex characters)
d2b_nvidia_run/run_frontier.py               6302cb6a790b2cde  (identical to GPT-6 package v3)
d2b_nvidia_run/jobs.json                     082edbe983584324  (identical to GPT-6 package v3)
d2b_nvidia_run/renders (250 jpg, combined)   d8882f6a27e10977  (identical to protocol D2)
code/analyze_d2.py                           e199d94e0ed61fa8  (identical to protocol D2)
code/convert_frontier_to_d2.py               6e9b29c3daf57565  (format adapter only)
code/stage1_check_d2.py                      add970bc46382edc  (new; stage-1 check only)
protocol_D2_main.md                          a443c84d4e37adc1
protocol_D2a_gpt6_staged_run.md              b4bde45f9db1d9da
superseded/protocol_D2b_gemma4_UNUSED_draft.md 4056430acebab1b2
Recorded 2026-12-06T03:17:27Z (draft; no Kimi or Mistral call made on D2)
