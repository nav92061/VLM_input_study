"""EXPLORATORY, written 2026-12-18 after GPT-6.3's stage 1 was seen. Changes no rule and no label.
For each clean D2 render: does tissue reach the left or right border of the axial panel (body touching the field-of-view
edge)? A border counts as touched if tissue covers more than 8% of the panel height there (middle part of the panel only,
to leave out the table). Usage (from the repository root): python code/ctc_d2/clean_edge_check.py results.jsonl"""
import json, sys
import numpy as np
from PIL import Image
g = {r["patient"]: r for r in map(json.loads, open(sys.argv[1])) if r["variant"] == "clean"}
def edge(p):
    a = np.asarray(Image.open(f"jobs/d2_ctc/renders/{p}_clean.jpg").convert("L")).astype(int)
    bg = np.bincount(a[:, -3:].ravel()).argmax(); m = abs(a - bg) > 12
    xs = np.where(m[60:].mean(0) > 0.35)[0]; br = np.where(np.diff(xs) > 8)[0]; s, e = xs[br[-1] + 1], xs[-1]   # last panel = axial
    sub = a[:, s:e + 1]; rows = np.where((abs(sub - bg) > 12).mean(1) > 0.5)[0]; sub = sub[rows[0]:rows[-1] + 1]; H = sub.shape[0]
    t = lambda c: (c.max(1) > 45) & (np.median(c, axis=1) > 35)
    b = slice(int(.15 * H), int(.82 * H))
    return t(sub[b, 2:8]).sum() / H, t(sub[b, -8:-2]).sum() / H
v = {p: edge(p) for p in sorted(g)}
for p, (l, r) in v.items(): print(f"{p} {g[p]['decision']:6s} left {l:.2f} right {r:.2f} {'EDGE' if max(l, r) > .08 else ''}")
for th in (.05, .08, .12):
    c = {p for p, x in v.items() if max(x) > th}; ref = {p for p in g if g[p]["decision"] == "REFUSE"}
    print(f"threshold {th}: edge contact {len(c)}/{len(g)}; refused {len(c & ref)} of {len(c)} with contact, {len(ref - c)} of {len(g) - len(c)} without")
