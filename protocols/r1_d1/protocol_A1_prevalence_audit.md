# Protocol A1: prevalence of header-image inconsistencies in public CT (written before the audit query)

Question: how often do DICOM headers in public CT archives disagree with what the image data or companion series show?
Data: IDC (NCI Imaging Data Commons) series-level index, Modality = CT. No model calls.
Checks, all computed from metadata the archive already holds:
1. BodyPartExamined missing or not an anatomical region (blank, or a value that names no body region).
2. BodyPartExamined disagrees with the series or study description (e.g. "CHEST" with a description naming only abdomen
   or pelvis, and the reverse), using fixed keyword lists written here: chest = CHEST, THORAX, LUNG; abdomen/pelvis =
   ABD, ABDOMEN, PELVIS, LIVER, KIDNEY, COLON.
3. Within NLST: among same-study reconstruction pairs that share frame of reference and acquisition time (the 262 pairs
   in real_pairs_geometry.csv), the share whose z-coverage differs (z-IoU < 0.95), whose slice thickness differs, and
   whose kernel differs; these are cases a coverage/thickness check would have to catch.
Outcome: counts and percentages per collection, reported in full. Nothing in this audit is used to choose models,
prompts or cases for any later model run except as a source of real-conflict candidates, listed separately.
2026-11-21T02:03:30Z
