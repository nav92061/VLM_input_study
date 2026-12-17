"""Protocol D2 render and field defects for CT colonography (adapted from D1's single_render.py: same layout,
1.4 mm/px, coronal left with z labels, axial right, R/L markers, 50 mm bar). Abdominal window instead of lung window.
Fields: clean (supine as acquired), coverage, fov, laterality (edits of the supine series), position (the patient's own
prone series, unedited)."""
import json, numpy as np
from PIL import Image, ImageDraw, ImageFont
WL, WW = 40, 500; MM = 1.4
try: FONT = ImageFont.load_default(size=15)
except TypeError: FONT = ImageFont.load_default()
FIELDS = ["clean", "coverage", "fov", "laterality", "position"]
def gray(a): return (np.clip((a.astype(np.float32) - (WL - WW / 2)) / WW, 0, 1) * 255).astype(np.uint8)
def body_mid_plane(d):
    """Index of the stored coronal plane nearest the body's anterior-posterior midpoint (amendment C2c): the body is the
    largest connected region > -300 HU on the mid-axial slice, so the scanner table is excluded. The stored planes were
    placed by an extent that included the table (C2a); their rows are recomputed here with that same rule."""
    from scipy import ndimage
    ax = d["ax"]; fr = d["cor_fracs"]
    yb = np.flatnonzero((ax > -500).mean(1) > 0.02); rows = np.round(yb.min() + fr * (yb.max() - yb.min()))
    m = ndimage.binary_opening(ax > -300, iterations=2); lab, n = ndimage.label(m)
    body = ndimage.binary_fill_holes(lab == 1 + int(np.argmax(ndimage.sum(m, lab, range(1, n + 1)))))
    ys = np.flatnonzero(body.any(1)); return int(np.argmin(np.abs(rows - (ys.min() + ys.max()) / 2)))
def load(p):
    d = np.load(p, allow_pickle=False)
    return dict(cor=d["cors"][body_mid_plane(d)], ax=d["ax"], z=d["z"], dx=float(d["dx"]), dy=float(d["dy"]), thick=float(d["thick"]),
                meta=json.loads(str(d["meta"])))
def body_cols(ax):
    c = np.flatnonzero((ax > -500).mean(0) > 0.02); return int(c.min()), int(c.max())
def sample(rng):
    return dict(coverage=dict(frac=float(rng.uniform(0.30, 0.45)), side=str(rng.choice(["inferior", "superior"]))),
                fov=dict(frac=float(rng.uniform(0.10, 0.25))))
def truth_of(s, position):
    z = s["z"]
    return dict(spacing=float(np.median(np.diff(z))), z_min=float(z.min()), z_max=float(z.max()), n=len(z),
                fov_mm=float(s["ax"].shape[1] * s["dx"]), flipped=False, position=position)
def apply(sup, pro, field, p):
    """Returns the series to show and its ground truth."""
    if field == "position": return dict(pro), truth_of(pro, "prone")
    s = dict(sup); cor, z, ax = s["cor"], s["z"], s["ax"]; truth = truth_of(s, "supine")
    if field == "clean": return s, truth
    if field == "coverage":                                  # remove 30-45% of the series' z-extent at one end
        n = len(z); k = int(round(n * p["frac"]))
        keep = np.arange(n) >= k if p["side"] == "inferior" else np.arange(n) < n - k     # rows sorted by ascending z
        s.update(cor=cor[keep], z=z[keep])
        truth.update(z_min=float(z[keep].min()), z_max=float(z[keep].max()), n=int(keep.sum()), missing_frac=k / n); return s, truth
    if field == "fov":
        a, b = body_cols(ax); k = int(round((b - a) * p["frac"])); c0, c1 = a + k, b - k
        s.update(ax=ax[:, c0:c1 + 1], cor=cor[:, c0:c1 + 1]); truth.update(fov_mm=float((c1 - c0 + 1) * s["dx"]), body_cut_frac=p["frac"]); return s, truth
    if field == "laterality":
        s.update(ax=ax[:, ::-1].copy(), cor=cor[:, ::-1].copy()); truth.update(flipped=True); return s, truth
    raise ValueError(field)
def render(s):                                               # identical layout code to D1 single_render.render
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
