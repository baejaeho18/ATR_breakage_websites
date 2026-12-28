#!/usr/bin/env python3
"""Confirmed broken sites revisited with the full rules of the 8 lists (request rules + element hiding +
scriptlets): does the breakage remain (block8), and do stub8 / shadow8 remove it? Same-crawl comparison, v2 signals."""
import json, gzip, os, collections, sys
from urllib.parse import urlsplit
RUN_NAME = os.environ.get('INJ_RUNS', 'runs_inj'); NINE = RUN_NAME != 'runs_inj'; OUTN = 'inj9_restore' if NINE else 'inj_restore'
sys.argv = [sys.argv[0], '--runs', f'/home/user/atr_data/{RUN_NAME}', '--out', '/dev/null']
import signals_v2 as S2
A = '/home/user/atr_data'; RUNS = f'{A}/{RUN_NAME}'
SITES = [json.loads(l)['site'] for l in open(f'{A}/sites_clean.jsonl')]
MOMENTS = ['load', 'settle', 'scrolled']; MODES = ['block', 'block8', 'stub8', 'shadow8']
NAME = {'block': '차단 (2종, 요청 규칙만)', 'block8': '차단 (8종, 전체 규칙)', 'stub8': 'stub (8종, 전체 규칙)', 'shadow8': 'shadow (8종, 전체 규칙)'}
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
VH = json.load(open(f'{A}/vendor_hits.json')) if os.path.exists(f'{A}/vendor_hits.json') else {}
gate = {l['site'] for l in LC if l['src'] == 'wall_site'}; wall_r = {'wall', 'wall_t1', 'adblock_notice', 'consent_wall_under_block'}
iswall = lambda s: s in gate or (s in FJ and FJ[s]['manual'] == 'real' and FJ[s]['reason'] in wall_r)
R = []; skip = collections.Counter()
for s in SITES:
    U1, U2 = load('cdp', s), load('ext', s); V = {m: load(m, s) for m in MODES}
    if not (ok(U1) and ok(U2)): skip['vanilla 실패'] += 1; continue
    if any(V[m] is None for m in MODES): skip['모드 누락'] += 1; continue
    sg = {m: sigs(U1, U2, V[m]) for m in MODES}
    if any(v is None for v in sg.values()): skip['상태 기록 없음'] += 1; continue
    R.append({'site': s, 'wall': iswall(s), 'admiral': 'Admiral' in (VH.get(s) or []), 'sg': {m: sorted(v) for m, v in sg.items()},
              'scriptlets': (V['block8'].get('cosmetic') or {}).get('scriptlets', 0), 'n': {m: len(V[m].get('blocked') or []) for m in MODES}})
os.makedirs('../reports/p3', exist_ok=True); json.dump(R, open(f'../reports/p3/{OUTN}.json', 'w'), indent=0)
f = lambda k, n: f'{k}/{n} ({100*k/n:.1f}%)' if n else '–'
L = ['# 스크립트 주입 규칙까지 적용하면 깨짐이 얼마나 남나\n',
     f'대상: 확정 깨짐 사이트 {len(SITES)}개. 비교 가능 {len(R)}개 (제외: {dict(skip)}). 같은 크롤에서 vanilla 2회와 아래 네 방식을 방문했다. v2 신호(성능 제외).\n',
     '8종 전체 규칙 = 요청 규칙 + 요소 숨김 + 스크립트 주입(scriptlet). 예외 규칙은 뺐다. uBlock Origin의 기본 리스트(uBlock filters)는 8종에 없다.\n']
def tab(title, rows):
    n = len(rows)
    if not n: return
    L.extend(['', f'## {title} ({n}개)\n', '| | ' + ' | '.join(NAME[m] for m in MODES) + ' |', '|---|---|---|---|---|',
              '| 깨짐 신호가 있는 사이트 | ' + ' | '.join(f(sum(1 for r in rows if r['sg'][m]), n) for m in MODES) + ' |'])
    bb = [r for r in rows if r['sg']['block']]; nb = len(bb)
    L.append(f'| 2종 차단에서 깨진 {nb}개 중 신호가 전부 사라짐 | – | ' + ' | '.join(f(sum(1 for r in bb if not r['sg'][m]), nb) for m in MODES[1:]) + ' |')
    b8 = [r for r in rows if r['sg']['block8']]; n8 = len(b8)
    L.append(f'| 8종 차단에서 깨진 {n8}개 중 신호가 전부 사라짐 | – | – | ' + ' | '.join(f(sum(1 for r in b8 if not r['sg'][m]), n8) for m in MODES[2:]) + ' |')
    L.append('| 2종 차단에 없던 신호가 새로 생김 | – | ' + ' | '.join(f(sum(1 for r in rows if set(r['sg'][m]) - set(r['sg']['block'])), n) for m in MODES[1:]) + ' |')
tab('전체', R); tab('경고창·벽 사이트', [r for r in R if r['wall']]); tab('경고창이 아닌 깨짐 사이트', [r for r in R if not r['wall']])
tab('HTML에 Admiral이 있는 사이트', [r for r in R if r['admiral']]); tab('스크립트 주입 규칙이 1개 이상 적용된 사이트', [r for r in R if r['scriptlets']])
b8 = [r for r in R if r['sg']['block8']]
c = collections.Counter(('stub' if not r['sg']['stub8'] else '') + ('+shadow' if not r['sg']['shadow8'] else '') or '둘 다 실패' for r in b8)
L += ['', '## 8종 차단에서 깨진 사이트의 stub·shadow 조합\n', '| 결과 | 사이트 |', '|---|---|'] + [f'| {k} | {f(v, len(b8))} |' for k, v in c.most_common()]
L += ['', f"- 요청 처리 수 합계: " + ', '.join(f"{NAME[m]} {sum(r['n'][m] for r in R):,}건" for m in MODES) + '.']
T = '\n'.join(L) + '\n'
if NINE: T = T.replace('8종', '9종').replace('uBlock Origin의 기본 리스트(uBlock filters)는 9종에 없다.', '9종 = 8종 + uBlock Origin의 기본 리스트(uBlock filters).')
open(f'../reports/p3/{OUTN}.md', 'w').write(T); print(T)
