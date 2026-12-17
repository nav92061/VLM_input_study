# Amendment C2c (recorded before any D2 model call)

What was seen: contact sheets of all 50 clean and 50 prone renders (no model output exists).
The body extent used in C2a to place the coronal plane counted the scanner table as body. The table lies behind a
supine patient and in front of a prone one (after reorientation), so the plane fell near the spine for supine series
and in the anterior bowel for prone series: an artefact of processing that would have let the coronal panel signal
patient position. Change: the coronal panel uses, of the seven stored planes, the one nearest the midpoint of the body
defined as the largest connected region > -300 HU on the mid-axial slice (table excluded). Distance between the chosen
plane and that midpoint: median 3.2 mm, maximum 10.3 mm over the 100 series. Renders and job file were rebuilt; the
superseded renders are kept in jobs_superseded_table_plane/. No other change.
Recorded 2026-11-30T23:15:27.686535+00:00
