#!/usr/bin/env python3
"""Can pre-execution inputs tell which handling a site needs? Targets from the first-crawl per-mode records
(reports/types: stub / shadow restoration of confirmed cases). Features: rows dumped by pred_inputs.py (ROWS_DUMP)."""
import json, math, io, contextlib, collections, numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.metrics import roc_auc_score
A = '/home/user/atr_data'
src = open('types_v2.py').read(); src = src[:src.index('# ---------- recount')]
with contextlib.redirect_stdout(io.StringIO()): exec(src, globals())
bys = collections.defaultdict(list)
for c in real: bys[c['site']].append(c)
ok = lambda s, m: all(c['res'][m] for c in bys[s])
rows = json.load(open(f'{A}/pred_rows.json'))
def cls(s, y):
    if not y: return 'none'
    if s not in bys: return None
    return 'stub' if ok(s, 'stub') else ('shadow' if ok(s, 'shadow') else 'neither')
rows = [(r, cls(r[0], r[1])) for r in rows]; rows = [(r, c) for r, c in rows if c]
keys = sorted({k for r, _ in rows for i in range(4) for k in r[3 + i]})
X = np.array([[math.log1p(float(sum(r[3 + i].get(k, 0) for i in range(4) if k in r[3 + i]))) for k in keys] for r, _ in rows]); C = np.array([c for _, c in rows])
f = lambda k, n: f'{k:,}/{n:,} ({100*k/n:.1f}%)' if n else '–'
n = len(rows); cnt = collections.Counter(C)
o = ['# 실행 전 입력으로 필요한 처리 방식을 맞히나\n',
     f'단위는 사이트 {n:,}개. 정답은 첫 크롤의 방식별 기록이다: 차단해도 안 깨짐 {f(cnt["none"], n)}, stub으로 복구(유출 없음) {f(cnt["stub"], n)}, stub은 실패하고 shadow로 복구 {f(cnt["shadow"], n)}, 둘 다 실패 {f(cnt["neither"], n)}. 입력은 I3 전체(필터 리스트 매칭, 서비스 사전, DOM, 1p·인라인 정적 분석). 5겹 교차검증, 랜덤 포레스트.\n',
     '| 질문 | 대상 사이트 | 양성 | AUC | 양성의 90%를 잡을 때 음성을 걸러내는 비율 |', '|---|---|---|---|---|']
def run(name, mask, pos):
    Xm, y = X[mask], np.isin(C[mask], pos).astype(int)
    p = cross_val_predict(RandomForestClassifier(400, min_samples_leaf=3, class_weight='balanced', random_state=0, n_jobs=2), Xm, y, cv=StratifiedKFold(5, shuffle=True, random_state=11), method='predict_proba')[:, 1]
    thr = np.quantile(p[y == 1], 0.10); tn = int(((p < thr) & (y == 0)).sum()); nn = int((y == 0).sum())
    o.append(f'| {name} | {len(y):,} | {f(int(y.sum()), len(y))} | {roc_auc_score(y, p):.3f} | {f(tn, nn)} |')
allm = np.ones(n, bool); brk = C != 'none'
run('차단하면 깨지나 (stub 이상이 필요한가)', allm, ['stub', 'shadow', 'neither'])
run('stub으로 부족한가 (전체 사이트에서)', allm, ['shadow', 'neither'])
run('stub으로 부족한가 (깨지는 사이트 안에서)', brk, ['shadow', 'neither'])
run('shadow로도 부족한가 (깨지는 사이트 안에서)', brk, ['neither'])
o += ['', '- "음성을 걸러내는 비율"이 높을수록 더 약한 방식에 머물 수 있는 사이트가 많다.', '- 정답은 v1 신호 기준의 첫 크롤 기록이고, 재방문에서만 벽이 뜨는 사이트는 복구 여부가 벽과 무관할 수 있다.', '- 깨지는 사이트 안의 표본이 작다. 구간 추정은 하지 않았다.']
open('../reports/pred/mode.md', 'w').write('\n'.join(o) + '\n'); print('\n'.join(o))
