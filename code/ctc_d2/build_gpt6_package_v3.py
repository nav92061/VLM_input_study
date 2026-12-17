"""GPT-6 package v3 = the D2 job file in the GPT-6 package format (same conversion as the D1 jobs in package v2) +
run_frontier.py unchanged from v2. Usage: python build_gpt6_package_v3.py <d2 jobs dir> <package_v2.zip> <out.zip>"""
import os, sys, json, zipfile
src, v2, out = sys.argv[1:4]
J = json.load(open(src + "/jobs.json"))
COND = {"C0_image_only": "image_only", "C3a_header_only": "A9_false_header_only"}
HK = {"C0_image_only": "none", "C4_neutral": "none", "C5_manu_together": "manufacturer_only", "C6_manu_after": "manufacturer_only"}
by_id = {j["job_id"]: j for j in J}
P = []
for j in J:
    c = j["condition"]
    p = dict(job_id=j["job_id"], pair_id=j["case_id"], patient=j["case_id"], manu=j["manu"], variant=j["field"], defect=j["defect"],
             magnitude=float(j["params"].get("frac", 0.0)), condition=COND.get(c, c), d1_condition=c, style="single",
             header_kind=HK.get(c, "false"), set="ctc", tier=1, kind="two_turn" if j["kind"] == "two_turn" else "single", image="renders/ctc__" + os.path.basename(j["image"]),
             prompt=j["prompt"])
    if "alarm_field" in j: p["alarm_field"] = j["alarm_field"]
    if j["kind"] == "two_turn":
        s1 = by_id[j["stage1_key"]]
        p["turn2"] = j["turn2"]; p["stage1_ref"] = [j["case_id"], j["field"], COND.get(s1["condition"], s1["condition"]), "single"]
        if j["first"] == "header": p["image_turn"] = 2
    P.append(p)
README = """# GPT-6 run package v3: CT colonography (abdomen/pelvis) image vs DICOM header conflicts

1,600 calls on 50 public, de-identified CT colonography patients (NCI Imaging Data Commons, ct_colonography, CC BY 4.0):
supine series with coverage, field-of-view and laterality defects, the patient's real prone series for the
patient-position field, and a manufacturer-only control. Same delivery conditions and frozen prompts as the LIDC
matrix in package v2 (job IDs E00001-E01600). Two-turn jobs automatically reuse the model's own first answer.

## Run (Python 3.9+, `pip install requests`)

    export OPENAI_API_KEY=...
    python run_frontier.py --provider openai --model <gpt-6 model id> --tier 1 --limit 20   # quick test
    python run_frontier.py --provider openai --model <gpt-6 model id> --tier 1              # full run, resumable

Optional spending cap: `--price-in <$ per M input> --price-out <$ per M output> --max-cost <$>`.
For reasoning models, `--reasoning-effort low` keeps answers short. Offline self-test without a key:
`python run_frontier.py --provider mock --model mock --tier 1`.

Expected size: 1,600 calls, about 0.8M input and 0.05-0.1M output tokens.

## Send back

The single file `results_openai_<model>.jsonl`, and the exact model ID and date of the run.
"""
with zipfile.ZipFile(v2) as z: rf = z.read("run_frontier.py")
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("README.md", README); z.writestr("run_frontier.py", rf); z.writestr("jobs.json", json.dumps(P))
    for f in sorted(os.listdir(src + "/renders")): z.write(src + "/renders/" + f, "renders/ctc__" + f)
print(len(P), "jobs ->", out)
