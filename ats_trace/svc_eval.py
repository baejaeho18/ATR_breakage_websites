#!/usr/bin/env python3
"""Per-service default (pre0 with the out-of-fold service map: services predicted safe are blocked, every other
ATS request gets shadow): live restoration on the confirmed broken sites, same-crawl comparison, v2 signals."""
import json, gzip, os, collections, sys
from urllib.parse import urlsplit
sys.argv = [sys.argv[0], '--runs', '/home/user/atr_data/runs_svc', '--out', '/dev/null']
import signals_v2 as S2
A = '/home/user/atr_data'; RUNS = f'{A}/runs_svc'
SITES = [json.loads(l)['site'] for l in open(f'{A}/sites_clean.jsonl')]
MOMENTS = ['load', 'settle', 'scrolled']; MODES = ['block', 'shadow', 'pre0']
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
MAP = json.load(open(f'{A}/svc_map.json'))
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
    acts = collections.Counter(x.get('action') for x in V['pre0'].get('blocked') or [])
    R.append({'site': s, 'wall': iswall(s), 'sg': {m: sorted(v) for m, v in sg.items()}, 'acts': dict(acts), 'n_block': len(V['block'].get('blocked') or []), 'n_shadow': len(V['shadow'].get('blocked') or []), 'mapped': len(MAP.get(s, []))})
os.makedirs('../reports/p3', exist_ok=True); json.dump(R, open('../reports/p3/svc_restore.json', 'w'), indent=0)
f = lambda k, n: f'{k}/{n} ({100*k/n:.1f}%)' if n else '–'
L = ['# 서비스별 기본값 실측: 복구\n',
     f'대상: 확정 깨짐 사이트 {len(SITES)}개. 비교 가능 {len(R)}개 (제외: {dict(skip)}). 같은 크롤에서 vanilla 2회, block, shadow, 서비스별 기본값을 차례로 방문했다. v2 신호(성능 제외).\n',
     '서비스별 기본값 = 서비스 사전(F1+F2, t=0.01, 그 사이트를 뺀 학습 폴드로 계산)이 완전 차단 안전으로 본 서비스의 요청은 차단하고, 나머지 ATS 요청은 shadow로 처리한다.\n']
def tab(title, rows):
    n = len(rows)
    if not n: return
    brk = {m: [r for r in rows if r['sg'][m]] for m in MODES}; bb = brk['block']; nb = len(bb); T = ('shadow', 'pre0')
    L.extend(['', f'## {title} ({n}개)\n', '| | block | shadow | 서비스별 기본값 |', '|---|---|---|---|',
              '| 깨짐 신호가 있는 사이트 | ' + ' | '.join(f(len(brk[m]), n) for m in MODES) + ' |',
              f'| block에서 깨진 {nb}개 중 신호가 전부 사라짐 | – | ' + ' | '.join(f(sum(1 for r in bb if not r["sg"][m]), nb) for m in T) + ' |',
              f'| block에서 깨진 {nb}개 중 block의 신호가 하나라도 사라짐 | – | ' + ' | '.join(f(sum(1 for r in bb if set(r["sg"]["block"]) - set(r["sg"][m])), nb) for m in T) + ' |',
              f'| block에 없던 신호가 새로 생김 | – | ' + ' | '.join(f(sum(1 for r in rows if set(r["sg"][m]) - set(r["sg"]["block"])), n) for m in T) + ' |'])
tab('전체', R); tab('경고창·벽 사이트', [r for r in R if r['wall']]); tab('경고창이 아닌 깨짐 사이트', [r for r in R if not r['wall']])
bb = [r for r in R if r['sg']['block']]
both = sum(1 for r in bb if not r['sg']['shadow'] and not r['sg']['pre0']); so = sum(1 for r in bb if not r['sg']['shadow'] and r['sg']['pre0']); co = sum(1 for r in bb if r['sg']['shadow'] and not r['sg']['pre0'])
A_ = collections.Counter()
for r in R: A_.update(r['acts'])
tot = sum(A_.values()); nm = sum(1 for r in R if r['mapped'])
L += ['', '## shadow와의 일치\n', f'- block에서 깨진 {len(bb)}개 중: 둘 다 복구 {f(both, len(bb))}, shadow만 복구 {f(so, len(bb))}, 서비스별 기본값만 복구 {f(co, len(bb))}.',
      '', '## 서비스별 기본값이 ATS 요청을 처리한 방식\n', '| 처리 | 요청 수 |', '|---|---|',
      f"| 차단 | {f(A_.get('block', 0), tot)} |", f"| 코드 실행 (shadow) | {f(A_.get('run', 0), tot)} |", f"| 가짜 응답 (shadow) | {f(A_.get('fake', 0), tot)} |",
      '', f'- 사전에 차단 안전 서비스가 하나라도 있는 사이트: {f(nm, len(R))}.',
      f"- 차단이 0건인 사이트: {f(sum(1 for r in R if not r['acts'].get('block')), len(R))}.",
      f"- 같은 크롤에서 block이 차단한 요청 {sum(r['n_block'] for r in R):,}건, shadow가 처리한 ATS 요청 {sum(r['n_shadow'] for r in R):,}건."]
open('../reports/p3/svc_restore.md', 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))
