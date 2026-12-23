"""Re-assign breakage cases to the dependency axis (design of 2026-12-23).

Axis 1 = how much the site depends on the blocked ATS; it is the runtime decision:
  L1 existence/API: the site calls an ATS global or waits for its callback  -> template stub
  L2 load success: the site checks that the ATS loaded (onload/onerror, fetch ok) -> fake success
  L3 response shape: the site reads fields of the ATS response              -> per-site shape / LLM
  L4 response content/identity: the site or the ATS server verifies values   -> cannot fake: strip+allow or ask
  X1 the ATS is the content (ad slot, ad media)                             -> layout decision (collapse)
  X2 non-ATS content travels on a blocked host or loader                    -> allow content (list false positive)
  X3 tracking and function in one script                                    -> split patch (LLM)
  E  side effect only (timeout wait)                                         -> fake success fast
  ?  evidence missing
L0 (no dependency) has no breakage case by definition; it is counted on sites, not cases.

Structural level comes from the catalog pattern. Two patterns are split by what the
neutralized page shows, since the pattern alone does not tell the level:
  P8 (ATS response data): restored by a fake {} reply (shadow) -> L2, else L3 candidate
  P19 (ad-block wall): restored by stub or shadow -> L2, else L4 candidate (server-side check)
"""
import json, collections, argparse

ap = argparse.ArgumentParser()
ap.add_argument('--cases', required=True)
ap.add_argument('--out', required=True)
a = ap.parse_args()

PAT = {'P1': 'L1', 'P2': 'L1', 'P4': 'L1', 'P5': 'L1', 'P9': 'L1', 'P10': 'L1', 'P11': 'L1', 'P12': 'L1',
       'P13': 'L2', 'P6': 'X2', 'P17': 'X2', 'P20': 'X2', 'P3': 'X1', 'P7': 'X3', 'P18': 'E', 'P?': '?'}
NAME = {'L1': 'L1 존재·API·콜백 필요', 'L2': 'L2 로드 성공 여부 검사', 'L3': 'L3 응답 형태 의존 (후보)',
        'L4': 'L4 응답 내용 검증 (후보)', 'X1': 'X1 ATS가 곧 콘텐츠', 'X2': 'X2 비-ATS 콘텐츠가 차단 호스트·로더에 실림',
        'X3': 'X3 추적과 기능이 한 스크립트', 'E': 'E 부수 증상 (타임아웃 대기)', '?': '? 증거 부족'}
ACT = {'L1': '템플릿 stub', 'L2': '성공 위장', 'L3': '응답 형태 사전 / LLM', 'L4': '식별자 제거 후 허용 / 사용자 확인',
       'X1': '자리 접기 (복구 대상 아님)', 'X2': '콘텐츠 허용 (리스트 오탐)', 'X3': '분리 patch (LLM)', 'E': '성공 위장 (빠르게)', '?': '-'}
ORDER = ['L1', 'L2', 'L3', 'L4', 'X1', 'X2', 'X3', 'E', '?']
MODES = ['fixed', 'stub', 'late', 'shadow']
TIMES = ['load', 'settle', 'scrolled', 'interaction']

C = json.load(open(a.cases))
for c in C:
    p, r = c['pat'], c['res']
    if p == 'P8': lv = 'L2' if r['shadow'] else 'L3'
    elif p == 'P19': lv = 'L2' if (r['stub'] or r['shadow']) else 'L4'
    else: lv = PAT.get(p, '?')
    c['lv'] = lv

N = len(C)
f = lambda k, n: f'{k:,} / {n:,} ({100 * k / n:.1f}%)' if n else '–'
by = collections.defaultdict(list)
for c in C: by[c['lv']].append(c)
sites = len({c['site'] for c in C})

L = ['# 의존 수준 축으로 다시 나눈 breakage case', '',
     f'Input: {a.cases} ({N:,} cases on {sites:,} broken sites). Rules: ats_trace/dep_levels.py docstring.', '',
     '## 1. 수준별 분포 × 드러나는 시점', '',
     '| 수준 | 처리 | cases | sites | load | settle | scrolled | interaction |', '|---|---|---|---|---|---|---|---|']
for lv in ORDER:
    cs = by[lv]; n = len(cs)
    t = collections.Counter(c['first'] for c in cs)
    L.append(f'| {NAME[lv]} | {ACT[lv]} | {f(n, N)} | {len({c["site"] for c in cs}):,} | ' + ' | '.join(f(t[x], n) for x in TIMES) + ' |')
L += ['', '| 수준 | 패턴 (cases) |', '|---|---|']
for lv in ORDER:
    pc = collections.Counter(c['pat'] for c in by[lv])
    L.append(f'| {lv} | ' + ', '.join(f'{p} {k:,}' for p, k in pc.most_common()) + ' |')

L += ['', '## 2. 수준별 복구율 (방문 하나에 수단 하나)', '',
      'X1은 복구가 목표가 아니다(광고 자리를 되살리는 것이 아니라 접어야 함). 표의 값은 신호가 사라졌는지만 센다.', '',
      '| 수준 | cases | fixed | stub | late | shadow | 하나라도 | 어느 것도 안 됨 |', '|---|---|---|---|---|---|---|---|']
for lv in ORDER:
    cs = by[lv]; n = len(cs)
    if not n: continue
    anyr = sum(any(c['res'][m] for m in MODES) for c in cs)
    L.append(f'| {lv} | {n:,} | ' + ' | '.join(f(sum(c['res'][m] for c in cs), n) for m in MODES) + f' | {f(anyr, n)} | {f(n - anyr, n)} |')
allany = sum(any(c['res'][m] for m in MODES) for c in C)
L.append(f'| all | {N:,} | ' + ' | '.join(f(sum(c['res'][m] for c in C), N) for m in MODES) + f' | {f(allany, N)} | {f(N - allany, N)} |')

# the level's own tactic
OWN = {'L1': ['stub'], 'L2': ['stub', 'shadow'], 'E': ['stub', 'shadow']}
L += ['', '## 3. 그 수준의 처리로 풀리는가', '',
      '| 수준 | 해당 처리 (측정에 쓴 모드) | 풀림 | 안 풀림 → 한 단계 위 후보 |', '|---|---|---|---|']
for lv, ms in OWN.items():
    cs = by[lv]; n = len(cs); k = sum(any(c['res'][m] for m in ms) for c in cs)
    L.append(f'| {lv} | {ACT[lv]} ({"/".join(ms)}) | {f(k, n)} | {f(n - k, n)} |')
L += ['', '- L3·L4는 정의상 "L2 처리로 안 풀린 것"이라 이 표에 넣지 않는다. 진짜 형태 의존·내용 검증인지는 사례를 직접 봐야 한다.',
      '- X2·X3·?는 대응하는 처리(콘텐츠 허용, 분리 patch)가 아직 구현·측정되지 않았다.',
      '- L4의 식별자 혼합 요청(기능 요청에 식별자)은 breakage case가 아니므로 여기 없다. 추적 차단 측정에서 따로 센다.']
open(a.out, 'w').write('\n'.join(L) + '\n')
json.dump(C, open(a.out.replace('.md', '_cases.json'), 'w'))
print('\n'.join(L))
