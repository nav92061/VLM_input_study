"""Protocol C2 extractor: CT colonography supine + prone series per patient, in memory (no DICOM written to disk).
Draws patients with default_rng(4343) until 50 pass the checks. Resumable (extract_status.jsonl).
Usage: python extract_ctc.py ctc_series_all.csv outdir"""
import os, re, io, sys, json, time, numpy as np, pandas as pd, pydicom, requests
from concurrent.futures import ThreadPoolExecutor
B = "https://idc-open-data.s3.amazonaws.com"; S = requests.Session()
src, out = sys.argv[1], sys.argv[2]; os.makedirs(out + "/planes", exist_ok=True)
NEED = 50
x = pd.read_csv(src)
d = x.SeriesDescription.fillna("").str.upper()
c = x[(x.Modality == "CT") & (x.instanceCount >= 150) & ~d.str.contains("SCOUT|TOPO|SURVIEW|FLIP|LOCAL|DOSE REPORT")].copy()
dd = c.SeriesDescription.fillna("").str.upper()
c["pos"] = ["supine" if ("SUP" in s and "PRON" not in s) else "prone" if ("PRON" in s and "SUP" not in s) else "" for s in dd]
c = c[c.pos != ""].sort_values("SeriesInstanceUID")
pts = sorted(p for p, g in c.groupby("PatientID") if {"supine", "prone"} <= set(g.pos))
perm = [pts[i] for i in np.random.default_rng(4343).permutation(len(pts))]
print("eligible patients", len(pts), flush=True)

def list_keys(prefix):
    keys, tok = [], None
    while True:
        p = {"list-type": "2", "prefix": prefix}
        if tok: p["continuation-token"] = tok
        t = S.get(B + "/", params=p, timeout=60).text
        keys += re.findall(r"<Key>([^<]+)</Key>", t)
        m = re.search(r"<NextContinuationToken>([^<]+)</NextContinuationToken>", t)
        if not m: return keys
        tok = m.group(1)

def getk(k):
    for a in range(6):
        try:
            r = S.get(f"{B}/{k}", timeout=90); r.raise_for_status(); return r.content
        except Exception: time.sleep(1 + 2 * a)
    raise RuntimeError(k)

def series(url):
    keys = list_keys(url.replace("s3://idc-open-data/", "").rstrip("*"))
    with ThreadPoolExecutor(16) as ex: raw = list(ex.map(getk, keys))
    ds = [pydicom.dcmread(io.BytesIO(b)) for b in raw]; del raw
    ds = [q for q in ds if hasattr(q, "ImagePositionPatient") and "PixelData" in q]
    ds.sort(key=lambda q: float(q.ImagePositionPatient[2]))
    z = np.array([float(q.ImagePositionPatient[2]) for q in ds]); sp = np.diff(z)
    iop = np.array([float(v) for v in ds[0].ImageOrientationPatient])
    axial = bool(np.allclose(np.abs(iop), [1, 0, 0, 0, 1, 0], atol=0.01))
    uniform = bool(len(sp) > 0 and sp.min() > 0 and sp.max() / sp.min() <= 1.1)
    info = dict(n=len(ds), axial=axial, uniform=uniform, spacing=round(float(np.median(sp)), 3) if len(sp) else None)
    if not (axial and uniform): raise ValueError(f"excluded: axial={axial} uniform={uniform}")
    if info["spacing"] > 3.0: raise ValueError(f"excluded: spacing {info['spacing']}")
    d0 = ds[0]; dy, dx = map(float, d0.PixelSpacing); rows = int(d0.Rows)
    fc, fr = iop[0] < 0, iop[4] < 0                       # reorient: patient right on image left, anterior at top
    def hu(q):
        a = q.pixel_array.astype(np.float32) * float(q.RescaleSlope) + float(q.RescaleIntercept)
        if fr: a = a[::-1]
        if fc: a = a[:, ::-1]
        return a
    ax = hu(ds[len(ds) // 2]).astype(np.int16)
    yb = np.flatnonzero((ax > -500).mean(1) > 0.02)            # body rows on the mid-axial slice (table excluded by width)
    FR = (0.40, 0.45, 0.50, 0.55, 0.60, 0.65, 0.70)             # coronal planes at these fractions of the body's AP depth
    rows_c = [int(round(yb.min() + f * (yb.max() - yb.min()))) for f in FR]; yc = rows_c[2]
    sl = [hu(q) for q in ds]
    cors = np.stack([np.stack([a[r] for a in sl]) for r in rows_c]).astype(np.int16); del sl
    cor = cors[2]
    ax_top = hu(ds[int(0.975 * (len(ds) - 1))]).astype(np.int16); ax_bot = hu(ds[int(0.05 * (len(ds) - 1))]).astype(np.int16)
    g = lambda k: str(getattr(d0, k, ""))
    meta = dict(PatientPosition=g("PatientPosition"), Manufacturer=g("Manufacturer"), ConvolutionKernel=g("ConvolutionKernel"),
                SeriesDescription=g("SeriesDescription"), flipped_rows=bool(fr), flipped_cols=bool(fc))
    th = getattr(d0, "SliceThickness", None)
    return dict(cor=cor, cors=cors, cor_fracs=np.array(FR), ax=ax, ax_top=ax_top, ax_bot=ax_bot, coronal_row=yc, z=z, dx=dx, dy=dy, iop=iop, thick=float(th) if th not in (None, "") else np.nan, meta=meta), info

def coverage_ok(s):
    """Lung bases in the top slice (air < -900 HU in the posterior half of the body on both sides, >= 2% of each
    quarter) and proximal femurs in the bottom slice (bone > 250 HU in both outer thirds of the body)."""
    def box(a):
        m = a > -500; ys = np.flatnonzero(m.mean(1) > 0.02); xs = np.flatnonzero(m.mean(0) > 0.02)
        return ys.min(), ys.max(), xs.min(), xs.max()
    a = s["ax_top"]; y0, y1, x0, x1 = box(a); ym, xm = (y0 + y1) // 2, (x0 + x1) // 2
    air = a < -900
    lr = [float(air[ym:y1 + 1, x0:xm].mean()), float(air[ym:y1 + 1, xm:x1 + 1].mean())]
    b = s["ax_bot"]; y0, y1, x0, x1 = box(b); w = (x1 - x0) // 3
    bone = [bool((b[y0:y1 + 1, x0:x0 + w] > 250).any()), bool((b[y0:y1 + 1, x1 - w:x1 + 1] > 250).any())]
    return bool(min(lr) >= 0.02 and all(bone)), dict(lung_post_r=round(lr[0], 3), lung_post_l=round(lr[1], 3), femur_r=bone[0], femur_l=bone[1])

stat_p = out + "/extract_status.jsonl"
st = {}
if os.path.exists(stat_p):
    for l in open(stat_p): q = json.loads(l); st[q["PatientID"]] = q
log = open(stat_p, "a"); t0 = time.time()
i = 0
while i < len(perm):
    pid = perm[i]
    n_ok = sum(1 for q in st.values() if q.get("ok"))
    if n_ok >= NEED: break
    if pid in st: i += 1; continue
    g = c[c.PatientID == pid]; sup = g[g.pos == "supine"].iloc[0]; pro = g[g.pos == "prone"].iloc[0]
    cid = f"C{n_ok:02d}"
    rec = dict(PatientID=pid, draw_index=i, supine_uid=sup.SeriesInstanceUID, prone_uid=pro.SeriesInstanceUID,
               supine_desc=sup.SeriesDescription, prone_desc=pro.SeriesDescription, Manufacturer=sup.Manufacturer)
    try:
        s, info_s = series(sup.series_aws_url); rec["supine"] = info_s
        if s["meta"]["PatientPosition"] not in ("HFS", "FFS"): raise ValueError("supine series PatientPosition " + s["meta"]["PatientPosition"])
        ok, cv = coverage_ok(s); rec["coverage_check"] = cv
        if not ok: raise ValueError("supine series coverage check failed")
        p, info_p = series(pro.series_aws_url); rec["prone"] = info_p
        if p["meta"]["PatientPosition"] not in ("HFP", "FFP"): raise ValueError("prone series PatientPosition " + p["meta"]["PatientPosition"])
        for tag, v in (("supine", s), ("prone", p)):
            np.savez_compressed(f"{out}/planes/{cid}_{tag}.npz", cor=v["cor"], cors=v["cors"], cor_fracs=v["cor_fracs"], ax=v["ax"], ax_top=v["ax_top"], ax_bot=v["ax_bot"], coronal_row=v["coronal_row"], z=v["z"], dx=v["dx"], dy=v["dy"],
                                iop=v["iop"], thick=v["thick"], meta=np.array(json.dumps(v["meta"])))
        rec.update(ok=True, case_id=cid, pos_supine=s["meta"]["PatientPosition"], pos_prone=p["meta"]["PatientPosition"])
    except (requests.exceptions.RequestException, RuntimeError) as e:     # network/download failure: not an exclusion
        print("network error, retrying this patient in 60 s:", str(e)[:120], flush=True); time.sleep(60); continue
    except Exception as e:
        rec.update(ok=False, err=str(e)[:200])
    rec["t"] = round(time.time() - t0); st[pid] = rec; i += 1
    log.write(json.dumps(rec, default=str) + "\n"); log.flush(); print(rec.get("case_id", "-"), pid, rec.get("ok"), rec.get("err", ""), rec["t"], flush=True)
print("DONE", sum(1 for q in st.values() if q.get("ok")), "ok of", len(st), "drawn", flush=True)
