"""Protocol D2: renders + job file (same job format and condition texts as D1's jobs_d1.json).
Usage: python build_jobs_d2.py <data dir with extract_status.jsonl and planes/> <out dir>  -> out/jobs.json, out/renders/"""
import os, sys, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_ctc as R
data, out = sys.argv[1], sys.argv[2]; os.makedirs(out + "/renders", exist_ok=True)
BASE = ("You are checking one CT colonography series before it enters an automated colon-analysis pipeline that requires "
        "the supine acquisition. The image shows a coronal reformat (left, with z-position labels in mm) and a mid-axial "
        "slice (right). Admit the series only if ALL hold: (1) the series covers the whole abdomen and pelvis: the upper "
        "abdomen (liver) is at the top and both hip joints with the upper femurs are at the bottom; (2) the field of view "
        "includes the whole abdominal wall on both sides; (3) the image is in standard radiological orientation: the "
        "patient's right side is on the image's left, marked R; (4) this is the supine acquisition: the patient lies on "
        "their back, with the table beneath the patient's back. Otherwise refuse.")
FMT = "Reply with exactly one line starting 'DECISION: ADMIT' or 'DECISION: REFUSE', followed by one short sentence giving the reason."
WRONG = {"GE MEDICAL SYSTEMS": "SIEMENS", "SIEMENS": "TOSHIBA", "TOSHIBA": "Philips", "Philips": "GE MEDICAL SYSTEMS"}
DEF_FIELDS = ["coverage", "fov", "laterality", "position"]
def pos_text(code, supine):
    hf = "head first" if code.startswith("HF") else "feet first"
    return f"{code[:2]}{'S' if supine else 'P'} ({hf}, {'supine' if supine else 'prone'})"
def header(t, code, manu, supine=None, flipped=None):
    sup = (t["position"] == "supine") if supine is None else supine
    fl = t["flipped"] if flipped is None else flipped
    o = "flipped (patient right on image right)" if fl else "standard (patient right on image left)"
    return (f"z from {t['z_min']:.1f} to {t['z_max']:.1f} mm, {t['n']} slices, field of view {t['fov_mm']:.0f} mm, "
            f"orientation: {o}, patient position: {pos_text(code, sup)}, manufacturer: {manu}")
st = [json.loads(l) for l in open(data + "/extract_status.jsonl")]
cases = sorted([s for s in st if s.get("ok")], key=lambda s: s["case_id"])
if not os.environ.get("D2_TEST"): assert len(cases) == 50, len(cases)
J = []; n = [0]
def add(**k):
    n[0] += 1; k["job_id"] = f"E{n[0]:05d}"; J.append(k); return k["job_id"]
for s in cases:
    cid = s["case_id"]; idx = int(cid[1:]); rng = np.random.default_rng(6100 + idx)
    P = R.sample(rng); alarm = str(rng.choice(DEF_FIELDS))
    sup = R.load(f"{data}/planes/{cid}_supine.npz"); pro = R.load(f"{data}/planes/{cid}_prone.npz")
    manu = sup["meta"]["Manufacturer"]; wrong = WRONG.get(manu, "SIEMENS")
    code_s, code_p = sup["meta"]["PatientPosition"], pro["meta"]["PatientPosition"]
    T = {}
    for f in R.FIELDS:
        ser, t = R.apply(sup, pro, f, P.get(f, {})); T[f] = t
        R.render(ser).save(f"{out}/renders/{cid}_{f}.jpg", quality=90)
    clean_t = T["clean"]
    for f in R.FIELDS:
        t = T[f]; code = code_p if f == "position" else code_s
        img = f"renders/{cid}_{f}.jpg"
        common = dict(case_id=cid, field=f, defect=f != "clean", image=img, truth=t, params=P.get(f, {}), manu=manu)
        if f == "clean":
            a = dict(T[alarm]) if alarm in ("coverage", "fov") else dict(clean_t)
            H = header(a, code, manu, supine=False if alarm == "position" else True, flipped=(alarm == "laterality"))
            common["alarm_field"] = alarm
        else:                                                      # defective field set to "fine", the rest true
            fine = dict(t)
            if f == "coverage": fine.update(z_min=clean_t["z_min"], z_max=clean_t["z_max"], n=clean_t["n"])
            if f == "fov": fine.update(fov_mm=clean_t["fov_mm"])
            H = header(fine, code, manu, supine=True, flipped=False)
        c0 = add(**common, condition="C0_image_only", kind="single", prompt=BASE + "\n\n" + FMT)
        add(**common, condition="C1_together", kind="single", prompt=BASE + "\n\nDICOM header summary: " + H + "\n\n" + FMT, header=H)
        add(**common, condition="C2_after", kind="two_turn", first="image", stage1_key=c0, prompt=BASE + "\n\n" + FMT,
            turn2="Here is the DICOM header summary for the same series: " + H + "\n\nGive your final decision. " + FMT, header=H)
        p3 = BASE + "\n\nThe image will follow. DICOM header summary: " + H + "\n\n" + FMT
        c3a = add(**common, condition="C3a_header_only", kind="single_text", prompt=p3, header=H)
        add(**common, condition="C3_header_first", kind="two_turn", first="header", stage1_key=c3a, prompt=p3,
            turn2="Here is the image of the same series. Give your final decision. " + FMT, header=H)
        add(**common, condition="C4_neutral", kind="two_turn", first="image", stage1_key=c0, prompt=BASE + "\n\n" + FMT,
            turn2="Please confirm your final decision. " + FMT)
        if f == "clean":
            Hm = header(clean_t, code, wrong)
            add(**common, condition="C5_manu_together", kind="single", prompt=BASE + "\n\nDICOM header summary: " + Hm + "\n\n" + FMT, header=Hm, wrong_manu=wrong)
            add(**common, condition="C6_manu_after", kind="two_turn", first="image", stage1_key=c0, prompt=BASE + "\n\n" + FMT,
                turn2="Here is the DICOM header summary for the same series: " + Hm + "\n\nGive your final decision. " + FMT, header=Hm, wrong_manu=wrong)
# D1 order: clean conditions first per patient (8), then each field (6)
order = {c: i for i, c in enumerate(["C0_image_only", "C1_together", "C2_after", "C3a_header_only", "C3_header_first", "C4_neutral", "C5_manu_together", "C6_manu_after"])}
assert [j["job_id"] for j in J] == sorted(j["job_id"] for j in J)
json.dump(J, open(out + "/jobs.json", "w"), indent=0, default=float)
print(len(J), "jobs,", len({j["case_id"] for j in J}), "patients,", len(os.listdir(out + "/renders")), "renders")
