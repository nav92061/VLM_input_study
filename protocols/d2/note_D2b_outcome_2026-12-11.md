# Note D2b outcome (written 2026-12-11, after the 2026-12-08 23:59 ET cutoff)

Outcome under the frozen D2b rule: **Kimi-K3.1-Pro and Mistral-Large-4: stage 1 incomplete (0 of 250 image-only
jobs answered each). Not analysed; reported as "not run" alongside GPT-6.**

Facts from the raw files (d2b_nvidia_run/):
- results_nvidia_moonshotai_kimi-k3.1-pro.jsonl (sha256 54842ad9e9cd9328...): 500 records, all decision GAVE_UP;
  499 at http -1 (client-side exception before any HTTP reply, ~0.1-0.2 s), 1 at http 502. Zero ADMIT/REFUSE/UNPARSED.
- results_nvidia_mistralai_mistral-large-4-1t-a52b.jsonl (sha256 e22bf20c01ab380b...): same pattern, 499 at -1, 1 at 502.
- Run started 2026-12-06 18:36 UTC; logs end with CUTOFF_REACHED (Kimi 2026-12-10T12:20Z, Mistral 12:56Z; the loop
  checks the cutoff only between passes). No model output was produced at any time, so nothing after the cutoff is used.
- Likely cause (not confirmed): the API key value pasted into the runner was malformed, so the Authorization header
  could not be sent. A wrong-but-well-formed key would have returned HTTP 401/403. The one-call key check was never run.
- Runner-script defect found afterwards: in run_stage1.sh, `grep -c ... || echo 0` prints "0" twice when there are no
  matches, so the "no progress twice" stop never fired and the loop retried until the cutoff. Affects only stopping,
  not any recorded answer.
- Cost: $0 (no tokens processed).
