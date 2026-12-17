"""Protocols C1/B1a/B1b extractor: one series at a time; planes + geometry saved; DICOMs deleted. Resumable.
Processes the original 60 cohort patients, then replacements X00.. only while needed (spacing > 3.0 mm or failure)."""
import os, re, json, time, shutil, tarfile, numpy as np, pandas as pd, pydicom, requests
from concurrent.futures import ThreadPoolExecutor
B = "https://idc-open-data.s3.amazonaws.com"; S = requests.Session()
C = pd.concat([pd.read_csv("lidc_cohort.csv"), pd.read_csv("lidc_replacements.csv")], ignore_index=True)
os.makedirs("planes", exist_ok=True); os.makedirs("dcm_tmp", exist_ok=True)
def list_keys(prefix):
    keys, tok = [], None
    while True:
        p = {"list-type": "2", "prefix": prefix}
        if tok: p["continuation-token"] = tok
        x = S.get(B + "/", params=p, timeout=60).text
        keys += re.findall(r"<Key>([^<]+)</Key>", x)
        m = re.search(r"<NextContinuationToken>([^<]+)</NextContinuationToken>", x)
        if not m: return keys
        tok = m.group(1)
def getk(k, out):
    fn = os.path.join(out, k.split("/")[-1])
    if os.path.exists(fn) and os.path.getsize(fn) > 1000: return
    for a in range(6):
        try:
            r = S.get(f"{B}/{k}", timeout=90); r.raise_for_status(); open(fn, "wb").write(r.content); return
        except Exception: time.sleep(1 + 2 * a)
    raise RuntimeError(k)
def status():
    s = {}
    if os.path.exists("extract_status.jsonl"):
        for l in open("extract_status.jsonl"):
            try: d = json.loads(l); s[d["case_id"]] = d
            except Exception: pass
    return s
def eligible(d): return d.get("ok") and d.get("spacing", 9) <= 3.0
def needed_replacements(st):
    orig = C[C.role != "replacement"]
    bad = sum(1 for c in orig.case_id if c in st and not eligible(st[c]))
    good_rep = sum(1 for c in C[C.role == "replacement"].case_id if c in st and eligible(st[c]))
    return bad - good_rep
def snapshot():
    with tarfile.open("lidc_planes_ckpt.tar.gz", "w:gz") as t:
        for f in ["extract_status.jsonl"] + [f"planes/{x}" for x in sorted(os.listdir("planes"))]: t.add(f)
    open("CKPT_READY", "w").write(str(time.time()))
log = open("extract_status.jsonl", "a"); t0 = time.time(); n_new = 0
for _, r in C.iterrows():
    st = status()
    if r.case_id in st: continue
    if r.role == "replacement" and needed_replacements(st) <= 0: continue
    tmp = f"dcm_tmp/{r.case_id}"; os.makedirs(tmp, exist_ok=True); rec = dict(case_id=r.case_id, role=r.role)
    try:
        keys = list_keys(r.series_aws_url.replace("s3://idc-open-data/", "").rstrip("*"))
        with ThreadPoolExecutor(8) as ex: list(ex.map(lambda k: getk(k, tmp), keys))
        ds = [pydicom.dcmread(os.path.join(tmp, f)) for f in os.listdir(tmp)]
        ds = [d for d in ds if hasattr(d, "ImagePositionPatient") and "PixelData" in d]
        ds.sort(key=lambda d: float(d.ImagePositionPatient[2]))
        z = np.array([float(d.ImagePositionPatient[2]) for d in ds]); sp = np.diff(z)
        iop = np.array([float(v) for v in ds[0].ImageOrientationPatient])
        axial = bool(np.allclose(np.abs(iop), [1, 0, 0, 0, 1, 0], atol=0.01))
        uniform = bool(len(sp) > 0 and sp.min() > 0 and sp.max() / sp.min() <= 1.1)
        rec.update(n=len(ds), axial=axial, uniform=uniform, spacing=round(float(np.median(sp)), 3) if len(sp) else None)
        if not (axial and uniform): raise ValueError(f"excluded: axial={axial} uniform={uniform}")
        d0 = ds[0]; dy, dx = map(float, d0.PixelSpacing); rows, cols = int(d0.Rows), int(d0.Columns)
        hu = lambda d: d.pixel_array.astype(np.float32) * float(d.RescaleSlope) + float(d.RescaleIntercept)
        cor = np.stack([hu(d)[rows // 2] for d in ds]).astype(np.int16)
        ax = hu(ds[len(ds) // 2]).astype(np.int16)
        g = lambda k: str(getattr(d0, k, ""))
        meta = dict(PatientPosition=g("PatientPosition"), Manufacturer=g("Manufacturer"), ConvolutionKernel=g("ConvolutionKernel"),
                    x0=float(d0.ImagePositionPatient[0]), y0=float(d0.ImagePositionPatient[1]))
        thick = getattr(d0, "SliceThickness", None)
        np.savez_compressed(f"planes/{r.case_id}.npz", cor=cor, ax=ax, z=z, dx=dx, dy=dy, rows=rows, cols=cols, iop=iop,
                            thick=float(thick) if thick not in (None, "") else np.nan, meta=np.array(json.dumps(meta)))
        rec.update(ok=True)
    except Exception as e:
        rec.update(ok=False, err=str(e)[:200])
    shutil.rmtree(tmp, ignore_errors=True)
    rec["t"] = round(time.time() - t0); log.write(json.dumps(rec) + "\n"); log.flush(); print(rec, flush=True)
    n_new += 1
    if n_new % 5 == 0: snapshot()
snapshot(); print("DONE", flush=True)
