# Amendment B1c: full lung coverage eligibility (recorded before any main-set model call)

Finding (geometry only, no model output): in 18 of 60 originally drawn LIDC series, lung tissue reaches the first or last
10 mm of the series, so the unaltered series fails requirement (1) ("covers both lungs completely") and its true label
would be REFUSE without any edit.
Rule: a series is eligible only if, in its mid-coronal plane, the fraction of in-body pixels below -500 HU is < 0.05 in
every slice within 10 mm of both ends (in addition to parse/axial/uniform checks and spacing <= 3.0 mm).
Ineligible main-set patients: L10, L12, L14, L16, L18, L22, L23, L26, L33, L37, L39, L40, L42, L44, L45, L47, L53, L54, L55.
They (19 in total: 18 coverage failures + L23, which failed to parse) are replaced, in order, by eligible series from lidc_replacements.csv (X00, X01, ...), per amendment B1b.
All 10 feasibility patients are eligible. Exclusions are reported with reasons.
Recorded 2026-11-26T16:57:39.530660+00:00
