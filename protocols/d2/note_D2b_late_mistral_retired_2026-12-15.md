# Note: Mistral-Large-4 retired from the NVIDIA API during the D2b-late run (written 2026-12-15 ~05:00 ET)

From 2026-12-15T09:06Z, every Mistral call returned HTTP 410: "The model 'mistralai/mistral-large-4-1t-a52b' has
reached its end of life on 2026-12-15T09:00:00Z and is no longer available."
- 685 calls returned 410 between 09:06Z and 09:16Z.
- The worker logged STOPPED_NO_PROGRESS STAGE1 at 09:16:58Z, then END.
- The last answer was at 07:42:32Z.

Final state: stage 1 incomplete, **76 of 250** image-only jobs answered. Under protocol D2b's completion rule, the
check is applied only to a complete stage 1, so Mistral is reported as "stage 1 incomplete (76/250); not checked;
model retired by the provider before the cutoff". It cannot be resumed on this endpoint. Its 76 answers were not
analysed, and stay in results_nvidia_mistralai_mistral-large-4-1t-a52b.jsonl. Nothing else changes.

Kimi at the same time: the position round (r1, amendment D2b-late-2) logged STAGE2_PRIORITY_r1_COMPLETE at
09:49:22Z, and the worker moved on to r2 (coverage). No delivery result was computed.
