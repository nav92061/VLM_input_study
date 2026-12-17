"""Protocol D2 (CT colonography): Nemotron-3.5-VL (NVIDIA API) and MedGemma-1.5-4B (A10G) from 2026-12-01 00:05 UTC.

Volume "d2-ctc":
  inputs/jobs.json, inputs/renders.tar, inputs/run_d1_pipelined.py, inputs/medgemma_d1.py, inputs/READY
  out/results_<model>.jsonl, out/attempts_<model>.jsonl, out/run_log_<name>.txt   (synced every 10 min and at the end)
The NVIDIA key comes from the existing D1 runner image (env NVIDIA_API_KEY); it is never printed or written out.

  modal run modal_d2.py::smoke      no model calls: checks both images, key presence (boolean), inputs
  modal deploy modal_d2.py          arms the one-time Dec 1 schedules
  modal app stop d2-ctc-run         disarms them (after the run)
"""
import datetime as dt, glob, os, shutil, subprocess, sys, tarfile, threading
import modal

NEMO = "nvidia/nemotron-3.5-super-vl-120b-a12b"
START = dt.datetime(2026, 12, 1, 0, 0, tzinfo=dt.UTC)
STOP = dt.datetime(2026, 12, 4, 4, 0, tzinfo=dt.UTC)            # 23:00 ET on Dec 3, as the Kimi rerun

app = modal.App("d2-ctc-run")
vol = modal.Volume.from_name("d2-ctc", create_if_missing=True)
nv_image = modal.Image.from_id("im-FrdHoxT34hE1rY2Um3WktU")      # D1 NVIDIA runner image (python 3.11 + requests)
mg_image = modal.Image.from_id("im-Dez2Ud2k1vV6ENXjYIWzG8")      # MedGemma-1.5-4B image (weights baked in, offline)
NV = dict(image=nv_image, volumes={"/vol": vol}, cpu=0.25, memory=1024, timeout=86400)
MG = dict(image=mg_image, volumes={"/vol": vol}, gpu="A10G", timeout=6 * 3600)


def _now():
    return dt.datetime.now(dt.UTC)


def _sync(out, dest="/vol/out"):
    os.makedirs(dest, exist_ok=True)
    for f in glob.glob(out + "/*"):
        b = os.path.basename(f); shutil.copy(f, dest + "/" + b + ".tmp"); os.replace(dest + "/" + b + ".tmp", dest + "/" + b)
    vol.commit()


def _guard():
    now = _now()
    if now < START - dt.timedelta(minutes=10): return "early"
    if now >= STOP: return "past"
    vol.reload()
    if not os.path.exists("/vol/inputs/READY"): return "not-ready"
    return None


def _prepare(out, names):
    w = "/tmp/w"; shutil.rmtree(out, ignore_errors=True); os.makedirs(w, exist_ok=True); os.makedirs(out, exist_ok=True)
    with tarfile.open("/vol/inputs/renders.tar") as t: t.extractall(w)
    shutil.copy("/vol/inputs/jobs.json", w + "/jobs.json")
    for f in glob.glob("/vol/out/*"):                                   # resume from earlier containers
        if any(n in os.path.basename(f) for n in names): shutil.copy(f, out + "/" + os.path.basename(f))
    return w


def _watch(p, out, log):
    stop = threading.Event()
    def syncer():
        while not stop.wait(600): _sync(out)
    threading.Thread(target=syncer, daemon=True).start()
    rc = p.wait(); stop.set(); log.close(); _sync(out); return rc


def _nemotron():
    g = _guard()
    if g: print("nothing done:", g); return g
    out = "/tmp/out"; tag = NEMO.replace("/", "_")
    w = _prepare(out, [tag, "run_log_nemotron"])
    shutil.copy("/vol/inputs/run_d1_pipelined.py", w + "/run.py")
    stop_at = min(STOP, _now() + dt.timedelta(hours=23))
    log = open(out + "/run_log_nemotron.txt", "a")
    p = subprocess.Popen([sys.executable, w + "/run.py", w + "/jobs.json", out, NEMO, "3", stop_at.isoformat()], stdout=log, stderr=subprocess.STDOUT)
    rc = _watch(p, out, log)
    tail = open(out + "/run_log_nemotron.txt").read()[-400:]; print("runner exit", rc, "| log tail:", tail)
    if "ALL_DONE" in tail: return "done"
    if _now() < STOP - dt.timedelta(minutes=30): nemotron_continue.spawn(); return "continued"
    return "stopped-at-limit"


def _medgemma():
    g = _guard()
    if g: print("nothing done:", g); return g
    out = "/tmp/out"; name = "results_google_medgemma-1.5-4b-it.jsonl"
    w = _prepare(out, [name, "run_log_medgemma"])
    shutil.copy("/vol/inputs/medgemma_d1.py", w + "/mg.py")
    log = open(out + "/run_log_medgemma.txt", "a")
    p = subprocess.Popen([sys.executable, w + "/mg.py", w + "/jobs.json", "/vol/inputs/renders.tar", out + "/" + name],
                         stdout=log, stderr=subprocess.STDOUT, cwd=w)
    rc = _watch(p, out, log)
    tail = open(out + "/run_log_medgemma.txt").read()[-300:]; print("medgemma exit", rc, "| log tail:", tail)
    if "DONE" in tail: return "done"
    if _now() < STOP - dt.timedelta(minutes=30): medgemma_continue.spawn(); return "continued"
    return "stopped-at-limit"


@app.function(schedule=modal.Cron("5 0 1 12 *"), **NV)
def nemotron_scheduled():
    if _now().year != 2026: print("schedule fired outside 2026; nothing done"); return "wrong-year"
    return _nemotron()


@app.function(**NV)
def nemotron_continue():
    return _nemotron()


@app.function(schedule=modal.Cron("5 0 1 12 *"), **MG)
def medgemma_scheduled():
    if _now().year != 2026: print("schedule fired outside 2026; nothing done"); return "wrong-year"
    return _medgemma()


@app.function(**MG)
def medgemma_continue():
    return _medgemma()


@app.function(image=nv_image, volumes={"/vol": vol}, cpu=0.25, memory=1024)
def smoke():
    """No model calls. Checks the NVIDIA image, key presence (boolean only) and the uploaded inputs."""
    import json, requests  # noqa: F401
    vol.reload()
    ins = sorted(os.listdir("/vol/inputs")) if os.path.exists("/vol/inputs") else []
    r = {"python": sys.version.split()[0], "key_present": bool(os.environ.get("NVIDIA_API_KEY")), "inputs": ins}
    if "jobs.json" in ins:
        J = json.load(open("/vol/inputs/jobs.json")); r["jobs"] = len(J); r["patients"] = len({j["case_id"] for j in J})
        with tarfile.open("/vol/inputs/renders.tar") as t: names = set(t.getnames())
        r["renders"] = sum(n.endswith(".jpg") for n in names); r["all_images_present"] = all(j["image"] in names for j in J)
    for f in ("run_d1_pipelined.py", "medgemma_d1.py"):
        if f in ins: r[f + "_compiles"] = subprocess.run([sys.executable, "-m", "py_compile", "/vol/inputs/" + f]).returncode == 0
    print(r); return r


@app.function(image=mg_image, cpu=0.25, memory=2048)
def smoke_medgemma():
    """No GPU, no model load: checks that the MedGemma image has torch/transformers and the offline weights."""
    import torch, transformers  # noqa: F401
    snaps = glob.glob("/opt/hf/hub/models--google--medgemma-1.5-4b-it/snapshots/*")
    r = {"torch": torch.__version__, "transformers": transformers.__version__, "snapshot": [os.path.basename(s) for s in snaps],
         "safetensors": sum(len(glob.glob(s + "/*.safetensors")) for s in snaps), "offline": os.environ.get("HF_HUB_OFFLINE")}
    print(r); return r
