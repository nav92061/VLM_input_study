"""Read a send_to_Nicolas_stage1.zip / _stage2.zip from MGH (amendment D2a) and run the pre-specified analysis.
Nothing in the zip is executed: only the expected files are read.

    python code/ingest_gpt6.py ~/Downloads/send_to_Nicolas_stage1.zip

Stage 1: copies the files to gpt6_results/stage1/, converts the results with convert_frontier_to_d2.py and runs
stage1_check_d2.py (the same check as every other D2 model). Stage 2: also runs analyze_d2b_partial.py in
d2a_analysis/ (identical to analyze_d2.py on complete data)."""
import functools, json, os, shutil, subprocess, sys, zipfile
print = functools.partial(print, flush=True)

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # D2_ctc_study
PY = sys.executable
JOBS = os.path.join(HERE, "d2b_nvidia_run", "jobs.json")
ALLOWED = ("gpt6_run_settings.json", "gpt6_run_log.txt", "run_info.json", "run_azure.py")  # run_azure.py is archived, never run

zpath = sys.argv[1]
with zipfile.ZipFile(zpath) as z:
    names = z.namelist()
    res = [n for n in names if n.startswith("results_") and n.endswith(".jsonl") and "/" not in n]
    if len(res) != 1 or any(n not in ALLOWED and n not in res for n in names):
        sys.exit(f"Unexpected contents, nothing done: {names}")
    info = json.loads(z.read("run_info.json"))
    stage = info["stage"]
    if stage not in ("stage1", "stage2"):
        sys.exit(f"Unknown stage {stage!r}")
    out = os.path.join(HERE, "gpt6_results", stage)
    os.makedirs(out, exist_ok=True)
    for n in names:
        with z.open(n) as src, open(os.path.join(out, n), "wb") as dst:
            shutil.copyfileobj(src, dst)

print(json.dumps(info, indent=1))
raw = os.path.join(out, res[0])
conv = os.path.join(HERE, "d2_results", "results_gpt6_d2a.jsonl")
subprocess.run([PY, os.path.join(HERE, "code", "convert_frontier_to_d2.py"), raw, JOBS, conv], check=True)
if info["answered"] < 250:
    print(f"Stage 1 incomplete ({info['answered']}/250): the check is not applied (protocol D2b completion rule).")
else:
    print("== Pre-specified discrimination check (protocol D2, amendment D2a)")
    subprocess.run([PY, os.path.join(HERE, "code", "stage1_check_d2.py"), conv], check=True)
if stage == "stage2":
    ad = os.path.join(HERE, "d2a_analysis"); os.makedirs(ad, exist_ok=True)
    print("== Stage 2 analysis")
    subprocess.run([PY, os.path.join(HERE, "code", "analyze_d2b_partial.py"), conv], cwd=ad, check=True)
