#!/usr/bin/env python3
"""P5: pre-execution application vs the current default (shadow), on the same sites and visits.

Modes (runs_p5): cdp, ext = vanilla references; shadow = every ATS request neutralized (current S3);
pre0 = predictor decision applied at request time (predicted-safe services blocked, the rest
neutralized); pre = pre0 + EasyList element hiding as a stylesheet at document start (slot collapse).

Per mode:
  looks broken    any page-state signal (signals.TESTS, M_embeds, N_nav) fires against (cdp, ext),
                  load-only transients ignored, exactly as the labels are made
  empty ad slots  visible ad containers with no media and no text at settle (SLOT_MEASURE), above
                  the fold and whole page
  collapse risk   long non-ad text blocks hidden by the collapse stylesheet
  ATS handling    share of ATS requests blocked outright / run without cookies / answered locally
  timing          FCP, load, CLS medians
usage: p5_eval.py --runs RUNS_P5 --out reports/p5/p5.md
"""
import argparse, collections, gzip, json, os, statistics
from urllib.parse import urlsplit
from signals import TESTS, t_embeds

ap = argparse.ArgumentParser()
ap.add_argument('--runs', default='/home/user/atr_data/runs_p5')
ap.add_argument('--eval', default='/home/user/atr_data/an_v4/eval.jsonl')
ap.add_argument('--out', required=True)
a = ap.parse_args()
MODES = ['shadow', 'pre0', 'pre']
MOMENTS = ['load', 'settle', 'scrolled']
LAB = {e['site']: e['label'] for e in map(json.loads, open(a.eval))}

def load(m, s):
    p = os.path.join(a.runs, m, s + '.json.gz')
    try: return json.load(gzip.open(p))
    except Exception: return None
def ok(v):
    n = (v or {}).get('nav') or {}
    return bool(v) and not v.get('error') and not n.get('error') and (n.get('status') or 0) < 400

def signals(U1, U2, X, blocked):
    if not ok(X): return {'N_nav'}
    s1, s2, sx = ((v.get('state') or {}) for v in (U1, U2, X))
    out = set()
    for name, fn in TESTS + [('M_embeds', None)]:
        at = []
        for mo in MOMENTS:
            u1, u2, b = s1.get(mo), s2.get(mo), sx.get(mo)
            if not (u1 and u2 and b) or any(x.get('err') or x.get('timeout') for x in (u1, u2, b)): continue
            r = t_embeds(u1, u2, b, blocked) if name == 'M_embeds' else fn(u1, u2, b)
            if r[0]: at.append(mo)
        if at and not (at == ['load'] and name != 'P_perf'): out.add(name)
    return out

R = {m: collections.defaultdict(list) for m in MODES}
sites = sorted(f[:-8] for f in os.listdir(os.path.join(a.runs, 'pre')) if f.endswith('.json.gz'))
n_ok = collections.Counter()
for s in sites:
    U1, U2 = load('cdp', s), load('ext', s)
    if not (ok(U1) and ok(U2)): continue
    V = {m: load(m, s) for m in MODES}
    if any(v is None for v in V.values()): continue
    grp = 'broken' if LAB.get(s) else 'clean'
    n_ok[grp] += 1
    blocked = {urlsplit(x['url']).hostname or '' for x in (V['shadow'].get('blocked') or [])}
    for m, X in V.items():
        r = R[m]
        sg = signals(U1, U2, X, blocked)
        r[grp + '_broken'].append(bool(sg))
        if grp == 'broken': r['label_restored'].append(not (set(LAB[s]) & sg))
        sl = X.get('slots') or {}
        if 'n' in sl:
            r['slot_any'].append(sl['n'] > 0); r['slot_fold'].append(sl['n_fold'] > 0)
            r['slot_fold_share'].append(sl['area_fold'] / max(1, sl['vp']))
            if 'collapse' in sl: r['hidden_text'].append(sl['collapse']['hidden_text_blocks'] > 0)
        acts = collections.Counter(x.get('action') for x in X.get('blocked') or [])
        r['act_block'].append(acts['block']); r['act_run'].append(acts['run']); r['act_fake'].append(acts['fake'])
        st = (X.get('state') or {}).get('settle') or {}
        pf = st.get('perf') or {}
        for k in ('fcp', 'load', 'cls'):
            if isinstance(pf.get(k), (int, float)): r[k].append(pf[k])

f = lambda xs: f'{sum(xs):,} / {len(xs):,} ({100*sum(xs)/len(xs):.1f}%)' if xs else '–'
med = lambda xs, d=0: f'{statistics.median(xs):,.{d}f}' if xs else '–'
L = ['# P5 실행 전 적용: shadow(전부 무력화) vs pre0(예측대로 차단+무력화) vs pre(+광고 자리 접기)', '',
     f'Sites with both vanilla visits OK and all three modes: broken {n_ok["broken"]:,}, clean {n_ok["clean"]:,}.', '',
     '| 지표 | ' + ' | '.join(MODES) + ' |', '|---|' + '---|' * len(MODES)]
rows = [('깨진 사이트: 라벨된 깨짐이 모두 사라짐', 'label_restored', f),
        ('깨진 사이트: 아무 신호도 안 남(깨져 보이지 않음)', 'broken_broken', lambda xs: f([not x for x in xs])),
        ('안 깨진 사이트: 새로 깨져 보임', 'clean_broken', f),
        ('빈 광고 자리가 보이는 사이트 (페이지 전체)', 'slot_any', f),
        ('빈 광고 자리가 첫 화면에 보이는 사이트', 'slot_fold', f),
        ('첫 화면 중 빈 광고 자리 면적 비율 (중앙값, 있는 사이트만)', 'slot_fold_share', lambda xs: med([100 * x for x in xs if x > 0], 1) + '%'),
        ('접기가 긴 비광고 텍스트를 숨긴 사이트', 'hidden_text', f),
        ('ATS 요청: 차단 (사이트당 합계 비율)', 'act_block', None), ('ATS 요청: 코드 실행 (실제로 받아 옴)', 'act_run', None), ('ATS 요청: 로컬 가짜 응답', 'act_fake', None),
        ('FCP 중앙값 (ms)', 'fcp', med), ('load 중앙값 (ms)', 'load', med), ('CLS 중앙값', 'cls', lambda xs: med(xs, 3))]
for lab, k, fn in rows:
    if fn is None:
        cells = []
        for m in MODES:
            tot = sum(sum(R[m][x]) for x in ('act_block', 'act_run', 'act_fake'))
            cells.append(f'{sum(R[m][k]):,} ({100*sum(R[m][k])/max(1, tot):.1f}%)')
    else: cells = [fn(R[m][k]) for m in MODES]
    L.append(f'| {lab} | ' + ' | '.join(cells) + ' |')
L += ['', '- 세 모드 모두 실행 전에 결정한다(새로고침 없음). 차이는 결정 내용뿐이다.',
      '- pre0·pre의 차단 목록은 P2 기준선(F1+F2, t=0.01)의 교차검증 바깥 폴드 예측이다. 이 사이트를 학습에 쓰지 않은 모델의 결정이다.',
      '- 라벨은 정리 전(P1 진행 중) 라벨이다.']
os.makedirs(os.path.dirname(a.out), exist_ok=True)
open(a.out, 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))
