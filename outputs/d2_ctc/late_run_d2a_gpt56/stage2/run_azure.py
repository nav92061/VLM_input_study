#!/usr/bin/env python3
"""Run Nicolas's gpt6_package_v3_ctc on MGH Azure (deployment gpt-5.6-sol = the group's GPT-6).

Adds an 'azure' provider to the package's run_frontier.py without editing it, then mirrors run_gpt6.py:
  python3 run_azure.py stage1   # 20-call test, then the 250 image-only calls -> send_to_Nicolas_stage1.zip
  python3 run_azure.py stage2   # only after Nicolas confirms -> send_to_Nicolas_stage2.zip
The key is read from the config file set in CFG, in memory, and never written anywhere.
"""
import datetime, hashlib, importlib.util, json, os, platform, re, sys, zipfile
from pathlib import Path

PKG = Path("<path to the gpt6_package_v3_ctc folder>")
CFG = Path("<path to your Azure config>")
API_VERSION = "2025-03-01-preview"
LOG = PKG / "gpt6_run_log.txt"
SETTINGS = PKG / "gpt6_run_settings.json"
FLAGS = ["--tier", "1", "--max-tokens", "16384", "--no-temperature"]


def load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def say(msg):
    print(msg, flush=True)
    with open(LOG, "a") as f: f.write(f"[{now()}] {msg}\n")


cfg = load("cfg", CFG)
rf = load("run_frontier", PKG / "run_frontier.py")
ENDPOINT, DEPLOY = cfg.endpoint.rstrip("/"), cfg.deployment
os.environ["AZURE_OPENAI_API_KEY"] = cfg.subscription_key


def call_azure(model, turns, img, a):
    """Same message construction as the package's call_openai; only URL and auth header differ."""
    import requests
    t2img = isinstance(img, tuple)
    if t2img: img = img[1]
    content = [{"type": "text", "text": turns[0]}]
    if img and not t2img: content.append({"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + rf.b64(img)}})
    msgs = [{"role": "user", "content": content if (img and not t2img) else turns[0]}]
    if len(turns) == 3:
        last = [{"type": "text", "text": turns[2]}, {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + rf.b64(img)}}] if t2img else turns[2]
        msgs += [{"role": "assistant", "content": turns[1]}, {"role": "user", "content": last}]
    body = {"messages": msgs, "max_completion_tokens": a.max_tokens}
    if a.temperature is not None: body["temperature"] = a.temperature
    if a.reasoning_effort: body["reasoning_effort"] = a.reasoning_effort
    r = requests.post(f"{ENDPOINT}/openai/deployments/{DEPLOY}/chat/completions?api-version={API_VERSION}",
                      timeout=a.timeout, json=body, headers={"api-key": os.environ["AZURE_OPENAI_API_KEY"]})
    if r.status_code != 200: return r.status_code, r.text[:400], None, None
    j = r.json(); u = j.get("usage", {})
    return 200, j["choices"][0]["message"].get("content") or "", j["choices"][0].get("finish_reason"), \
        dict(input=u.get("prompt_tokens"), output=u.get("completion_tokens"), model_returned=j.get("model"))


rf.CALL["azure"] = call_azure
rf.KEYVAR["azure"] = "AZURE_OPENAI_API_KEY"
RES = PKG / f"results_azure_{DEPLOY}.jsonl"


def records():
    out = []
    if RES.exists():
        for l in open(RES):
            try: out.append(json.loads(l))
            except json.JSONDecodeError: pass
    return out


def answered(image_only=False):
    return {r["job_id"] for r in records() if r.get("decision") in ("ADMIT", "REFUSE", "UNPARSED")
            and (not image_only or r.get("condition") == "image_only")}


def run(extra):
    argv = ["run_frontier.py", "--provider", "azure", "--model", DEPLOY] + FLAGS + extra
    say("RUN " + " ".join(argv[1:]))
    sys.argv = argv
    rf.main()


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()[:16]


def bundle(stage, n_done, n_total):
    returned = sorted({(r.get("usage") or {}).get("model_returned") or "" for r in records()} - {""})
    info = dict(stage=stage, finished_utc=now(), model_id=f"{DEPLOY} (MGH Azure)", model_returned=returned,
                settings_flags=FLAGS, answered=n_done, expected=n_total, python=sys.version.split()[0],
                platform=platform.platform(), run_frontier_sha256_16=sha(PKG / "run_frontier.py"),
                jobs_sha256_16=sha(PKG / "jobs.json"))
    json.dump(info, open(PKG / "run_info.json", "w"), indent=1)
    json.dump(dict(provider="azure", model=DEPLOY, flags=FLAGS), open(SETTINGS, "w"), indent=1)
    name = PKG / f"send_to_Nicolas_{stage}.zip"
    with zipfile.ZipFile(name, "w", zipfile.ZIP_DEFLATED) as z:
        for p in (RES, SETTINGS, LOG, PKG / "run_info.json"):
            txt = open(p).read()
            txt = txt.replace(cfg.subscription_key, "<masked>")
            z.writestr(p.name, re.sub(r"sk-[A-Za-z0-9_*.-]+", "sk-<masked>", txt))
    say(f"DONE: {n_done}/{n_total} answered -> {name}")


if __name__ == "__main__":
    stage = sys.argv[1] if len(sys.argv) > 1 else "stage1"
    if stage == "stage1":
        if not answered(image_only=True):
            say("Quick test: 20 calls")
            run(["--conditions", "image_only", "--limit", "20"])
            if not answered():
                last = (records() or [{}])[-1]
                sys.exit(f"Quick test failed: HTTP {last.get('http')}: {(last.get('text') or '')[:300]}")
            say(f"Quick test OK: {len(answered())} answers.")
        for i in range(3):
            if len(answered(image_only=True)) >= 250: break
            say(f"Stage 1: 250 image-only calls (pass {i + 1})")
            run(["--conditions", "image_only"])
        bundle("stage1", len(answered(image_only=True)), 250)
    elif stage == "stage2":
        if len(answered(image_only=True)) < 250: sys.exit("Stage 1 not complete.")
        for i in range(3):
            if len(answered()) >= 1600: break
            say(f"Stage 2: remaining calls (pass {i + 1})")
            run([])
        bundle("stage2", len(answered()), 1600)
