#!/usr/bin/env python3
"""Real-time facade (crawl mode `rtf`) scored against vanilla, breakage-case units.

Same-time visits per site: cdp (vanilla 1, runs/), cdp (vanilla 2, runs2/), block, rtf.
A case = (site, signal) where the two vanilla visits agree and block differs (same tests as the
labels, signals.py). Restored = the rtf page no longer differs. New breakage = a signal that
fires on rtf but not on block. Noise: the same fresh cases scored on the block visit of the
main crawl (runs_v4, days earlier): how often a case "passes" with no facade at all.

usage: rtf_eval.py DIR RUNS_V4 SHOTS_V4 CASE_UNITS_JSON OUT_MD
"""
import collections, gzip, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from signals import TESTS, t_embeds, ad_mask, ad_share, pixel_diff  # noqa: E402
import numpy as np
from PIL import Image

D, RV4, SV4, CU, OUT = sys.argv[1:6]
XR, XM = (sys.argv[6], sys.argv[7]) if len(sys.argv) > 7 else ('runs', 'rtf')  # candidate run dir and mode
XS = XR.replace('runs', 'shots')
S = json.load(open(os.path.join(D, 'sample.json')))
grp = {(r['site'], r['sig']): r['grp'] for r in json.load(open(CU))}
SIGS = ['V_blank', 'V_layout', 'C_content', 'M_images', 'M_embeds', 'M_media', 'V_fonts', 'L_placeholder', 'V_pixels']


def load(p):
    try:
        return json.load(gzip.open(p)) if os.path.exists(p) else None
    except Exception:
        return None


def ok(v):
    n = (v or {}).get('nav') or {}
    return bool(v) and not v.get('error') and not n.get('error') and (n.get('status') or 0) < 400


def st(v):
    s = ((v or {}).get('state') or {}).get('settle')
    return s if s and not s.get('err') and not s.get('timeout') else None


def img(p):
    try:
        return np.asarray(Image.open(p).convert('L').resize((96, 64)), dtype=np.float32) if os.path.exists(p) else None
    except Exception:
        return None


def blocked_hosts(v):
    from urllib.parse import urlsplit
    return {urlsplit(b['url']).hostname for b in (v or {}).get('blocked') or [] if b.get('url')}


def fires(u1, u2, x, i1, i2, ix, bh):
    out = {}
    for name, fn in TESTS:
        if name not in SIGS:
            continue
        r = t_embeds(u1, u2, x, bh) if name == 'M_embeds' else fn(u1, u2, x)
        out[name] = bool(r[0])
    if i1 is not None and i2 is not None and ix is not None:
        g1, g2 = u1.get('grid'), u2.get('grid')
        if g1 and g2 and ad_share(g1, g2) < 0.1:
            cells = ad_mask(g1, g2)
            noise = pixel_diff(i1, i2, cells)
            if noise is not None:
                out['V_pixels'] = min(pixel_diff(i1, ix, cells), pixel_diff(i2, ix, cells)) >= max(12.0, 2.5 * noise)
    return out


rows = []
for kind in ('broken', 'control'):
    for site in S[kind]:
        f = site + '.json.gz'
        V1, V2, B, X = load(f'{D}/runs/cdp/{f}'), load(f'{D}/runs2/cdp/{f}'), load(f'{D}/runs/block/{f}'), load(f'{D}/{XR}/{XM}/{f}')
        Bo = load(f'{RV4}/block/{f}')
        r = {'site': site, 'kind': kind, 'ok': False}
        rows.append(r)
        if not all(ok(v) for v in (V1, V2, B, X)):
            continue
        u1, u2, b, x = st(V1), st(V2), st(B), st(X)
        if not all((u1, u2, b, x)):
            continue
        i1, i2 = img(f'{D}/shots/cdp/{site}.jpg'), img(f'{D}/shots2/cdp/{site}.jpg')
        ib, ix = img(f'{D}/shots/block/{site}.jpg'), img(f'{D}/{XS}/{XM}/{site}.jpg')
        bh = blocked_hosts(B)
        fb = fires(u1, u2, b, i1, i2, ib, bh)
        fx = fires(u1, u2, x, i1, i2, ix, bh)
        fo = None
        if ok(Bo) and st(Bo):
            fo = fires(u1, u2, st(Bo), i1, i2, img(f'{SV4}/block/{site}.jpg'), bh)
        r.update(ok=True, fb=fb, fx=fx, fo=fo, rtf=X.get('rtf'), rtfs=X.get('rtfs'), load_ms=(X.get('nav') or {}).get('load_ms'))

P = lambda a, b: f'{a} / {b} ({100 * a / b:.1f}%)' if b else f'{a} / 0'
okr = [r for r in rows if r['ok']]
L = [f'# Real-time facade (no earlier visit): case-level results ({XR}/{XM})', '']
L.append(f"Sites: broken sample {len(S['broken'])}, control {len(S['control'])}; all four visits loaded: broken {sum(1 for r in okr if r['kind']=='broken')}, control {sum(1 for r in okr if r['kind']=='control')}.")
L.append('')
cases = [(r, s) for r in okr for s, v in r['fb'].items() if v]
L.append(f'Cases (vanilla 1 and 2 agree, fresh block differs): {len(cases)} on {len({r["site"] for r, _ in cases})} sites.')
L.append('')
L.append('| signal | cases | restored by rtf | passes on the earlier block visit (noise) |')
L.append('|---|---|---|---|')
tot = [0, 0, 0, 0]
for s in SIGS:
    cs = [(r, x) for r, x in cases if x == s]
    if not cs:
        continue
    rx = sum(1 for r, _ in cs if not r['fx'].get(s, True))
    no = [(r, _) for r, _ in cs if r['fo'] is not None and s in r['fo']]
    rn = sum(1 for r, _ in no if not r['fo'][s])
    tot = [tot[0] + len(cs), tot[1] + rx, tot[2] + len(no), tot[3] + rn]
    L.append(f'| {s} | {len(cs)} | {P(rx, len(cs))} | {P(rn, len(no))} |')
L.append(f'| **all** | {tot[0]} | {P(tot[1], tot[0])} | {P(tot[3], tot[2])} |')
L.append('')
# by group (where the (site, signal) case is in the catalog)
L.append('| group (catalog) | cases | restored by rtf |')
L.append('|---|---|---|')
for g in ['A1', 'A2', 'B', 'C', 'E', 'new']:
    cs = [(r, s) for r, s in cases if grp.get((r['site'], s), 'new') == g]
    if cs:
        L.append(f"| {g} | {len(cs)} | {P(sum(1 for r, s in cs if not r['fx'].get(s, True)), len(cs))} |")
L.append('')
# acted on
act = lambda r: (r['rtf'] or {}).get('boxes', 0) + (r['rtf'] or {}).get('lazy', 0) + len((r.get('rtfs') or {}).get('inserted') or []) > 0
for kind in ('broken', 'control'):
    k = [r for r in okr if r['kind'] == kind]
    L.append(f"{kind}: rtf found a hole {P(sum(1 for r in k if (r['rtf'] or {}).get('holes', 0) > 0), len(k))}; acted (box or lazy content) {P(sum(1 for r in k if act(r)), len(k))}")
cs_act = [(r, s) for r, s in cases if act(r)]
cs_no = [(r, s) for r, s in cases if not act(r)]
L.append('')
L.append(f"Cases on sites where rtf acted: {P(sum(1 for r, s in cs_act if not r['fx'].get(s, True)), len(cs_act))} restored; where it did nothing: {P(sum(1 for r, s in cs_no if not r['fx'].get(s, True)), len(cs_no))} restored (noise floor).")
L.append('')
# new breakage
nb = collections.Counter(); nbs = collections.Counter()
for r in okr:
    new = [s for s in SIGS if r['fx'].get(s) and not r['fb'].get(s, False)]
    for s in new:
        nb[(r['kind'], s)] += 1
    if new:
        nbs[r['kind']] += 1
for kind in ('broken', 'control'):
    k = [r for r in okr if r['kind'] == kind]
    ka = [r for r in k if act(r)]
    na = sum(1 for r in ka if any(r['fx'].get(s) and not r['fb'].get(s, False) for s in SIGS))
    L.append(f"New breakage (fires on rtf, not on block), {kind}: {P(nbs[kind], len(k))} sites; on sites where rtf acted {P(na, len(ka))}; by signal " + ', '.join(f'{s} {n}' for (kk, s), n in sorted(nb.items()) if kk == kind))
L.append('')
# what it did, time
by = collections.Counter(); boxes = []; lazy = []; ms = []; wall = []; at = []
for r in okr:
    x = r['rtf'] or {}
    for k, v in (x.get('by') or {}).items():
        by[k] += v
    if 'ms' in x:
        ms.append(x['ms']); wall.append(x.get('wall_ms') or 0); at.append((x.get('at_ms') or 0) - (r['load_ms'] or 0))
    boxes.append(x.get('boxes', 0)); lazy.append(x.get('lazy', 0))
q = lambda a, p: float(np.percentile(a, p)) if a else None
L.append(f"Stand-ins inserted: boxes {sum(boxes)} ({', '.join(f'{k} {v}' for k, v in by.most_common())}); lazy content revealed {sum(lazy)} elements.")
L.append(f"Time to build all stand-ins in the page: median {q(ms,50):.1f} ms (p90 {q(ms,90):.1f}, max {max(ms):.1f}); round trip from the crawler median {q(wall,50):.0f} ms; inserted at load + {q(at,50):.0f} ms (median).")
gp = collections.Counter((r['rtf'] or {}).get('replay', {}).get('gpt', 0) > 0 for r in okr)
L.append(f"Queued ATS calls replayed against the recorder (googletag.cmd) on {gp[True]} / {len(okr)} sites.")
rs = [r.get('rtfs') for r in okr if r.get('rtfs')]
if rs:
    ins = [len(x.get('inserted') or []) for x in rs]
    sl = [x['shadow_load_ms'] for x in rs if x.get('shadow_load_ms')]
    mm = [x['ms'] for x in rs if 'ms' in x]; at = [x['at_ms'] - (r['load_ms'] or 0) for r in okr for x in [r.get('rtfs')] if x and 'at_ms' in x]
    L.append(f"Shadow page: loaded within the cap on {len(sl)} / {len(rs)} sites (median {q(sl,50):.0f} ms from visit start); elements missing in the user's page (top-level) median {q([x.get('missing',0) for x in rs],50):.0f}; image stand-ins inserted {sum(ins)} on {sum(1 for i in ins if i)} sites; time from shadow ready to all images in place median {q(mm,50):.0f} ms (p90 {q(mm,90):.0f}); images in place at user load + {q(at,50):.0f} ms (median).")
open(OUT, 'w').write('\n'.join(L) + '\n')
json.dump(rows, open(OUT.replace('.md', '_rows.json'), 'w'))
print('\n'.join(L))

# ---- visual check (DOM signals cannot see an image stand-in: it has no text, no <img>, no
# element key of the original). First-screen screenshots, 96x64 grey, ad cells of the vanilla
# grids masked; closer = mean pixel difference to the nearer vanilla visit drops.
V = ['', f'## Visual check, first screen ({XR}/{XM})', '']
rowsv = []
for r in okr:
    if r['kind'] != 'broken' or not any(r['fb'].values()):
        continue
    s = r['site']
    i1, i2 = img(f'{D}/shots/cdp/{s}.jpg'), img(f'{D}/shots2/cdp/{s}.jpg')
    ib, ix = img(f'{D}/shots/block/{s}.jpg'), img(f'{D}/{XS}/{XM}/{s}.jpg')
    if any(v is None for v in (i1, i2, ib, ix)):
        continue
    V1 = load(f'{D}/runs/cdp/{s}.json.gz'); V2 = load(f'{D}/runs2/cdp/{s}.json.gz')
    g1, g2 = st(V1).get('grid'), st(V2).get('grid')
    cells = ad_mask(g1, g2) if g1 and g2 else None
    if cells is not None and len(cells) < 20:
        cells = None
    n = pixel_diff(i1, i2, cells); db = min(pixel_diff(i1, ib, cells), pixel_diff(i2, ib, cells)); dx = min(pixel_diff(i1, ix, cells), pixel_diff(i2, ix, cells))
    acted = act(r)
    rowsv.append((s, n, db, dx, acted))
thr = lambda n: max(6.0, 2.5 * n)
for lab, rr in (('all broken sites with a case', rowsv), ('sites where the stand-in acted', [x for x in rowsv if x[4]])):
    k = len(rr)
    if not k:
        continue
    closer = sum(1 for x in rr if x[3] < x[2] - 1.0); farther = sum(1 for x in rr if x[3] > x[2] + 1.0)
    pb = sum(1 for x in rr if x[2] < thr(x[1])); px = sum(1 for x in rr if x[3] < thr(x[1]))
    V.append(f"{lab}: {k} sites; first screen like vanilla (within noise): block {P(pb, k)}, with stand-ins {P(px, k)}; closer to vanilla {P(closer, k)}, farther {P(farther, k)}; median distance block {float(np.median([x[2] for x in rr])):.1f} -> {float(np.median([x[3] for x in rr])):.1f} (vanilla vs vanilla {float(np.median([x[1] for x in rr])):.1f})")
open(OUT, 'a').write('\n'.join(V) + '\n')
print('\n'.join(V))
