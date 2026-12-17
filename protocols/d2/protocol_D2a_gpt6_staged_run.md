# Amendment D2a: staged GPT-6 run on D2 (cost)

Written before any GPT-6 output on D2 exists (package v3 not yet sent). Parent: protocol_D2_main.md.
Change: GPT-6 (MGH) may run D2 in two stages to limit cost.
- Stage 1: `run_frontier.py --tier 1 --conditions image_only` (250 image-only calls).
- The D2 discrimination check (clean image-only admission >= 70% AND >= 70% image-only refusal in at least one defect
  field) is applied to stage 1 exactly as for the other models.
- Stage 2 (remaining 1,350 calls, resumed by the same command without --conditions) is requested only if GPT-6 passes.
  If it fails, GPT-6 is reported as "non-discriminating on D2" with its image-only rates, and the delivery conditions
  are reported as "not run (staged, failed discrimination check)", not as missing.
Unchanged: jobs, prompts, analysis (analyze_d2.py), thresholds, and every other model. Tested offline with the
package's mock provider: stage 1 = 250 jobs; full run afterwards = 1,600 distinct jobs, no duplicates.
Recorded 2026-12-01T23:43:11.385461+00:00
