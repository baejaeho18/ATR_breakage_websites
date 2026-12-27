#!/usr/bin/env python3
"""Two variants of the per-service default (A: site predictor -> full shadow; B: top-20 common services never blocked): live restoration on the confirmed broken sites, same-crawl comparison, v2 signals."""
import json, gzip, os, collections, sys
from urllib.parse import urlsplit
sys.argv = [sys.argv[0], '--runs', '/home/user/atr_data/runs_svA', '--out', '/dev/null']
import signals_v2 as S2
A = '/home/user/atr_data'; RUNS = f'{A}/runs_svA'
SITES = [json.loads(l)['site'] for l in open(f'{A}/sites_clean.jsonl')]
MOMENTS = ['load', 'settle', 'scrolled']; MODES = ['block', 'shadow', 'pre0A', 'pre0B']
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
FJ = {j['site']: j for j in json.load(open('../reports/noise/full_judgments.json'))}
LC = json.load(open('../reports/noise/labels_confirmed.json'))
gate = {l['site'] for l in LC if l['src'] == 'wall_site'}; wall_r = {'wall', 'wall_t1', 'adblock_notice', 'consent_wall_under_block'}
iswall = lambda s: s in gate or (s in FJ and FJ[s]['manual'] == 'real' and FJ[s]['reason'] in wall_r)
R = []; skip = collections.Counter()
for s in SITES:
    U1, U2 = load('cdp', s), load('ext', s); V = {m: load(m, s) for m in MODES}
    if not (ok(U1) and ok(U2)): skip['vanilla 실패'] += 1; continue
    if any(V[m] is None for m in MODES): skip['모드 누락'] += 1; continue
    sg = {m: sigs(U1, U2, V[m]) for m in MODES}
    if any(v is None for v in sg.values()): skip['상태 기록 없음'] += 1; continue
    acts = {m: dict(collections.Counter(x.get('action') for x in V[m].get('blocked') or [])) for m in ('pre0A','pre0B')}
    R.append({'site': s, 'wall': iswall(s), 'sg': {m: sorted(v) for m, v in sg.items()}, 'acts': acts})
json.dump(R, open('../reports/p3/svab_restore.json', 'w'), indent=0)
f = lambda k, n: f'{k}/{n} ({100*k/n:.1f}%)' if n else '–'
L = ['# 서비스별 기본값의 두 변형 실측: 복구\n',
     f'대상: 확정 깨짐 사이트 {len(SITES)}개. 비교 가능 {len(R)}개 (제외: {dict(skip)}). 같은 크롤에서 vanilla 2회, block, shadow, 변형 A를 방문했고, 변형 B는 바로 이어진 크롤에서 방문해 같은 vanilla·block과 비교했다. v2 신호(성능 제외).\n',
     '- 변형 A: 사이트 예측기(학습 폴드 밖 점수, 재현율 90% 임계값)가 위험하다고 본 사이트는 ATS 요청 전부를 shadow로, 나머지 사이트는 서비스별 기본값으로 처리한다.',
     '- 변형 B: 서비스별 기본값에서, 깨진 사이트에 가장 자주 나오는 서비스 20개(그 사이트를 빼고 계산)는 차단하지 않고 shadow로 처리한다.\n']
T = ('shadow', 'pre0A', 'pre0B')
def tab(title, rows):
    n = len(rows)
    if not n: return
    brk = {m: [r for r in rows if r['sg'][m]] for m in MODES}; bb = brk['block']; nb = len(bb)
    L.extend(['', f'## {title} ({n}개)\n', '| | block | shadow | 변형 A | 변형 B |', '|---|---|---|---|---|',
              '| 깨짐 신호가 있는 사이트 | ' + ' | '.join(f(len(brk[m]), n) for m in MODES) + ' |',
              f'| block에서 깨진 {nb}개 중 신호가 전부 사라짐 | – | ' + ' | '.join(f(sum(1 for r in bb if not r["sg"][m]), nb) for m in T) + ' |',
              f'| block에서 깨진 {nb}개 중 block의 신호가 하나라도 사라짐 | – | ' + ' | '.join(f(sum(1 for r in bb if set(r["sg"]["block"]) - set(r["sg"][m])), nb) for m in T) + ' |',
              f'| block에 없던 신호가 새로 생김 | – | ' + ' | '.join(f(sum(1 for r in rows if set(r["sg"][m]) - set(r["sg"]["block"])), n) for m in T) + ' |'])
tab('전체', R); tab('경고창·벽 사이트', [r for r in R if r['wall']]); tab('경고창이 아닌 깨짐 사이트', [r for r in R if not r['wall']])
bb = [r for r in R if r['sg']['block']]; sh = [r for r in bb if not r['sg']['shadow']]
L += ['', '## shadow가 복구한 사이트 중 변형도 복구한 비율\n', '| 변형 | 복구 |', '|---|---|']
for m, nm in (('pre0A', '변형 A'), ('pre0B', '변형 B')): L.append(f"| {nm} | {f(sum(1 for r in sh if not r['sg'][m]), len(sh))} |")
L += ['', '## ATS 요청을 처리한 방식\n', '| 처리 | 변형 A | 변형 B |', '|---|---|---|']
C = {m: collections.Counter() for m in ('pre0A', 'pre0B')}
for r in R:
    for m in C: C[m].update(r['acts'][m])
for k, nm in (('block', '차단'), ('run', '코드 실행 (shadow)'), ('fake', '가짜 응답 (shadow)')):
    L.append(f'| {nm} | ' + ' | '.join(f(C[m].get(k, 0), sum(C[m].values())) for m in ('pre0A', 'pre0B')) + ' |')
L.append('| 차단이 0건인 사이트 | ' + ' | '.join(f(sum(1 for r in R if not r['acts'][m].get('block')), len(R)) for m in ('pre0A', 'pre0B')) + ' |')
L += ['', '유출은 두 변형에 대해 측정하지 않았다.']
open('../reports/p3/svab_restore.md', 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))
