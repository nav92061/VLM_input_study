#!/usr/bin/env python3
"""One-command GPT-6 run for this package. Only needs Python 3.9+ and `pip install requests`.

    python run_gpt6.py            # Stage 1: quick test, then the 250 image-only calls -> send_to_Nicolas_stage1.zip
    python run_gpt6.py stage2     # Stage 2 (only after Nicolas confirms):         -> send_to_Nicolas_stage2.zip
    python run_gpt6.py offline    # practice run with a fake model: no key, no cost

It asks for the model ID (and the OpenAI key, if OPENAI_API_KEY is not set) and remembers the settings, so stage 2
uses exactly the same ones. When it finishes, email the zip it names to Nicolas. Safe to rerun after an interruption:
finished calls are skipped. The key is never written to any file.
"""
import datetime, getpass, hashlib, json, os, platform, re, subprocess, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SETTINGS = os.path.join(HERE, "gpt6_run_settings.json")
LOG = os.path.join(HERE, "gpt6_run_log.txt")
BASE = ["--tier", "1", "--max-tokens", "16384"]


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def say(msg):
    print(msg, flush=True)
    with open(LOG, "a") as f:
        f.write(f"[{now()}] {msg}\n")


def results_path(provider, model):
    return os.path.join(HERE, f"results_{provider}_{re.sub(r'[^A-Za-z0-9._-]', '_', model)}.jsonl")


def records(path):
    out = []
    if os.path.exists(path):
        for line in open(path):
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return out


def answered(path, image_only=False):
    return {r["job_id"] for r in records(path) if r.get("decision") in ("ADMIT", "REFUSE", "UNPARSED")
            and (not image_only or r.get("condition") == "image_only")}


def runner(s, extra):
    cmd = [sys.executable, "run_frontier.py", "--provider", s["provider"], "--model", s["model"]] + BASE + s["flags"] + extra
    say("RUN " + " ".join(cmd[1:]))
    with open(LOG, "a") as f:
        subprocess.run(cmd, cwd=HERE, stdout=f, stderr=subprocess.STDOUT)


def sha(p):
    return hashlib.sha256(open(os.path.join(HERE, p), "rb").read()).hexdigest()[:16]


def bundle(s, stage, n_done, n_total):
    res = results_path(s["provider"], s["model"])
    returned = sorted({(r.get("usage") or {}).get("model_returned") or "" for r in records(res)} - {""})
    info = dict(stage=stage, finished_utc=now(), model_id=s["model"], model_returned=returned,
                settings_flags=BASE + s["flags"], answered=n_done, expected=n_total,
                python=sys.version.split()[0], platform=platform.platform(),
                run_frontier_sha256_16=sha("run_frontier.py"), jobs_sha256_16=sha("jobs.json"))
    json.dump(info, open(os.path.join(HERE, "run_info.json"), "w"), indent=1)
    name = "send_to_Nicolas_TEST.zip" if s["provider"] == "mock" else f"send_to_Nicolas_{stage}.zip"
    with zipfile.ZipFile(os.path.join(HERE, name), "w", zipfile.ZIP_DEFLATED) as z:
        for p in (res, SETTINGS, LOG, os.path.join(HERE, "run_info.json")):
            # API error messages can echo part of a key: mask anything key-like before it leaves this computer
            z.writestr(os.path.basename(p), re.sub(r"sk-[A-Za-z0-9_*.-]+", "sk-<masked>", open(p).read()))
    say(f"DONE: {n_done}/{n_total} answered. Please email this file to Nicolas: {os.path.join(HERE, name)}")


def setup(offline):
    if os.path.exists(SETTINGS):
        s = json.load(open(SETTINGS))
        if (s["provider"] == "mock") == offline:
            say(f"Using saved settings: model {s['model']}, extra flags {s['flags'] or 'none'}")
            return s
    if offline:
        s = dict(provider="mock", model="mock", flags=[])
    else:
        model = input("GPT-6 model ID (exactly as in your OpenAI account): ").strip()
        if not model:
            sys.exit("No model ID given; nothing was run.")
        s = dict(provider="openai", model=model, flags=[])
    json.dump(s, open(SETTINGS, "w"), indent=1)
    return s


def need_key(s):
    if s["provider"] != "mock" and not os.environ.get("OPENAI_API_KEY"):
        os.environ["OPENAI_API_KEY"] = getpass.getpass("OpenAI API key (nothing will show; it is not saved): ").strip()


def stage1(s):
    res = results_path(s["provider"], s["model"])
    if len(answered(res, image_only=True)) == 0:
        say("Quick test: 20 calls")
        runner(s, ["--conditions", "image_only", "--limit", "20"])
        errs = [r for r in records(res) if r.get("http") == 400]
        if not answered(res) and any("temperature" in (r.get("text") or "").lower() for r in errs) and "--no-temperature" not in s["flags"]:
            say("The model rejected the temperature setting; switching to --no-temperature (saved for stage 2).")
            s["flags"].append("--no-temperature"); json.dump(s, open(SETTINGS, "w"), indent=1)
            runner(s, ["--conditions", "image_only", "--limit", "20"])
        if not answered(res):
            last = (records(res) or [{}])[-1]
            sys.exit(f"The quick test got no answers (last error: HTTP {last.get('http')}: {(last.get('text') or '')[:300]}). "
                     f"Please email {LOG} to Nicolas.")
        say(f"Quick test OK: {len(answered(res))} answers.")
    for attempt in range(3):
        if len(answered(res, image_only=True)) >= 250:
            break
        say(f"Stage 1: 250 image-only calls (pass {attempt + 1})")
        runner(s, ["--conditions", "image_only"])
    bundle(s, "stage1", len(answered(res, image_only=True)), 250)


def stage2(s):
    res = results_path(s["provider"], s["model"])
    if len(answered(res, image_only=True)) < 250:
        sys.exit("Stage 1 is not complete yet; run `python run_gpt6.py` first.")
    for attempt in range(3):
        if len(answered(res)) >= 1600:
            break
        say(f"Stage 2: remaining calls (pass {attempt + 1})")
        runner(s, [])
    bundle(s, "stage2", len(answered(res)), 1600)


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else "stage1"
    if arg not in ("stage1", "stage2", "offline"):
        sys.exit(__doc__)
    s = setup(offline=(arg == "offline"))
    need_key(s)
    stage2(s) if arg == "stage2" else stage1(s)
