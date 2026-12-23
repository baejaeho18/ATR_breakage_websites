#!/usr/bin/env python3
"""Label-noise steps 3 and 4: manual verdicts on the stratified sample, and the population estimate.

Input: the sample (noise_step3_sample.py) and one manual verdict per case (real / noise / unclear,
with a reason code). Evidence per case: settle screenshots [t0 vanilla | t0 block | t1 vanilla |
t1 block], label detail, step 2 attribution; F_func: element keys and probe results of t0 and the
key-fixed re-measurement; N_nav / P_perf: status, errors and timings of all five visits.

Step 3: agreement of the automatic verdict (keep / drop / conflict / unknown from steps 1, 1b, 2)
with the manual verdict, and the reasons for noise.
Step 4: estimated number of real cases = sum over strata (signal x automatic verdict) of
population size x real share in the sample (unclear excluded from the share).
"""
import argparse, collections, json, math

ap = argparse.ArgumentParser()
ap.add_argument('--sample', required=True)
ap.add_argument('--judg', required=True)
ap.add_argument('--step1', default='../reports/noise/step1.json')
ap.add_argument('--step1b', default='../reports/noise/step1b.json')
ap.add_argument('--out-json', required=True)
ap.add_argument('--md', required=True)
a = ap.parse_args()

R = {r['i']: r for r in json.load(open(a.sample))}
J = {}
for l in open(a.judg):
    x = json.loads(l); J[x['i']] = x
S1 = {(r['site'], r['sig']): r['v'] for r in json.load(open(a.step1))}
def prov(r):
    b = r['v']; s = S1.get((r['site'], r['sig'])) or ''
    if b == 'untestable': return 'unknown'
    if b == 'real': return 'conflict' if s.startswith('not_reproduced') else 'keep'
    return 'conflict' if s == 'reproduced' else 'drop'
POP = collections.Counter((r['sig'], prov(r)) for r in json.load(open(a.step1b)))
rows = [{**R[i], 'manual': J[i]['v'], 'reason': J[i]['r']} for i in sorted(R)]
json.dump([{k: r[k] for k in ('i', 'site', 'sig', 'prov', 'step1', 'step1b', 'manual', 'reason')} for r in rows], open(a.out_json, 'w'), indent=1, ensure_ascii=False)

f = lambda k, n: f'{k:,} / {n:,} ({100*k/n:.1f}%)' if n else '–'
def wilson(k, n, z=1.96):
    if not n: return (0, 0)
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - h) / d, (c + h) / d)
L = ['# 라벨 잡음 3·4단계: 표본 수동 확인과 전체 추정', '',
     f'Sample: {len(rows):,} cases, signal x automatic verdict strata, up to 5 per stratum (seed 3). Manual verdict per case: real / noise / unclear.', '']
m = collections.Counter(r['manual'] for r in rows)
L += ['## 3단계: 수동 판정', '', '| 판정 | 사례 |', '|---|---|'] + [f'| {k} | {f(m[k], len(rows))} |' for k in ('real', 'noise', 'unclear')]
L += ['', '### 자동 판정(1·1b·2단계)과 수동 판정', '', '| 자동 판정 | 표본 | real | noise | unclear | real 비율 (unclear 제외) |', '|---|---|---|---|---|---|']
for pv in ('keep', 'drop', 'conflict', 'unknown'):
    xs = [r for r in rows if r['prov'] == pv]; c = collections.Counter(r['manual'] for r in xs)
    L.append(f'| {pv} | {len(xs)} | {c["real"]} | {c["noise"]} | {c["unclear"]} | {f(c["real"], c["real"] + c["noise"])} |')
L += ['', '### 신호별 수동 판정', '', '| 신호 | 표본 | real | noise | unclear |', '|---|---|---|---|---|']
for sig in sorted({r['sig'] for r in rows}):
    xs = [r for r in rows if r['sig'] == sig]; c = collections.Counter(r['manual'] for r in xs)
    L.append(f'| {sig} | {len(xs)} | {c["real"]} | {c["noise"]} | {c["unclear"]} |')
def group(reason):
    for k, g in (('adblock_wall', '광고 차단 경고창(anti-adblock wall)'), ('ad_', '광고 자체(배너·iframe·영상·위젯·자리)'), ('ats_', 'ATS 제품 UI(마케팅 팝업·위젯)'),
                 ('tracking_pixel', '추적 픽셀을 이미지로 셈'), ('cmp', '쿠키 배너(CMP)'), ('synthetic_fallback_font', 'Next.js 합성 대체 폰트 오류'),
                 ('body_key', 'body 키 착시'), ('transient', '일시적(로딩·빈 화면, 반복 방문에서 사라짐)'), ('carousel', '캐러셀·내용 회전'),
                 ('server_', '서버 오류(429·502·403)'), ('site_', '사이트 자체 장애·봇 차단'), ('vanilla_', 'vanilla 쪽 이상(봇 페이지·팝업·로딩)'),
                 ('perf_', '성능 수치 흔들림'), ('no_visible', '눈에 보이는 차이 없음'), ('page_', '페이지 실패·빈 화면')):
        if reason.startswith(k) or k in reason: return g
    return reason
L += ['', '### noise의 원인', '', '| 원인 | 사례 |', '|---|---|']
nz = collections.Counter(group(r['reason']) for r in rows if r['manual'] == 'noise')
L += [f'| {k} | {v} |' for k, v in nz.most_common()]
L += ['', '### real의 내용', '', '| 내용 | 사례 |', '|---|---|']
rz = collections.Counter(group(r['reason']) for r in rows if r['manual'] == 'real')
L += [f'| {k} | {v} |' for k, v in rz.most_common()]

# step 4
L += ['', '## 4단계: 전체 추정 (층별 가중)', '',
      '| 신호 | 라벨 사례 | 추정 real | 추정 real 비율 |', '|---|---|---|---|']
tot_n = tot_r = 0.0; per = {}
for sig in sorted({s for s, _ in POP}):
    n_sig = r_sig = 0.0
    for pv in ('keep', 'drop', 'conflict', 'unknown'):
        N = POP.get((sig, pv), 0)
        if not N: continue
        xs = [r for r in rows if r['sig'] == sig and r['prov'] == pv and r['manual'] != 'unclear']
        if not xs:  # no decided sample in this stratum: fall back to the signal's decided share
            xs = [r for r in rows if r['sig'] == sig and r['manual'] != 'unclear']
        p = sum(r['manual'] == 'real' for r in xs) / len(xs) if xs else 0.0
        n_sig += N; r_sig += N * p
    per[sig] = (n_sig, r_sig); tot_n += n_sig; tot_r += r_sig
    L.append(f'| {sig} | {int(n_sig):,} | {r_sig:,.0f} | {100*r_sig/n_sig:.1f}% |')
L.append(f'| 전체 | {int(tot_n):,} | {tot_r:,.0f} | {100*tot_r/tot_n:.1f}% |')
kr = sum(r['manual'] == 'real' for r in rows); kd = sum(r['manual'] != 'unclear' for r in rows)
lo, hi = wilson(kr, kd)
L += ['', f'- 표본 전체(가중 전) real 비율 {100*kr/kd:.1f}% (95% Wilson {100*lo:.1f}–{100*hi:.1f}%). 층별 표본이 5건 이하라 신호별 추정의 오차는 크다.',
      '- E_error는 표본 밖(이 비교 방식으로 판정 불가)이라 위 표에 없다.',
      '- unclear는 첫 화면 밖 변화, 반복 방문 실패 등으로 화면 증거가 없는 사례다. 비율 계산에서 뺐다.']
open(a.md, 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))
