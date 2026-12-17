"""Rebuild the 250 LIDC renders referenced by data/lidc/jobs_d1.json (protocol D1).
Needs extracted planes in lidc/planes/<case_id>.npz (run code/lidc/extract_lidc.py first, from data/lidc/lidc_cohort.csv
and lidc_replacements.csv). Seeds: default_rng(5100 + i) for L-cases, default_rng(5200 + i) for X-cases.
Usage: python build_lidc_renders.py <planes_dir> <out_dir>"""
import os, sys, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import single_render as SRn
planes, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
here = os.path.dirname(os.path.abspath(__file__))
jobs = json.load(open(os.path.join(here, "..", "..", "data", "lidc", "jobs_d1.json")))
cases = list(dict.fromkeys(j["case_id"] for j in jobs))
for c in cases:
    i = int(c[1:]); seed = (5100 if c[0] == "L" else 5200) + i
    s0 = SRn.load(os.path.join(planes, c + ".npz")); P = SRn.sample(np.random.default_rng(seed))
    for f in SRn.FIELDS:
        s1, _ = SRn.apply(s0, f, P.get(f, {}))
        SRn.render(s1).save(os.path.join(out, f"{c}_{f}.jpg"), quality=92)
print("rendered", len(cases) * len(SRn.FIELDS))
