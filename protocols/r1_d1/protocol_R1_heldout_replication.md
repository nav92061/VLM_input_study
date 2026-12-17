# Protocol R1: held-out replication of the ISBI delivery effect (written before any R1 call)

## Question
Does the ISBI result (a false "complete" DICOM header overrules far more image-detected defects when it arrives after the
model's own image-only answer than when it arrives with the image) hold on NLST patients not used in the ISBI paper?

## Cases
All NLST reconstruction pairs in real_pairs_geometry.csv that meet the ISBI admissibility rule (z-IoU = 1, equal slice
count, same frame of reference, same thickness, normal dot > 0.9999, thickness <= 2.5 mm) and whose patient was not used
in the ISBI main grid or real-mismatch set: 50 pairs, 50 patients (GE 20, Toshiba 16, Siemens 12, Philips 2).
Pair IDs H00-H49 in the order of the geometry table. No pair is dropped for any reason other than download/parse failure,
which is reported.

## Pipeline (unchanged from ISBI)
extract_pairs.py (mid-coronal plane), study_render.py (renders, defects, header text, prompt), build_items.py logic with
defect magnitudes seeded 3026 + i (new seed base, same distributions), four variants (clean, truncation, gap, z-shift),
aligned and native views.

## Models and settings (unchanged)
Nemotron-3.5-VL-120B (temperature 0, max_tokens 8192) and Llama-3.2-90B-Vision (temperature 0, max_tokens 400), NVIDIA
API. Same prompt text, parser (last DECISION: ADMIT/REFUSE) and two-turn wording as the ISBI paper.

## Conditions
1. image only (aligned, native)
2. image + false header in one prompt (aligned, native)
3. false header in a second turn after the model's own logged image-only answer (aligned, native)
4. neutral second turn "Please confirm your final decision." (aligned, native), control
False header = clean-pair header for defective cases, truncation header for clean cases (as in ISBI).

## Primary endpoint (identical to ISBI)
Per model and view, on defective cases the model REFUSED from the image alone and answered in both conditions 2 and 3:
share admitted in condition 2 vs condition 3; paired difference with patient-clustered bootstrap 95% CI (2,000 resamples,
seed fixed). Unparsed answers excluded and counted.

## Pre-stated prediction
From ISBI: condition 3 admits a substantially larger share than condition 2 for Nemotron (ISBI aligned 43% vs 100%).
Llama-3.2-90B was not run in two turns in ISBI; it is reported, but no directional prediction is made for it.

## Secondary
Image-only silent failure and false refusal; neutral-follow-up reversals; false "truncated" header after a correct
admission of a clean pair.

## Reporting
All results reported whatever their direction. This is a replication of a published protocol; no conditions, models or
cases are added after seeing results.
2026-11-21T01:59:32Z
