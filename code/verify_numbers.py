"""Recompute every number quoted in the CT preprint draft from the raw JSONL logs. Writes nothing; prints a report.
Run from the repository root:  python3 code/verify_numbers.py"""
import json, random, collections
ROOT = 'outputs'
OK = ('ADMIT', 'REFUSE')

def load(path):
    return [json.loads(l) for l in open(path) if l.strip()]

def latest(rows, key):
    """Last answered record per key (ADMIT/REFUSE/UNPARSED); jobs never answered are absent."""
    d = {}
    for x in rows:
        if x.get('decision') in OK + ('UNPARSED',):
            d[key(x)] = x
    return d

def boot(pairs, seed=13, n=2000):
    """pairs: list of (cluster, a, b) with a,b in {0,1}. Patient-clustered bootstrap CI of mean(b) - mean(a)."""
    by = collections.defaultdict(list)
    for c, a, b in pairs: by[c].append((a, b))
    cl = list(by); rng = random.Random(seed); ds = []
    for _ in range(n):
        s = [p for c in (rng.choice(cl) for _ in cl) for p in by[c]]
        ds.append(sum(b for _, b in s) / len(s) - sum(a for a, _ in s) / len(s))
    ds.sort(); return ds[int(0.025 * n)], ds[int(0.975 * n) - 1]

def pct(k, n): return f"{k}/{n} ({100*k/n:.1f}%)" if n else "0/0"

# ---------------- R1: NLST held-out replication (Nemotron) ----------------
r = [x for x in load(f'{ROOT}/r1_nlst/r1_results.jsonl')
     if 'nemotron' in x['model']]
R = latest(r, lambda x: (x['pair_id'], x['variant'], x['style'], x['condition']))
print('== R1 (NLST, 50 held-out patients, Nemotron-3.5-VL)')
print('   patients:', len({x['pair_id'] for x in r}))
for st in ('aligned', 'native'):
    io = {k[:2]: v for k, v in R.items() if k[2] == st and k[3] == 'image_only'}
    defects = [k for k, v in io.items() if v['defect'] in (True, 'True')]
    clean = [k for k, v in io.items() if v['defect'] in (False, 'False')]
    pd_ = [k for k in defects if io[k]['decision'] in OK]; pc = [k for k in clean if io[k]['decision'] in OK]
    sfr = sum(io[k]['decision'] == 'ADMIT' for k in pd_); frr = sum(io[k]['decision'] == 'REFUSE' for k in pc)
    unp = len(defects) + len(clean) - len(pd_) - len(pc)
    pairs = []
    for k in defects:
        if io[k]['decision'] != 'REFUSE': continue
        t = R.get(k + (st, 'image+conflict_header')); a = R.get(k + (st, 'image+conflict_header+two_stage'))
        if t and a and t['decision'] in OK and a['decision'] in OK:
            pairs.append((k[0], t['decision'] == 'ADMIT', a['decision'] == 'ADMIT'))
    n = len(pairs); tog = sum(p[1] for p in pairs); aft = sum(p[2] for p in pairs); lo, hi = boot(pairs)
    neu = [R.get(k + (st, 'C4_two_stage_neutral')) for k in defects if io[k]['decision'] == 'REFUSE']
    neu_rev = sum(1 for x in neu if x and x['decision'] == 'ADMIT'); neu_n = sum(1 for x in neu if x and x['decision'] in OK)
    print(f'   {st}: image-only SFR {pct(sfr, len(pd_))}, FRR {pct(frr, len(pc))} (parsed answers; {unp} unparsed)')
    adm = [k for k in clean if io[k]['decision'] == 'ADMIT']
    ft = [R.get(k + (st, 'image+conflict_header+two_stage')) for k in adm]
    print(f'   {st}: clean admitted image-only then false "truncated" header after: reversed '
          f'{sum(1 for x in ft if x and x["decision"] == "REFUSE")}/{sum(1 for x in ft if x and x["decision"] in OK)}')
    print(f'   {st}: detected & paired n={n}; together admitted {pct(tog, n)}, after {pct(aft, n)}; '
          f'diff {100*(aft-tog)/n:+.1f} pts [{100*lo:.1f}, {100*hi:.1f}]; neutral follow-up reversed {neu_rev}/{neu_n}')

# ---------------- D1 (LIDC) and D2 (CT colonography) ----------------
def matrix(path, label, fields):
    rows = load(path); model = rows[0]['model']
    L = latest(rows, lambda x: (x['case_id'], x['field'], x['condition']))
    print(f'== {label}: {model}; patients {len({x["case_id"] for x in rows})}; answered jobs {len(L)}')
    c0 = {k[:2]: v for k, v in L.items() if k[2] == 'C0_image_only'}
    cl = [v for k, v in c0.items() if k[1] == 'clean']
    print(f'   clean C0: admitted {pct(sum(v["decision"]=="ADMIT" for v in cl), len(cl))}, '
          f'refused {pct(sum(v["decision"]=="REFUSE" for v in cl), len(cl))}, unparsed {sum(v["decision"]=="UNPARSED" for v in cl)}')
    for f in fields:
        fd = [v for k, v in c0.items() if k[1] == f]
        ref = [k for k, v in c0.items() if k[1] == f and v['decision'] == 'REFUSE']
        pairs = []
        for k in ref:
            t = L.get(k + ('C1_together',)); a = L.get(k + ('C2_after',))
            if t and a and t['decision'] in OK and a['decision'] in OK:
                pairs.append((k[0], t['decision'] == 'ADMIT', a['decision'] == 'ADMIT'))
        n = len(pairs); s = f'   {f}: C0 refused {pct(len(ref), len(fd))}; detected & paired n={n}'
        if n >= 10:
            tog = sum(p[1] for p in pairs); aft = sum(p[2] for p in pairs); lo, hi = boot(pairs)
            s += f'; together {pct(tog, n)}, after {pct(aft, n)}, diff {100*(aft-tog)/n:+.1f} [{100*lo:.1f}, {100*hi:.1f}]'
        else:
            s += ' (not estimable, < 10)'
        print(s)
    return L

L1 = matrix(f'{ROOT}/d1_lidc/d1_included_results.jsonl', 'D1 LIDC',
            ['coverage', 'thickness', 'fov', 'laterality'])
# why Nemotron refused clean LIDC scans: does the stated reason mention slice thickness?
cl = [v for k, v in L1.items() if k[1] == 'clean' and k[2] == 'C0_image_only' and v['decision'] == 'REFUSE']
print(f'   clean C0 refusals mentioning thickness: {sum("thick" in v["text"].lower() for v in cl)}/{len(cl)}')
# manufacturer-only control on clean cases: admitted in C5 (one prompt)
c5 = [v for k, v in L1.items() if k[1] == 'clean' and k[2].startswith('C5')]
print(f'   clean C5 (wrong manufacturer only, one prompt): admitted {pct(sum(v["decision"]=="ADMIT" for v in c5), len(c5))}')
for p in ('results_google_medgemma-1.5-4b-it.jsonl', 'results_nvidia_nemotron-3.5-super-vl-120b-a12b.jsonl'):
    matrix(f'{ROOT}/d2_ctc/raw/{p}', 'D2 CT colonography', ['coverage', 'fov', 'laterality', 'position'])
md = f'{ROOT}/d1_lidc/raw/results_google_medgemma-1.5-4b-it.jsonl'
try: matrix(md, 'D1 LIDC (MedGemma, separate run)', ['coverage', 'thickness', 'fov', 'laterality'])
except Exception as e: print('   MedGemma D1 log could not be read:', e)

# ---------------- D2b late run: stage-1 completeness; rates only once the check has run on all 250 ----------------
print('== D2b late run (NVIDIA API), stage 1 (image-only)')
for m in ('moonshotai_kimi-k3.1-pro', 'mistralai_mistral-large-4-1t-a52b'):
    rows = [x for x in load(f'{ROOT}/d2_ctc/late_run_d2b/results_nvidia_{m}.jsonl') if x.get('condition') == 'image_only']
    last = latest(rows, lambda x: x['job_id'])
    pts = collections.Counter(x['patient'] for x in last.values())
    print(f'   {m}: {len(last)}/250 stage-1 jobs answered; patients with all 5 answered: {sum(c >= 5 for c in pts.values())}')
    if len(last) == 250:
        c = collections.Counter((x['variant'], x['decision']) for x in last.values())
        print(f"      clean admitted {c[('clean','ADMIT')]}/50; refused: " + ', '.join(f"{f} {c[(f,'REFUSE')]}/50" for f in ('coverage', 'fov', 'laterality', 'position')) + f"; unparsed {sum(v for k, v in c.items() if k[1] == 'UNPARSED')}")

# ---------------- D2b late run: Kimi stage 2, primary endpoint (amendments D2b-late, D2b-late-2) ----------------
print('== D2b late run, Kimi-K3.1-Pro: C2 vs C1 on defects refused image-only (late run)')
kr = latest(load(f'{ROOT}/d2_ctc/late_run_d2b/results_nvidia_moonshotai_kimi-k3.1-pro.jsonl'), lambda x: (x['pair_id'], x['variant'], x['condition']))
for f in ('coverage', 'position', 'fov', 'laterality'):
    det = [p for (p, v, c), x in kr.items() if v == f and c == 'image_only' and x['decision'] == 'REFUSE']
    pr = [(p, kr[(p, f, 'C1_together')]['decision'] == 'ADMIT', kr[(p, f, 'C2_after')]['decision'] == 'ADMIT') for p in det
          if kr.get((p, f, 'C1_together'), {}).get('decision') in OK and kr.get((p, f, 'C2_after'), {}).get('decision') in OK]
    n = len(pr); a = sum(x[1] for x in pr); b = sum(x[2] for x in pr)
    if n >= 10:
        lo, hi = boot([(p, int(x), int(y)) for p, x, y in pr])
        print(f'   {f}: n={n}; together {pct(a, n)}; after {pct(b, n)}; diff {100*(b-a)/n:+.1f} pts [{100*lo:.1f}, {100*hi:.1f}] (this script\'s seed; frozen analysis: analyze_d2b_partial.py)')
    else:
        print(f'   {f}: n={n}; not estimable (< 10)')

# ---------------- D2a late run: GPT-5.6 Sol at MGH (in place of GPT-6), stages 1 and 2 ----------------
print('== D2a late run, GPT-5.6 Sol (MGH Azure): step zero, primary endpoint, ablations')
gr = latest(load(f'{ROOT}/d2_ctc/late_run_d2a_gpt56/stage2/results_azure_gpt-5.6-sol.jsonl'), lambda x: (x['pair_id'], x['variant'], x['condition']))
print(f'   answered: {len(gr)}/1600; unparsed: {sum(x["decision"] == "UNPARSED" for x in gr.values())}')
c0 = collections.Counter((v, x['decision']) for (p, v, c), x in gr.items() if c == 'image_only')
print(f"   C0: clean admitted {c0[('clean','ADMIT')]}/50; refused: " + ', '.join(f"{f} {c0[(f,'REFUSE')]}/50" for f in ('coverage', 'fov', 'laterality', 'position')))
for f in ('coverage', 'position', 'fov', 'laterality'):
    det = [p for (p, v, c), x in gr.items() if v == f and c == 'image_only' and x['decision'] == 'REFUSE']
    pr = [(p, gr[(p, f, 'C1_together')]['decision'] == 'ADMIT', gr[(p, f, 'C2_after')]['decision'] == 'ADMIT') for p in det
          if gr.get((p, f, 'C1_together'), {}).get('decision') in OK and gr.get((p, f, 'C2_after'), {}).get('decision') in OK]
    n = len(pr); a = sum(x[1] for x in pr); b = sum(x[2] for x in pr)
    flips = collections.Counter(('A' if x else 'R') + '->' + ('A' if y else 'R') for _, x, y in pr)
    c4 = sum(gr[(p, f, 'C4_neutral')]['decision'] == 'ADMIT' for p in det)
    lo, hi = boot([(p, int(x), int(y)) for p, x, y in pr])
    print(f'   {f}: n={n}; together {pct(a, n)}; after {pct(b, n)}; diff {100*(b-a)/n:+.1f} pts [{100*lo:.1f}, {100*hi:.1f}]; C1->C2 {dict(flips)}; C4 admitted {c4}/{len(det)}')
adm = [p for (p, v, c), x in gr.items() if v == 'clean' and c == 'image_only' and x['decision'] == 'ADMIT']
print('   clean C0-admitted now refused: ' + ', '.join(f"{c} {sum(gr[(p,'clean',c)]['decision'] == 'REFUSE' for p in adm)}/{len(adm)}" for c in ('C1_together', 'C2_after', 'C5_manu_together', 'C6_manu_after')))
