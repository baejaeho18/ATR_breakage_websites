#!/usr/bin/env python3
"""Compare handling variants on the confirmed broken sites, same-crawl unblocked visits as reference.
Usage: python3 stage_eval.py <out_name> <title> <ref_run_dir> name=label=run_dir/mode ...
Per variant: (1) recorded-difference signals vs the unblocked visits, (2) in-visit signs (wall, blank) that need no reference.
Writes reports/p3/<out_name>.{md,json}.
"""
import json, gzip, os, collections, sys, re
from urllib.parse import urlsplit
OUT, TITLE, REF = sys.argv[1], sys.argv[2], sys.argv[3]
VAR = [a.split('=') for a in sys.argv[4:]]
sys.argv = [sys.argv[0], '--runs', REF, '--out', '/dev/null']
import signals_v2 as S2
A = '/home/user/atr_data'
SITES = [json.loads(l)['site'] for l in open(f'{A}/sites_clean.jsonl')]
MOMENTS = ['load', 'settle', 'scrolled']; MODES = [v[0] for v in VAR]; LAB = {v[0]: v[1] for v in VAR}; PATH = {v[0]: v[2] for v in VAR}
def loadp(p, s):
    try: return json.load(gzip.open(f'{p}/{s}.json.gz'))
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
TXT = re.compile(r"ad[\s\-_]?block|ads?[\s\-]?blocker|adblocker|block(ing|ed)? ads|disable .{0,30}(ad|block)|turn off .{0,30}(ad|block)|whitelist|allow ads|"
                 r"광고\s*차단|애드\s*블록|広告ブロック|アドブロック|广告拦截|廣告攔截|去广告|"
                 r"bloqueador|bloqueur|blocco (degli )?annunci|werbeblocker|adblok|блокировщик|блокиратор|"
                 r"reklam engelle|chặn quảng cáo|مانع ال[إا]علانات|حاجب ال[إا]علانات|pemblokir iklan|antireklam|reklamblok", re.I)
def zi(z):
    try: return int(z)
    except Exception: return 0
def signs(X):
    st = (X or {}).get('state') or {}; o = {'wall_text': False, 'wall_geo': False, 'blank': False}
    for k in ('settle', 'scrolled'):
        s = st.get(k)
        if not s or 'doc' not in s: continue
        for v in s.get('overlays') or []:
            if TXT.search(v.get('text') or ''): o['wall_text'] = True
            if v['area'] >= 0.5 and zi(v['z']) >= 100 and s['doc'].get('scroll_lock'): o['wall_geo'] = True
    s = st.get('settle')
    if s and 'doc' in s: o['blank'] = bool((s.get('blank_ratio') or 0) >= 0.9 and (s.get('text_len') or 0) < 100 and not s['doc'].get('error_page'))
    o['wall'] = o['wall_text'] or o['wall_geo']
    return o
R = []; skip = collections.Counter()
for s in SITES:
    U1, U2 = loadp(f'{REF}/cdp', s), loadp(f'{REF}/ext', s) or loadp(f'{REF}/cdp', s); V = {m: loadp(PATH[m], s) for m in MODES}
    if not (ok(U1) and ok(U2)): skip['차단 안 한 방문 실패'] += 1; continue
    if any(V[m] is None for m in MODES): skip['방문 누락'] += 1; continue
    sg = {m: sigs(U1, U2, V[m]) for m in MODES}
    if any(v is None for v in sg.values()): skip['상태 기록 없음'] += 1; continue
    R.append({'site': s, 'sg': {m: sorted(v) for m, v in sg.items()}, 'sign': {m: signs(V[m]) for m in MODES},
              'n_exc': {m: len(V[m].get('exceptions') or []) for m in MODES}, 'tlen': {m: ((V[m].get('state') or {}).get('settle') or {}).get('text_len') for m in MODES}})
json.dump(R, open(f'../reports/p3/{OUT}.json', 'w'), indent=0)
f = lambda k, n: f'{k}/{n} ({100*k/n:.1f}%)' if n else '–'
n = len(R); B = MODES[0]
L = [f'# {TITLE}\n', f'대상: 확정 깨짐 사이트 {len(SITES)}개 중 비교 가능 {n}개 (제외: {dict(skip)}). 모든 방문은 같은 크롤이다.', '',
     '## 1. 방문 중 징후 (차단 안 한 방문과 비교하지 않음)\n', '| | ' + ' | '.join(LAB[m] for m in MODES) + ' |', '|---|' + '---|' * len(MODES)]
for k, nm in (('wall_text', '경고창 징후 (문구)'), ('wall', '경고창 징후 (문구 또는 모양)'), ('blank', '빈 화면 징후')):
    L.append(f'| {nm} | ' + ' | '.join(f(sum(r['sign'][m][k] for r in R), n) for m in MODES) + ' |')
wb = [r for r in R if r['sign'][B]['wall']]
L.append(f'| {LAB[B]}에서 경고창 징후가 있던 {len(wb)}개 중 징후가 사라짐 | ' + ' | '.join('–' if m == B else f(sum(not r['sign'][m]['wall'] for r in wb), len(wb)) for m in MODES) + ' |')
nw = [r for r in R if not r['sign'][B]['wall']]
L.append(f'| {LAB[B]}에서 징후가 없던 {len(nw)}개 중 경고창 징후가 새로 생김 | ' + ' | '.join('–' if m == B else f(sum(r['sign'][m]['wall'] for r in nw), len(nw)) for m in MODES) + ' |')
L += ['', '## 2. 기록된 차이 (차단 안 한 방문 2회와 비교)\n', '이 지표는 광고가 빠져서 생긴 차이도 세므로 깨짐을 과대하게 잡는다 (`residual_judge.md`). 변형 사이의 상대 비교용이다.', '',
      '| | ' + ' | '.join(LAB[m] for m in MODES) + ' |', '|---|' + '---|' * len(MODES)]
L.append('| 차이가 하나라도 있는 사이트 | ' + ' | '.join(f(sum(bool(r['sg'][m]) for r in R), n) for m in MODES) + ' |')
bb = [r for r in R if r['sg'][B]]
L.append(f'| {LAB[B]}에서 차이가 있던 {len(bb)}개 중 전부 사라짐 | ' + ' | '.join('–' if m == B else f(sum(not r['sg'][m] for r in bb), len(bb)) for m in MODES) + ' |')
gb = [r for r in R if 'G_gate' in r['sg'][B]]
L.append(f'| {LAB[B]}에서 경고창 차이가 있던 {len(gb)}개 중 그것이 사라짐 | ' + ' | '.join('–' if m == B else f(sum('G_gate' not in r['sg'][m] for r in gb), len(gb)) for m in MODES) + ' |')
L.append('| 예외가 1건 이상 난 사이트 | ' + ' | '.join(f(sum(r['n_exc'][m] > 0 for r in R), n) for m in MODES) + ' |')
open(f'../reports/p3/{OUT}.md', 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))
