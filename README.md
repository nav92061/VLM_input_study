# VLM input study: when does a late DICOM header overrule a VLM's CT input check?

Data, code, protocols and model outputs for the preprint *Detect first, then test delivery: when does a late DICOM
header overrule a VLM's CT input check?* (Avelar, Wu and Li, 2026).

A vision-language model (VLM) sees a rendered CT image and decides whether to ADMIT or REFUSE it for a downstream
pipeline. A false DICOM header summary arrives either with the image or after the model's own image-only answer. We
test whether delivery order changes the decision on held-out NLST patients (R1), LIDC-IDRI chest CT (D1) and CT
colonography (D2).

## Layout

| Folder | Contents |
|---|---|
| `protocols/r1_d1/` | Time-stamped protocols and amendments for R1 (NLST replication) and D1 (LIDC-IDRI) |
| `protocols/d2/` | Time-stamped protocols, amendments and notes for D2 (CT colonography), including the late runs (D2a GPT-5.6, D2b Kimi/Mistral) |
| `code/nlst_r1/` | R1: pair extraction, rendering, runner, analysis |
| `code/lidc_d1/` | D1: extraction, rendering, runners (API and MedGemma), analysis |
| `code/ctc_d2/` | D2: extraction, rendering, job building, analysis, discrimination check |
| `code/runner/` | API runner used for the late runs, the one-command GPT wrapper (`run_gpt6.py`), and the Modal environments |
| `code/verify_numbers.py` | Recomputes the preprint's counts, rates and paired differences from `outputs/` (CIs with its own seed) |
| `data/` | Cohort lists, eligibility, replacements and extracted planes (`.npz` in the `.tar.gz` files) |
| `jobs/` | The exact job files sent to the models; `jobs/d2_ctc/renders/` holds the 250 D2 images |
| `outputs/` | Every model answer (`raw/`), and the frozen analysis outputs for R1, D1 and D2 |

## Reproducing the numbers

```bash
python3 code/verify_numbers.py
```

Needs Python 3 only (standard library). The output should match `outputs/verify_numbers_output.txt`. The
bootstrap here uses its own seed, so a confidence interval can differ by up to a few points from the frozen
analysis files in `outputs/`. The paper reports the frozen values.

## Notes

- Each line in a `results_*.jsonl` file is one model call: job, condition, model, settings, raw reply, parsed
  decision (ADMIT, REFUSE, UNPARSED) and latency. Calls that failed (HTTP errors, timeouts) are kept.
- `outputs/d2_ctc/late_run_d2b/` holds the later Kimi-K3.1-Pro and Mistral-Large-4 run, final at the cutoff
  (2026-12-15 23:59 ET). Kimi's stage 2 ran its primary-endpoint calls first (amendment D2b-late-2; job lists
  `jobs_kimi_priority_r*.json`, worker `code/runner/d2b_worker_priority.sh`). Its analysis is in `analysis/`
  (`code/ctc_d2/analyze_d2b_partial.py`). Mistral stopped at 76/250 image-only answers when NVIDIA retired the
  model. `original_run_2026-12-06/` is the first attempt, which produced no answers. NVIDIA account identifiers in
  error messages are redacted.
- `verify_numbers.py` uses its own bootstrap seed, so its CIs can differ slightly from the frozen analyses (for
  example Kimi coverage [58.1, 87.1] here vs [58.1, 90.3] in analyze_d2b_partial.py, or GPT-5.6 FOV [-51.9, -7.4] vs
  [-48.1, -7.4]); every count matches.
- `outputs/d2_ctc/late_run_d2a_gpt56/` holds GPT-5.6 Sol (`gpt-5.6-sol-2026-07-09`), run at MGH on Azure OpenAI in
  place of the pre-specified GPT-6, in two stages (amendment D2a; notes `protocols/d2/note_D2a_*`). `stage1/` and
  `stage2/` are the files returned by MGH; `stage2/run_azure.py` is the wrapper used there: it loads the unchanged
  `code/runner/run_frontier.py` and only switches the endpoint and authentication to Azure (it is kept as a record and
  needs MGH's configuration to run). `analysis/` holds the converted results and the outputs of
  `code/ctc_d2/stage1_check_d2.py` and `analyze_d2b_partial.py`. Local folder paths in
  `run_azure.py` and the two logs were replaced with placeholders or removed on 2026-12-18; nothing else was changed.
- `outputs/d2_ctc/late_run_d2c_gpt63/` holds GPT-6.3 (`gpt-6.3-astra-2026-12-11`), stage 1 only (amendment D2c). It failed
  the discrimination check (clean admitted 26/50), so stage 2 was not run. See
  `protocols/d2/note_D2c_gpt63_stage1_outcome_2026-12-18.md`, which also reports that in 22 of the 50 clean D2 scans the
  body touches the edge of the image.
- **Correction (2026-12-17):** in the API runs of D2 (Kimi, Mistral, GPT-5.6; jobs converted by
  `code/ctc_d2/build_gpt6_package_v3.py`), the header-only job (`A9_false_header_only` / C3a) was sent with the image,
  so their C3a and C3 (header-first) results do not test header-first delivery. Nemotron and MedGemma (D1, D2) are not
  affected, and no other condition is. See `protocols/d2/note_correction_header_first_C3_2026-12-17.md`.
- Superseded protocol drafts are kept in `protocols/d2/superseded/`.

## Data sources and licences

All images are de-identified public CT from the NCI Imaging Data Commons:

- NLST, CC BY 4.0, doi:10.7937/TCIA.HMQ8-J677
- LIDC-IDRI, CC BY 3.0, doi:10.7937/K9/TCIA.2015.LO9QL9SX
- CT colonography (ACRIN 6664), CC BY 3.0, doi:10.7937/K9/TCIA.2015.NWTESAY1

The renders and planes here are derived from these collections, and the same licences apply to them.

## Citation

[[preprint citation and arXiv link, once posted]]
