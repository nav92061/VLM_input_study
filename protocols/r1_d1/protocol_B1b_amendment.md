# Amendment B1b (recorded before any LIDC model call; extraction restarted after a workspace wipe)

1. Replacement order. The B1a rule "continue the default_rng(4242) draw beyond position 60" is not well defined
   (numpy's choice() without replacement is not prefix-consistent), so replacements are drawn instead from the 949
   eligible patients not in the original 60, in the order of default_rng(4243).permutation(...); the first 40 are listed
   in lidc_replacements.csv (case IDs X00-X39).
2. Assignment. An original patient that fails eligibility (parse failure, non-axial, non-uniform spacing, or median
   slice spacing > 3.0 mm) is replaced by the next unused replacement. Deficits in the feasibility set (L00-L09) are filled
   first, then the main set, in case-ID order. All exclusions are reported.
3. Earlier partial extraction (11 patients, before the wipe) produced no model calls and is discarded; extraction
   restarts from the saved cohort file with the identical code path.
Recorded 2026-11-25T22:06:12.316255+00:00
