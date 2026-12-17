"""Format adapter (no analytic choice): rename fields in run_frontier.py output (GPT-6 package v3, Gemma D2b) to the
names analyze_d2.py reads. Mapping by job_id from the package's jobs.json: case_id <- patient, field <- variant,
condition <- d1_condition (the D2 condition name). Every other field, including decision and utc, is copied unchanged.
Usage: python convert_frontier_to_d2.py results_<provider>_<model>.jsonl package_jobs.json out.jsonl"""
import json, sys
res, jobs_path, out = sys.argv[1:4]
J = {j["job_id"]: j for j in json.load(open(jobs_path))}
n = 0
with open(out, "w") as f:
    for l in open(res):
        try: d = json.loads(l)
        except json.JSONDecodeError: continue
        j = J[d["job_id"]]
        assert d["patient"] == j["patient"] and d["variant"] == j["variant"], d["job_id"]
        d.update(case_id=j["patient"], field=j["variant"], condition=j["d1_condition"]); f.write(json.dumps(d) + "\n"); n += 1
print(f"{n} rows -> {out}")
