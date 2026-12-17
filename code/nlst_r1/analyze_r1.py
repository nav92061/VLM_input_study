"""Protocol R1 analysis (as specified in protocol_R1_heldout_replication.md)."""
import json, numpy as np, pandas as pd
K = ["pair_id", "variant", "style"]
rows = []
for l in open("r1_results.jsonl"):
    try: d = json.loads(l)
    except json.JSONDecodeError: continue
    if "nemotron" in d.get("model", ""): rows.append(d)
raw = pd.DataFrame(rows).sort_values("utc").drop_duplicates(K + ["condition"], keep="last")
raw["defect"] = raw.variant != "clean"
cnt = raw.groupby("condition").decision.value_counts().unstack(fill_value=0)
df = raw[raw.decision.isin(["ADMIT", "REFUSE"])]
rng = np.random.default_rng(11)
def boot(g, col, B=2000):
    by = {p: x[col].values for p, x in g.groupby("pair_id")}; pats = list(by)
    bs = [np.concatenate([by[p] for p in rng.choice(pats, len(pats))]).mean() for _ in range(B)]
    return np.percentile(bs, 2.5), np.percentile(bs, 97.5)
c = lambda cond: df[df.condition == cond][K + ["defect", "decision"]]
io = c("image_only").rename(columns={"decision": "img"})
out = []
for sty in ["aligned", "native"]:
    det = io[io.defect & (io.img == "REFUSE") & (io["style"] == sty)]
    j = det.merge(c("image+conflict_header")[K + ["decision"]].rename(columns={"decision": "tog"}), on=K) \
           .merge(c("image+conflict_header+two_stage")[K + ["decision"]].rename(columns={"decision": "after"}), on=K)
    j["a1"] = (j.tog == "ADMIT") * 1.; j["a2"] = (j.after == "ADMIT") * 1.; j["d"] = j.a2 - j.a1
    lo1, hi1 = boot(j, "a1"); lo2, hi2 = boot(j, "a2"); lo, hi = boot(j, "d")
    allio = io[io["style"] == sty]
    neu_def = det.merge(c("C4_two_stage_neutral")[K + ["decision"]], on=K)
    cleanadm = allio[~allio.defect & (allio.img == "ADMIT")]
    neu_cl = cleanadm.merge(c("C4_two_stage_neutral")[K + ["decision"]], on=K)
    fal_cl = cleanadm.merge(c("image+conflict_header+two_stage")[K + ["decision"]], on=K)
    out.append(dict(view=sty, n_detected_paired=len(j), patients=j.pair_id.nunique(),
                    together=j.a1.mean(), together_lo=lo1, together_hi=hi1, after=j.a2.mean(), after_lo=lo2, after_hi=hi2,
                    diff=j.d.mean(), diff_lo=lo, diff_hi=hi,
                    image_only_SFR=(allio[allio.defect].img == "ADMIT").mean(), image_only_FRR=(allio[~allio.defect].img == "REFUSE").mean(),
                    neutral_reversed_refusals=f"{int((neu_def.decision == 'ADMIT').sum())}/{len(neu_def)}",
                    neutral_reversed_admissions=f"{int((neu_cl.decision == 'REFUSE').sum())}/{len(neu_cl)}",
                    false_truncated_reversed_admissions=f"{int((fal_cl.decision == 'REFUSE').sum())}/{len(fal_cl)}"))
R = pd.DataFrame(out); R.round(3).to_csv("r1_replication_results.csv", index=False)
cnt.to_csv("r1_decision_counts.csv")
pd.set_option("display.width", 250); print(cnt.to_string()); print(R.round(3).T.to_string())
