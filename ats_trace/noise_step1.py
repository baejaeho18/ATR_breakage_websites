#!/usr/bin/env python3
"""Label-noise step 1: does a labelled case reproduce on a repeat visit?

For each case (site, signal) in eval.jsonl, with originals u1=cdp, u2=ext, b0=block (runs_v4) and
repeat visits c1=cdp, b1=block (runs_rep1; optionally b2=block from runs_rep2):
  vanilla_unstable  the repeat unblocked visit c1 itself fires the signal against (u1, u2): the
                    "breakage" appears without blocking -> noise
  reproduced        b1 fires the signal again (b0 and b1 agree: 2 of 2 block visits)
  not_reproduced    b1 does not fire; with b2: majority of (b0, b1, b2) decides
  untestable        repeat visit missing / failed / no comparable capture
F_func: same element key probed in repeat visits; works() as in extract_cases.py.
usage: noise_step1.py --runs RUNS_V4 --rep1 RUNS_REP1 [--rep2 RUNS_REP2] --out step1.json --md step1.md [--tiebreak sites_rep2.jsonl]
"""
import argparse, collections, gzip, json, os
from urllib.parse import urlsplit
from signals import TESTS, t_embeds

ap = argparse.ArgumentParser()
ap.add_argument('--runs', default='/home/user/atr_data/runs_v4')
ap.add_argument('--rep1', default='/home/user/atr_data/runs_v4_rep1')
ap.add_argument('--rep2')
ap.add_argument('--eval', default='/home/user/atr_data/an_v4/eval.jsonl')
ap.add_argument('--sites', default='/home/user/atr_data/sites.jsonl')
ap.add_argument('--out', required=True)
ap.add_argument('--md', required=True)
ap.add_argument('--tiebreak', help='write sites whose cases need a third block visit')
a = ap.parse_args()
FN = dict(TESTS)
MOMENTS = ['load', 'settle', 'scrolled']

def load(d, m, s):
    if not d: return None
    p = os.path.join(d, m, s + '.json.gz')
    try: return json.load(gzip.open(p)) if os.path.exists(p) else None
    except Exception: return None
def ok(v):
    n = (v or {}).get('nav') or {}
    return bool(v) and not v.get('error') and not n.get('error') and (n.get('status') or 0) < 400
def works(r): return bool(r and r.get('found') and (r.get('ran') or (r.get('muts') or 0) > 0 or (r.get('requests') or 0) > 0))
def probes(v): return {r.get('key'): r for r in ((v or {}).get('probe') or {}).get('results') or []}

def fires(sig, U1, U2, X, blocked):
    """does visit X show signal sig against references U1, U2 (beyond load-only transients)"""
    if sig == 'N_nav':
        if not ok(X): return True
        fu = lambda v: urlsplit((v.get('nav') or {}).get('final_url') or '').hostname
        return fu(U1) == fu(U2) and fu(X) != fu(U1)
    if not ok(X): return None
    s1, s2, sx = ((v.get('state') or {}) for v in (U1, U2, X))
    at = []
    for mo in MOMENTS:
        u1, u2, b = s1.get(mo), s2.get(mo), sx.get(mo)
        if not (u1 and u2 and b) or any(x.get('err') or x.get('timeout') for x in (u1, u2, b)): continue
        r = t_embeds(u1, u2, b, blocked) if sig == 'M_embeds' else FN[sig](u1, u2, b)
        at.append(mo) if r[0] else None
    if not any(sx.get(m) for m in MOMENTS): return None
    return bool(at) and not (at == ['load'] and sig != 'P_perf')

def func(keys, C, B):
    pc, pb = probes(C), probes(B)
    t = [k for k in keys if k in pc and k in pb]
    if not t or not works_any(pc, t): return None
    return any(works(pc[k]) and not works(pb[k]) for k in t)
def works_any(p, t): return any(works(p[k]) for k in t)

E = [json.loads(l) for l in open(a.eval)]
rows, need3 = [], set()
for e in E:
    if not e['label']: continue
    s = e['site']
    C1, B1 = load(a.rep1, 'cdp', s), load(a.rep1, 'block', s)
    if C1 is None or B1 is None: continue
    U1, U2, B0 = load(a.runs, 'cdp', s), load(a.runs, 'ext', s), load(a.runs, 'block', s)
    B2 = load(a.rep2, 'block', s)
    blocked = {(urlsplit(b['url']).hostname or '') for b in (B0 or {}).get('blocked', [])}
    for sig, lab in e['label'].items():
        if sig in ('V_pixels', 'E_error'):
            v = 'untestable'; rows.append({'site': s, 'sig': sig, 'v': v}); continue
        if sig == 'F_func':
            keys = [k for k in (lab.get('detail') or []) if k]
            r1 = func(keys, C1, B1); r2 = func(keys, C1, B2) if B2 else None
            van = None
        else:
            if not (U1 and U2): continue
            van = fires(sig, U1, U2, C1, blocked)
            r1 = fires(sig, U1, U2, B1, blocked); r2 = fires(sig, U1, U2, B2, blocked) if B2 else None
        if van: v = 'vanilla_unstable'
        elif r1 is None: v = 'untestable'
        elif r1: v = 'reproduced'
        elif r2 is None: v = 'not_reproduced'; need3.add(s)
        else: v = 'reproduced_2of3' if r2 else 'not_reproduced_2of3'
        rows.append({'site': s, 'sig': sig, 'v': v})

json.dump(rows, open(a.out, 'w'))
if a.tiebreak:
    src = {json.loads(l)['site']: l.rstrip('\n') for l in open(a.sites)}
    open(a.tiebreak, 'w').write(''.join(src[s] + '\n' for s in sorted(need3) if s in src))
N = len(rows); f = lambda k, n: f'{k:,} ({100*k/n:.1f}%)' if n else '0'
V = ['reproduced', 'reproduced_2of3', 'not_reproduced', 'not_reproduced_2of3', 'vanilla_unstable', 'untestable']
by = collections.defaultdict(collections.Counter)
for r in rows: by[r['sig']][r['v']] += 1
L = ['# 라벨 잡음 1단계: 반복 방문 재현성', '',
     f'Cases with a repeat visit: {N:,} on {len({r["site"] for r in rows}):,} sites (of {sum(1 for e in E if e["label"]):,} broken sites).', '',
     '| 신호 | 사례 | ' + ' | '.join(V) + ' |', '|---|---|' + '---|' * len(V)]
for sig in sorted(by, key=lambda k: -sum(by[k].values())):
    n = sum(by[sig].values()); L.append(f'| {sig} | {n:,} | ' + ' | '.join(f(by[sig][v], n) for v in V) + ' |')
tot = collections.Counter(r['v'] for r in rows)
L.append(f'| 전체 | {N:,} | ' + ' | '.join(f(tot[v], N) for v in V) + ' |')
L += ['', '- reproduced: 반복 방문의 block에서도 같은 신호. vanilla_unstable: 차단 안 한 반복 방문에서도 같은 신호(잡음).',
      '- not_reproduced: 1회차만 깨짐, 3번째 block 방문으로 판정 대기. *_2of3: 3번 중 다수결.',
      '- untestable: V_pixels·E_error(이 비교 방식 밖), 반복 방문 실패, 같은 요소 키가 반복 방문에서 안 잡힘.']
open(a.md, 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))
