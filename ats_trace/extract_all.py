#!/usr/bin/env python3
"""All-kind breakage signals from v4 runs (visual, content, media, layout,
performance, navigation, page gates, errors, functional).

Each signal compares the two unblocked visits (cdp, ext) with block:
a signal fires only when the two unblocked visits agree with each other
(within tolerance) and block differs beyond it. `fixed` is checked the same
way to see whether existing fix rules restore it. Each signal is also
checked at the three capture moments (load, settle, scrolled) so we know
when it is visible and whether it is transient.

usage: extract_all.py --runs RUNS_V4 --shots SHOTS_V4 --out all.jsonl --summary all.md [--cases cases.jsonl]
"""
import argparse, collections, gzip, json, os, re
from urllib.parse import urlsplit

try:
    import numpy as np
    from PIL import Image
except Exception:  # screenshots optional
    np = None

MODES = ['cdp', 'ext', 'block', 'fixed']
MOMENTS = ['load', 'settle', 'scrolled']
ap = argparse.ArgumentParser()
ap.add_argument('--runs', required=True)
ap.add_argument('--shots')
ap.add_argument('--out', required=True)
ap.add_argument('--summary', required=True)
ap.add_argument('--cases', help='functional cases.jsonl from extract_cases.py')
a = ap.parse_args()


def load(m, f):
    p = os.path.join(a.runs, m, f)
    if not os.path.exists(p):
        return None
    try:
        return json.load(gzip.open(p))
    except Exception:
        return None


def ok(v):
    n = v.get('nav') or {}
    return not v.get('error') and not n.get('error') and (n.get('status') or 0) < 400


def shot(m, site):
    if not (a.shots and np):
        return None
    p = os.path.join(a.shots, m, site + '.jpg')
    if not os.path.exists(p):
        return None
    try:
        return np.asarray(Image.open(p).convert('L').resize((96, 64)), dtype=np.float32)
    except Exception:
        return None


from signals import TESTS, LABEL, t_embeds, ad_mask, ad_share, pixel_diff  # noqa: E402


func = collections.defaultdict(list)
if a.cases and os.path.exists(a.cases):
    for l in open(a.cases):
        c = json.loads(l)
        func[c['site']].append(c)

S = collections.Counter()
SIG_SITES, SIG_FIXED, SIG_FIRST, SIG_TRANSIENT = collections.Counter(), collections.Counter(), collections.defaultdict(collections.Counter), collections.Counter()
rows = []
files = sorted(f for f in os.listdir(os.path.join(a.runs, 'ext')) if f.endswith('.json.gz'))
for f in files:
    V = {m: load(m, f) for m in MODES}
    if any(V[m] is None for m in MODES):
        continue
    S['crawled'] += 1
    site = V['cdp'].get('site') or f[:-8]
    if not (ok(V['cdp']) and ok(V['ext'])):
        S['vanilla_failed'] += 1
        continue
    S['vanilla_ok'] += 1
    sig = {}
    # navigation-level breakage
    nb = V['block'].get('nav') or {}
    if V['block'].get('error') or nb.get('error') or (nb.get('status') or 0) >= 400:
        sig['N_nav'] = {'first': 'load', 'detail': {'error': (nb.get('error') or V['block'].get('error') or nb.get('status'))}, 'fixed': ok(V['fixed'])}
    else:
        fu = lambda v: urlsplit((v.get('nav') or {}).get('final_url') or '').hostname
        if fu(V['cdp']) == fu(V['ext']) and fu(V['block']) and fu(V['block']) != fu(V['cdp']):
            sig['N_nav'] = {'first': 'load', 'detail': {'final': fu(V['block']), 'expected': fu(V['cdp'])}, 'fixed': fu(V['fixed']) == fu(V['cdp'])}
    st = {m: (V[m].get('state') or {}) for m in MODES}
    if 'N_nav' not in sig and all(st[m].get('settle') for m in MODES):
        S['with_state'] += 1
        blocked = {(urlsplit(b['url']).hostname or '') for b in V['block'].get('blocked', [])}
        for name, fn in TESTS + [('M_embeds', None)]:
            fired_at, det = [], None
            for mo in MOMENTS:
                u1, u2, b = st['cdp'].get(mo), st['ext'].get(mo), st['block'].get(mo)
                if not (u1 and u2 and b) or any(x.get('err') or x.get('timeout') for x in (u1, u2, b)):
                    continue
                r = t_embeds(u1, u2, b, blocked) if name == 'M_embeds' else fn(u1, u2, b)
                if r[0]:
                    fired_at.append(mo)
                    det = det or r[1]
            if not fired_at:
                continue
            if fired_at == ['load'] and name != 'P_perf':
                # differs only right after load and recovers by settle: transient, not breakage
                SIG_TRANSIENT[name] += 1
                continue
            fx = st['fixed'].get('settle')
            fixed_ok = None
            if fx and not fx.get('err'):
                r2 = t_embeds(st['cdp']['settle'], st['ext']['settle'], fx, blocked) if name == 'M_embeds' else fn(st['cdp']['settle'], st['ext']['settle'], fx)
                fixed_ok = not r2[0]
            sig[name] = {'first': fired_at[0], 'at': fired_at, 'detail': det, 'fixed': fixed_ok}
        # screenshot pixels with noise baseline
        im = {m: shot(m, site) for m in MODES}
        if all(im[m] is not None for m in ('cdp', 'ext', 'block')):
            gg = (st['cdp']['settle'].get('grid'), st['ext']['settle'].get('grid'))
            cells = ad_mask(*gg)  # ads / consent UI excluded
            # when ads take >= 10% of the unblocked viewport, removing them shifts everything: not comparable
            noise = pixel_diff(im['cdp'], im['ext'], cells) if ad_share(*gg) < 0.1 else None
            S['shots_ad_shift'] += noise is None
            diff = None if noise is None else min(pixel_diff(im['cdp'], im['block'], cells), pixel_diff(im['ext'], im['block'], cells))
            S['with_shots'] += 1
            if diff is not None and diff >= max(12.0, 2.5 * noise):
                fxd = min(pixel_diff(im['cdp'], im['fixed'], cells), pixel_diff(im['ext'], im['fixed'], cells)) if im['fixed'] is not None else None
                sig['V_pixels'] = {'first': 'settle', 'detail': {'noise': round(noise, 1), 'diff': round(diff, 1), 'cells': len(cells)}, 'fixed': fxd is not None and fxd < max(12.0, 2.5 * noise)}
    for c in func.get(site, []):
        if c['kind'] in ('element', 'link'):
            sig.setdefault('F_func', {'first': 'interaction', 'detail': [], 'fixed': True})
            sig['F_func']['detail'].append((c.get('key') or c.get('href') or '')[:60])
            sig['F_func']['fixed'] = sig['F_func']['fixed'] and bool(c.get('fixed_restores'))
    if not sig and any(c['kind'] == 'init_error' for c in func.get(site, [])):
        sig['E_error'] = {'first': 'load', 'detail': [c.get('msg', '')[:80] for c in func[site] if c['kind'] == 'init_error'][:3], 'fixed': None}
    for k, v in sig.items():
        SIG_SITES[k] += 1
        SIG_FIRST[k][v.get('first')] += 1
        if v.get('fixed'):
            SIG_FIXED[k] += 1
    S['any'] += bool(set(sig) - {'E_error'})
    S['visible_any'] += bool(set(sig) - {'E_error', 'F_func', 'P_perf'})
    rows.append({'site': site, 'signals': sig})

with open(a.out, 'w') as fo:
    for r in rows:
        fo.write(json.dumps(r) + '\n')

pc = lambda n, d: f'{n} / {d} ({100 * n / d:.1f}%)' if d else f'{n} / 0'
d = S['vanilla_ok']
L = ['# All-kind breakage signals (v4, interim)', '',
     f"- sites crawled in all 4 modes: {S['crawled']}; both unblocked visits loaded: {pc(d, S['crawled'])}",
     f"- with page-state captures in all modes: {pc(S['with_state'], d)}; with screenshots: {pc(S['with_shots'], d)} (pixel test skipped where ads fill >= 10% of the unblocked viewport: {S['shots_ad_shift']})",
     f"- **any breakage (excluding error-only)**: {pc(S['any'], d)}; with a visible (non-interaction, non-timing) symptom: {pc(S['visible_any'], d)}", '',
     '| signal | meaning | sites | restored by `fixed` | first seen at load / settle / scrolled / interaction |', '|---|---|---|---|---|']
for k in ['N_nav', 'V_blank', 'G_gate', 'V_layout', 'V_pixels', 'C_content', 'M_images', 'M_embeds', 'M_media', 'V_fonts', 'L_placeholder', 'P_perf', 'F_func', 'E_error']:
    n = SIG_SITES[k]
    fs_ = SIG_FIRST[k]
    L.append(f"| {k} | {LABEL[k]} | {pc(n, d)} | {pc(SIG_FIXED[k], n) if n else '-'} | {fs_['load']} / {fs_['settle']} / {fs_['scrolled']} / {fs_['interaction']} |")
L += ['', '| transient only at load (gone by settle; not counted above) | sites |', '|---|---|']
for k, n in SIG_TRANSIENT.most_common():
    L.append(f'| {k} | {pc(n, d)} |')
co = collections.Counter(len(set(r['signals']) - {'E_error'}) for r in rows if set(r['signals']) - {'E_error'})
L += ['', '| number of breakage kinds per broken site | sites |', '|---|---|'] + [f'| {k} | {pc(v, S["any"])} |' for k, v in sorted(co.items())]
open(a.summary, 'w').write('\n'.join(L) + '\n')
print('\n'.join(L))
