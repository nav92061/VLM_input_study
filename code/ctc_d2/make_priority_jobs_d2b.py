"""Amendment D2b-late-2 (2026-12-13): write ordered subsets of d2b_nvidia_run/jobs.json for one model's stage 2.
Uses only that model's stage-1 (image-only) decisions, which are complete (250/250) and were checked before this ran.
Round files hold the C1_together and C2_after jobs of the defect cases the model refused image-only (C0), one field
group per round, in jobs.json order; job records are copied unchanged. Nothing else is read.
Usage: python make_priority_jobs_d2b.py results_<provider>_<model>.jsonl jobs.json OUTPREFIX"""
import json, sys, collections
res_path, jobs_path, prefix = sys.argv[1:4]
J = json.load(open(jobs_path))
c0 = {}
for l in open(res_path):
    try: d = json.loads(l)
    except json.JSONDecodeError: continue
    if d.get("condition") == "image_only" and d.get("decision") in ("ADMIT", "REFUSE", "UNPARSED"): c0[d["job_id"]] = d["decision"]
s1 = [j for j in J if j["condition"] == "image_only"]
assert all(j["job_id"] in c0 for j in s1), "stage 1 not complete"
refused = {(j["pair_id"], j["variant"]) for j in s1 if j["variant"] != "clean" and c0[j["job_id"]] == "REFUSE"}
ROUNDS = [("r1", {"position"}), ("r2", {"coverage"}), ("r3", {"fov", "laterality"})]
for name, fields in ROUNDS:
    sub = [j for j in J if j["condition"] in ("C1_together", "C2_after") and j["variant"] in fields and (j["pair_id"], j["variant"]) in refused]
    json.dump(sub, open(f"{prefix}_{name}.json", "w"))
    print(name, sorted(fields), len(sub), "jobs", dict(collections.Counter(j["condition"] for j in sub)))
