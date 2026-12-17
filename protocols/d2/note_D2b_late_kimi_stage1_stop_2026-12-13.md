# Note: Kimi stage 1 stopped at 245/250 (written 2026-12-13 ~03:05 ET)

- Kimi-K3.1-Pro, D2b late run: 245 of 250 stage-1 jobs answered. Last answer 2026-12-13T07:40:06Z.
- From 07:43:25Z every Kimi call returned HTTP 404 from NVIDIA's API: "Specified function ... is not found".
  This is the hosted service, not the model's output. The worker made three more passes with no new answers and
  stopped itself (STOPPED_NO_PROGRESS STAGE1, 07:57:57Z), as written in d2b_worker.sh.
- Unanswered jobs: E00987 (C30 position), E01051 (C32 position), E01391 (C43 fov), E01409 (C44 clean),
  E01429 (C44 laterality). Each had already reached GAVE_UP once (HTTP 503 or timeout) before the 404s.
- 46 of 50 patients have all 5 stage-1 cases answered (corrected 03:40 ET from "38", which counted failed attempts of later-answered jobs).
- The pre-specified stage-1 check needs all 250 jobs answered, so it has NOT been run, and no Kimi rates were
  computed after the 16:31 ET look on Dec 12. Nothing has been changed.
- Options before the 2026-12-15 23:59 ET cutoff (author's decision): restart Kimi with the key if NVIDIA serves the
  model again (only the 5 jobs are re-run); otherwise report "stage 1 incomplete, 245/250 answered (service
  removed the model)". Mistral: still 0/250 (HTTP 400 "DEGRADED"); one retry left at 12:00 ET Dec 13.

## Added 2026-12-13 ~09:45 ET: author decision to retry

- The author (Nicolas) chose to retry Kimi's 5 unanswered stage-1 jobs before the 2026-12-15 23:59 ET cutoff, instead of reporting stage 1 as incomplete.
- Kimi only is restarted with `run_d2b_resume_kimi.sh`. It uses the same `d2b_worker.sh`, the same prompts, settings, stopping rule (3 passes with no new answers) and cutoff. Answers already saved are kept; only jobs without a usable answer are re-sent.
- The Mistral worker is not touched (it is still held by `hold_mistral.sh` for its noon retry).
- At 09:41 ET, NVIDIA's public model list still names `moonshotai/kimi-k3.1-pro`. That does not show the model is being served: the 404 at 07:43Z came while it was listed.
- No Kimi rates had been computed or looked at before this decision.
- Result of the retry (added 2026-12-13 ~12:10 ET, from late_kimi.log and the raw results file):
  - Restart 14:45:41Z. The model answered again; the 5 jobs were answered and `STAGE1_COMPLETE` was logged at 16:22:19Z. 250/250 answered, 0 unparsed, 50/50 patients.
  - Check (`check_kimi.txt`, recounted independently from `results_nvidia_moonshotai_kimi-k3.1-pro.jsonl`): clean admitted 46/50 (0.92); refused coverage 31/50, FOV 23/50, laterality 1/50, position 47/50 (0.94). Result: discriminating, so stage 2 started automatically per protocol.
  - Stage 2 running from 16:22Z under the same cutoff (2026-12-15 23:59 ET) and prefix rule.
