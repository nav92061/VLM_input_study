"""Single-series render (coronal + axial) and field defects for protocols B1/B1a/B1b and D1."""
import json, numpy as np
from PIL import Image, ImageDraw, ImageFont
WL, WW = -300, 1400; MM = 1.4
try: FONT = ImageFont.load_default(size=15)
except TypeError: FONT = ImageFont.load_default()
FIELDS = ["clean", "coverage", "thickness", "fov", "laterality"]
def gray(a): return (np.clip((a.astype(np.float32) - (WL - WW / 2)) / WW, 0, 1) * 255).astype(np.uint8)
def load(p):
    d = np.load(p, allow_pickle=False)
    return dict(cor=d["cor"], ax=d["ax"], z=d["z"], dx=float(d["dx"]), dy=float(d["dy"]), thick=float(d["thick"]),
                meta=json.loads(str(d["meta"])))
def lung_rows(cor):
    body = cor > -500
    inside = np.maximum.accumulate(body, 1) & np.maximum.accumulate(body[:, ::-1], 1)[:, ::-1]
    return np.flatnonzero(((cor < -500) & inside).mean(1) >= 0.05)
def body_cols(ax):
    c = np.flatnonzero((ax > -500).mean(0) > 0.02); return int(c.min()), int(c.max())
def sample(rng):
    return dict(coverage=dict(frac=float(rng.uniform(0.20, 0.40)), side=str(rng.choice(["inferior", "superior"]))),
                fov=dict(frac=float(rng.uniform(0.10, 0.25))))
def apply(s, field, p):
    """Returns the edited series and the true values of the edited quantity (ground truth)."""
    s = dict(s); cor, z, ax = s["cor"], s["z"], s["ax"]; sp = float(np.median(np.diff(z)))
    truth = dict(spacing=sp, z_min=float(z.min()), z_max=float(z.max()), n=len(z), fov_mm=float(ax.shape[1] * s["dx"]), flipped=False)
    if field == "clean": return s, truth
    if field == "coverage":
        lr = lung_rows(cor); lo, hi = int(lr.min()), int(lr.max()); k = int(round((hi - lo + 1) * p["frac"]))
        keep = np.arange(len(z)) >= lo + k if p["side"] == "inferior" else np.arange(len(z)) <= hi - k
        s.update(cor=cor[keep], z=z[keep]); truth.update(z_min=float(z[keep].min()), z_max=float(z[keep].max()), n=int(keep.sum()),
                                                         lung_missing_frac=k / (hi - lo + 1)); return s, truth
    if field == "thickness":
        m = max(2, int(round(5.0 / sp))); n = len(z) // m * m
        s.update(cor=cor[:n].reshape(-1, m, cor.shape[1]).mean(1).astype(np.int16), z=z[:n].reshape(-1, m).mean(1))
        truth.update(spacing=m * sp, n=n // m); return s, truth
    if field == "fov":
        a, b = body_cols(ax); k = int(round((b - a) * p["frac"])); c0, c1 = a + k, b - k
        s.update(ax=ax[:, c0:c1 + 1], cor=cor[:, c0:c1 + 1]); truth.update(fov_mm=float((c1 - c0 + 1) * s["dx"]), body_cut_frac=p["frac"]); return s, truth
    if field == "laterality":
        s.update(ax=ax[:, ::-1].copy(), cor=cor[:, ::-1].copy()); truth.update(flipped=True); return s, truth
    raise ValueError(field)
def render(s):
    ax, cor, z, dx, dy = s["ax"], s["cor"], s["z"], s["dx"], s["dy"]
    th = float(np.median(np.abs(np.diff(z)))) if len(z) > 1 else 1.0
    a = Image.fromarray(gray(ax)).resize((max(1, int(round(ax.shape[1] * dx / MM))), max(1, int(round(ax.shape[0] * dy / MM)))))
    order = np.argsort(-z); zz = z[order]
    ci = Image.fromarray(gray(cor[order])).resize((max(1, int(round(cor.shape[1] * dx / MM))), max(1, int(round(len(z) * th / MM)))), Image.NEAREST)
    lm, gap, top = 66, 24, 34; H = max(a.size[1], ci.size[1])
    cv = Image.new("L", (lm + ci.size[0] + gap + a.size[0] + 12, H + top + 34), 90); d = ImageDraw.Draw(cv)
    cv.paste(ci, (lm, top)); x2 = lm + ci.size[0] + gap; cv.paste(a, (x2, top))
    d.text((lm + ci.size[0] // 2 - 30, 8), "Coronal", fill=255, font=FONT); d.text((x2 + a.size[0] // 2 - 20, 8), "Axial", fill=255, font=FONT)
    for x0, w in ((lm, ci.size[0]), (x2, a.size[0])):
        d.text((x0 + 4, top + 4), "R", fill=255, font=FONT); d.text((x0 + w - 14, top + 4), "L", fill=255, font=FONT)
    ztop, zbot, h = zz[0], zz[-1], ci.size[1]
    for zt in np.arange(np.floor(ztop / 50) * 50, zbot, -50):
        y = top + int(round((ztop - zt) / (ztop - zbot + 1e-6) * h)); d.line((lm - 8, y, lm - 1, y), fill=255)
        d.text((4, y - 8), f"{int(zt)}", fill=255, font=FONT)
    d.text((4, top + h + 4), "z (mm)", fill=255, font=FONT)
    bar = int(round(50 / MM)); y = top + H + 20; d.line((x2, y, x2 + bar, y), fill=255, width=3); d.text((x2 + bar + 6, y - 9), "50 mm", fill=255, font=FONT)
    return cv.convert("RGB")
