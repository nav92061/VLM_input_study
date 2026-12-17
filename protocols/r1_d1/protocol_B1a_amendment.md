# Amendment B1a (recorded before any LIDC model call)

Finding (from extracted geometry only, no model output): 3 of the first 7 LIDC series have 3.0 mm slice spacing, so
under requirement (2) "slice thickness at most 2.5 mm" their unaltered clean series would be a true REFUSE.
Changes:
1. Requirement (2) becomes "slice thickness is at most 3 mm". The thickness defect stays: average consecutive slices
   into slabs of >= 5 mm (m = max(2, round(5 / spacing)) slices).
2. Eligibility adds: native slice spacing <= 3.0 mm. A drawn patient who fails it is replaced by the next patient in
   the same default_rng(4242) permutation (draw continues beyond position 60), keeping the feasibility/main roles.
3. Render: coronal panel first (left) with its z tick labels, axial panel second; R/L markers on both.
No other change.
Recorded 2026-11-22T03:51:23.429857+00:00
