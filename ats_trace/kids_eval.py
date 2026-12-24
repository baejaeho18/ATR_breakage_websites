#!/usr/bin/env python3
"""Loader treatment test, step 2: block the loader, load only its benign children (kids mode).
Same-crawl comparison of block / kids / shadow against two vanilla visits, v2 signals."""
import json, gzip, os, collections, sys
from urllib.parse import urlsplit
sys.argv = [sys.argv[0], '--runs', '/home/user/atr_data/runs_kids', '--out', '/dev/null']
import signals_v2 as S2
A = '/home/user/atr_data'; RUNS = f'{A}/runs_kids'
B = json.load(open(f'{A}/kids_build.json')); K = json.load(open(f'{A}/kids_map.json'))
MOMENTS = ['load', 'settle', 'scrolled']; MODES = ['block', 'kids', 'shadow']
def load(m, s):
    try: return json.load(gzip.open(f'{RUNS}/{m}/{s}.json.gz'))
    except Exception: return None
def ok(v):
    n = (v or {}).get('nav') or {}
    return bool(v) and not v.get('error') and not n.get('error') and (n.get('status') or 0) < 400
fu = lambda v: urlsplit((v.get('nav') or {}).get('final_url') or '').hostname
def sigs(U1, U2, X):
    if not ok(X): return {'N_nav'}
    if fu(U1) == fu(U2) and fu(X) and fu(X) != fu(U1): return {'N_nav'}
    blocked = frozenset((urlsplit(b['url']).hostname or '') for b in X.get('blocked') or [])
    s1, s2, sx = ((v.get('state') or {}) for v in (U1, U2, X))
    if not all(s.get('settle') for s in (s1, s2, sx)): return None
    out = set()
    for name, fn in S2.TESTS:
        at = []
        for mo in MOMENTS:
            u1, u2, b = s1.get(mo), s2.get(mo), sx.get(mo)
            if not (u1 and u2 and b) or any(x.get('err') or x.get('timeout') for x in (u1, u2, b)): continue
            if fn(u1, u2, b, blocked)[0]: at.append(mo)
        if at and not (at == ['load'] and name != 'P_perf'): out.add(name)
    return out - {'P_perf'}
bare = lambda u: u.split('?')[0]
R = []; skip = collections.Counter()
for s in B['sites']:
    U1, U2 = load('cdp', s), load('ext', s); V = {m: load(m, s) for m in MODES}
    if not (ok(U1) and ok(U2)): skip['vanilla 실패'] += 1; continue
    if any(V[m] is None for m in MODES): skip['모드 누락'] += 1; continue
    sg = {m: sigs(U1, U2, V[m]) for m in MODES}
    if any(v is None for v in sg.values()): skip['상태 기록 없음'] += 1; continue
    got = {bare(r['url']) for r in V['kids'].get('net') or [] if r.get('ev') == 'resp' and (r.get('status') or 0) < 400}
    req = {r['id']: bare(r['url']) for r in V['kids'].get('net') or [] if r.get('ev') == 'req'}
    okr = {req.get(r['id']) for r in V['kids'].get('net') or [] if r.get('ev') == 'resp' and (r.get('status') or 0) < 400}
    kk = K.get(s, []); R.append({'site': s, 'sg': {m: sorted(v) for m, v in sg.items()}, 'n_kids': len(kk), 'kids_loaded': sum(1 for k in kk if bare(k['url']) in okr),
                                 't4': s in B['t4'], 'nonwall': s in B['nonwall'], 'exc': {m: len(V[m].get('exceptions') or []) for m in MODES}})
json.dump(R, open('../reports/types/kids.json', 'w'), indent=0)
f = lambda k, n: f'{k}/{n} ({100*k/n:.1f}%)' if n else '–'
L = ['# loader 처리 방향: loader를 막고 정상 자식만 직접 싣기 (kids)\n',
     f'대상: 확정 라벨의 T4(자식) case가 있는 사이트 {len(B["t4"])}개 + 경고창이 아닌 깨짐 {len(B["nonwall"])}개 = {len(B["sites"])}개. 비교 가능 {len(R)}개 (제외: {dict(skip)}).',
     '같은 크롤에서 vanilla 2회, block, shadow, kids를 방문하고 v2 신호(성능 제외)로 비교했다.\n',
     '## 1. 정상 자식 목록 (기존 shadow 방문 기록에서)\n',
     '정상 자식 = shadow 방문에서 ATS 스크립트가 직접 부른 요청 중, 리스트에 없고 block 방문에서는 나가지 않은 것.\n',
     f'- 자식이 하나라도 있는 사이트: {f(sum(1 for x in B["stat"] if x[1]), len(B["sites"]))}. 직접 실을 수 있는 자식(스크립트·스타일시트)이 있는 사이트: {f(len(K), len(B["sites"]))}.', '',
     '| 자식 유형 | 요청 수 | 사이트 | 직접 싣기 |', '|---|---|---|---|']
tot = sum(B['types'].values())
for t, n in sorted(B['types'].items(), key=lambda x: -x[1]):
    L.append(f"| {t} | {n} ({100*n/tot:.1f}%) | {B['type_sites'][t]} | {'가능 (태그로 삽입)' if t in ('Script', 'Stylesheet') else '불가: 문서 안 자리(iframe·img)나 호출 코드(fetch)가 loader 안에 있다'} |")
def tab(title, rows):
    n = len(rows)
    if not n: return
    brk = {m: [r for r in rows if r['sg'][m]] for m in MODES}
    bb = brk['block']; nb = len(bb)
    L.extend(['', f'### {title} ({n}개)\n', '| | block | kids | shadow |', '|---|---|---|---|',
              '| 깨짐 신호가 있는 사이트 | ' + ' | '.join(f(len(brk[m]), n) for m in MODES) + ' |',
              f'| block에서 깨진 {nb}개 중 신호가 전부 사라짐 | – | ' + ' | '.join(f(sum(1 for r in bb if not r["sg"][m]), nb) for m in ('kids', 'shadow')) + ' |',
              f'| block에서 깨진 {nb}개 중 block의 신호가 하나라도 사라짐 | – | ' + ' | '.join(f(sum(1 for r in bb if set(r["sg"]["block"]) - set(r["sg"][m])), nb) for m in ('kids', 'shadow')) + ' |',
              f'| block에 없던 신호가 새로 생김 | – | ' + ' | '.join(f(sum(1 for r in rows if set(r["sg"][m]) - set(r["sg"]["block"])), n) for m in ('kids', 'shadow')) + ' |'])
L += ['', '## 2. 복구 측정']
tab('전체', R); tab('자식을 실제로 넣은 사이트', [r for r in R if r['n_kids']]); tab('넣을 자식이 없던 사이트 (kids = block)', [r for r in R if not r['n_kids']])
tab('T4 확정 사이트', [r for r in R if r['t4']]); tab('경고창이 아닌 깨짐 사이트', [r for r in R if r['nonwall']])
wk = [r for r in R if r['n_kids']]
L += ['', f"- 넣은 자식 {sum(r['n_kids'] for r in wk)}개 중 응답을 받은 것: {f(sum(r['kids_loaded'] for r in wk), sum(r['n_kids'] for r in wk))}.",
      f"- 처리되지 않은 예외가 block보다 늘어난 사이트 (자식 넣은 사이트 중): {f(sum(1 for r in wk if r['exc']['kids'] > r['exc']['block']), len(wk))}."]
open('../reports/types/kids.md', 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))
