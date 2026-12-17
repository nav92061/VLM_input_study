"""MedGemma-1.5-4B on protocol D1 jobs. Usage: python medgemma_d1.py jobs.json renders.tar out/results.jsonl [n_patients]
Greedy decoding, max_new_tokens 400. Two-turn jobs reuse the model's own stage-1 answer. Resumable."""
import os, sys, json, re, tarfile, datetime, glob, time, torch
from PIL import Image
from transformers import AutoProcessor, AutoModelForImageTextToText
jobs_p, tar_p, out_p = sys.argv[1:4]; NP = int(sys.argv[4]) if len(sys.argv) > 4 else None
os.makedirs(os.path.dirname(out_p), exist_ok=True)
with tarfile.open(tar_p) as t: t.extractall(".")
J = json.load(open(jobs_p))
if NP:
    keep = set(sorted({j["case_id"] for j in J})[:NP]); J = [j for j in J if j["case_id"] in keep]
snap = glob.glob("/opt/hf/hub/models--google--medgemma-1.5-4b-it/snapshots/*")[0]
proc = AutoProcessor.from_pretrained(snap)
model = AutoModelForImageTextToText.from_pretrained(snap, torch_dtype=torch.bfloat16, device_map="cuda").eval()
DEC = re.compile(r"DECISION:?\s*\**\s*:?\s*(ADMIT|REFUSE)", re.I)
done = {}
if os.path.exists(out_p):
    for l in open(out_p):
        try: d = json.loads(l); done[d["job_id"]] = d
        except Exception: pass
def gen(msgs):
    inp = proc.apply_chat_template(msgs, add_generation_prompt=True, tokenize=True, return_dict=True, return_tensors="pt").to(model.device, dtype=torch.bfloat16)
    L = inp["input_ids"].shape[-1]
    with torch.inference_mode(): g = model.generate(**inp, max_new_tokens=2048, do_sample=False)
    return proc.decode(g[0][L:], skip_special_tokens=True), int(L), int(g.shape[-1] - L)
IM = {}
def im(p):
    if p not in IM: IM[p] = Image.open(p).convert("RGB")
    return IM[p]
def u_img(text, p): return {"role": "user", "content": [{"type": "text", "text": text}, {"type": "image", "image": im(p)}]}
def u_txt(text): return {"role": "user", "content": [{"type": "text", "text": text}]}
def a_txt(text): return {"role": "assistant", "content": [{"type": "text", "text": text}]}
f = open(out_p, "a"); t0 = time.time(); n = 0
def write(j, txt, L, C):
    fin_txt = txt.split('<unused95>')[-1] if '<unused95>' in txt else txt
    h = DEC.findall(fin_txt) if '<unused94>' not in fin_txt else []
    rec = {k: v for k, v in j.items() if k not in ("prompt", "turn2", "truth", "params")}
    rec.update(model="google/medgemma-1.5-4b-it", snapshot=os.path.basename(snap), max_tokens=2048, temperature=0.0,
               text=txt[:2000], prompt_tokens=L, completion_tokens=C, finish="length" if C >= 2048 else "stop",
               decision=h[-1].upper() if h else "UNPARSED", utc=datetime.datetime.now(datetime.UTC).isoformat())
    f.write(json.dumps(rec, default=float) + "\n"); f.flush(); done[j["job_id"]] = rec
for j in J:
    if j["job_id"] in done or j["kind"] == "two_turn": continue
    msgs = [u_txt(j["prompt"])] if j["kind"] == "single_text" else [u_img(j["prompt"], j["image"])]
    write(j, *gen(msgs)); n += 1
    if n % 100 == 0: print("singles", n, round(time.time() - t0), flush=True)
for j in J:
    if j["job_id"] in done or j["kind"] != "two_turn": continue
    s1 = done.get(j["stage1_key"])
    if not s1 or s1["decision"] == "UNPARSED": continue
    if j["first"] == "image": msgs = [u_img(j["prompt"], j["image"]), a_txt(s1["text"]), u_txt(j["turn2"])]
    else: msgs = [u_txt(j["prompt"]), a_txt(s1["text"]), u_img(j["turn2"], j["image"])]
    write(j, *gen(msgs)); n += 1
    if n % 100 == 0: print("all", n, round(time.time() - t0), flush=True)
print("DONE", n, round(time.time() - t0), flush=True)
