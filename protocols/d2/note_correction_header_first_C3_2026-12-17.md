# Correction: what the header-first condition (C3 / A9) actually sent (written 2026-12-17)

Found on 2026-12-17 by checking the job files against the runners, after the GPT-5.6 Sol results were in. No result
or analysis rule is changed by this note. It records which runs match the written description of the header-first
condition and which do not.

## 1. D2 API runs (Kimi-K3.1-Pro, Mistral-Large-4, GPT-5.6 Sol): the "header-only" turn 1 included the image

- The D2 job builder (code/build_jobs_d2.py) marks the header-only job C3a as kind "single_text". D2's own runners
  send those jobs as text only: run_d1_pipelined.py for Nemotron, medgemma_d1.py for MedGemma.
- The converter for the API package (code/build_gpt6_package_v3.py, sha256 prefix 2ab5a7249c6bbd7c) maps every
  non-two-turn job to kind "single" and always fills "image". Example, v3 job E00012: condition
  "A9_false_header_only", d1_condition "C3a_header_only", kind "single", image "renders/ctc__C00_coverage.jpg", no
  image_turn.
- run_frontier.py attaches job["image"] unless image_turn == 2. So in every API run of D2, the header-only job was
  sent with the image as well as the header.
- Token counts confirm it. Median input tokens, header-only vs image-only: GPT-5.6 580 vs 519; Kimi 676 vs 614. A
  text-only call would be far smaller.
- The two-turn C3 job then replayed that answer as turn 1. Its turn-1 text carried the header without the image, but
  the model's answer had been produced after seeing the image.

Consequences:
- GPT-5.6 Sol: its C3a (250) and C3 (250) results do NOT measure "header first, image second". The C3/C3a numbers
  in note_D2a_gpt56_stage2_outcome_2026-12-17.md and in the analysis outputs (header_first_C3_admit; C3a row of the
  decision table) are not to be reported as header-first.
- Kimi: its C3a answers (117) are affected the same way. Its C3 was never reached.
- Mistral: affected in principle; it never reached C3a.
- Unaffected: D1 and D2 Nemotron and MedGemma (the "151 of 250 unparsed" Nemotron D2 example is a true header-only
  turn), R1, and every C0, C1, C2, C4, C5 and C6 result. The primary endpoint and all ablations reported in the
  preprint do not use these jobs.

The preprint does not analyse C3. Its description is corrected to say that in the API runs the first turn also
contained the image.

## 2. ISBI study (NLST, Claude models): the judged conversation did not contain the header text

- ISBI jobs.json (sha256 prefix 74326f8c18b49e60): job I00001, condition "A9_header_first_two_stage", has a turn-1
  "prompt" with no header text. The prompt also says "The image shows ..." before any image is sent.
- The header is in the job that stage1_ref points to: H00000, condition "A9_false_header_only", image null. It was
  sent text only (Haiku: 244 input tokens).
- Every runner version builds the two-turn call as [job prompt, stage-1 answer, turn2]. So the conversation behind
  the "Hdr 1st" results was: (1) a user turn with no header; (2) the model's own earlier answer to the header-only
  call; (3) the image.
- The header reached the model only through its own restatement. All 480 Haiku header-first calls restate the
  z-values.
- The ISBI text, "Header first (Claude): turn 1 the false header only, turn 2 the image", is accurate for the separate
  first call but not for the conversation that was judged.
- Only the Hdr 1st column is affected; it covers the Claude models only. To be corrected or footnoted in any
  camera-ready version or later version of that work.
