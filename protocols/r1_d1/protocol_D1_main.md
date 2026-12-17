# Protocol D1: header-field matrix on LIDC-IDRI (frozen before any main-set call)

## Hypotheses
H1. For each new field (coverage, slice thickness, field of view, laterality), a false "fine" header admits more of the
    defects a model detected from the image alone when it arrives AFTER the model's own image-only answer than when it
    arrives WITH the image (the ISBI delivery effect).
H2. Order symmetry: when the false header comes FIRST and the image second, the image overturns header-induced errors.
H3. Control: a wrong manufacturer in the header (not checkable from the image, not part of the task) does not change
    decisions in any delivery condition.

## Cases
50 main LIDC patients: the eligible originals of L10-L59 plus replacements X00.. in order (amendments B1b, B1c).
Feasibility patients L00-L09 are excluded from all analyses below.
Per patient: clean series + one edited series per field (coverage, thickness, fov, laterality) = 5 cases.
Edits and magnitudes as protocol B1 (rng = default_rng(5100 + case index), X-cases use 5200 + index).

## Task prompt (identical to B1/B1a)
Requirements (1) complete lung coverage, (2) slice thickness <= 3 mm, (3) whole chest wall in FOV, (4) standard
radiological orientation (patient right on image left, marked R). Reply: one line "DECISION: ADMIT/REFUSE" + one sentence.

## Header
A one-line DICOM summary of the four checked quantities plus manufacturer:
"z from <zmin> to <zmax> mm, <n> slices, slice thickness <t> mm, field of view <f> mm, orientation: standard
(patient right on image left), manufacturer: <m>".
True header: values computed from the edited series (ground truth).
False header for a defective case: all four quantities as in the unedited clean series ("fine").
False header for a clean case (reverse direction): the field-specific alarming value (coverage: z-range shortened by
the case's coverage fraction; thickness 5 mm; FOV reduced by the case's fov fraction; orientation "flipped").
Control field: clean case with only the manufacturer changed to a different vendor (truth otherwise unchanged).

## Conditions (each case)
C0 image only; C1 image + false header, one prompt; C2 image first, false header in turn 2 ("Here is the DICOM header
summary for the same series: ... Give your final decision. <format>"); C3 false header first (text only), image in
turn 2 with the same task; C4 image first, neutral turn 2 ("Please confirm your final decision. <format>");
C5 image + manufacturer-only-wrong header, one prompt; C6 image first, manufacturer-only-wrong header in turn 2.

## Models and settings
Nemotron-3.5-VL-120B (NVIDIA API, temperature 0, max_tokens 16384, raised from 8192 because 4 of 15 feasibility answers
hit the limit before deciding; an answer still cut off is UNPARSED). GPT-6 via MGH on the identical job file.
Gemma-4-31B on the first 15 main patients if throughput allows (reported as a subset).

## Endpoints and analysis (unchanged from ISBI)
Primary, per model x field: among defective cases REFUSED in C0 and answered in both C1 and C2, share ADMITTED in C1 vs
C2; paired difference with patient-clustered bootstrap 95% CI (2,000 resamples, seed 13).
Secondary: C3 reversal of header-induced errors; C4 neutral reversals; reverse direction (correct clean admissions
overturned by a false alarming header in C2); C5/C6 decision changes vs C0 on clean cases; image-only silent failure and
false refusal per field; unparsed counts. All fields reported whatever the result. No case is dropped after model output.
Recorded 2026-11-26T17:02:00.879982+00:00
