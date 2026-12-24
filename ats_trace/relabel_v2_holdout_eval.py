#!/usr/bin/env python3
"""Hold-out result of the v2 recount: precision of kept (clean) cases and share of real cases among dropped ones,
on 90 manually judged cases from sites outside the step 3 sample. Also splits clean cases into tiers.
  A: site shows an adblock wall (G_gate)   B: no wall, visible signal (V_*, C_content)   C: no wall, M_* / V_fonts only
"""
import collections, json, math
R = json.load(open('../reports/noise/relabel_v2.json')); J = json.load(open('../reports/noise/holdout_judgments.json'))
VIS = {'V_layout', 'V_pixels', 'C_content', 'V_blank', 'G_gate'}
def tier(r): return 'A' if r.get('gate') else ('B' if r['sig'] in VIS else 'C')
def wil(k, n):
    if not n: return '–'
    z = 1.96; p = k / n; d = 1 + z * z / n; c = (p + z * z / 2 / n) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / d
    return f'{k}/{n} ({100*p:.1f}%, 95% CI {100*(c-h):.1f}–{100*(c+h):.1f})'
key = {(r['site'], r['sig']): r for r in R}
for j in J: j['tier'] = tier(key[(j['site'], j['sig'])])
o = ['# 신호 v2 재집계의 hold-out 검증\n',
     '규칙을 만들 때 쓴 3단계 표본(228건)에 없는 사이트에서 90건(clean 60, dropped 30; 사이트당 1건, F_func·N_nav 제외)을 뽑아 화면 4장(t0 vanilla, t0 block, t1 vanilla, t1 block)으로 판정했다. 판정자는 한 명이고 v2 판정을 가린 순서로 보았다.\n',
     '| v2 판정 | real | noise | unclear | real / (real+noise) |', '|---|---|---|---|---|']
for v in ('clean', 'dropped'):
    c = collections.Counter(j['manual'] for j in J if j['v2'] == v)
    o.append(f"| {v} | {c['real']} | {c['noise']} | {c['unclear']} | {wil(c['real'], c['real'] + c['noise'])} |")
o += ['', '## clean을 세 층으로 나누면\n', '| 층 | 전체 clean 건수 | 사이트 | 표본 real | 표본 noise | 정밀도 |', '|---|---|---|---|---|---|']
cl = [r for r in R if r['v'] == 'clean']; N = len(cl); est = 0
names = {'A': 'A. 차단 경고창이 뜬 사이트의 신호', 'B': 'B. 경고창 없음, 화면 신호 (V_layout·V_pixels·C_content·V_blank)', 'C': 'C. 경고창 없음, 요소 신호만 (M_media·M_embeds·M_images·V_fonts)'}
for t in 'ABC':
    xs = [r for r in cl if tier(r) == t]; c = collections.Counter(j['manual'] for j in J if j['v2'] == 'clean' and j['tier'] == t)
    n = c['real'] + c['noise']; est += len(xs) * (c['real'] / n if n else 0)
    o.append(f"| {names[t]} | {len(xs):,} ({100*len(xs)/N:.1f}%) | {len({r['site'] for r in xs}):,} | {c['real']} | {c['noise']} | {wil(c['real'], n)} |")
o += ['', f'- 층별 정밀도를 전체 clean {N:,}건에 적용한 추정: 실제 깨짐 약 {est:,.0f}건 ({100*est/N:.1f}%).',
      '- 층 구분은 이 표본을 보고 정했으므로 층별 수치는 다시 낙관적이다. 표의 첫 행(clean 전체)만 사전에 정한 규칙의 hold-out 값이다.\n',
      '## clean인데 noise였던 이유\n', '| 이유 | 건수 |', '|---|---|']
for k, v in collections.Counter(j['reason'] for j in J if j['v2'] == 'clean' and j['manual'] == 'noise').most_common(): o.append(f'| {k} | {v} |')
o += ['', '## dropped인데 real이었던 것\n'] + [f"- {j['site']} {j['sig']} ({j['reason']})" for j in J if j['v2'] == 'dropped' and j['manual'] == 'real']
o += ['', '## clean real의 종류\n', '| 종류 | 건수 |', '|---|---|']
for k, v in collections.Counter(j['reason'] for j in J if j['v2'] == 'clean' and j['manual'] == 'real').most_common(): o.append(f'| {k} | {v} |')
open('../reports/noise/holdout.md', 'w').write('\n'.join(o) + '\n'); print('\n'.join(o))
