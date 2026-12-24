#!/usr/bin/env python3
"""Label noise step 4b: recount the labels with the v2 signal rules (signals_v2.py) and the
same-time repeat, and check the result against the manual verdicts of step 3.

Per site in eval.jsonl (both unblocked visits fine):
  t0      v2 tests on runs_v4 cdp, ext, block (fires at settle or scrolled, P_perf at any moment).
          V_pixels and N_nav as in v1 (V_pixels needs the screenshots; it is kept only if confirmed).
          F_func: an_v4/cases.jsonl element/link cases minus body/html keys, ad-like keys,
          elements made by an ATS script and links to ATS hosts.
  confirm the same test at another time, within one time: the key-fixed re-measurement
          (runs_v4_rekey, two references) where it exists, else the repeat visit (rep1 cdp vs rep1
          block). V_pixels: the step 1b verdict.
  clean   t0 fires and (confirmed, or the signal is an anti-adblock wall: walls are often
          intermittent and are breakage whenever they show).
  pending t0 fires and no same-time repeat exists (not counted as clean).

Output: an_v4_clean/eval.jsonl (eval.jsonl with label = clean label; the other files of an_v4 are
linked), reports/noise/relabel_v2.md, and the per-case table relabel_v2.json.
"""
import argparse, collections, gzip, json, os
from urllib.parse import urlsplit
import signals_v2 as S2

ap = argparse.ArgumentParser()
ap.add_argument('--data', default='/home/user/atr_data')
ap.add_argument('--step1b', default='../reports/noise/step1b.json')
ap.add_argument('--judg', default='../reports/noise/step3_judgments.json')
ap.add_argument('--md', default='../reports/noise/relabel_v2.md')
ap.add_argument('--out-json', default='../reports/noise/relabel_v2.json')
ap.add_argument('--limit', type=int, default=0)
a = ap.parse_args()
D = a.data
FN = dict(S2.TESTS)
MOMENTS = ['load', 'settle', 'scrolled']

def load(d, m, s):
    p = os.path.join(D, d, m, s + '.json.gz')
    try: return json.load(gzip.open(p)) if os.path.exists(p) else None
    except Exception: return None
def ok(v):
    n = (v or {}).get('nav') or {}
    return bool(v) and not v.get('error') and not n.get('error') and (n.get('status') or 0) < 400
fu = lambda v: urlsplit((v.get('nav') or {}).get('final_url') or '').hostname
def bl(v): return frozenset((urlsplit(b['url']).hostname or '') for b in (v or {}).get('blocked') or [])

def page_sigs(U1, U2, X):
    """v2 page-state signals of X against references U1, U2 (U2 may be U1). None = not comparable."""
    if not (ok(U1) and ok(U2)): return None
    if not ok(X): return {'N_nav': {'error': ((X or {}).get('nav') or {}).get('status') or ((X or {}).get('nav') or {}).get('error')}}
    if fu(U1) == fu(U2) and fu(X) and fu(X) != fu(U1): return {'N_nav': {'final': fu(X), 'expected': fu(U1)}}
    blocked = bl(X)
    s1, s2, sx = ((v.get('state') or {}) for v in (U1, U2, X))
    if not all(s.get('settle') for s in (s1, s2, sx)): return None
    out = {}
    for name, fn in S2.TESTS:
        at, det = [], None
        for mo in MOMENTS:
            u1, u2, b = s1.get(mo), s2.get(mo), sx.get(mo)
            if not (u1 and u2 and b) or any(x.get('err') or x.get('timeout') for x in (u1, u2, b)): continue
            r = fn(u1, u2, b, blocked)
            if r[0]: at.append(mo); det = det or r[1]
        if at and not (at == ['load'] and name != 'P_perf'):
            out[name] = det
    return out

cases = collections.defaultdict(list)
for l in open(f'{D}/an_v4/cases.jsonl'):
    c = json.loads(l); cases[c['site']].append(c)
rk_cases = collections.defaultdict(list)
for l in open(f'{D}/an_rekey_cases.jsonl'):
    c = json.loads(l); rk_cases[c['site']].append(c)
rk_sites = {f[:-8] for f in os.listdir(f'{D}/runs_v4_rekey/block')}
B1 = {(r['site'], r['sig']): r['v'] for r in json.load(open(a.step1b))}

E = [json.loads(l) for l in open(f'{D}/an_v4/eval.jsonl')]
if a.limit: E = E[:a.limit]
rows, clean_eval, n_cmp = [], [], 0
for i, e in enumerate(E):
    s = e['site']
    V = {m: load('runs_v4', m, s) for m in ('cdp', 'ext', 'block')}
    t0 = page_sigs(V['cdp'], V['ext'], V['block']) or {}
    n_cmp += bool(t0 is not None)
    if 'V_pixels' in e['label'] and 'N_nav' not in t0: t0['V_pixels'] = e['label']['V_pixels'].get('detail')
    st = lambda m: ((V[m] or {}).get('state') or {}).get('settle')
    if 'N_nav' not in t0 and S2.vanilla_popup(st('cdp'), st('ext'), st('block')):
        for k in ('V_layout', 'V_pixels', 'C_content'): t0.pop(k, None)
    blocked = bl(V['block'])
    fc = [c for c in cases.get(s, []) if c['kind'] in ('element', 'link') and S2.func_case_ok(c, blocked)]
    if fc: t0['F_func'] = [(c.get('key') or c.get('href') or '')[:60] for c in fc]
    if not t0:
        clean_eval.append({**e, 'label': {}}); continue
    # same-time confirmation
    if s in rk_sites:
        R = {m: load('runs_v4_rekey', m, s) for m in ('cdp', 'ext', 'block')}
        t1, how = page_sigs(R['cdp'], R['ext'], R['block']), 'rekey'
        rb = bl(R['block'])
        t1f = any(c['kind'] in ('element', 'link') and S2.func_case_ok(c, rb) for c in rk_cases.get(s, []))
    else:
        C1, X1 = load('runs_v4_rep1', 'cdp', s), load('runs_v4_rep1', 'block', s)
        t1, how, t1f = (page_sigs(C1, C1, X1) if C1 and X1 else None), 'rep1', None
    lab = {}
    site_wall = bool((t0.get('G_gate') or {}).get('wall'))
    for sig, det in t0.items():
        # gates are triggered by detection that does not run on every visit: a gate seen once is
        # breakage. On a wall site the other signals describe the wall, so they stay too.
        is_wall = sig == 'G_gate' or (site_wall and sig not in S2.WEAK)
        if sig == 'F_func': c = t1f
        elif sig == 'V_pixels': c = {'real': True, 'not_real': False}.get(B1.get((s, sig)))
        else: c = None if t1 is None else sig in t1
        v = 'weak' if sig in S2.WEAK else 'clean' if (c or is_wall) else 'pending' if c is None else 'dropped'
        rows.append({'site': s, 'sig': sig, 'v': v, 'wall': bool(site_wall), 'gate': bool(is_wall), 'how': how, 'v1': sig in e['label']})
        if v == 'clean':
            old = e['label'].get(sig) or {}
            lab[sig] = {'first': old.get('first', 'settle'), 'detail': det, 'fixed': old.get('fixed'), 'wall': bool(site_wall)}
    # restoration flags of v1 apply to signals present in v1; new signals carry none
    clean_eval.append({**e, 'label': lab, 'restored': {k: {g: x for g, x in (r or {}).items() if g in lab} for k, r in (e.get('restored') or {}).items()}})
    if i % 500 == 0: print(i, len(rows), flush=True)

os.makedirs(f'{D}/an_v4_clean', exist_ok=True)
for f in os.listdir(f'{D}/an_v4'):
    p = f'{D}/an_v4_clean/{f}'
    if f != 'eval.jsonl' and not os.path.exists(p): os.symlink(f'{D}/an_v4/{f}', p)
with open(f'{D}/an_v4_clean/eval.jsonl', 'w') as fo:
    for e in clean_eval: fo.write(json.dumps(e) + '\n')
json.dump(rows, open(a.out_json, 'w'))

# ---- report
f = lambda k, n: f'{k:,} ({100*k/n:.1f}%)' if n else '–'
v1_cases = sum(len({k for k in e['label'] if k != 'E_error'}) for e in E)
v1_sites = sum(bool(set(e['label']) - {'E_error'}) for e in E)
clean_sites = {r['site'] for r in rows if r['v'] == 'clean'}
L = ['# 라벨 재집계 (신호 v2 + 같은 시각 반복 확인)', '',
     f'Sites with both unblocked visits fine: {len(E):,}. v1 label: {v1_cases:,} cases (E_error excluded) on {v1_sites:,} sites.', '',
     '| 신호 | v1 라벨 | v2 t0 발화 | clean | dropped (반복에서 안 남) | pending (반복 측정 없음) | weak (단독으로는 깨짐 아님) | clean 중 v1에 없던 것 |', '|---|---|---|---|---|---|---|---|']
by = collections.defaultdict(collections.Counter)
for r in rows:
    by[r['sig']][r['v']] += 1; by[r['sig']]['t0'] += 1; by[r['sig']]['new'] += r['v'] == 'clean' and not r['v1']
v1c = collections.Counter(k for e in E for k in e['label'] if k != 'E_error')
for sig in sorted(by, key=lambda k: -by[k]['clean']):
    c = by[sig]; L.append(f"| {sig} | {v1c[sig]:,} | {c['t0']:,} | {c['clean']:,} | {c['dropped']:,} | {c['pending']:,} | {c['weak']:,} | {c['new']:,} |")
T = collections.Counter(r['v'] for r in rows)
L.append(f"| 전체 | {v1_cases:,} | {len(rows):,} | {T['clean']:,} | {T['dropped']:,} | {T['pending']:,} | {T['weak']:,} | {sum(r['v']=='clean' and not r['v1'] for r in rows):,} |")
walls = {r['site'] for r in rows if r['wall']}
L += ['', f'- 깨진 사이트(clean 신호 ≥1): {f(len(clean_sites), len(E))} (v1: {f(v1_sites, len(E))}).',
      f'- 광고 차단 경고창 사이트: {len(walls):,} (clean 사이트의 {100*len(walls & clean_sites)/max(1,len(clean_sites)):.1f}%).',
      f'- clean 중 반복 확인 없이 가림·경고창 규칙으로 남은 사례: {sum(r["v"]=="clean" and r["gate"] for r in rows):,}.',
      f'- 사이트 수 기준 깨짐 종류 (clean, 사이트당 복수 가능):']
sc = collections.defaultdict(set)
for r in rows:
    if r['v'] == 'clean': sc[r['sig']].add(r['site'])
L += [f'  - {k}: {len(v):,}' for k, v in sorted(sc.items(), key=lambda x: -len(x[1]))]

# ---- check against the manual verdicts
J = json.load(open(a.judg))
keep = {(r['site'], r['sig']) for r in rows if r['v'] == 'clean'}
pend = {(r['site'], r['sig']) for r in rows if r['v'] == 'pending'}
wall_site = {r['site'] for r in rows if r['wall'] and r['v'] == 'clean'}
def kept(j):
    if (j['site'], j['sig']) in keep: return 'clean'
    if 'adblock_wall' in j['reason'] and j['site'] in wall_site: return 'clean'  # same wall, now under G_gate
    if (j['site'], j['sig']) in pend: return 'pending'
    if j['sig'] in S2.WEAK: return 'weak'
    return 'dropped'
M = collections.Counter((j['manual'], kept(j)) for j in J if j['sig'] != 'E_error')
L += ['', '## 수동 판정 228건과 비교 (3단계 표본, 규칙을 만든 표본이라 낙관적)', '',
      '| 수동 \\ v2 | clean | dropped | pending | weak |', '|---|---|---|---|---|']
for m in ('real', 'noise', 'unclear'):
    L.append(f'| {m} | ' + ' | '.join(str(M[(m, k)]) for k in ('clean', 'dropped', 'pending', 'weak')) + ' |')
tp, fp = M[('real', 'clean')], M[('noise', 'clean')]
fn_ = M[('real', 'dropped')] + M[('real', 'pending')] + M[('real', 'weak')]
L += ['', f'- clean의 정밀도(real / (real+noise)): {f(tp, tp+fp)}. v1 라벨 전체는 50/203 (24.6%).',
      f'- real 중 clean으로 남은 비율: {f(tp, tp+fn_)}.']
miss = [j for j in J if j['manual'] == 'real' and kept(j) != 'clean']
fpl = [j for j in J if j['manual'] == 'noise' and kept(j) == 'clean']
L += ['', '놓친 real:'] + [f"- #{j['i']} {j['site']} {j['sig']} ({j['reason']}) → {kept(j)}" for j in miss]
L += ['', '남은 noise:'] + [f"- #{j['i']} {j['site']} {j['sig']} ({j['reason']})" for j in fpl]
open(a.md, 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))
