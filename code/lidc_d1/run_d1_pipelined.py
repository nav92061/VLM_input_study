"""Protocol D1 runner, pipelined (amendment D1d). One model per process. Resumable.

Identical to run_d1.py in everything that can affect a model's answer: endpoint, request body, messages, image
encoding, temperature 0, max_tokens, retry policy (12 attempts, same back-off), decision parser, the 2,000-character
stored text that turn 2 replays, and the output record format. Only scheduling differs:
- run_d1.py finished all first-turn jobs of a patient, then all its second-turn jobs, then moved on, so one slow call
  left the other workers idle at each checkpoint;
- here, up to W calls are always in flight, picked by case-ID order (D1b rule 3), first-turn jobs before second-turn
  jobs of the same patient. A second-turn job starts as soon as its own first turn has a parsed answer.
A job whose call ends in HTTP_ERROR/EXCEPTION is retried up to 4 times in total, as in run_d1.py's 4 rounds.
Also logs every failed attempt (status, seconds) to attempts_<model>.jsonl, which run_d1.py did not record.

Usage: python run_d1_pipelined.py jobs.json outdir model [workers=3] [stop_utc_iso]
Stops dispatching new calls at stop_utc_iso, lets calls in flight finish, then exits.
Key: env NVIDIA_API_KEY (or file named by NVKEY_FILE). Endpoint override for testing only: env D1_URL.
"""
import os, sys, json, re, time, base64, datetime, threading, requests
from concurrent.futures import ThreadPoolExecutor, FIRST_COMPLETED, wait

URL = os.environ.get("D1_URL", "https://integrate.api.nvidia.com/v1/chat/completions")
kf = os.environ.get("NVKEY_FILE", "/keys/nvidia_key.txt")
K = open(kf).read().strip() if os.path.exists(kf) else os.environ["NVIDIA_API_KEY"]
MAXTOK = int(os.environ.get("MAXTOK", "16384"))
DEC = re.compile(r"DECISION:?\s*\**\s*:?\s*(ADMIT|REFUSE)", re.I); LOCK = threading.Lock()
OK = ("ADMIT", "REFUSE", "UNPARSED")
jobs_p, outdir, m = sys.argv[1], sys.argv[2], sys.argv[3]
W = int(sys.argv[4]) if len(sys.argv) > 4 else 3
STOP = datetime.datetime.fromisoformat(sys.argv[5]) if len(sys.argv) > 5 else None
os.makedirs(outdir, exist_ok=True); JOBS = json.load(open(jobs_p)); BASE = os.path.dirname(os.path.abspath(jobs_p))
B64 = {}
def now(): return datetime.datetime.now(datetime.UTC)
def img(p):
    if p not in B64: B64[p] = base64.b64encode(open(os.path.join(BASE, p), "rb").read()).decode()
    return {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + B64[p]}}
OUT = os.path.join(outdir, "results_" + m.replace("/", "_") + ".jsonl")
ATT = os.path.join(outdir, "attempts_" + m.replace("/", "_") + ".jsonl")
def load_done():
    s = {}
    if os.path.exists(OUT):
        for l in open(OUT):
            try: d = json.loads(l)
            except json.JSONDecodeError: continue
            if d.get("decision") in OK: s[d["job_id"]] = d
    return s
def log_attempt(job_id, a, what, secs):
    with LOCK:
        with open(ATT, "a") as f: f.write(json.dumps({"job_id": job_id, "attempt": a, "result": what, "seconds": round(secs, 2), "utc": now().isoformat()}) + "\n")
def call(job, msgs):                                   # request and record: as run_d1.py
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
            log_attempt(job["job_id"], a, r.status_code, time.time() - t)
            if r.status_code in (408, 429, 500, 502, 503, 504): time.sleep(min(120, 8 * (a + 1))); continue
            rec.update(text=r.text[:300], decision="HTTP_ERROR"); break
        except Exception as e:
            log_attempt(job["job_id"], a, type(e).__name__, time.time() - t)
            rec.update(text=type(e).__name__, decision="EXCEPTION"); time.sleep(10)
    rec["utc"] = now().isoformat()
    with LOCK:
        with open(OUT, "a") as f: f.write(json.dumps(rec, default=float) + "\n")
    return rec
def first_msgs(job):                                   # as run_d1.py
    if job["kind"] == "single_text": return [{"role": "user", "content": job["prompt"]}]
    return [{"role": "user", "content": [{"type": "text", "text": job["prompt"]}, img(job["image"])]}]
def second_msgs(job, s1):                              # as run_d1.py
    if job["first"] == "image":
        return [{"role": "user", "content": [{"type": "text", "text": job["prompt"]}, img(job["image"])]},
                {"role": "assistant", "content": s1["text"]}, {"role": "user", "content": job["turn2"]}]
    return [{"role": "user", "content": job["prompt"]}, {"role": "assistant", "content": s1["text"]},
            {"role": "user", "content": [{"type": "text", "text": job["turn2"]}, img(job["image"])]}]

order = list(dict.fromkeys(j["case_id"] for j in JOBS)); rank = {p: i for i, p in enumerate(order)}
pos = {j["job_id"]: i for i, j in enumerate(JOBS)}
done = load_done(); tries = {}; inflight = {}
def ready():
    """Jobs that can start now, best first: earliest patient, first turns before second turns, job-file order."""
    out = []
    for j in JOBS:
        jid = j["job_id"]
        if jid in done or jid in inflight.values() or tries.get(jid, 0) >= 4: continue
        if j["kind"] == "two_turn":
            s1 = done.get(j["stage1_key"])
            if s1 is None or s1["decision"] == "UNPARSED": continue
            out.append(((rank[j["case_id"]], 1, pos[jid]), j, s1))
        else:
            out.append(((rank[j["case_id"]], 0, pos[jid]), j, None))
    out.sort(key=lambda x: x[0]); return out
def patient_status(pid):
    js = [j for j in JOBS if j["case_id"] == pid]; n = sum(j["job_id"] in done for j in js); return n, len(js)
reported = set()
print(m, "start", now().isoformat(), "| already done", len(done), "| workers", W, "| stop", STOP, flush=True)
with ThreadPoolExecutor(W) as ex:
    while True:
        stopping = STOP is not None and now() >= STOP
        if not stopping:
            for key, j, s1 in ready():
                if len(inflight) >= W: break
                tries[j["job_id"]] = tries.get(j["job_id"], 0) + 1
                fut = ex.submit(call, j, second_msgs(j, s1) if s1 is not None else first_msgs(j))
                inflight[fut] = j["job_id"]
        if not inflight: break
        fin, _ = wait(list(inflight), timeout=60, return_when=FIRST_COMPLETED)
        for fut in fin:
            jid = inflight.pop(fut); rec = fut.result()
            if rec.get("decision") in OK: done[jid] = rec
        for pid in order:                              # progress line once per patient, when nothing is left to run
            if pid in reported: continue
            pend = [j for j in JOBS if j["case_id"] == pid and j["job_id"] not in done]
            if any(j["job_id"] in inflight.values() for j in pend): break
            if any((j["kind"] != "two_turn" or (j["stage1_key"] in done and done[j["stage1_key"]]["decision"] != "UNPARSED"))
                   and tries.get(j["job_id"], 0) < 4 for j in pend): break
            n, tot = patient_status(pid); reported.add(pid)
            print(m, pid, "patient jobs done", n, "/", tot, "| total", len(done), flush=True)
print("STOPPED_AT_LIMIT" if STOP is not None and now() >= STOP else "ALL_DONE", now().isoformat(), "| total", len(done), flush=True)
