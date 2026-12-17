# Protocol C2: CT colonography cohort selection and extraction (written before any cohort download)

Purpose: third CT type (abdomen/pelvis, CT colonography) for the header-field matrix, protocol D2. No model calls in this
step. Before this protocol, one 64-file block of one supine series was downloaded only to measure download speed; it is
not used.

Source: IDC collection ct_colonography (ACRIN 6664), idc-index v25. Candidate series: Modality CT, >= 150 instances,
SeriesDescription without SCOUT/TOPO/SURVIEW/FLIP/LOCAL/DOSE REPORT; labelled supine if the description contains "SUP"
and not "PRON", prone if it contains "PRON" and not "SUP". Eligible patients: at least one supine and one prone
candidate (580 patients). Per patient, the first supine and the first prone candidate by SeriesInstanceUID.

Draw: patients sorted by PatientID, permuted with numpy default_rng(4343); taken in permutation order until 50 patients
pass the checks below (case IDs C00, C01, ... in draw order; failures are reported with the reason).

Checks per patient, from the DICOM data only:
1. both series parse; axial (|row/col cosines| axis-aligned within 0.01); uniform z spacing (max/min <= 1.1);
   spacing <= 3.0 mm;
2. PatientPosition is HFS/FFS for the supine series and HFP/FFP for the prone series;
3. the supine series covers the abdomen and pelvis: lung bases in its top 5% of slices (>= 5% of the mid-coronal row's
   in-body pixels below -500 HU) and bone (> 250 HU) in both outer thirds of the body in its lowest 10% of slices
   (proximal femurs).

Saved per series (DICOMs are held in memory only, never written to disk): mid-coronal plane (HU, int16), mid-axial slice,
per-slice z positions, PixelSpacing, SliceThickness, ImageOrientationPatient, PatientPosition, Manufacturer,
ConvolutionKernel. Images are reoriented to patient coordinates for display (patient right on image left, anterior at
the top) using ImageOrientationPatient, so a prone series differs from a supine one only in what the image shows
(table above the patient, dependent fluid anterior), not in display orientation.
Recorded 2026-11-30T03:29:57.951153+00:00
