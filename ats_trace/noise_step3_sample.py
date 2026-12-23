#!/usr/bin/env python3
"""Label-noise step 3: stratified sample for manual checking, with the evidence for each case.

Provisional verdict from steps 1, 1b, 2:
  keep      1b real and step 1 not 'not_reproduced*'
  drop      1b not_real and step 1 not 'reproduced'
  conflict  1b and step 1 disagree
  unknown   1b untestable
Strata: signal x provisional verdict, up to K cases each (seeded).
Evidence: montage per case [t0 vanilla | t0 block | t1 vanilla | t1 block] (settle screenshots),
plus the label detail, step 2 attribution, and for F_func the element key and probe results.
"""
import argparse, collections, gzip, json, os, random
from PIL import Image, ImageDraw

ap = argparse.ArgumentParser()
ap.add_argument('--k', type=int, default=6)
ap.add_argument('--out', required=True, help='directory')
a = ap.parse_args()
D = '/home/user/atr_data'
S1 = {(r['site'], r['sig']): r['v'] for r in json.load(open('../reports/noise/step1.json'))}
S1b = {(r['site'], r['sig']): r for r in json.load(open('../reports/noise/step1b.json'))}
S2 = {(r['site'], r['sig']): r for r in json.load(open('../reports/noise/step2.json'))}
LAB = {e['site']: e['label'] for e in map(json.loads, open(f'{D}/an_v4/eval.jsonl')) if e['label']}

def prov(k):
    b = S1b[k]['v']; s = S1.get(k) or ''
    if b == 'untestable': return 'unknown'
    if b == 'real': return 'conflict' if s.startswith('not_reproduced') else 'keep'
    return 'conflict' if s == 'reproduced' else 'drop'

strata = collections.defaultdict(list)
for k in S1b: strata[(k[1], prov(k))].append(k)
rng = random.Random(3)
sample = []
for st in sorted(strata):
    ks = sorted(strata[st]); rng.shuffle(ks); sample += [(st, k) for k in ks[:a.k]]
os.makedirs(a.out, exist_ok=True)

def tile(p, w=320, h=211):
    try: return Image.open(p).convert('RGB').resize((w, h))
    except Exception:
        im = Image.new('RGB', (w, h), (90, 90, 90)); ImageDraw.Draw(im).text((10, 10), 'missing', fill=(255, 255, 255)); return im
def load(d, m, s):
    try: return json.load(gzip.open(f'{d}/{m}/{s}.json.gz'))
    except Exception: return None

rows = []
for i, ((sig, pv), (s, _)) in enumerate(sample):
    k = (s, sig)
    ev = {'i': i, 'site': s, 'sig': sig, 'prov': pv, 'step1': S1.get(k), 'step1b': S1b[k]['v'], 'how': S1b[k]['how'],
          'step2': {x: S2.get(k, {}).get(x) for x in ('v', 'why')}, 'detail': LAB[s][sig].get('detail'), 'first': LAB[s][sig].get('first')}
    if sig == 'F_func':
        keys = [x for x in (LAB[s][sig].get('detail') or []) if x][:4]
        pr = {}
        for m in ('cdp', 'block'):
            v = load(f'{D}/runs_v4', m, s); res = {r.get('key'): r for r in ((v or {}).get('probe') or {}).get('results') or []}
            pr[m] = {kk: {x: (res.get(kk) or {}).get(x) for x in ('found', 'n_handlers', 'ran', 'muts', 'requests', 'threw')} for kk in keys}
        ev['probe_t0'] = pr
        rc = [c for c in map(json.loads, open(f'{D}/an_rekey_cases.jsonl')) if c['site'] == s and c['kind'] in ('element', 'link')]
        ev['rekey_cases'] = [{x: c.get(x) for x in ('kind', 'key', 'href', 'how', 'who')} for c in rc[:4]]
    if sig in ('P_perf', 'N_nav'):
        for lab, d, ms in (('t0', 'runs_v4', ('cdp', 'ext', 'block')), ('t1', 'runs_v4_rep1', ('cdp', 'block'))):
            for m in ms:
                v = load(f'{D}/{d}', m, s) or {}
                ev[f'{lab}_{m}'] = {'nav': {x: (v.get('nav') or {}).get(x) for x in ('status', 'error', 'final_url')}, 'perf': ((v.get('state') or {}).get('settle') or {}).get('perf')}
    im = Image.new('RGB', (4 * 320 + 30, 211 + 22), (255, 255, 255))
    for j, (d, m) in enumerate((('shots_v4', 'cdp'), ('shots_v4', 'block'), ('shots_v4_rep1', 'cdp'), ('shots_v4_rep1', 'block'))):
        im.paste(tile(f'{D}/{d}/{m}/{s}.jpg'), (j * 320 + (30 if j >= 2 else 0), 22))
    ImageDraw.Draw(im).text((4, 4), f'#{i} {s} {sig} [{pv}]   t0 vanilla | t0 block || t1 vanilla | t1 block', fill=(0, 0, 0))
    ev['img'] = f'c{i:03d}.jpg'; im.save(os.path.join(a.out, ev['img']), quality=70)
    rows.append(ev)
json.dump(rows, open(os.path.join(a.out, 'sample.json'), 'w'), indent=1, ensure_ascii=False)
c = collections.Counter((r['sig'], r['prov']) for r in rows)
print(len(rows), 'cases;', len(strata), 'strata'); print(sorted(c.items()))
print('population per verdict:', collections.Counter(prov(k) for k in S1b))
