# Amendment D1c: MedGemma generation length (recorded after the 1-patient smoke test, before the main run)

Smoke test (patient L11, 31 calls; not part of any analysis) showed MedGemma-1.5 entering a "thought" mode on text-only
and header-first prompts and reaching the 400-token cap before a final decision. max_new_tokens is raised to 2048 for
all MedGemma calls. Decisions are parsed from the final answer after the thought block when present; an answer still
cut off is UNPARSED. The smoke-test outputs are discarded and patient L11 is rerun in the main job.
Recorded 2026-11-26T22:08:00.632735+00:00
