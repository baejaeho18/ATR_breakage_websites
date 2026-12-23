"""P2 baseline predictors on (site, service) units, site-split 5-fold CV.

Task: predict 'safe' (block fully) vs 'harm' (do not block: neutralize / allow / hide / escalate).
Models (no learning library; transparent rules):
  all_block      every unit safe
  all_neutral    no unit safe (default neutralize)
  F1             safe unless the unit sends script or sub_frame requests (types that can carry code/content)
  F1+F2          safe unless the service's harm rate on training sites >= t (smoothed), or unseen and F1 says code
  F1+F2(+F3)     F3 added when sources are collected (not in this file yet)
Scored on units labelled safe/harm; unknown units excluded. Site-level outcome on broken sites:
'protected' = no harmful unit predicted safe.
"""
import json, collections, random, argparse

ap = argparse.ArgumentParser()
ap.add_argument('--units', default='/home/user/atr_data/pred_units.jsonl')
ap.add_argument('--out', required=True)
ap.add_argument('--dump', help='write {site: [services predicted safe]} for --dump-model (out-of-fold)')
ap.add_argument('--dump-model', default='F1+F2 t=0.01')
a = ap.parse_args()
U = [json.loads(l) for l in open(a.units)]
sites = sorted({u['site'] for u in U}); random.Random(11).shuffle(sites)
fold = {s: i % 5 for i, s in enumerate(sites)}
CODE = {'script', 'sub_frame'}

def m_f1(u, prior): return not (set(u['types']) & CODE)
def make_f12(t):
    def f(u, prior):
        p = prior.get(u['svc'])
        if p is None: return m_f1(u, prior)
        h, n = p
        return (h + 0.1) / (n + 1) < t
    return f
MODELS = {'all_block': lambda u, p: True, 'all_neutral': lambda u, p: False, 'F1': m_f1}
for t in (0.005, 0.01, 0.02, 0.05): MODELS[f'F1+F2 t={t}'] = make_f12(t)

res = {k: collections.Counter() for k in MODELS}
site_out = {k: collections.Counter() for k in MODELS}
req_block = {k: [0, 0] for k in MODELS}
DUMP = collections.defaultdict(list)
for k_ in range(5):
    train = [u for u in U if fold[u['site']] != k_ and u['label'] != 'unknown']
    test = [u for u in U if fold[u['site']] == k_]
    prior = collections.defaultdict(lambda: [0, 0])
    for u in train: prior[u['svc']][0] += u['label'].startswith('harm'); prior[u['svc']][1] += 1
    prior = dict(prior)
    for name, m in MODELS.items():
        bysite = collections.defaultdict(list)
        for u in test:
            safe = m(u, prior); bysite[u['site']].append((u, safe))
            if safe and name == a.dump_model: DUMP[u['site']].append(u['svc'])
            req_block[name][0] += u['n'] * safe; req_block[name][1] += u['n']
            if u['label'] == 'unknown': continue
            harm = u['label'].startswith('harm')
            res[name][('TP_safe' if not harm else 'FP_safe') if safe else ('FN_safe' if not harm else 'TN_harm')] += 1
        for s, xs in bysite.items():
            hs = [(u, sf) for u, sf in xs if u['label'].startswith('harm')]
            if not hs: continue
            site_out[name]['broken_with_harm'] += 1
            site_out[name]['protected'] += all(not sf for u, sf in hs)

N_l = sum(1 for u in U if u['label'] != 'unknown')
lab = collections.Counter(u['label'] for u in U)
f = lambda k, n: f'{k:,} / {n:,} ({100*k/n:.1f}%)' if n else '–'
L = ['# P2 기준선: 서비스 단위 safe(완전 차단) 예측', '',
     f'Units (site, service): {len(U):,} on {len(sites):,} sites. Labels: ' + ', '.join(f'{k} {v:,}' for k, v in lab.most_common()), '',
     '| 모델 | safe 정밀도 (차단해도 안 깨짐) | safe 재현율 (막을 수 있는 것 중 막은 것) | harm 서비스를 safe로 잘못 본 수 | 깨진 사이트 중 보호됨 | 전체 ATS 요청 중 완전 차단 |',
     '|---|---|---|---|---|---|']
for name in MODELS:
    r = res[name]; tp, fp, fn = r['TP_safe'], r['FP_safe'], r['FN_safe']
    so = site_out[name]
    L.append(f'| {name} | {f(tp, tp + fp)} | {f(tp, tp + fn)} | {fp:,} | {f(so["protected"], so["broken_with_harm"])} | {f(req_block[name][0], req_block[name][1])} |')
L += ['', '- 사이트 단위 5겹 교차검증. 서비스 사전(F2)은 학습 폴드에서만 계산.',
      '- "보호됨" = 그 사이트의 harm 서비스를 하나도 safe(차단)로 예측하지 않음. 정답이 culprit 증거가 있는 사례에 한정되므로, 실제 보호율은 이보다 낮을 수 있다.',
      '- F3(1p 정적 스캔)은 원문 수집 후 추가.']
if a.dump: json.dump(DUMP, open(a.dump, 'w'))
open(a.out, 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))
