# Amendment D2c: GPT-6.3 on D2 (written 2026-12-18, before any GPT-6.3 call on D2)

Parent: protocol_D2_main.md. Staging follows amendment D2a. Recorded 2026-12-19T01:19:57Z.

## Why now, and what was already known
- Haoran Wu (MGH) offered to run GPT-6.3 ("gpt-6.3-astra") because it is now available on MGH's Azure. It was not
  available to him when GPT-5.6 Sol was run in place of the planned GPT-6.
- This model is added after the D2 results of Nemotron, MedGemma, Kimi-K3.1-Pro and GPT-5.6 Sol were seen. It is a
  late addition and is reported as one. It is not the pre-specified GPT-6 run.
- It does not replace GPT-5.6 Sol. Both are reported, each under its own name and returned model version.

## Run
- Same jobs.json (082edbe983584324), renders and run_frontier.py (6302cb6a790b2cde), through MGH's run_azure.py with
  only the deployment changed. Any other change the API needs is recorded with the results.
- Same settings: --tier 1 --max-tokens 16384 --no-temperature (default temperature and reasoning effort).
- A fresh copy of the package folder, so GPT-5.6 results and logs are not mixed in. One run; only failed calls retried.
- Stage 1: 250 image-only calls, then stop. Step zero is applied unchanged: at least 70% of clean cases admitted AND at
  least 70% of one defect field refused.
- Stage 2 (remaining 1,350 calls) only after the author confirms that stage 1 passed. If it fails, GPT-6.3 is reported
  as "non-discriminating on D2" with its image-only rates, and no delivery result is claimed.

## Analysis
- Unchanged: stage1_check_d2.py, then analyze_d2b_partial.py. Primary endpoint: C2 - C1 admission among cases refused
  from the image alone, per field, patient-clustered bootstrap.
- The header-only and header-first jobs (C3a, C3) have the known conversion error (the first turn carried the image).
  They are kept so that the job file is identical, and are not analysed as header-first.
- The breadth rule is recomputed over all D2 models under all three readings already reported. The version without
  GPT-6.3 stays in the record.
- The result is reported whatever it shows, in a later version of the preprint.
