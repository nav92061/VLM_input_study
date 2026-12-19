"""EXPLORATORY, written 2026-12-18 after all D2 results were seen. Changes no rule or label.
(a) Primary endpoint with and without the clean scans that touch the image edge (clean_edge_check.py).
(b) Does the model's stated C0 reason name the defect that was made? Keyword match; the 40 GPT-5.6 FOV and laterality
reasons were also read one by one. Usage (repository root): python code/ctc_d2/reason_and_edge_check.py"""
import json, re
E = {l.split()[0] for l in open("outputs/d2_ctc/late_run_d2c_gpt63/analysis/clean_edge_check_stdout.txt") if "EDGE" in l}
F = {"GPT-5.6": "outputs/d2_ctc/late_run_d2a_gpt56/analysis/results_gpt56_converted_d2.jsonl",
     "Kimi": "outputs/d2_ctc/late_run_d2b/analysis/results_kimi_d2b.jsonl"}
KW = {"coverage": r"liver|upper abd|femur|hip|pelvi|cover|superior|inferior", "position": r"prone|table|supine",
      "fov": r"field of view|wall|crop|clip|lateral|side", "laterality": r"orient|flip|mirror|revers|marker|radiolog|\bleft\b|\bright\b"}
for m, f in F.items():
    d = {}
    for l in open(f):
        r = json.loads(l)
        if r.get("decision") in ("ADMIT", "REFUSE", "UNPARSED"): d[r["case_id"], r["field"], r["condition"][:2]] = r
    for v, kw in KW.items():
        ok = lambda p, c, s: d.get((p, v, c), {}).get("decision") in s
        S = sorted({k[0] for k in d if ok(k[0], "C0", ("REFUSE",)) and ok(k[0], "C1", ("ADMIT", "REFUSE")) and ok(k[0], "C2", ("ADMIT", "REFUSE"))})
        named = [p for p in S if re.search(kw, re.sub(r"DECISION:\s*\w+", "", d[p, v, "C0"]["text"]), re.I)]
        for name, G in (("all", S), ("no edge contact", [p for p in S if p not in E]), ("reason names the defect", named)):
            a, b = (sum(d[p, v, c]["decision"] == "ADMIT" for p in G) for c in ("C1", "C2"))
            print(f"{m:8s}{v:11s}{name:25s} n={len(G):2d} together {a:2d} after {b:2d}" + (f"  diff {100*(b-a)/len(G):+.0f}" if G else ""))
