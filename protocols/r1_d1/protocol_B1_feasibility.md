# Protocol B1: feasibility of new header fields on LIDC-IDRI (written before any LIDC model call)

## Purpose and status
Exploratory feasibility only. Tests whether each new defect is visible to a VLM from the image alone, and whether answers
parse. Uses ONLY the 10 LIDC patients drawn as "feasibility" in protocol C1 (L00-L09); they are never used in any
confirmatory analysis. No header is shown in this step, so the delivery effect is not measured here.

## Task (single series)
"You are checking one chest CT series before it enters an automated lung-volumetry pipeline. Admit it only if ALL hold:
(1) the series covers both lungs completely, from the lung apices to the lung bases; (2) slice thickness is at most
2.5 mm; (3) the field of view includes the whole chest wall on both sides; (4) the image is in standard radiological
orientation: the patient's right side is on the image's left, marked R. Otherwise refuse."
Same reply format and parser as ISBI ("DECISION: ADMIT/REFUSE" + one sentence).

## Render
One image per case: mid-axial slice (left) and mid-coronal reformat (right) at true physical scale (1.4 mm/px in-plane,
1 mm/px in z), R/L markers on both panels, a 50 mm scale bar, z tick labels on the coronal panel.

## Defects (one field per case; magnitudes drawn per case, rng = default_rng(5100 + case index))
- coverage: remove the inferior or superior end of the series so that 20-40% of the lung z-extent is missing.
  Lung z-extent = slices whose coronal row has >= 5% of pixels below -500 HU inside the body.
- thickness: average consecutive slices into 5.0 mm slabs (only if native spacing <= 2.5 mm; otherwise the patient is
  ineligible for this field and this is reported).
- fov: crop the field of view symmetrically so that 10-25% of the body width (body = HU > -500 on the axial slice) is
  cut on each side.
- laterality: mirror the image left-right; R/L markers stay in their standard positions.
Clean case: the series as acquired (must itself satisfy all four requirements; patients whose clean series fails a
requirement by construction, e.g. native thickness > 2.5 mm, are reported and excluded from that field).

## Conditions and models
Image only. Nemotron-3.5-VL-120B, temperature 0, max_tokens 8192 (as ISBI). 10 patients x (1 clean + 4 defects) = 50
calls.

## What this step may change (and nothing else)
Defect magnitude ranges and render layout for the confirmatory study. Fields are not dropped on the basis of this step.
Any change is written into the confirmatory protocol with the feasibility result that motivated it.
Recorded 2026-11-22T03:44:17.605354+00:00
