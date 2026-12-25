#!/usr/bin/env python3
"""Clean shadow (SHADOW_CLEAN: ATS code fetched outside the browser, no Cookie / Referer / Set-Cookie):
does it keep the restoration of plain shadow? Same-crawl comparison on the confirmed broken sites, v2 signals."""
import json, gzip, os, collections, sys
from urllib.parse import urlsplit
sys.argv = [sys.argv[0], '--runs', '/home/user/atr_data/runs_cl', '--out', '/dev/null']
import signals_v2 as S2
A = '/home/user/atr_data'; RUNS = f'{A}/runs_cl'
SITES = [json.loads(l)['site'] for l in open(f'{A}/sites_clean.jsonl')]
MOMENTS = ['load', 'settle', 'scrolled']; MODES = ['block', 'shadow', 'shadowc']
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
    c = V['shadowc']
    R.append({'site': s, 'wall': iswall(s), 'sg': {m: sorted(v) for m, v in sg.items()}, 'exc': {m: len(V[m].get('exceptions') or []) for m in MODES},
              'clean': len(c.get('clean') or []), 'clean_bad': sum(1 for x in c.get('clean') or [] if x['status'] >= 400), 'clean_err': len(c.get('clean_err') or [])})
os.makedirs('../reports/p3', exist_ok=True); json.dump(R, open('../reports/p3/clean_restore.json', 'w'), indent=0)
f = lambda k, n: f'{k}/{n} ({100*k/n:.1f}%)' if n else '–'
L = ['# 헤더 제거 shadow가 복구율을 유지하나\n',
     f'대상: 확정 깨짐 사이트 {len(SITES)}개. 비교 가능 {len(R)}개 (제외: {dict(skip)}). 같은 크롤에서 vanilla 2회, block, shadow를 방문하고, 이어서 헤더 제거 shadow를 방문했다. v2 신호(성능 제외).\n',
     '헤더 제거 shadow = ATS 코드(스크립트·스타일시트·iframe 문서)를 브라우저 밖에서 쿠키·Referer 없이 받아 넘기고 Set-Cookie를 뺀다.\n']
def tab(title, rows):
    n = len(rows)
    if not n: return
    brk = {m: [r for r in rows if r['sg'][m]] for m in MODES}; bb = brk['block']; nb = len(bb); T = ('shadow', 'shadowc')
    L.extend(['', f'## {title} ({n}개)\n', '| | block | shadow | 헤더 제거 shadow |', '|---|---|---|---|',
              '| 깨짐 신호가 있는 사이트 | ' + ' | '.join(f(len(brk[m]), n) for m in MODES) + ' |',
              f'| block에서 깨진 {nb}개 중 신호가 전부 사라짐 | – | ' + ' | '.join(f(sum(1 for r in bb if not r["sg"][m]), nb) for m in T) + ' |',
              f'| block에서 깨진 {nb}개 중 block의 신호가 하나라도 사라짐 | – | ' + ' | '.join(f(sum(1 for r in bb if set(r["sg"]["block"]) - set(r["sg"][m])), nb) for m in T) + ' |',
              f'| block에 없던 신호가 새로 생김 | – | ' + ' | '.join(f(sum(1 for r in rows if set(r["sg"][m]) - set(r["sg"]["block"])), n) for m in T) + ' |'])
tab('전체', R); tab('경고창·벽 사이트', [r for r in R if r['wall']]); tab('경고창이 아닌 깨짐 사이트', [r for r in R if not r['wall']])
bb = [r for r in R if r['sg']['block']]
both = sum(1 for r in bb if not r['sg']['shadow'] and not r['sg']['shadowc']); so = sum(1 for r in bb if not r['sg']['shadow'] and r['sg']['shadowc']); co = sum(1 for r in bb if r['sg']['shadow'] and not r['sg']['shadowc'])
tc = sum(r['clean'] for r in R)
L += ['', '## 두 방식의 일치\n', f'- block에서 깨진 {len(bb)}개 중: 둘 다 복구 {f(both, len(bb))}, shadow만 복구 {f(so, len(bb))}, 헤더 제거 shadow만 복구 {f(co, len(bb))}.',
      f"- 브라우저 밖에서 받은 코드 요청 {tc:,}건 중 4xx·5xx 응답 {f(sum(r['clean_bad'] for r in R), tc)}, 받기 실패 {sum(r['clean_err'] for r in R):,}건.",
      f"- 처리되지 않은 예외가 shadow보다 늘어난 사이트: {f(sum(1 for r in R if r['exc']['shadowc'] > r['exc']['shadow']), len(R))}, 줄어든 사이트: {f(sum(1 for r in R if r['exc']['shadowc'] < r['exc']['shadow']), len(R))}."]
open('../reports/p3/clean_restore.md', 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))
