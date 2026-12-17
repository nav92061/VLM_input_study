# Amendment C2a (recorded before any D2 model call)

What was seen: the extracted planes and renders of the first drawn patient only (no model output exists).
1. The mid-coronal plane was taken at the scanner's image centre row, which cut the supine body far anterior (bowel
   only) and the prone body through the spine, so the coronal panel differed by position for a reason unrelated to the
   task. Change: the coronal plane is taken through the body's anterior-posterior midpoint on the mid-axial slice.
2. The coverage check counted bowel gas as lung. Change: lung bases are checked on an axial slice at 97.5% of the
   series height (air < -900 HU in the posterior half of the body, >= 2% of each side), and proximal femurs on an axial
   slice at 5% of the series height (bone > 250 HU in both outer thirds of the body).
The extraction restarts from the first drawn patient with the same draw order (output folder data_v2/).
Recorded 2026-11-30T03:33:42.988507+00:00
