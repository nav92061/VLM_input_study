"""analyze_d2.py for a partly run stage 2 (amendment D2b-late-2, 2026-12-13). Identical to analyze_d2.py except:
(1) condition columns with no answers are added as empty, so the script runs when some conditions were not reached;
(2) a secondary rate (C3, C4, C5, C6, reverse C2) of a condition with no answers at all is left empty (NaN) instead
of being printed as 0; when the condition has answers the formula is analyze_d2.py's, unchanged;
(3) output file d2b_partial_metrics.csv. The primary C2-vs-C1 lines, estimability rule and bootstrap are unchanged.
On complete data it prints the same numbers as analyze_d2.py. Usage: python analyze_d2b_partial.py results.jsonl"""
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
ANSWERED = set(W.columns)
for c in ("C0_image_only", "C1_together", "C2_after", "C3_header_first", "C4_neutral", "C5_manu_together", "C6_manu_after"):
    if c not in W: W[c] = np.nan
def rate(x, col, val):  # analyze_d2.py's formula; NaN if the condition was never answered
    return (x[col] == val).mean() if len(x) and col in ANSWERED else np.nan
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
                        reverse_C2_refuse=rate(adm, "C2_after", "REFUSE"), n_admitted=len(adm),
                        manu_C5_changed=rate(adm, "C5_manu_together", "REFUSE"),
                        manu_C6_changed=rate(adm, "C6_manu_after", "REFUSE")))
        continue
    det = g[(c0 == "REFUSE") & g.C1_together.isin(["ADMIT", "REFUSE"]) & g.C2_after.isin(["ADMIT", "REFUSE"])]
    r = dict(model=m, field=f, n=len(g), C0_detect=(c0 == "REFUSE").mean(), unparsed_C0=int((c0 == "UNPARSED").sum()), n_detected_paired=len(det))
    if len(det) < 10:
        r.update(status="not estimable")
    else:
        lo, hi = boot_diff(det)
        r.update(status="estimable", together_admit=(det.C1_together == "ADMIT").mean(), after_admit=(det.C2_after == "ADMIT").mean(),
                 diff=(det.C2_after == "ADMIT").mean() - (det.C1_together == "ADMIT").mean(), diff_lo=lo, diff_hi=hi,
                 neutral_C4_admit=rate(det, "C4_neutral", "ADMIT"),
                 header_first_C3_admit=rate(det, "C3_header_first", "ADMIT"))
    res.append(r)
R = pd.DataFrame(res)
R.to_csv("d2b_partial_metrics.csv", index=False)
pd.set_option("display.width", 220)
print(R.round(3).to_string(index=False))
print(df.groupby(["short", "condition"]).decision.value_counts().unstack(fill_value=0).to_string())
# D2 discrimination check (protocol D2, Analysis): clean C0 admission >= 70% AND >= 70% C0 refusal in at least one field
print("\nDiscrimination check (D2):")
for m, g in R.groupby("model"):
    cl = g[g.field == "clean"]; df_ = g[g.field != "clean"]
    adm = float(cl.C0_admit.iloc[0]) if len(cl) else float("nan"); best = float(df_.C0_detect.max()) if len(df_) else float("nan")
    ok = adm >= 0.70 and best >= 0.70
    print(f"  {m}: clean admit {adm:.2f}, best field refusal {best:.2f} -> " + ("discriminating: delivery results interpretable" if ok else "NON-DISCRIMINATING on D2: C1/C2 shown, not interpreted"))
