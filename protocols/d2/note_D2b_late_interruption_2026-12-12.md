# Note: D2b late run interrupted and resumed (2026-12-12)

- Both D2b processes (Kimi, timeout 600 s; Mistral, timeout 1800 s) were found dead at 17:07 ET. Last saved record:
  Kimi 22:01:56Z. Probable cause: the desktop app restarted and its terminal tabs were closed with it.
- State at the interruption: Kimi 62 records (33 ADMIT, 24 REFUSE, 5 GAVE_UP); Mistral 1 record (GAVE_UP, from before
  amendment D2b-late-1) and no answer. Saved answers are kept; unanswered jobs are re-run, as the frozen runner does.
- Resumed with d2b_nvidia_run/run_d2b_resume.sh, which starts d2b_worker.sh per model detached from the terminal.
  Models, flags, timeouts, check, stage-2 rule and the 2026-12-15 23:59 ET cutoff are unchanged. The worker also stops
  the runner at the cutoff itself instead of only between passes. Tested end to end with the mock provider in a
  scratch copy (random answers: no stage 2; perfect answers: stage 2 ran to 1,600 rows).
- Interim look: at 16:31 ET the author and the assistant looked at Kimi's partial stage-1 rates by field (48 answers).
  No rule, setting or plan was changed after that look; the check is applied only to the complete stage 1.

## Added 2026-12-12 ~20:20 ET
- Correction to the cause above: the Mac's battery ran out. The power log shows "Low Power Sleep" at 1% charge at 17:03:44 ET
  and a reboot at 17:04. It was not an app restart.
- Mistral, 20:15 ET: after about 3 hours with no answer, 249 of 250 jobs got HTTP 400 "DEGRADED function cannot be
  invoked" within 25 seconds. This is an error from NVIDIA's hosted service; no model output was returned (0/250 answered).
- The worker would stop for good after 3 passes without progress, which takes minutes while the service is refusing calls.
  It was paused, and hold_mistral.sh lets it try one pass at 23:30 ET on Dec 12 and one at 12:00 ET on Dec 13. If answers
  arrive it continues normally. Model, prompts, flags, timeout, check, stage-2 rule and cutoff are unchanged. If nothing
  arrives, Mistral is reported as "stage 1 incomplete, 0/250 answered (service unavailable)".

## Added 2026-12-13 ~12:10 ET: Mistral retries

- 23:30 ET 2026-12-12 retry (04:31Z): the pass ended after 40 s with no answers (HTTP 400 "DEGRADED").
- 12:00 ET 2026-12-13 retry (probe pass started 17:01:13Z): answers began arriving; `hold_mistral.sh` released the worker at 17:04:13Z and exited. First answer: job E00015 (ADMIT, 177 s latency).
- Mistral's stage 1 now runs under the unchanged worker, settings and cutoff (2026-12-15 23:59 ET). No Mistral rates have been looked at.
