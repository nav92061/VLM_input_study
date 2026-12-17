# Note: one-command runner for the GPT-6 D2 run (written 2026-12-16, before any GPT-6 output on D2)

Dr. Li assigned Haoran Wu (his group) to run GPT-6. To make the hand-off simple, package v3 gets one added file,
run_gpt6.py. It is a wrapper around the unchanged runner: run_frontier.py 6302cb6a790b2cde, jobs.json
082edbe983584324, same renders. It runs the staged plan of amendment D2a and packs the results into one zip to send
back.

Settings, fixed now, before any GPT-6 call:
- `--tier 1 --max-tokens 16384` (the D2b limit for API models; the runner's default of 4096 could cut a reasoning
  model off before its answer).
- Temperature 0, as the runner's default. If the 20-call quick test gets HTTP 400 errors that mention temperature,
  the wrapper switches to `--no-temperature`. That choice is saved and used for both stages. A model that rejects
  temperature 0 can only run at its default.

Stage 1 (250 image-only calls) produces send_to_Nicolas_stage1.zip. Stage 2 runs only after the author confirms that
the pre-specified check passed, and produces send_to_Nicolas_stage2.zip. Key-like strings are masked in the zip. Any
other flag Haoran uses, such as reasoning effort, will be recorded from run_info.json and the log.

On our side, code/ingest_gpt6.py reads only the expected files from the zip. It copies them to gpt6_results/<stage>/,
converts the results, runs stage1_check_d2.py and, for stage 2, analyze_d2b_partial.py in d2a_analysis/.

Tests, offline:
- mock provider;
- a fake OpenAI module that rejects temperature;
- 20 + 230 + 1,350 calls, ending at 1,600/1,600, with --no-temperature carried into stage 2;
- the intake script on both zips;
- a zip with unexpected files was refused.

During testing, one 20-call quick test reached the real OpenAI API with the dummy key "sk-test" (the first fake did
not load). All 20 calls returned HTTP 401, so nothing was billed and no real key was involved.

The README has a quick start added at the top, and its licence line was corrected to CC BY 3.0.
