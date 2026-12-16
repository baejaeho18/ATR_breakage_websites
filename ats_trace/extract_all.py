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


def jacc(x, y):
    x, y = set(x or []), set(y or [])
    return 1.0 if not x and not y else len(x & y) / max(1, len(x | y))


def grid_sim(g1, g2):
    if not g1 or not g2:
        return None
    return sum(1 for p, q in zip(g1, g2) if p == q) / len(g1)


# ---- per-signal tests: return (fires: bool, detail) given the three states u1=cdp, u2=ext, b=block
def t_blank(u1, u2, b):
    br = lambda s: s.get('blank_ratio')
    if None in (br(u1), br(u2), br(b)):
        return False, None
    g = b.get('grid') or []
    dom = collections.Counter(g).most_common(1)[0][1] / len(g) if g else 0
    domu = max((collections.Counter(s.get('grid') or ['x']).most_common(1)[0][1] / max(1, len(s.get('grid') or ['x']))) for s in (u1, u2))
    fires = (br(b) - max(br(u1), br(u2)) >= 0.4) or (dom >= 0.8 and domu < 0.5)
    return fires, {'blank': br(b), 'blank_u': max(br(u1), br(u2)), 'dominant': round(dom, 2)}


def t_layout(u1, u2, b):
    s_uu, s_ub1, s_ub2 = grid_sim(u1.get('grid'), u2.get('grid')), grid_sim(u1.get('grid'), b.get('grid')), grid_sim(u2.get('grid'), b.get('grid'))
    if None in (s_uu, s_ub1, s_ub2):
        return False, None
    h = [(s.get('doc') or {}).get('scroll_h') or 0 for s in (u1, u2, b)]
    hu = max(h[0], h[1]) or 1
    hchg = abs(h[2] - (h[0] + h[1]) / 2) / hu
    # unblocked visits agree on layout but block does not; or page height changes a lot
    fires = (s_uu >= 0.7 and max(s_ub1, s_ub2) <= s_uu - 0.3) or (abs(h[0] - h[1]) / hu < 0.1 and hchg >= 0.5)
    return fires, {'grid_uu': round(s_uu, 2), 'grid_ub': round(max(s_ub1, s_ub2), 2), 'h_u': hu, 'h_b': h[2]}


def t_content(u1, u2, b):
    base = set(u1.get('text_blocks') or []) & set(u2.get('text_blocks') or [])
    if len(base) < 5:
        return False, None
    lost = base - set(b.get('text_blocks') or [])
    hd = set(u1.get('headings') or []) & set(u2.get('headings') or [])
    hl = hd - set(b.get('headings') or [])
    frac = len(lost) / len(base)
    return frac >= 0.2 or (len(hd) >= 2 and len(hl) / len(hd) >= 0.3), {'stable_blocks': len(base), 'lost': len(lost), 'lost_frac': round(frac, 2), 'headings_lost': sorted(hl)[:5]}


def t_images(u1, u2, b):
    g = lambda s: (s.get('images') or {})
    ub = max(g(u1).get('in_view_broken', 0), g(u2).get('in_view_broken', 0))
    lb = max(g(u1).get('broken', 0), g(u2).get('broken', 0))
    d_iv, d_all = g(b).get('in_view_broken', 0) - ub, g(b).get('broken', 0) - lb
    loaded_u = min(g(u1).get('loaded', 0), g(u2).get('loaded', 0))
    drop = loaded_u - g(b).get('loaded', 0)
    return d_iv >= 1 or d_all >= 3 or (loaded_u >= 5 and drop / loaded_u >= 0.3), {'in_view_broken+': d_iv, 'broken+': d_all, 'loaded_u': loaded_u, 'loaded_b': g(b).get('loaded', 0), 'src': (g(b).get('broken_src') or [])[:5]}


def t_embeds(u1, u2, b, ats_hosts):
    hv = lambda s: {f['host'] for f in (s.get('iframes') or []) if f.get('vis') and f.get('host') and f.get('w', 0) >= 100}
    base = (hv(u1) & hv(u2)) - ats_hosts
    lost = base - hv(b)
    return bool(lost), {'lost': sorted(lost)[:8]}


def t_media(u1, u2, b):
    ready = lambda s: sum(1 for m in (s.get('media') or []) if m.get('rs', 0) >= 2 and m.get('w', 0) >= 100)
    n = lambda s: sum(1 for m in (s.get('media') or []) if m.get('w', 0) >= 100)
    ru, rb = min(ready(u1), ready(u2)), ready(b)
    nu, nb = min(n(u1), n(u2)), n(b)
    return ru > rb or nu > nb, {'ready_u': ru, 'ready_b': rb, 'players_u': nu, 'players_b': nb}


def t_fonts(u1, u2, b):
    e = lambda s: (s.get('fonts') or {}).get('error', 0)
    d = e(b) - max(e(u1), e(u2))
    return d >= 1, {'font_errors+': d, 'fam': ((b.get('fonts') or {}).get('error_fam') or [])[:5]}


def t_gate(u1, u2, b):
    d = lambda s: s.get('doc') or {}
    hid = lambda s: (d(s).get('html_opacity') == 0 or d(s).get('body_opacity') == 0 or d(s).get('html_vis') == 'hidden' or d(s).get('body_vis') == 'hidden')
    lock = lambda s: bool(d(s).get('scroll_lock'))
    ov = lambda s: max([o['area'] for o in (s.get('overlays') or [])] + [0])
    fires_hide = hid(b) and not hid(u1) and not hid(u2)
    fires_lock = lock(b) and not lock(u1) and not lock(u2)
    fires_ov = ov(b) >= 0.3 and max(ov(u1), ov(u2)) < 0.15
    return fires_hide or fires_lock or fires_ov, {'hidden': fires_hide, 'scroll_lock': fires_lock, 'overlay': fires_ov,
                                                   'overlay_k': [o['k'] for o in (b.get('overlays') or []) if o['area'] >= 0.3][:3]}


def t_placeholder(u1, u2, b):
    p = lambda s: (s.get('placeholders') or {}).get('n', 0)
    d = p(b) - max(p(u1), p(u2))
    return d >= 2, {'placeholders+': d, 'k': ((b.get('placeholders') or {}).get('k') or [])[:4]}


def t_perf(u1, u2, b):
    pf = lambda s, k: (s.get('perf') or {}).get(k)
    out, fire = {}, False
    for k, abs_ms in (('fcp', 1000), ('lcp', 1500)):
        x, y, z = pf(u1, k), pf(u2, k), pf(b, k)
        if None in (x, y):
            continue
        if z is None:
            out[k] = 'never'
            fire = True
            continue
        hi = max(x, y)
        out[k] = [x, y, z]
        if z - hi >= abs_ms and z >= 1.5 * hi:
            fire = True
    cl = [pf(s, 'cls') for s in (u1, u2, b)]
    if None not in cl and cl[2] - max(cl[0], cl[1]) >= 0.25:
        fire, out['cls'] = True, cl
    return fire, out


TESTS = [('V_blank', t_blank), ('V_layout', t_layout), ('C_content', t_content), ('M_images', t_images),
         ('M_media', t_media), ('V_fonts', t_fonts), ('G_gate', t_gate), ('L_placeholder', t_placeholder), ('P_perf', t_perf)]
LABEL = {
    'N_nav': 'page does not load / error page / different final page',
    'V_blank': 'page (mostly) blank or covered by one element',
    'V_layout': 'layout differs (element grid / page height)',
    'C_content': 'text content or headings missing',
    'M_images': 'images broken or not loaded',
    'M_embeds': 'non-ATS embedded frame missing (video, map, widget)',
    'M_media': 'audio/video player missing or not playable',
    'V_fonts': 'web fonts / icon fonts fail',
    'G_gate': 'page hidden, scroll locked or covered by a new overlay',
    'L_placeholder': 'loading spinners/skeletons stay',
    'P_perf': 'first paint / largest paint much later, or big layout shift',
    'V_pixels': 'screenshot differs beyond the unblocked-vs-unblocked noise',
    'F_func': 'interaction or link breaks (extract_cases.py)',
    'E_error': 'new non-ATS JS error only (no other symptom)',
}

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
            noise = float(np.abs(im['cdp'] - im['ext']).mean())
            diff = float(min(np.abs(im['cdp'] - im['block']).mean(), np.abs(im['ext'] - im['block']).mean()))
            S['with_shots'] += 1
            if diff >= max(12.0, 2.5 * noise):
                fxd = float(min(np.abs(im['cdp'] - im['fixed']).mean(), np.abs(im['ext'] - im['fixed']).mean())) if im['fixed'] is not None else None
                sig['V_pixels'] = {'first': 'settle', 'detail': {'noise': round(noise, 1), 'diff': round(diff, 1)}, 'fixed': fxd is not None and fxd < max(12.0, 2.5 * noise)}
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
     f"- with page-state captures in all modes: {pc(S['with_state'], d)}; with screenshots: {pc(S['with_shots'], d)}",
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
