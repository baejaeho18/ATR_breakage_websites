#!/usr/bin/env python3
"""Full manual pass over v2 'clean' cases on sites without a t0 adblock wall (tiers B and C).
Joins site-level verdicts (judg.jsonl) with the sample and the v2 recount, writes
  reports/noise/full_judgments.json   one row per judged site
  reports/noise/labels_confirmed.json one row per (site, signal) with its final status
  reports/noise/full_judge.md         tables
Run from ats_trace/.
"""
import collections, json, math, os
D = '/home/user/atr_data/full_judge'
R = json.load(open('../reports/noise/relabel_v2.json'))
if os.path.exists(D + '/judg.jsonl'):
    S = {s['i']: s for s in json.load(open(D + '/sample.json'))}
    J = [dict(json.loads(l)) for l in open(D + '/judg.jsonl')]
    FJ = [{'i': j['i'], 'site': S[j['i']]['site'], 'sigs': S[j['i']]['sigs'], 'manual': j['v'], 'reason': j['r']} for j in sorted(J, key=lambda j: j['i'])]
    json.dump(FJ, open('../reports/noise/full_judgments.json', 'w'), ensure_ascii=False, indent=0)
else: FJ = json.load(open('../reports/noise/full_judgments.json'))
VIS = {'V_layout', 'V_pixels', 'C_content', 'V_blank', 'G_gate'}; NOSHOT = {'F_func', 'N_nav'}
def tier(r): return 'A' if r.get('gate') else ('B' if r['sig'] in VIS else 'C')
def pc(k, n): return f'{k:,} ({100*k/n:.1f}%)' if n else '0'
WALLR = {'wall', 'wall_t1', 'adblock_notice', 'consent_wall_under_block'}
def kind(r):
    if r in ('wall', 'adblock_notice'): return '차단 경고창·안내 (t0부터)'
    if r == 'wall_t1': return '차단 경고창 (재방문에서만)'
    if r == 'consent_wall_under_block': return '동의·구독 벽 (차단 때만)'
    if r in ('page_blank', 'app_fails', 'app_data_fail', 'css_lost'): return '페이지·앱이 안 뜸'
    return '콘텐츠 일부 손실 (이미지·지도·영상·안내 띠)'
NK = {'ad': '광고만 사라짐', 'ad_video': '광고만 사라짐', 'shift': '광고 제거로 자리 이동', 'nodiff': '보이는 차이 없음', 'carousel': '회전 배너·기사 교체',
      'variation': '회전 배너·기사 교체', 'transient': '일시적 로딩 차이', 'mkt_popup': '구독·홍보 팝업이 vanilla에만', 'cmp_removed': '동의 배너가 사라짐',
      'cmp_all': '동의창·연령 확인이 양쪽 모두', 'gate_all': '동의창·연령 확인이 양쪽 모두', 'parked': '주차 도메인', 'blocked_all': '양쪽 모두 접근 차단·오류'}
jd = {j['site']: j for j in FJ}
cl = [r for r in R if r['v'] == 'clean']; N = len(cl)
A = [r for r in cl if tier(r) == 'A']; nw = [r for r in cl if tier(r) != 'A']
shot = [r for r in nw if r['sig'] not in NOSHOT]; nos = [r for r in nw if r['sig'] in NOSHOT]
for r in shot: r['m'] = jd[r['site']]['manual']; r['why'] = jd[r['site']]['reason']
sc = collections.Counter(j['manual'] for j in FJ); cc = collections.Counter(r['m'] for r in shot)
o = ['# 경고창 없는 사이트의 clean case 전수 수동 판정\n',
     f'신호 v2.1 재집계에서 clean으로 남은 {N:,}건 가운데, v2 규칙이 t0 차단 경고창(G_gate)으로 묶어 남긴 {len(A):,}건(A층)을 뺀 {len(nw):,}건이 대상이다. '
     f'이 중 화면으로 판정할 수 있는 {len(shot):,}건({len(FJ)}개 사이트)을 사이트마다 화면 4장(t0 vanilla, t0 block, 재방문 vanilla, 재방문 block)으로 모두 보았다. '
     f'F_func·N_nav {len(nos)}건은 화면으로 판정할 수 없어 남겼다. 판정은 사이트 단위이고(그 사이트의 신호 전부에 같은 판정), 판정자는 한 명이다.\n',
     '## 결과\n', '| 판정 | 사이트 | case |', '|---|---|---|']
for v in ('real', 'noise', 'unclear'): o.append(f'| {v} | {pc(sc[v], len(FJ))} | {pc(cc[v], len(shot))} |')
o.append(f'| 합계 | {len(FJ):,} | {len(shot):,} |')
o += ['', '## 층·신호별 (case 단위)\n', '| 구분 | case | real | noise | unclear |', '|---|---|---|---|---|']
def row(name, xs):
    c = collections.Counter(r['m'] for r in xs); n = len(xs); o.append(f"| {name} | {n:,} | {pc(c['real'], n)} | {pc(c['noise'], n)} | {pc(c['unclear'], n)} |")
row('B. 화면 신호', [r for r in shot if tier(r) == 'B']); row('C. 요소 신호만', [r for r in shot if tier(r) == 'C'])
for s, _ in collections.Counter(r['sig'] for r in shot).most_common(): row(s, [r for r in shot if r['sig'] == s])
o += ['', '## real의 종류 (사이트 단위)\n', '| 종류 | 사이트 |', '|---|---|']
nr = sc['real']; kc = collections.Counter(kind(j['reason']) for j in FJ if j['manual'] == 'real')
for k, v in kc.most_common(): o.append(f'| {k} | {pc(v, nr)} |')
wl = sum(1 for j in FJ if j['manual'] == 'real' and j['reason'] in WALLR)
gs = {r['site'] for r in A}
wj = [j for j in FJ if j['manual'] == 'real' and j['reason'] in WALLR]; had = sum(1 for j in wj if j['site'] in gs)
rj = [j for j in FJ if j['manual'] == 'real']; hadr = sum(1 for j in rj if j['site'] in gs)
o += ['', f'- real {nr}개 사이트 중 {pc(wl, nr)}가 경고창·안내·동의 벽이다. 이 가운데 {had}개는 같은 사이트의 G_gate case가 이미 A층에 있었고(벽 때문에 화면 신호도 함께 켜진 것), 나머지 {wl-had}개는 t0 G_gate 탐지가 놓친 벽이다. 재방문에서만 뜬 벽은 {kc["차단 경고창 (재방문에서만)"]}개다.',
      f'- real {nr}개 사이트 중 A층과 겹치는 사이트는 {hadr}개, 새로 확인된 사이트는 {nr-hadr}개다.',
      '', '## noise의 이유 (사이트 단위)\n', '| 이유 | 사이트 |', '|---|---|']
nn = sc['noise']
for k, v in collections.Counter(NK.get(j['reason'], j['reason']) for j in FJ if j['manual'] == 'noise').most_common(): o.append(f'| {k} | {pc(v, nn)} |')
o += ['', '## unclear\n'] + [f"- {j['site']} ({j['reason']})" for j in FJ if j['manual'] == 'unclear']
# final label set
L = [{'site': r['site'], 'sig': r['sig'], 'status': 'real', 'src': 'wall_site'} for r in A]
L += [{'site': r['site'], 'sig': r['sig'], 'status': r['m'], 'src': 'manual', 'reason': r['why']} for r in shot]
L += [{'site': r['site'], 'sig': r['sig'], 'status': 'unjudged', 'src': 'no_screenshot_check'} for r in nos]
json.dump(L, open('../reports/noise/labels_confirmed.json', 'w'), ensure_ascii=False, indent=0)
real = [l for l in L if l['status'] == 'real']; rs = {l['site'] for l in real}
ms = {l['site'] for l in real if l['src'] == 'manual'}; ws = {l['site'] for l in real if l['src'] == 'wall_site'}
allsites = 6159
o += ['', '## 확정 라벨 세트\n', '| 출처 | case | 사이트 |', '|---|---|---|',
      f"| A. t0 경고창으로 묶인 case (규칙, 표본 정밀도 16/17) | {len(A):,} | {len(ws):,} |",
      f"| B·C 수동 판정 real | {cc['real']:,} | {len(ms):,} (A와 겹침 {len(ms & ws)}) |",
      f"| 합계 (real) | {len(real):,} | {len(rs):,} ({100*len(rs)/allsites:.1f}% of {allsites:,}) |",
      f"| 제외: 수동 판정 noise | {cc['noise']:,} | {sc['noise']:,} |",
      f"| 보류: unclear | {cc['unclear']:,} | {sc['unclear']:,} |",
      f"| 보류: F_func·N_nav (화면 판정 불가) | {len(nos):,} | {len({r['site'] for r in nos}):,} |",
      '', f'- v2 clean {N:,}건 중 real로 확정한 것은 {pc(len(real), N)}이다. hold-out 표본에서 추정한 값(약 795건, 46.8%)과 비교할 수 있다.',
      f'- 깨진 사이트 수: v1 라벨 2,127개(34.5%) → v2 규칙 965개(15.7%) → 확정 {len(rs):,}개({100*len(rs)/allsites:.1f}%). 보류 case가 real로 판명되면 늘어난다.',
      '- 한계: 판정자 한 명, 첫 화면만 봄(스크롤 아래·클릭 후 동작은 못 봄), A층은 전수 판정이 아니라 규칙 그대로다.']
open('../reports/noise/full_judge.md', 'w').write('\n'.join(o) + '\n'); print('\n'.join(o))
