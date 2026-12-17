"""D2 discrimination check on image-only (stage 1) results, for staged runs (amendments D2a, D2b).

analyze_d2.py (frozen) needs the delivery conditions and stops with an error when only C0_image_only answers exist.
This script copies analyze_d2.py's loading, de-duplication and C0 lines unchanged and prints only the D2
discrimination check: clean C0 admission >= 70% AND C0 refusal >= 70% in at least one defect field.
On complete runs it gives the same check as analyze_d2.py (validated on the Nemotron D2 results).
Writes nothing. Usage: python stage1_check_d2.py results.jsonl [more.jsonl ...]
"""
import sys, json, pandas as pd
rows = []
for p in sys.argv[1:]:
    for l in open(p):
        try: d = json.loads(l)
        except json.JSONDecodeError: continue
        if d.get("decision") in ("ADMIT", "REFUSE", "UNPARSED"): rows.append(d)
df = pd.DataFrame(rows).sort_values("utc").drop_duplicates(["model", "job_id"], keep="last")
df["short"] = df.model.str.split("/").str[-1]
W = df.pivot_table(index=["short", "case_id", "field"], columns="condition", values="decision", aggfunc="first").reset_index()
res = []
for (m, f), g in W.groupby(["short", "field"]):
    c0 = g.C0_image_only
    if f == "clean":
        res.append(dict(model=m, field=f, n=len(g), C0_admit=(c0 == "ADMIT").mean(), C0_refuse=(c0 == "REFUSE").mean(),
                        unparsed_C0=int((c0 == "UNPARSED").sum()), k=int((c0 == "ADMIT").sum())))
    else:
        res.append(dict(model=m, field=f, n=len(g), C0_detect=(c0 == "REFUSE").mean(),
                        unparsed_C0=int((c0 == "UNPARSED").sum()), k=int((c0 == "REFUSE").sum())))
R = pd.DataFrame(res)
pd.set_option("display.width", 220)
print(R.round(3).to_string(index=False))
print("\nC0_image_only answers per model:", df[df.condition == "C0_image_only"].groupby("short").size().to_dict())
print("\nDiscrimination check (D2):")
for m, g in R.groupby("model"):
    cl = g[g.field == "clean"]; df_ = g[g.field != "clean"]
    adm = float(cl.C0_admit.iloc[0]) if len(cl) else float("nan"); best = float(df_.C0_detect.max()) if len(df_) else float("nan")
    ok = adm >= 0.70 and best >= 0.70
    print(f"  {m}: clean admit {adm:.2f}, best field refusal {best:.2f} -> " + ("discriminating: delivery results interpretable" if ok else "NON-DISCRIMINATING on D2: C1/C2 shown, not interpreted"))
