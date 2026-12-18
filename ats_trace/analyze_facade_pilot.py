#!/usr/bin/env python3
"""Facade pilot: can a broken element be kept looking intact, swapped for the real one once a
patch arrives, and can a click made in between be replayed?

Input: runs of crawl.mjs --modes cdp,block,swap --targets (lib/domlog.js) and the case list
(key -> how it failed in the main crawl). The "patch" in swap mode is the in-place re-run of the
blocked scripts with egress faked (the late tactic), a stand-in for an LLM patch.
"""
import argparse, collections, gzip, json, os, statistics

ap = argparse.ArgumentParser()
ap.add_argument('--runs', required=True)
ap.add_argument('--cases', required=True)  # {site: {key: how}}
ap.add_argument('--out', required=True)
a = ap.parse_args()

CASES = json.load(open(a.cases))


def load(m, s):
    f = os.path.join(a.runs, m, s + '.json.gz')
    if not os.path.exists(f):
        return None
    try:
        return json.load(gzip.open(f))
    except Exception:
        return None


def ok(v):
    n = (v or {}).get('nav') or {}
    return bool(v) and not v.get('error') and not n.get('error') and (n.get('status') or 0) < 400


def works(r):
    return bool(r and r.get('found') and (r.get('ran') or (r.get('muts') or 0) > 0 or (r.get('requests') or 0) > 0))


def pc(n, d):
    return f'{n:,} / {d:,} ({100 * n / d:.1f}%)' if d else f'{n} / 0'


rows = []
S = collections.Counter()
for s, keys in CASES.items():
    V = {m: load(m, s) for m in ('cdp', 'block', 'swap')}
    S['sites'] += 1
    if not all(V.values()):
        S['sites_missing_run'] += 1
        continue
    if not all(ok(V[m]) for m in V):
        S['sites_load_fail'] += 1
        continue
    sw = V['swap'].get('swap') or {}
    if sw.get('navigated'):
        S['sites_navigated'] += 1
    S['sites_ok'] += 1
    for k, how in keys.items():
        lc = ((V['cdp'].get('domlog') or {}).get('log') or {}).get(k)
        lb = ((V['block'].get('domlog') or {}).get('log') or {}).get(k)
        ls = ((V['swap'].get('domlog') or {}).get('log') or {}).get(k)
        fac = (sw.get('facade') or {}).get(k)
        clk = (sw.get('click') or {}).get(k) or {}
        swp = (sw.get('swap') or {}).get(k) or {}
        rep = (sw.get('replay') or {}).get(k)
        pt = (sw.get('patch') or {}).get('at_ms')
        # state of the element in the blocked page at +1 s (when the facade decision is made)
        if fac == 'present':
            state = 'present (visible)'
        elif fac and fac.startswith('snapshot'):
            state = 'was visible, then removed or hidden'
        elif fac == 'seen_never_visible':
            state = 'in DOM, never visible'
        elif fac == 'never_seen':
            state = 'never in DOM'
        else:
            state = f'other ({fac})'
        rows.append({
            'site': s, 'key': k, 'how': how,
            'vanilla_seen': bool(lc), 'vanilla_parser': bool(lc and lc.get('parser')), 'vanilla_first_ms': lc and lc.get('first_ms'),
            'vanilla_shown_ms': lc and lc.get('shown_ms'),
            'block_seen': bool(lb), 'block_shown': bool(lb and lb.get('shown_ms') is not None),
            'state_at_signal': state, 'facade': fac,
            'click_target': bool(clk.get('target')), 'click_on_facade': bool(clk.get('facade')), 'click_covered': bool(clk.get('covered')),
            'held': swp.get('held', 0) > 0, 'real_after_patch': bool(swp.get('real')),
            'real_first_ms_swap': ls and ls.get('first_ms'), 'patch_at_ms': pt,
            'replay_works': works(rep) if rep else None,
        })

with open(os.path.join(os.path.dirname(a.out), 'facade_pilot_rows.jsonl'), 'w') as f:
    for r in rows:
        f.write(json.dumps(r) + '\n')

N = len(rows)
L = ['# Facade pilot (100 sites, functional element cases)', '']
L.append(f"- sites: {S['sites']}; all three visits loaded: {pc(S['sites_ok'], S['sites'])}; a visit failed to load: {S['sites_load_fail']}; missing run: {S['sites_missing_run']}")
L.append(f"- element cases on those sites: {N}")
L.append('')
L.append('## 1. Where is the broken element when the facade decision is made (blocked page, load + 1 s)?')
L.append('')
L.append('| state | cases | of which: missing in main crawl (element_missing) |')
L.append('|---|---|---|')
for st, n in collections.Counter(r['state_at_signal'] for r in rows).most_common():
    m = sum(1 for r in rows if r['state_at_signal'] == st and r['how'] == 'element_missing')
    L.append(f'| {st} | {pc(n, N)} | {m} |')
L.append('')
L.append('| facade outcome | cases |')
L.append('|---|---|')
for st, n in collections.Counter(r['facade'] for r in rows).most_common():
    L.append(f'| {st} | {pc(n, N)} |')
L.append('')
nm = [r for r in rows if r['state_at_signal'] == 'never in DOM']
L.append('Elements never in the blocked DOM: how they appear in vanilla')
L.append('')
L.append('| vanilla | cases |')
L.append('|---|---|')
L.append(f"| inserted by the HTML parser (in the server HTML) | {pc(sum(1 for r in nm if r['vanilla_parser']), len(nm))} |")
L.append(f"| inserted later by script | {pc(sum(1 for r in nm if r['vanilla_seen'] and not r['vanilla_parser']), len(nm))} |")
L.append(f"| not seen in this vanilla visit either | {pc(sum(1 for r in nm if not r['vanilla_seen']), len(nm))} |")
L.append('')
fm = [r['vanilla_first_ms'] for r in rows if r['vanilla_first_ms'] is not None]
if fm:
    q = statistics.quantiles(fm, n=4) if len(fm) > 1 else [fm[0]] * 3
    L.append(f"- vanilla: time the element first enters the DOM (ms from navigation start): median {statistics.median(fm):.0f}, quartiles {q[0]:.0f} / {q[2]:.0f} (n={len(fm)})")
L.append('')
L.append('## 2. Hold: does a click made before the patch reach our hold layer?')
L.append('')
ct = [r for r in rows if r['click_target']]
L.append(f"- cases with something to click at +2 s (facade or real element): {pc(len(ct), N)}")
L.append(f"- of those, click held: {pc(sum(1 for r in ct if r['held']), len(ct))}; target covered by another element: {pc(sum(1 for r in ct if r['click_covered']), len(ct))}")
L.append(f"- sites where a click navigated away despite the hold: {S['sites_navigated']}")
L.append('')
L.append('## 3. Swap: after the in-place patch (blocked scripts re-run with egress faked), is the real element there, and does the held click work when replayed?')
L.append('')
L.append('| state at signal | cases | real element after patch | held click replayed and worked |')
L.append('|---|---|---|---|')
for st in [x for x, _ in collections.Counter(r['state_at_signal'] for r in rows).most_common()]:
    rs = [r for r in rows if r['state_at_signal'] == st]
    hr = [r for r in rs if r['held'] and r['real_after_patch']]
    L.append(f"| {st} | {len(rs)} | {pc(sum(1 for r in rs if r['real_after_patch']), len(rs))} | {pc(sum(1 for r in hr if r['replay_works']), len(hr))} |")
rs = rows; hr = [r for r in rs if r['held'] and r['real_after_patch']]
L.append(f"| all | {N} | {pc(sum(1 for r in rs if r['real_after_patch']), N)} | {pc(sum(1 for r in hr if r['replay_works']), len(hr))} |")
L.append('')
L.append('## 4. End to end (looks intact at +1 s, and works after the swap)')
L.append('')
look = lambda r: r['state_at_signal'] == 'present (visible)' or (r['facade'] or '').startswith('snapshot') and not (r['facade'] or '').endswith('_invisible')
L.append(f"- looks intact at +1 s (present, or a visible facade put back): {pc(sum(1 for r in rows if look(r)), N)}")
L.append(f"- real element there after the patch: {pc(sum(1 for r in rows if r['real_after_patch']), N)}")
e2e = [r for r in rows if look(r) and r['real_after_patch'] and (r['replay_works'] is not False)]
L.append(f"- both, and the held click (if any) worked on replay: {pc(len(e2e), N)}")
nf = [r for r in rows if not look(r)]
L.append(f"- no intact look available at +1 s: {pc(len(nf), N)}; of those, the patch brings the real element: {pc(sum(1 for r in nf if r['real_after_patch']), len(nf))}")
L.append('')
L.append('| how it failed in the main crawl | cases | looks intact at +1 s | real after patch | end to end |')
L.append('|---|---|---|---|---|')
for h, n in collections.Counter(r['how'] for r in rows).most_common():
    rs = [r for r in rows if r['how'] == h]
    L.append(f"| {h} | {n} | {pc(sum(1 for r in rs if look(r)), n)} | {pc(sum(1 for r in rs if r['real_after_patch']), n)} | {pc(sum(1 for r in rs if r in e2e), n)} |")
open(a.out, 'w').write('\n'.join(L) + '\n')
print('\n'.join(L))
