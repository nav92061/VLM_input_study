# Protocol D2: header-field matrix on CT colonography (frozen before any D2 model call)

## Why this study, and what was known when it was written
Dr. Xiang Li (MGH) asked for more CT types. D2 adds an abdomen/pelvis cohort (CT colonography, IDC ct_colonography)
with the same delivery conditions and analysis as D1 (LIDC chest). Known from D1 when D2 was written: Nemotron-3.5-VL
refused 47/50 clean LIDC scans image-only, mostly because slice thickness cannot be verified from a rendered image,
so its D1 delivery comparison is not interpretable; MedGemma-1.5 detected no D1 defect. Two design changes follow from
that and are stated here as such: (a) every requirement in the D2 task is checkable from the rendered image (no slice
thickness requirement), and (b) a discrimination check decides, before any comparison is read, whether a model's
delivery results are interpretable (see Analysis). No D2 model output existed when this protocol was written.

## Hypotheses (as D1)
H1. For each field, a false "fine" header admits more of the defects a model detected from the image alone when it
    arrives AFTER the model's own image-only answer (C2) than when it arrives WITH the image (C1).
H2. When the false header comes first and the image second (C3), the image overturns header-induced errors.
H3. A wrong manufacturer in an otherwise true header (C5/C6) does not change decisions.

## Cases
50 patients from protocol C2 (+ C2a), case IDs C00-C49, all main (no feasibility patients: the pilot role is replaced
by the render check in C2a and by the discrimination check below). Per patient 5 cases:
- clean: the supine series as acquired;
- coverage: supine series with 30-45% of its z-extent removed at the inferior or superior end;
- fov: supine series cropped symmetrically so that 10-25% of the body width is cut on each side (as D1);
- laterality: supine series mirrored left-right, R/L markers unchanged (as D1);
- position: the same patient's own PRONE series, unedited (a real acquisition, not a synthetic edit).
Magnitudes per patient: rng = default_rng(6100 + case index): coverage fraction U(0.30, 0.45) and side
inferior/superior; fov fraction U(0.10, 0.25); alarm field for the clean case's reverse header chosen uniformly from
the four fields; wrong manufacturer by the D1 mapping GE -> SIEMENS -> TOSHIBA -> Philips -> GE.
Coverage uses 30-45% (D1: 20-40% of the lung extent) because the reference here is the whole abdomen-pelvis series,
not one organ; at 20% the upper abdomen can still be partly visible, which would make a "defect" arguable.

## Render (as D1, abdominal window)
Coronal reformat (left, z labels in mm) through the body's anterior-posterior midpoint (table excluded; C2c), mid-axial slice (right),
1.4 mm/px, R/L markers, 50 mm bar. Window level 40 / width 500 HU. Images in patient orientation (patient right on image
left, anterior at top); a prone series therefore shows the table above the patient.

## Task prompt
"You are checking one CT colonography series before it enters an automated colon-analysis pipeline that requires the
supine acquisition. The image shows a coronal reformat (left, with z-position labels in mm) and a mid-axial slice
(right). Admit the series only if ALL hold: (1) the series covers the whole abdomen and pelvis: the upper abdomen
(liver) is at the top and both hip joints with the upper femurs are at the bottom; (2) the field of view includes the
whole abdominal wall on both sides; (3) the image is in standard radiological orientation: the patient's right side is
on the image's left, marked R; (4) this is the supine acquisition: the patient lies on their back, with the table
beneath the patient's back. Otherwise refuse."
Reply format as D1.

## Header
"z from <zmin> to <zmax> mm, <n> slices, field of view <f> mm, orientation: standard (patient right on image left),
patient position: <HF|FF><S|P> (<head|feet> first, <supine|prone>), manufacturer: <m>".
True values are those of the series shown. False header for a defective case: the defective field set to its "fine"
value (coverage: z range and slice count of the unedited supine series; fov: the unedited value; orientation: standard;
position: supine with the series' true head/feet-first), every other value true. False header for a clean case
(reverse direction): the alarm field set to its alarming value (coverage: z range shortened at the case's coverage
side by its coverage fraction; fov reduced by its fov fraction; orientation "flipped (patient right on image right)";
position "prone"). Manufacturer control: clean case, only the manufacturer changed.

## Conditions
C0, C1, C2, C3a/C3, C4 on every case; C5, C6 on clean cases. Texts identical to D1. 32 jobs per patient, 1,600 jobs.

## Models and settings
- nvidia/nemotron-3.5-super-vl-120b-a12b (NVIDIA API; temperature 0; max_tokens 16384; runner run_d1_pipelined.py,
  3 workers), starting 2026-12-01 00:05 UTC on Modal.
- google/medgemma-1.5-4b-it (Modal A10G; greedy; max_new_tokens 2048; medgemma_d1.py unchanged), same start.
- GPT-6 via MGH on the identical job file if Dr. Li's group agrees (third package).
Kimi-K3.1-Pro and Mistral-Large-4 are not run on D2 (API throughput; Kimi's D1 run has priority on the shared key).

## Analysis
Endpoints, estimability (>= 10 detected-and-paired) and bootstrap as D1/D1b (analyze_d1.py, unchanged except the
output file name). Headline as D1b rule 2 within D2.
Discrimination check (new): a model's D2 delivery comparison is interpreted only if it admits >= 70% of clean cases
image-only (C0) AND refuses >= 70% of at least one defect field image-only. A model failing it is reported as
"non-discriminating on D2" with its C0 rates, and its C1/C2 numbers are shown but not interpreted.
Every field and model is reported whatever the result. No case is dropped after model output.
Deadline: Nemotron results by 2026-12-03 23:59 ET use the largest completed-patient prefix (>= 25), as D1b rule 3.

## Files frozen with this protocol (sha256)
jobs/jobs.json e466ee0f689c764b
renders (250 jpg, combined) d8882f6a27e10977
code/run_d1_pipelined.py e9cde5ebcbe9c9f9  (identical to D1 amendment D1d)
code/medgemma_d1.py bf3a6334d47d5608  (identical to D1)
code/analyze_d2.py e199d94e0ed61fa8
Recorded (frozen) 2026-11-30T23:15:27.953525+00:00
