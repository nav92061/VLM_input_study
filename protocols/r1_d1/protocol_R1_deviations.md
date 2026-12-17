# Protocol R1: deviations (recorded before the full run)

1. Llama-3.2-90B-Vision returned HTTP 410 "Gone" on all 8 smoke-test calls (model retired from the NVIDIA API on or
   before 2026-11-21). It is dropped. No replacement model is added. The replication runs on Nemotron-3.5-VL-120B only,
   which is the model with the pre-stated directional prediction.
2. Smoke-test calls (pair H00, clean and truncation variants) are kept in r1_results.jsonl and counted as part of the run;
   they used the identical code path.
2026-11-21T02:38:56Z
