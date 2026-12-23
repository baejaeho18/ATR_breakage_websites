#!/usr/bin/env python3
"""Label-noise step 1b: separate content drift from label noise with SAME-TIME comparisons.

Original label: cdp, ext, block of runs_v4, visited back to back (time t0).
Repeat: rep1 cdp and rep1 block, visited back to back (time t1, hours to days later).
Step 1 compared the t1 block with the t0 references, so a page whose content changed between t0
and t1 looks "broken without blocking" (drift). Here every comparison is within one time:

  same_t1   the signal fires for rep1 block against rep1 cdp (single reference: u1 = u2 = rep1 cdp)
  drift     the t1 vanilla differs from the t0 vanilla on this signal (step 1 'vanilla_unstable')

Verdict per case:
  real          t0 label and same_t1 both fire (two independent same-time measurements)
  not_real      same_t1 does not fire
  untestable    no usable same-time pair
V_pixels: rep1 screenshots, threshold max(12, 2.5 x the t0 noise) on the ad-masked difference.
F_func: the key-fixed re-measurement (runs_v4_rekey: cdp, ext, block back to back, new element
keys without the body/html artifact): real if a non-ATS element or link case exists there.
"""
import argparse, collections, gzip, json, os
from urllib.parse import urlsplit
from signals import TESTS, t_embeds, ad_mask, ad_share, pixel_diff
try:
    import numpy as np
    from PIL import Image
except Exception:
    np = None

ap = argparse.ArgumentParser()
ap.add_argument('--runs', default='/home/user/atr_data/runs_v4')
ap.add_argument('--rep1', default='/home/user/atr_data/runs_v4_rep1')
ap.add_argument('--shots1', default='/home/user/atr_data/shots_v4_rep1')
ap.add_argument('--rekey-cases', default='/home/user/atr_data/an_rekey_cases.jsonl')
ap.add_argument('--rekey', default='/home/user/atr_data/runs_v4_rekey')
ap.add_argument('--eval', default='/home/user/atr_data/an_v4/eval.jsonl')
ap.add_argument('--step1', default='../reports/noise/step1.json')
ap.add_argument('--out', required=True)
ap.add_argument('--md', required=True)
a = ap.parse_args()
FN = dict(TESTS)
MOMENTS = ['load', 'settle', 'scrolled']

def load(d, m, s):
    p = os.path.join(d, m, s + '.json.gz')
    try: return json.load(gzip.open(p)) if os.path.exists(p) else None
    except Exception: return None
def ok(v):
    n = (v or {}).get('nav') or {}
    return bool(v) and not v.get('error') and not n.get('error') and (n.get('status') or 0) < 400
def shot(m, s):
    p = os.path.join(a.shots1, m, s + '.jpg')
    if not (np is not None and os.path.exists(p)): return None
    try: return np.asarray(Image.open(p).convert('L').resize((96, 64)), dtype=np.float32)
    except Exception: return None

def fires2(sig, U1, U2, X, blocked):
    """two same-time references (exactly the label test)"""
    if not (ok(U1) and ok(U2)): return None
    if sig == 'N_nav':
        if not ok(X): return True
        fu = lambda v: urlsplit((v.get('nav') or {}).get('final_url') or '').hostname
        return fu(U1) == fu(U2) and fu(X) != fu(U1)
    if not ok(X): return None
    s1, s2, sx = ((v.get('state') or {}) for v in (U1, U2, X))
    at, any_ = [], False
    for mo in MOMENTS:
        u1, u2, b = s1.get(mo), s2.get(mo), sx.get(mo)
        if not (u1 and u2 and b) or any(x.get('err') or x.get('timeout') for x in (u1, u2, b)): continue
        any_ = True
        r = t_embeds(u1, u2, b, blocked) if sig == 'M_embeds' else FN[sig](u1, u2, b)
        if r[0]: at.append(mo)
    if not any_: return None
    return bool(at) and not (at == ['load'] and sig != 'P_perf')

def fires1(sig, C, B, blocked):
    if sig == 'N_nav':
        if not ok(C): return None
        if not ok(B): return True
        fu = lambda v: urlsplit((v.get('nav') or {}).get('final_url') or '').hostname
        return fu(B) != fu(C)
    if not (ok(C) and ok(B)): return None
    sc, sb = C.get('state') or {}, B.get('state') or {}
    at, any_ = [], False
    for mo in MOMENTS:
        u, b = sc.get(mo), sb.get(mo)
        if not (u and b) or any(x.get('err') or x.get('timeout') for x in (u, b)): continue
        any_ = True
        r = t_embeds(u, u, b, blocked) if sig == 'M_embeds' else FN[sig](u, u, b)
        if r[0]: at.append(mo)
    if not any_: return None
    return bool(at) and not (at == ['load'] and sig != 'P_perf')

rk = collections.defaultdict(list)
if os.path.exists(a.rekey_cases):
    for l in open(a.rekey_cases):
        c = json.loads(l); rk[c['site']].append(c)
rk_sites = {f[:-8] for f in os.listdir(os.path.join(a.rekey, 'block'))} if os.path.isdir(a.rekey) else set()
S1 = {(r['site'], r['sig']): r['v'] for r in json.load(open(a.step1))}

rows = []
for e in map(json.loads, open(a.eval)):
    if not e['label']: continue
    s = e['site']
    C1, B1 = load(a.rep1, 'cdp', s), load(a.rep1, 'block', s)
    for sig, lab in e['label'].items():
        how = 'rep1'
        if sig == 'F_func':
            how = 'rekey'
            if s not in rk_sites: v = None
            else: v = any(c['kind'] in ('element', 'link') for c in rk[s])
        elif sig == 'E_error' or ((C1 is None or B1 is None) and s not in rk_sites): v = None
        elif sig == 'V_pixels' and (C1 is None or B1 is None): v = None
        elif sig == 'V_pixels':
            ic, ib = shot('cdp', s), shot('block', s)
            g = ((C1.get('state') or {}).get('settle') or {}).get('grid')
            noise = (lab.get('detail') or {}).get('noise')
            if ic is None or ib is None or noise is None or not g or ad_share(g) >= 0.1: v = None
            else: v = pixel_diff(ic, ib, ad_mask(g)) >= max(12.0, 2.5 * noise)
        elif s in rk_sites:
            R1, R2, RB = load(a.rekey, 'cdp', s), load(a.rekey, 'ext', s), load(a.rekey, 'block', s)
            blocked = {(urlsplit(b['url']).hostname or '') for b in (RB or {}).get('blocked') or []}
            v = fires2(sig, R1, R2, RB, blocked) if RB else None; how = 'rekey'
        else:
            blocked = {(urlsplit(b['url']).hostname or '') for b in B1.get('blocked') or []}
            v = fires1(sig, C1, B1, blocked)
        verdict = 'untestable' if v is None else 'real' if v else 'not_real'
        rows.append({'site': s, 'sig': sig, 'v': verdict, 'step1': S1.get((s, sig)), 'drift': S1.get((s, sig)) == 'vanilla_unstable', 'how': how})

json.dump(rows, open(a.out, 'w'))
N = len(rows); f = lambda k, n: f'{k:,} ({100*k/n:.1f}%)' if n else '–'
by = collections.defaultdict(collections.Counter)
for r in rows: by[r['sig']][r['v']] += 1
L = ['# 라벨 잡음 1b단계: 같은 시각 비교로 내용 변화(drift)와 잡음 분리', '',
     f'Labelled cases: {N:,}.', '',
     '| 신호 | 사례 | real (t0·t1 둘 다 같은 시각 비교에서 깨짐) | not_real | untestable |', '|---|---|---|---|---|']
for sig in sorted(by, key=lambda k: -sum(by[k].values())):
    n = sum(by[sig].values()); L.append(f'| {sig} | {n:,} | ' + ' | '.join(f(by[sig][v], n) for v in ('real', 'not_real', 'untestable')) + ' |')
tot = collections.Counter(r['v'] for r in rows)
L.append(f'| 전체 | {N:,} | ' + ' | '.join(f(tot[v], N) for v in ('real', 'not_real', 'untestable')) + ' |')
for h in ('rekey', 'rep1'):
    hr = [r for r in rows if r['how'] == h]; hc = collections.Counter(r['v'] for r in hr)
    L.append(f'- t1 측정 방식 {h}: ' + ', '.join(f'{k} {f(hc[k], len(hr))}' for k in ('real', 'not_real', 'untestable')))
dr = [r for r in rows if r['drift']]
dc = collections.Counter(r['v'] for r in dr)
L += ['', f'1단계에서 "차단 안 해도 깨짐"(vanilla_unstable)이던 {len(dr):,}건을 같은 시각으로 다시 보면: ' + ', '.join(f'{k} {f(dc[k], len(dr))}' for k in ('real', 'not_real', 'untestable')),
      '- real이면 그 차이는 라벨 잡음이 아니라 시간에 따른 내용 변화였다는 뜻이다.', '',
      '1단계 판정 × 1b 판정:', '', '| 1단계 \\ 1b | real | not_real | untestable |', '|---|---|---|---|']
x = collections.defaultdict(collections.Counter)
for r in rows: x[r['step1'] or '(none)'][r['v']] += 1
for k in sorted(x, key=lambda k: -sum(x[k].values())):
    L.append(f'| {k} | ' + ' | '.join(f'{x[k][v]:,}' for v in ('real', 'not_real', 'untestable')) + ' |')
L += ['', '- 같은 시각 반복 방문은 참조가 vanilla 1회뿐이라 허용 오차가 원래 라벨(두 vanilla의 차이)보다 좁다. real은 다소 넉넉하게 잡힌다.',
      '- rekey: 키 수정 재측정(cdp·ext·block을 연달아, 713개 사이트)에서 원래 라벨과 같은 두-참조 검사. rep1: 나머지 사이트, 반복 방문 cdp 하나를 참조로.',
     '- F_func는 키 수정 재측정(runs_v4_rekey, 713개 사이트)의 기능 사례 유무로 본다.']
open(a.md, 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))
