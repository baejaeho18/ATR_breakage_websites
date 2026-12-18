"""E3: does the facade look like the vanilla element? Pixel check on full-page screenshots.

For every target element with a vanilla snapshot (rect from vanilla visit 1), crop that rect from
  ref       vanilla visit 1 (cdp, settle)  -> reference
  v2        vanilla visit 2                -> noise floor: how much a real element differs between visits
  pre       blocked+neutralized page just before the facade (same visit as post)
  post      ~300 ms after the facade was inserted
similarity = 1 - mean absolute grey difference (0..1). Crops whose reference is nearly uniform
(std < 0.03, blank areas) are dropped: blank vs blank would count as a perfect match.
match = similarity >= 25th percentile of the vanilla-vs-vanilla similarities (cross-visit noise).
Facade sources on the same elements:
  html_vanilla  HTML clone from the vanilla visit (scripts/handlers removed)        runs_v / shots_v
  html_fixed    HTML clone from a visit that allowed exception-rule resources     runs_f / shots_f
  image         screenshot crop of the element from the vanilla visit, same size   runs_i / shots_i
(the image source is cut from vanilla visit 1, so its pixels are scored against vanilla visit 2)
"""
import json, gzip, os, statistics as st, collections
import numpy as np
from PIL import Image
F = '/home/user/atr_data/e3'
T = json.load(open(f'{F}/targets.json'))
SV = json.load(open(f'{F}/snaps_cdp.json')); SF = json.load(open(f'{F}/snaps_fixed.json'))
SI = json.load(open(f'{F}/snaps_img.json')) if os.path.exists(f'{F}/snaps_img.json') else {}

def img(p):
    try: return np.asarray(Image.open(p).convert('L'), dtype=np.float32) / 255.0
    except Exception: return None
def crop(a, r):
    if a is None or not r: return None
    x, y, w, h = [int(round(v)) for v in r]
    if w < 4 or h < 4 or x < 0 or y < 0 or y + h > a.shape[0] or x + w > a.shape[1]: return None
    return a[y:y + h, x:x + w]
def sim(a, b):
    if a is None or b is None or a.shape != b.shape: return None
    return float(1 - np.abs(a - b).mean())
def rec(d, s):
    try: return json.load(gzip.open(f'{F}/{d}/swap/{s}.json.gz'))
    except Exception: return None

SRC = [('html_vanilla', 'runs_v', 'shots_v', SV), ('html_fixed', 'runs_f', 'shots_f', SF), ('image', 'runs_i', 'shots_i', SI)]
rows = []; noise = []
for s, keys in T.items():
    v1 = img(f'{F}/shots/cdp/{s}.jpg'); v2 = img(f'{F}/shots2/cdp/{s}.jpg')
    for k in keys:
        sv = (SV.get(s) or {}).get(k)
        if not sv: continue
        rect = sv['rect']; c1 = crop(v1, rect)
        if c1 is None or float(c1.std()) < 0.03: continue
        c2 = crop(v2, rect); nz = sim(c1, c2)
        if nz is not None: noise.append(nz)
        for src, runs, shots, SS in SRC:
            r = rec(runs, s)
            if not r: continue
            ref = c2 if src == 'image' else c1
            if ref is None: continue
            fac = ((r.get('swap') or {}).get('facade')) or {}
            pre = img(f'{F}/{shots}/swap_pre/{s}.jpg'); post = img(f'{F}/{shots}/swap_post/{s}.jpg')
            rows.append(dict(site=s, key=k, src=src, outcome=fac.get(k) if isinstance(fac, dict) else None,
                             had=bool((SS.get(s) or {}).get(k)), pre=sim(ref, crop(pre, rect)), post=sim(ref, crop(post, rect)), noise=nz))
json.dump(rows, open(f'{F}/e3_rows.json', 'w'))

def pct(n, d): return f'{n} / {d} ({100 * n / d:.1f}%)' if d else '0 / 0'
def med(x): x = [v for v in x if v is not None]; return f'{st.median(x):.3f}' if x else '-'
thr = st.quantiles(noise, n=4)[0] if len(noise) >= 4 else 0.9
L = ['# E3: facade pixel check', '',
     f'Non-blank target elements with a vanilla rect: {len({(r["site"], r["key"]) for r in rows})} on {len({r["site"] for r in rows})} sites.',
     f'Vanilla vs vanilla (same element, two visits, n={len(noise)}): median similarity {med(noise)}; match threshold (25th pct) = {thr:.3f}.', '',
     '| facade source | facade outcome | elements | before facade (median sim) | after facade (median sim) | match before | match after |', '|---|---|---|---|---|---|---|']
def grp(o):
    o = o or 'none'
    if o.startswith('offline_in_place'): return 'inserted in place'
    if o.startswith('offline_overlay'): return 'inserted as overlay'
    if o == 'present': return 'already present (no facade)'
    return 'no snapshot / not inserted'
for src, *_ in SRC:
    R = [r for r in rows if r['src'] == src and r['pre'] is not None and r['post'] is not None]
    if not R: continue
    by = collections.defaultdict(list)
    for r in R: by[grp(r['outcome'])].append(r)
    for o in ('inserted in place', 'inserted as overlay', 'already present (no facade)', 'no snapshot / not inserted'):
        g = by.get(o) or []
        if g: L.append(f'| {src} | {o} | {len(g)} | {med([r["pre"] for r in g])} | {med([r["post"] for r in g])} | {pct(sum(r["pre"] >= thr for r in g), len(g))} | {pct(sum(r["post"] >= thr for r in g), len(g))} |')
    ins = [r for r in R if grp(r['outcome']).startswith('inserted')]
    L.append(f'| {src} | **all inserted** | {len(ins)} | {med([r["pre"] for r in ins])} | {med([r["post"] for r in ins])} | {pct(sum(r["pre"] >= thr for r in ins), len(ins))} | {pct(sum(r["post"] >= thr for r in ins), len(ins))} |')
    L.append(f'| {src} | **all elements** | {len(R)} | {med([r["pre"] for r in R])} | {med([r["post"] for r in R])} | {pct(sum(r["pre"] >= thr for r in R), len(R))} | {pct(sum(r["post"] >= thr for r in R), len(R))} |')
# paired: elements where every source inserted a facade
L += ['', '## Same elements, all three sources inserted', '']
ok = collections.defaultdict(dict)
for r in rows:
    if r['post'] is not None and grp(r['outcome']).startswith('inserted'): ok[(r['site'], r['key'])][r['src']] = r
both = [v for v in ok.values() if len(v) == 3]
L += ['| source | elements | after facade (median sim) | match after |', '|---|---|---|---|']
for src, *_ in SRC:
    L.append(f'| {src} | {len(both)} | {med([v[src]["post"] for v in both])} | {pct(sum(v[src]["post"] >= thr for v in both), len(both))} |')
pair2 = [v for v in ok.values() if 'html_vanilla' in v and 'image' in v]
L += ['', f'html_vanilla vs image on the same inserted elements (n={len(pair2)}): match after {pct(sum(v["html_vanilla"]["post"] >= thr for v in pair2), len(pair2))} vs {pct(sum(v["image"]["post"] >= thr for v in pair2), len(pair2))}; median sim {med([v["html_vanilla"]["post"] for v in pair2])} vs {med([v["image"]["post"] for v in pair2])}']
tot = sum(len(ks) for ks in T.values())
L += ['', f'snapshot available: vanilla HTML {pct(sum(1 for s, ks in T.items() for k in ks if (SV.get(s) or {}).get(k)), tot)}; exception-allowed (fixed) HTML {pct(sum(1 for s, ks in T.items() for k in ks if (SF.get(s) or {}).get(k)), tot)}; image {pct(sum(1 for s, ks in T.items() for k in ks if (SI.get(s) or {}).get(k)), tot)}']
open(f'{F}/e3.md', 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))
