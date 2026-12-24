#!/usr/bin/env python3
"""P0 re-measurement: breakage under the 2 lists used so far vs the 8 target lists.

Visits per site, back to back (runs_l8): cdp, ext (unblocked references), then
  block    EasyList + EasyPrivacy request rules, exceptions removed (the condition measured so far)
  block8   8 lists, request rules + element hiding + scriptlets, exceptions removed
  fixed8   8 lists as published (with their exceptions) + the per-site fix rules
A signal fires for a mode when both references agree and the mode's page differs (signals_v2 rules;
the v1 rules are reported next to them). Same-time single measurement: no repeat confirmation.
"""
import argparse, collections, gzip, json, os
from urllib.parse import urlsplit
import signals as S1
import signals_v2 as S2

ap = argparse.ArgumentParser()
ap.add_argument('--runs', default='/home/user/atr_data/runs_l8')
ap.add_argument('--eval', default='/home/user/atr_data/an_v4/eval.jsonl')
ap.add_argument('--out', default='../reports/lists8/remeasure.md')
a = ap.parse_args()
MODES = ['block', 'block8', 'fixed8']
MOMENTS = ['load', 'settle', 'scrolled']

def load(m, s):
    p = os.path.join(a.runs, m, s + '.json.gz')
    try: return json.load(gzip.open(p)) if os.path.exists(p) else None
    except Exception: return None
def ok(v):
    n = (v or {}).get('nav') or {}
    return bool(v) and not v.get('error') and not n.get('error') and (n.get('status') or 0) < 400
fu = lambda v: urlsplit((v.get('nav') or {}).get('final_url') or '').hostname

def sigs(U1, U2, X, v2=True):
    if not ok(X): return {'N_nav'}
    if fu(U1) == fu(U2) and fu(X) and fu(X) != fu(U1): return {'N_nav'}
    blocked = frozenset((urlsplit(b['url']).hostname or '') for b in X.get('blocked') or [])
    s1, s2, sx = ((v.get('state') or {}) for v in (U1, U2, X))
    if not all(s.get('settle') for s in (s1, s2, sx)): return None
    out = set()
    tests = S2.TESTS if v2 else S1.TESTS + [('M_embeds', None)]
    for name, fn in tests:
        at = []
        for mo in MOMENTS:
            u1, u2, b = s1.get(mo), s2.get(mo), sx.get(mo)
            if not (u1 and u2 and b) or any(x.get('err') or x.get('timeout') for x in (u1, u2, b)): continue
            r = fn(u1, u2, b, blocked) if v2 else (S1.t_embeds(u1, u2, b, blocked) if name == 'M_embeds' else fn(u1, u2, b))
            if r[0]: at.append(mo)
        if at and not (at == ['load'] and name != 'P_perf'): out.add(name)
    return out

def wall(X):
    s = ((X or {}).get('state') or {})
    return any(S2.wall_text(s.get(mo)) for mo in ('settle', 'scrolled'))

OLD = {e['site']: bool(set(e['label']) - {'E_error'}) for e in map(json.loads, open(a.eval))}
sites = sorted(f[:-8] for f in os.listdir(os.path.join(a.runs, 'cdp')))
R = []; skipped = collections.Counter()
for s in sites:
    U1, U2 = load('cdp', s), load('ext', s)
    V = {m: load(m, s) for m in MODES}
    if not (ok(U1) and ok(U2)): skipped['vanilla_failed'] += 1; continue
    if any(V[m] is None for m in MODES): skipped['mode_missing'] += 1; continue
    row = {'site': s, 'old_broken': OLD.get(s)}
    for m in MODES:
        row[m] = {'v2': sigs(U1, U2, V[m]), 'v1': sigs(U1, U2, V[m], False), 'wall': wall(V[m]) and not wall(U1) and not wall(U2),
                  'blocked': collections.Counter(b.get('category') for b in V[m].get('blocked') or []), 'cos': V[m].get('cosmetic'),
                  'slots': (V[m].get('slots') or {}).get('n_fold'), 'perf': ((V[m].get('state') or {}).get('settle') or {}).get('perf') or {}}
    if any(row[m]['v2'] is None for m in MODES): skipped['no_state'] += 1; continue
    R.append(row)

N = len(R); f = lambda k, n=None: f'{k:,} ({100*k/(n or N):.1f}%)' if (n or N) else '–'
VIS = lambda x: x - {'P_perf'}
L = ['# P0 재측정: 리스트 2종(요청 규칙만) 대 8종(전체 규칙)', '',
     f'Sites: {N:,} comparable (skipped: {dict(skipped)}). Earlier label: broken {sum(bool(r["old_broken"]) for r in R):,}, clean {sum(r["old_broken"] is False for r in R):,}.', '',
     '| 지표 | block (2종, 요청 규칙) | block8 (8종, 전체 규칙) | fixed8 (8종 + 예외·수정 규칙) |', '|---|---|---|---|']
def line(name, fn): L.append(f'| {name} | ' + ' | '.join(fn(m) for m in MODES) + ' |')
line('깨짐 신호 ≥1 (v2 규칙)', lambda m: f(sum(bool(r[m]['v2']) for r in R)))
line('눈에 보이는 신호 ≥1 (v2, 성능 제외)', lambda m: f(sum(bool(VIS(r[m]['v2'])) for r in R)))
line('깨짐 신호 ≥1 (v1 규칙)', lambda m: f(sum(bool(r[m]['v1']) for r in R)))
line('광고 차단 경고창이 보임', lambda m: f(sum(r[m]['wall'] for r in R)))
line('페이지 로드 실패·다른 페이지 (N_nav)', lambda m: f(sum('N_nav' in r[m]['v2'] for r in R)))
line('차단된 요청 (사이트당 중앙값)', lambda m: str(sorted(sum(r[m]['blocked'].values()) for r in R)[N // 2]) if N else '–')
line('첫 화면에 빈 광고 자리가 있는 사이트', lambda m: f(sum((r[m]['slots'] or 0) > 0 for r in R)))
line('주입된 스크립트릿이 있는 사이트', lambda m: f(sum(bool((r[m]['cos'] or {}).get('scriptlets')) for r in R)) if m != 'block' else '–')
med = lambda xs: sorted(xs)[len(xs) // 2] if xs else None
line('FCP 중앙값 (ms)', lambda m: str(med([r[m]['perf'].get('fcp') for r in R if r[m]['perf'].get('fcp')])))
L += ['', '## 신호별 사이트 수 (v2 규칙)', '', '| 신호 | block | block8 | fixed8 |', '|---|---|---|---|']
for sg in sorted({x for r in R for m in MODES for x in r[m]['v2']}):
    L.append(f'| {sg} | ' + ' | '.join(f(sum(sg in r[m]['v2'] for r in R)) for m in MODES) + ' |')
L += ['', '## block에서 block8로 갈 때 사이트의 이동 (눈에 보이는 신호, v2)', '', '| block \\ block8 | 안 깨짐 | 깨짐 |', '|---|---|---|']
for b0 in (False, True):
    L.append(f"| {'깨짐' if b0 else '안 깨짐'} | " + ' | '.join(str(sum(bool(VIS(r['block']['v2'])) == b0 and bool(VIS(r['block8']['v2'])) == b1 for r in R)) for b1 in (False, True)) + ' |')
gone = collections.Counter(x for r in R for x in VIS(r['block']['v2']) - r['block8']['v2'])
new = collections.Counter(x for r in R for x in VIS(r['block8']['v2']) - r['block']['v2'])
L += ['', '- 8종에서 사라진 신호: ' + ', '.join(f'{k} {v}' for k, v in gone.most_common()),
      '- 8종에서 새로 생긴 신호: ' + ', '.join(f'{k} {v}' for k, v in new.most_common()),
      f"- 경고창: block에만 {sum(r['block']['wall'] and not r['block8']['wall'] for r in R)}, block8에만 {sum(r['block8']['wall'] and not r['block']['wall'] for r in R)}, 둘 다 {sum(r['block']['wall'] and r['block8']['wall'] for r in R)}.",
      '', '## 차단 요청의 범주 (전체 합)', '', '| 범주 | block | block8 | fixed8 |', '|---|---|---|---|']
cats = sorted({c for r in R for m in MODES for c in r[m]['blocked']}, key=str)
for c in cats:
    L.append(f'| {c} | ' + ' | '.join(f"{sum(r[m]['blocked'][c] for r in R):,}" for m in MODES) + ' |')
L += ['', '- 한 번의 같은 시각 측정이다(반복 확인 없음). 신호 v2의 수동 판정 대비 정밀도는 58.9%이므로 절대 수치보다 모드 간 차이를 본다.',
      '- block8의 동적 요소 숨김 규칙(808개, 0.1%)과 하위 프레임 안의 요소 숨김은 적용하지 않았다.']
os.makedirs(os.path.dirname(a.out), exist_ok=True)
open(a.out, 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))
json.dump([{'site': r['site'], **{m: {'v2': sorted(r[m]['v2']), 'wall': r[m]['wall']} for m in MODES}} for r in R], open(a.out[:-3] + '.json', 'w'))
