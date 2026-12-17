"""Protocol D1 analysis with amendment D1b rules 2 and 3 applied (added 2026-11-29, Claude Code continuation).

Wraps cc_bundle/code/lidc/analyze_d1.py unchanged: this script only decides WHICH patients enter the analysis for
each model, then runs the frozen analysis on them and evaluates the headline criterion.

D1b rule 3: a model uses the largest prefix of completed patients in case-ID order (jobs.json order). Fewer than 25
-> "not run". Mistral-Large-4 is dropped unless all 50 are complete.
A patient is complete when every single/single_text job has ADMIT/REFUSE/UNPARSED and every two_turn job either has
one or its stage-1 answer was UNPARSED (the runner never sends turn 2 then, per D1 "an answer still cut off is
UNPARSED").
D1b rule 2: generalisation is claimed only if the C2 - C1 CI excludes 0 in >= 2 fields AND >= 2 models (estimable cells).

Usage: python analyze_d1_rules.py jobs.json outdir results_A.jsonl [results_B.jsonl ...]
Writes outdir/d1_completion.csv, outdir/d1_metrics.csv, outdir/d1_headline.txt. Reads only; never edits inputs.
"""
import sys, os, json, subprocess, collections

HERE = os.path.dirname(os.path.abspath(__file__))
ANALYZE = os.path.join(HERE, "analyze_d1.py")  # frozen script, copied unchanged next to this file
if not os.path.exists(ANALYZE): ANALYZE = os.path.join(HERE, "..", "cc_bundle", "code", "lidc", "analyze_d1.py")
PY = sys.executable
MIN_PREFIX, FULL = 25, 50
OK = ("ADMIT", "REFUSE", "UNPARSED")

jobs_p, outdir, res_paths = sys.argv[1], sys.argv[2], sys.argv[3:]
outdir = os.path.abspath(outdir); os.makedirs(outdir, exist_ok=True)
JOBS = json.load(open(jobs_p))
order = list(dict.fromkeys(j["case_id"] for j in JOBS))
by_pat = collections.defaultdict(list)
for j in JOBS: by_pat[j["case_id"]].append(j)

# latest record per (model, job_id), same rule as analyze_d1.py (sort by utc, keep last)
recs = []
for p in res_paths:
    for l in open(p):
        try: d = json.loads(l)
        except json.JSONDecodeError: continue
        if d.get("decision") in OK: recs.append(d)
recs.sort(key=lambda d: d.get("utc", ""))
latest = {}
for d in recs: latest[(d["model"], d["job_id"])] = d
models = sorted({m for m, _ in latest})

def patient_complete(m, pid):
    missing = 0
    for j in by_pat[pid]:
        if (m, j["job_id"]) in latest: continue
        if j["kind"] == "two_turn":
            s1 = latest.get((m, j.get("stage1_key")))
            if s1 is not None and s1["decision"] == "UNPARSED": continue
        missing += 1
    return missing

keep_rows, comp_rows, kept = [], [], {}
for m in models:
    prefix, first_gap = 0, None
    for pid in order:
        miss = patient_complete(m, pid)
        if miss: first_gap = (pid, miss); break
        prefix += 1
    any_done = sum(patient_complete(m, pid) == 0 for pid in order)
    short = m.split("/")[-1]
    if "mistral" in m.lower():
        status = "included" if prefix == FULL else "dropped (D1b rule 3: Mistral needs all 50)"
    else:
        status = "included" if prefix >= MIN_PREFIX else f"not run (prefix {prefix} < {MIN_PREFIX})"
    comp_rows.append(dict(model=short, prefix_complete=prefix, patients_complete_anywhere=any_done,
                          first_incomplete=f"{first_gap[0]} ({first_gap[1]} jobs missing)" if first_gap else "",
                          status=status))
    if status == "included": kept[m] = set(order[:prefix])

import pandas as pd
C = pd.DataFrame(comp_rows)
C.to_csv(os.path.join(outdir, "d1_completion.csv"), index=False)
print("== Completion (D1b rule 3) ==\n" + C.to_string(index=False) + "\n")
if not kept:
    print("No model meets the inclusion rule yet; nothing to analyse."); sys.exit(0)

filt = os.path.join(outdir, "d1_included_results.jsonl")
with open(filt, "w") as f:
    for (m, jid), d in latest.items():
        if m in kept and d["case_id"] in kept[m]: f.write(json.dumps(d) + "\n")

# frozen analysis, run unchanged; it writes d1_metrics.csv into its cwd
r = subprocess.run([PY, ANALYZE, filt], cwd=outdir, capture_output=True, text=True)
print("== Frozen analysis (analyze_d1.py) ==\n" + r.stdout)
if r.returncode: print(r.stderr); sys.exit(r.returncode)

R = pd.read_csv(os.path.join(outdir, "d1_metrics.csv"))
est = R[(R.get("status") == "estimable")] if "status" in R else R.iloc[0:0]
sig = est[(est.diff_lo > 0) | (est.diff_hi < 0)]
fields_sig, models_sig = sorted(sig.field.unique()), sorted(sig.model.unique())
general = len(fields_sig) >= 2 and len(models_sig) >= 2
lines = [f"Estimable cells: {len(est)}; CI excluding 0: {len(sig)}",
         f"Fields with a CI excluding 0: {fields_sig or 'none'}",
         f"Models with a CI excluding 0: {models_sig or 'none'}",
         "Headline (D1b rule 2): " + ("the delivery effect GENERALISES across fields and models" if general
                                       else "report as field- and model-specific (criterion not met)")]
open(os.path.join(outdir, "d1_headline.txt"), "w").write("\n".join(lines) + "\n")
print("== Headline criterion (D1b rule 2) ==\n" + "\n".join(lines))
