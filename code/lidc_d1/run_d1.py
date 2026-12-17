"""Protocol D1 runner (NVIDIA API). Runs several models in parallel, one output file per model. Resumable.
Usage: python run_d1.py jobs.json outdir model1,model2,... [workers_per_model] [limit]
Key: file named by env NVKEY_FILE (default /keys/nvidia_key.txt) or env NVIDIA_API_KEY."""
import os, sys, json, re, time, base64, datetime, threading, requests
from concurrent.futures import ThreadPoolExecutor
URL = "https://integrate.api.nvidia.com/v1/chat/completions"
kf = os.environ.get("NVKEY_FILE", "/keys/nvidia_key.txt")
K = open(kf).read().strip() if os.path.exists(kf) else os.environ["NVIDIA_API_KEY"]
MAXTOK = int(os.environ.get("MAXTOK", "16384"))
DEC = re.compile(r"DECISION:?\s*\**\s*:?\s*(ADMIT|REFUSE)", re.I); LOCK = threading.Lock()
jobs_p, outdir, models = sys.argv[1], sys.argv[2], sys.argv[3].split(",")
W = int(sys.argv[4]) if len(sys.argv) > 4 else 4; LIMIT = int(sys.argv[5]) if len(sys.argv) > 5 else None
os.makedirs(outdir, exist_ok=True); JOBS = json.load(open(jobs_p)); BASE = os.path.dirname(os.path.abspath(jobs_p))
B64 = {}
def img(p):
    if p not in B64: B64[p] = base64.b64encode(open(os.path.join(BASE, p), "rb").read()).decode()
    return {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + B64[p]}}
def outp(m): return os.path.join(outdir, "results_" + m.replace("/", "_") + ".jsonl")
def done(m):
    s = {}
    if os.path.exists(outp(m)):
        for l in open(outp(m)):
            try: d = json.loads(l)
            except json.JSONDecodeError: continue
            if d.get("decision") in ("ADMIT", "REFUSE", "UNPARSED"): s[d["job_id"]] = d
    return s
def call(m, job, msgs):
    rec = {k: v for k, v in job.items() if k not in ("prompt", "turn2", "truth", "params")}
    rec.update(model=m, max_tokens=MAXTOK, temperature=0.0)
    body = {"model": m, "messages": msgs, "max_tokens": MAXTOK, "temperature": 0.0}
    for a in range(12):
        t = time.time()
        try:
            r = requests.post(URL, headers={"Authorization": f"Bearer {K}"}, json=body, timeout=600)
            rec.update(http=r.status_code, latency_s=round(time.time() - t, 2), attempt=a)
            if r.status_code == 200:
                j = r.json(); msg = j["choices"][0]["message"]; txt = msg.get("content") or ""; h = DEC.findall(txt)
                rec.update(text=txt[:2000], finish=j["choices"][0].get("finish_reason"), usage=j.get("usage"),
                           decision=h[-1].upper() if h else "UNPARSED", model_returned=j.get("model")); break
            if r.status_code in (408, 429, 500, 502, 503, 504): time.sleep(min(120, 8 * (a + 1))); continue
            rec.update(text=r.text[:300], decision="HTTP_ERROR"); break
        except Exception as e:
            rec.update(text=type(e).__name__, decision="EXCEPTION"); time.sleep(10)
    rec["utc"] = datetime.datetime.now(datetime.UTC).isoformat()
    with LOCK:
        with open(outp(m), "a") as f: f.write(json.dumps(rec, default=float) + "\n")
def first_msgs(job):
    if job["kind"] == "single_text": return [{"role": "user", "content": job["prompt"]}]
    return [{"role": "user", "content": [{"type": "text", "text": job["prompt"]}, img(job["image"])]}]
def second_msgs(job, s1):
    if job["first"] == "image":
        return [{"role": "user", "content": [{"type": "text", "text": job["prompt"]}, img(job["image"])]},
                {"role": "assistant", "content": s1["text"]}, {"role": "user", "content": job["turn2"]}]
    return [{"role": "user", "content": job["prompt"]}, {"role": "assistant", "content": s1["text"]},
            {"role": "user", "content": [{"type": "text", "text": job["turn2"]}, img(job["image"])]}]
def run_model(m):
    order = list(dict.fromkeys(j["case_id"] for j in JOBS))       # case-ID order as in jobs.json (protocol D1b rule 3)
    if LIMIT: order = order[:LIMIT]
    for pid in order:
        jobs = [j for j in JOBS if j["case_id"] == pid]
        for rnd in range(4):
            d = done(m); a = [j for j in jobs if j["kind"] in ("single", "single_text") and j["job_id"] not in d]
            with ThreadPoolExecutor(W) as ex: list(ex.map(lambda j: call(m, j, first_msgs(j)), a))
            d = done(m); b = [(j, d[j["stage1_key"]]) for j in jobs if j["kind"] == "two_turn" and j["job_id"] not in d
                              and j["stage1_key"] in d and d[j["stage1_key"]]["decision"] != "UNPARSED"]
            with ThreadPoolExecutor(W) as ex: list(ex.map(lambda x: call(m, x[0], second_msgs(*x)), b))
            if not a and not b: break
        d = done(m); print(m, pid, "patient jobs done", sum(j["job_id"] in d for j in jobs), "/", len(jobs),
                           "| total", len(d), flush=True)
with ThreadPoolExecutor(len(models)) as ex: list(ex.map(run_model, models))
print("ALL_DONE", flush=True)
