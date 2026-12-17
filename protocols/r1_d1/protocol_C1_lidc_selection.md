# Protocol C1: LIDC-IDRI cohort selection and extraction (written before any LIDC download)

Purpose: second chest CT cohort (diagnostic dose, mixed vendors) for the field matrix. No model calls in this step.
Eligible: IDC collection lidc_idri, Modality CT, >= 80 instances; one series per patient (first by SeriesInstanceUID
order within patient, after sorting patients by PatientID). Eligible patients: 1009.
Draw: simple random sample of 60 patients with numpy default_rng(4242); the first 10 drawn are FEASIBILITY patients
(image-only pilot only, never used in any confirmatory analysis), the remaining 50 are MAIN patients.
Per series, saved (DICOMs deleted after extraction): physical mid-coronal plane (HU, int16), mid-axial slice, per-slice
z positions, PixelSpacing, SliceThickness, ImageOrientationPatient, PatientPosition, Manufacturer, ConvolutionKernel,
Rows/Columns. Ground truth for geometric fields is computed from these values only.
Exclusion after download, reported: series that fail to parse, non-axial orientation (|row/col cosines| not axis-aligned
within 0.01), or non-uniform z spacing (max/min spacing ratio > 1.1).
Recorded 2026-11-22T03:40:18.142681Z
