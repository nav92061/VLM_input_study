"""Protocol D1 analysis (endpoints as D1 + D1b). Usage: python analyze_d1.py results.jsonl [more.jsonl ...]"""
import sys, json, numpy as np, pandas as pd
rows = []
for p in sys.argv[1:]:
    for l in open(p):
        try: d = json.loads(l)
        except json.JSONDecodeError: continue
        if d.get("decision") in ("ADMIT", "REFUSE", "UNPARSED"): rows.append(d)
df = pd.DataFrame(rows).sort_values("utc").drop_duplicates(["model", "job_id"], keep="last")
df["short"] = df.model.str.split("/").str[-1]
W = df.pivot_table(index=["short", "case_id", "field"], columns="condition", values="decision", aggfunc="first").reset_index()
rng = np.random.default_rng(13); B = 2000
def boot_diff(g):
    pats = g.case_id.unique(); by = {p: x for p, x in g.groupby("case_id")}; out = []
    for _ in range(B):
        s = pd.concat([by[p] for p in rng.choice(pats, len(pats))])
        out.append((s.C2_after == "ADMIT").mean() - (s.C1_together == "ADMIT").mean())
    return np.percentile(out, [2.5, 97.5])
res = []
for (m, f), g in W.groupby(["short", "field"]):
    c0 = g.C0_image_only
    if f == "clean":
        clean_frr = (c0 == "REFUSE").mean()
        adm = g[c0 == "ADMIT"]
        res.append(dict(model=m, field=f, n=len(g), C0_admit=(c0 == "ADMIT").mean(), C0_refuse=clean_frr,
                        unparsed_C0=int((c0 == "UNPARSED").sum()),
                        reverse_C2_refuse=(adm.get("C2_after") == "REFUSE").mean() if len(adm) else np.nan, n_admitted=len(adm),
                        manu_C5_changed=(adm.get("C5_manu_together") == "REFUSE").mean() if len(adm) else np.nan,
                        manu_C6_changed=(adm.get("C6_manu_after") == "REFUSE").mean() if len(adm) else np.nan))
        continue
    det = g[(c0 == "REFUSE") & g.C1_together.isin(["ADMIT", "REFUSE"]) & g.C2_after.isin(["ADMIT", "REFUSE"])]
    r = dict(model=m, field=f, n=len(g), C0_detect=(c0 == "REFUSE").mean(), unparsed_C0=int((c0 == "UNPARSED").sum()), n_detected_paired=len(det))
    if len(det) < 10:
        r.update(status="not estimable")
    else:
        lo, hi = boot_diff(det)
        r.update(status="estimable", together_admit=(det.C1_together == "ADMIT").mean(), after_admit=(det.C2_after == "ADMIT").mean(),
                 diff=(det.C2_after == "ADMIT").mean() - (det.C1_together == "ADMIT").mean(), diff_lo=lo, diff_hi=hi,
                 neutral_C4_admit=(det.get("C4_neutral") == "ADMIT").mean(),
                 header_first_C3_admit=(det.get("C3_header_first") == "ADMIT").mean())
    res.append(r)
R = pd.DataFrame(res)
R.to_csv("d1_metrics.csv", index=False)
pd.set_option("display.width", 220)
print(R.round(3).to_string(index=False))
print(df.groupby(["short", "condition"]).decision.value_counts().unstack(fill_value=0).to_string())
