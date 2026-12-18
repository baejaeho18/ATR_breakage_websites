#!/usr/bin/env python3
"""Real-time facade v4 (ATS / benign split), breakage-case units, judged per class.

Cases: (site, signal) where the two earlier vanilla visits agree and the earlier block visit
differs (RTF_DIR/runs, runs2). Candidate: the v4 visit (RTF4_DIR/runs/rtf). Noise: a block
visit made in the same sweep as the candidate (RTF4_DIR/runs/block), scored the same way.
A2 (benign content an ATS carried): success = case restored (signal no longer fires).
A1 (ATS content): success = no ad debris and layout not broken (remnants after tidy; page
height vs the vanilla visit of the same sweep, RTF4_DIR/runs/cdp).
usage: rtf4_eval.py RTF_DIR RTF4_DIR CASE_UNITS_JSON OUT_MD
"""
import collections, gzip, json, os, statistics as stt, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from signals import TESTS, t_embeds, ad_mask, ad_share, pixel_diff  # noqa: E402
import numpy as np
from PIL import Image
from urllib.parse import urlsplit

D, D4, CU, OUT = sys.argv[1:5]
S = json.load(open(os.path.join(D, 'sample.json')))
grp = {(r['site'], r['sig']): r['grp'] for r in json.load(open(CU))}
SIGS = ['V_blank', 'V_layout', 'C_content', 'M_images', 'M_embeds', 'M_media', 'V_fonts', 'L_placeholder', 'V_pixels']
load = lambda p: (json.load(gzip.open(p)) if os.path.exists(p) else None)
ok = lambda v: bool(v) and not v.get('error') and not (v.get('nav') or {}).get('error') and ((v.get('nav') or {}).get('status') or 0) < 400
def st(v):
    s = ((v or {}).get('state') or {}).get('settle')
    return s if s and not s.get('err') and not s.get('timeout') else None
def img(p):
    try: return np.asarray(Image.open(p).convert('L').resize((96, 64)), dtype=np.float32) if os.path.exists(p) else None
    except Exception: return None
def fires(u1, u2, x, i1, i2, ix, bh):
    out = {}
    for name, fn in TESTS:
        if name in SIGS:
            out[name] = bool((t_embeds(u1, u2, x, bh) if name == 'M_embeds' else fn(u1, u2, x))[0])
    if i1 is not None and i2 is not None and ix is not None:
        g1, g2 = u1.get('grid'), u2.get('grid')
        if g1 and g2 and ad_share(g1, g2) < 0.1:
            cells = ad_mask(g1, g2); noise = pixel_diff(i1, i2, cells)
            if noise is not None:
                out['V_pixels'] = min(pixel_diff(i1, ix, cells), pixel_diff(i2, ix, cells)) >= max(12.0, 2.5 * noise)
    return out
H = lambda v: ((st(v) or {}).get('doc') or {}).get('scroll_h')
rows = []
for kind in ('broken', 'control'):
    for site in S[kind]:
        f = site + '.json.gz'
        V1, V2, B = load(f'{D}/runs/cdp/{f}'), load(f'{D}/runs2/cdp/{f}'), load(f'{D}/runs/block/{f}')
        X, Bn, Vn = load(f'{D4}/runs/rtf/{f}'), load(f'{D4}/runs/block/{f}'), load(f'{D4}/runs/cdp/{f}')
        r = {'site': site, 'kind': kind, 'ok': False, 'rtf': (X or {}).get('rtf')}
        rows.append(r)
        if not all(ok(v) for v in (V1, V2, B, X, Bn)) or not all(st(v) for v in (V1, V2, B, X, Bn)):
            continue
        u1, u2 = st(V1), st(V2)
        i1, i2 = img(f'{D}/shots/cdp/{site}.jpg'), img(f'{D}/shots2/cdp/{site}.jpg')
        bh = {urlsplit(b['url']).hostname for b in B.get('blocked') or [] if b.get('url')}
        r.update(ok=True, fb=fires(u1, u2, st(B), i1, i2, img(f'{D}/shots/block/{site}.jpg'), bh),
                 fx=fires(u1, u2, st(X), i1, i2, img(f'{D4}/shots/rtf/{site}.jpg'), bh),
                 fn=fires(u1, u2, st(Bn), i1, i2, img(f'{D4}/shots/block/{site}.jpg'), bh),
                 h=(H(Vn) if ok(Vn) else None, H(Bn), H(X)))
P = lambda a, b: f'{a} / {b} ({100 * a / b:.1f}%)' if b else f'{a} / 0'
okr = [r for r in rows if r['ok']]
cases = [(r, s) for r in okr if r['kind'] == 'broken' for s, v in r['fb'].items() if v]
O = ['# Real-time facade v4: ATS content tidied, benign content restored', '']
O.append(f"Sample: broken {len(S['broken'])} + control {len(S['control'])} sites; all visits loaded: broken {sum(1 for r in okr if r['kind']=='broken')}, control {sum(1 for r in okr if r['kind']=='control')}. Cases: {len(cases)}.")
O.append('')
O.append('## Case restoration by group (signal no longer fires)')
O.append('')
O.append('| group | cases | restored by v4 | passes on a block visit of the same sweep (noise) |')
O.append('|---|---|---|---|')
for g in ['A1', 'A2', 'new', 'other']:
    cs = [(r, s) for r, s in cases if (grp.get((r['site'], s), 'new') if grp.get((r['site'], s), 'new') in ('A1', 'A2', 'new') else 'other') == g]
    if cs:
        O.append(f"| {g} | {len(cs)} | {P(sum(1 for r, s in cs if not r['fx'].get(s, True)), len(cs))} | {P(sum(1 for r, s in cs if not r['fn'].get(s, True)), len(cs))} |")
O.append(f"| all | {len(cases)} | {P(sum(1 for r, s in cases if not r['fx'].get(s, True)), len(cases))} | {P(sum(1 for r, s in cases if not r['fn'].get(s, True)), len(cases))} |")
O.append('')
# benign actions only: sites where v4 did something for benign content
ben = lambda r: (r['rtf'] or {}).get('lazy', 0) + sum(v for k, v in ((r['rtf'] or {}).get('by') or {}).items() if k.startswith('benign_') and 'none' not in k and 'hidden' not in k) + len(((r['rtf'] or {}).get('gtm') or {}).get('injected') or [])
a2 = [(r, s) for r, s in cases if grp.get((r['site'], s)) == 'A2']
a2b = [(r, s) for r, s in a2 if ben(r) > 0]
O.append(f"A2 cases on sites where v4 restored benign content (lazy media, noscript, thumbnail, loading box, tag-manager tags): restored {P(sum(1 for r, s in a2b if not r['fx'].get(s, True)), len(a2b))}; noise {P(sum(1 for r, s in a2b if not r['fn'].get(s, True)), len(a2b))}. Other A2 cases: restored {P(sum(1 for r, s in a2 if ben(r) == 0 and not r['fx'].get(s, True)), sum(1 for r, s in a2 if ben(r) == 0))}.")
O.append('')
# A1 success: debris and layout
O.append('## ATS content (A1): debris and layout')
O.append('')
a1s = sorted({r['site'] for r, s in cases if grp.get((r['site'], s)) == 'A1'})
R = {r['site']: r for r in okr}
pre = [R[s]['rtf']['pre']['rem'] for s in a1s if (R[s]['rtf'] or {}).get('pre')]
post = [R[s]['rtf']['post']['rem'] for s in a1s if (R[s]['rtf'] or {}).get('post')]
O.append(f"Sites with an A1 case: {len(a1s)}. Visible ad debris (blocked frames/images, empty ad containers, lone ad labels): before tidy {sum(pre)} on {sum(1 for x in pre if x)} sites; after {sum(post)} on {sum(1 for x in post if x)} sites.")
def dev(h, hv): return abs(h - hv) / hv if h and hv else None
db = [dev(R[s]['h'][1], R[s]['h'][0]) for s in a1s]; dx = [dev(R[s]['h'][2], R[s]['h'][0]) for s in a1s]
pairs = [(b, x) for b, x in zip(db, dx) if b is not None and x is not None]
if pairs:
    O.append(f"Page height vs vanilla of the same sweep (|h - h_vanilla| / h_vanilla), {len(pairs)} sites: block median {stt.median(b for b, _ in pairs):.3f}, v4 median {stt.median(x for _, x in pairs):.3f}; closer {sum(1 for b, x in pairs if x < b - 0.01)}, farther {sum(1 for b, x in pairs if x > b + 0.01)}, same {sum(1 for b, x in pairs if abs(x - b) <= 0.01)}.")
    big = [(b, x) for b, x in pairs if b > 0.10]
    O.append(f"Sites whose block page height is >10% off vanilla: {len(big)}; v4 within 10%: {P(sum(1 for b, x in big if x <= 0.10), len(big))}.")
O.append('')
O.append('## New breakage (signal fires on v4 but not on the same-sweep block visit)')
O.append('')
for kind in ('broken', 'control'):
    k = [r for r in okr if r['kind'] == kind]
    nb = [r for r in k if any(r['fx'].get(s) and not r['fn'].get(s) for s in SIGS)]
    nn = [r for r in k if any(r['fn'].get(s) and not r['fb'].get(s) for s in SIGS)]
    c = collections.Counter(s for r in nb for s in SIGS if r['fx'].get(s) and not r['fn'].get(s))
    O.append(f"{kind}: {P(len(nb), len(k))} sites ({', '.join(f'{a} {b}' for a, b in c.most_common())}); for scale, the same-sweep block visit vs the earlier block visit: {P(len(nn), len(k))}")
O.append('')
O.append('## What v4 did')
O.append('')
tot = collections.Counter(); hol = ats = bn = lz = 0; ms = []; gm = []; ginj = gcont = 0; gtrk = gblk = 0
for r in rows:
    x = r['rtf'] or {}
    if not x or x.get('err') or x.get('timeout'): continue
    tot.update(x.get('by') or {}); hol += x.get('holes', 0); ats += x.get('ats', 0); bn += x.get('benign', 0); lz += x.get('lazy', 0); ms.append(x.get('ms', 0))
    g = x.get('gtm') or {}; gcont += g.get('containers', 0); ginj += len(g.get('injected') or []); gtrk += g.get('skip_trk', 0); gblk += g.get('skip_blocked', 0)
    if g.get('containers'): gm.append(g.get('ms', 0))
O.append(f"Holes {hol}: classified ATS {ats} ({100*ats/max(1,ats+bn):.1f}%), benign {bn} ({100*bn/max(1,ats+bn):.1f}%). Lazy media revealed {lz}.")
O.append('Actions: ' + ', '.join(f'{k} {v}' for k, v in tot.most_common()))
O.append(f"Tag manager: containers read {gcont}; static custom-HTML tags injected {ginj}, skipped as tracking {gtrk}, skipped for a blocked URL {gblk}.")
if ms: O.append(f"Time in page: median {stt.median(ms):.1f} ms (p90 {sorted(ms)[int(.9*len(ms))]:.1f}); tag-manager read+inject median {stt.median(gm) if gm else 0:.0f} ms.")
open(OUT, 'w').write('\n'.join(O) + '\n')
json.dump([{k: v for k, v in r.items() if k != 'rtf'} | {'ev': (r['rtf'] or {}).get('ev')} for r in rows], open(OUT.replace('.md', '_rows.json'), 'w'))
print('\n'.join(O))
