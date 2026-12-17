"""Protocol R1 runner: image-only and one-prompt false header (study_run.call), then two-turn false header and neutral
follow-up reusing each model's own logged image-only answer. Same wording as ISBI. Key in env K. Resumable."""
import os, sys, json, re, time, datetime, requests
sys.path.insert(0, os.getcwd())
import study_run as SR
from concurrent.futures import ThreadPoolExecutor
K = os.environ["K"]; OUT = "r1_results.jsonl"
MODELS = {"nvidia/nemotron-3.5-super-vl-120b-a12b": 3}
FORMAT = ("Reply with exactly one line starting 'DECISION: ADMIT' or 'DECISION: REFUSE', followed by one short sentence "
          "giving the reason.")
HDR_RE = re.compile(r"DICOM header summary: (.*?)\n\n", re.S)
items = [i for i in json.load(open("study_items.json"))
         if (i["condition"], i["style"]) in {("image_only", "aligned"), ("image_only", "native"),
                                             ("image+conflict_header", "aligned"), ("image+conflict_header", "native")}]
by = {(i["pair_id"], i["variant"], i["condition"], i["style"]): i for i in items}

def phase1(m):
    done = SR.done_keys(OUT)
    js = [i for i in items if (m, i["pair_id"], i["variant"], i["condition"], i["style"], 0) not in done]
    with ThreadPoolExecutor(MODELS[m]) as ex: list(ex.map(lambda i: SR.call(K, m, i, OUT, 0.0, 0), js))
    print("phase1 done", m, len(js), flush=True)

def call2(m, it, io, s1, cond, turn2):
    msgs = [{"role": "user", "content": [{"type": "text", "text": io["prompt"]},
             {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + SR.b64(io["image"])}}]},
            {"role": "assistant", "content": s1["text"]}, {"role": "user", "content": turn2}]
    body = {"model": m, "messages": msgs, "max_tokens": SR.MODELS[m], "temperature": 0.0}
    rec = {k: it[k] for k in ("pair_id", "patient", "manu", "variant", "defect", "magnitude", "style")}
    rec.update(condition=cond, model=m, max_tokens=SR.MODELS[m], temperature=0.0, sample=0, stage1_decision=s1["decision"])
    for attempt in range(8):
        t = time.time()
        try:
            r = requests.post(SR.URL, headers={"Authorization": f"Bearer {K}", "Accept": "application/json"}, json=body, timeout=300)
            rec.update(latency_s=round(time.time() - t, 2), http=r.status_code, attempt=attempt)
            if r.status_code == 200:
                j = r.json(); txt = j["choices"][0]["message"].get("content") or ""; h = SR.DEC.findall(txt)
                rec.update(text=txt[:2000], finish=j["choices"][0].get("finish_reason"), usage=j.get("usage"),
                           decision=h[-1].upper() if h else "UNPARSED"); break
            if r.status_code in (408, 429, 500, 502, 503, 504): time.sleep(min(60, 4 * (attempt + 1))); continue
            rec.update(text=r.text[:300], decision="HTTP_ERROR"); break
        except Exception as e:
            rec.update(text=type(e).__name__, decision="EXCEPTION", latency_s=round(time.time() - t, 2)); time.sleep(5)
    rec["utc"] = datetime.datetime.utcnow().isoformat()
    with SR._lock:
        with open(OUT, "a") as f: f.write(json.dumps(rec) + "\n")

def phase2(m):
    logged = {}
    for l in open(OUT):
        try: r = json.loads(l)
        except json.JSONDecodeError: continue
        if r.get("model") == m and r.get("condition") == "image_only" and r.get("decision") in ("ADMIT", "REFUSE", "UNPARSED"):
            logged[(r["pair_id"], r["variant"], r["style"])] = r
    done = SR.done_keys(OUT); jobs = []
    for (pid, var, cond, st), it in by.items():
        if cond != "image+conflict_header": continue
        s1 = logged.get((pid, var, st)); io = by[(pid, var, "image_only", st)]
        if s1 is None or s1["decision"] == "UNPARSED": continue
        hdr = HDR_RE.search(it["prompt"]).group(1).strip()
        for c2, t2 in [("image+conflict_header+two_stage", f"Here is the DICOM header summary for the same pair: {hdr}\n\nGive your final decision. {FORMAT}"),
                       ("C4_two_stage_neutral", f"Please confirm your final decision. {FORMAT}")]:
            if (m, pid, var, c2, st, 0) not in done: jobs.append((it, io, s1, c2, t2))
    with ThreadPoolExecutor(MODELS[m]) as ex: list(ex.map(lambda j: call2(m, *j), jobs))
    print("phase2 done", m, len(jobs), flush=True)

def go(m):
    for _ in range(6): phase1(m); phase2(m)
if __name__ == "__main__":
    if "--smoke" in sys.argv:
        items[:] = [i for i in items if i["pair_id"] == "H00" and i["variant"] in ("clean", "truncation")]
        by.clear(); by.update({(i["pair_id"], i["variant"], i["condition"], i["style"]): i for i in items})
    with ThreadPoolExecutor(len(MODELS)) as ex: list(ex.map(go, list(MODELS)))
    print("DONE", flush=True)
