# Amendment D2b-late-1: Mistral client timeout 600 s -> 1800 s (written 2026-12-12 ~15:35 ET)

Parent: amendment_D2b_late_2026-12-12.md. Applies to mistralai/mistral-large-4-1t-a52b only.

What was known when this was written: no Mistral answer on D2 exists. The late run (started 2026-12-12 18:43Z)
produced one Mistral record in ~100 minutes: job GAVE_UP, http -1, every one of its 10 attempts ending at the 600 s
client timeout (latency_s 600.15). Calls stay connected to the API until the timeout, so the requests are accepted
but no complete reply arrives within 600 s (non-streaming replies arrive only when generation ends; Mistral-Large-4
returns reasoning before its answer). At ~100 min per job, stage 1 could not finish by the 2026-12-15 cutoff.
Kimi in the same run: answers in 3-7 min, unaffected and not changed.

Change: `--timeout 1800` for Mistral (stage 1 and stage 2). The timeout only sets how long the client waits; the
request sent to the model (prompt, image, max_tokens 16384, temperature 0) is unchanged, so an answer is the same
answer it would have given with a longer wait. The one GAVE_UP job is retried like any other.

Procedure: the Mistral part of the running driver was stopped (its process tree only; Kimi untouched) and Mistral
was restarted with d2b_nvidia_run/run_d2b_late_mistral.sh (= run_d2b_late.sh with timeout 1800, Mistral only).

Unchanged: everything else in D2b and D2b-late, including the 2026-12-15 23:59 ET cutoff and the prefix rule.
