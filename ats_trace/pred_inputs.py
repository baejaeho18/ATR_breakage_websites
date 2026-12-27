#!/usr/bin/env python3
"""Quick test: how well do pre-execution inputs predict breakage under blocking, on the confirmed labels.

Unit = site. Sites = those with saved sources (HTML as served + non-ATS scripts of the vanilla visit).
  positive  site has a confirmed real case (labels_confirmed.json)
  negative  every v2 case of the site is resolved as not real (manual noise / dropped / weak)
  excluded  sites with unjudged, unclear or pending cases
Input sets, cumulative:
  I0 filter list   blocked request counts by type and list category
  I1 + ATS API dictionary   which known ATS services are present (top services, one column each)
  I2 + DOM         ad containers, iframes, script tags in the served HTML
  I3 + static scan of first-party / inline script: ATS globals, onload/onerror, adblock checks, hide + timer
Usage: pred_inputs.py feat   (extract, cached)   |   pred_inputs.py eval
"""
import sys, json, gzip, re, os, collections, math
A = '/home/user/atr_data'; SRC = f'{A}/predsrc'; FEAT = f'{A}/pred_inputs_feat.jsonl'
GLOB = ['googletag', 'adsbygoogle', '__tcfapi', '__cmp', '__uspapi', '__gpp', 'gtag', 'dataLayer', 'ga', 'fbq', 'pbjs', 'apstag', '_comscore', 'clarity', 'NREUM', 'ym',
        'OneTrust', 'Optanon', 'Didomi', '_satellite', 'Sentry', 'hj', '_hsq', 'twq', 'ttq', '_tfa', 'google_tag_manager', 'ezstandalone', 'freestar', 'admiral']
KW = {'adblock': r'ad[\s_-]?block', 'blocklib': r'blockadblock|fuckadblock|adblockdetect|detectadblock|isadblock|canrunads|chp_ads|chpadblock|adsbox|adb_detected|adblock_detected',
      'askoff': r'disable (your )?ad|turn off (your )?ad|whitelist|allow ads|deactivate (your )?ad',
      'bait': r'adsbygoogle\.js|ads\.js|adframe|ad-banner|adbanner|pub_300x250|textads|banner_ad|ad-placement',
      'baitchk': r'offsetheight\s*(===?|<=?)\s*0|offsetparent\s*===?\s*null|getcomputedstyle\([^)]{0,40}\)\.display',
      'onerror': r'\.onerror\s*=|addeventlistener\(\s*[\'"]error', 'onload': r'\.onload\s*=|addeventlistener\(\s*[\'"]load',
      'flicker': r'async-hide|anti-?flicker|opacity\s*:\s*0\s*!important', 'timer': r'settimeout\(',
      'jsonread': r'\.then\(\s*(function\s*\(\w+\)|\(?\w+\)?\s*=>)\s*\{?\s*(return\s+)?\w+\.json\(\)',
      'paywall': r'paywall|subscribe to (continue|read)|piano|tinypass|admiral'}
KWc = {k: re.compile(v) for k, v in KW.items()}; GLall = re.compile(r'(?<![\w$])(' + '|'.join(sorted(map(re.escape, GLOB), key=len, reverse=True)) + r')(?![\w$])')
DOM = {'iframe': r'<iframe', 'ins_ads': r'<ins[^>]+adsbygoogle', 'gpt_div': r'div-gpt-ad|data-google-query-id|data-ad-slot|data-ad-client',
       'ad_cls': r'(class|id)=["\'][^"\']*\b(ad|ads|advert|banner-ad|sponsor)[-_ "\']', 'script': r'<script', 'noscript': r'<noscript', 'form': r'<form', 'video': r'<video'}
DOMc = {k: re.compile(v) for k, v in DOM.items()}

def feat():
    done = {json.loads(l)['site'] for l in open(FEAT)} if os.path.exists(FEAT) else set()
    out = open(FEAT, 'a'); sites = sorted(f[:-8] for f in os.listdir(f'{SRC}/html'))
    sh = int(sys.argv[2]) if len(sys.argv) > 2 else None
    for n, s in enumerate(sites):
        if s in done or (sh is not None and n % 2 != sh): continue
        try: html = gzip.open(f'{SRC}/html/{s}.html.gz').read().decode('utf8', 'replace')
        except Exception: continue
        f = {'site': s, 'html_len': len(html)}
        low = html.lower()
        for k, r in DOMc.items(): f['dom_' + k] = len(r.findall(low))
        inl = ' '.join(re.findall(r'<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>', html, flags=re.S | re.I)); f['inl_len'] = len(inl)
        js = []
        for run in ('runs_v4_rep1', 'runs_v4', 'runs_v4_neg'):
            try: v = json.load(gzip.open(f'{A}/{run}/cdp/{s}.json.gz')); break
            except Exception: v = None
        tot = 0
        for sc in (v or {}).get('scripts') or []:
            h = sc.get('hash'); u = sc.get('url') or ''
            if not h or u == '__ats_hooks__' or not u.startswith('http') or tot > 5e6: continue
            p = f'{SRC}/src/{h[:2]}/{h}.js.gz'
            if os.path.exists(p):
                try: t = gzip.open(p).read().decode('utf8', 'replace'); js.append(t); tot += len(t)
                except Exception: pass
        ext = '\n'.join(js); f['js_n'] = len(js); f['js_len'] = len(ext)
        for name, txt in (('inl', inl), ('js', ext)):
            lo = txt.lower()
            for k, r in KWc.items(): f[f'{name}_{k}'] = len(r.findall(lo))
            gs = set(GLall.findall(txt))
            for g in GLOB: f[f'{name}_g_{g}'] = int(g in gs)
        out.write(json.dumps(f) + '\n'); out.flush()  # one short line per write, safe with two appenders
        if n % 100 == 0: print(n, len(sites), flush=True)
    print('FEAT_DONE', flush=True)

def ev():
    import numpy as np
    from sklearn.linear_model import LogisticRegression
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.preprocessing import StandardScaler
    from sklearn.pipeline import make_pipeline
    from sklearn.model_selection import StratifiedKFold, cross_val_predict
    from sklearn.metrics import roc_auc_score, average_precision_score
    R = json.load(open('../reports/noise/relabel_v2.json')); L = json.load(open('../reports/noise/labels_confirmed.json'))
    FJ = {j['site']: j for j in json.load(open('../reports/noise/full_judgments.json'))}
    st = collections.defaultdict(set)
    for r in R: st[r['site']].add(r['v'])
    lc = collections.defaultdict(set)
    for l in L: lc[l['site']].add(l['status'])
    wall_r = {'wall', 'wall_t1', 'adblock_notice', 'consent_wall_under_block'}
    gate = {l['site'] for l in L if l['src'] == 'wall_site'}
    F = {}
    for l in open(FEAT):
        try: x = json.loads(l); F[x['site']] = x
        except Exception: pass
    U = collections.defaultdict(list)
    for l in open(f'{A}/pred_units.jsonl'): u = json.loads(l); U[u['site']].append(u)
    svc_n = collections.Counter(u['svc'] for s in F for u in U.get(s, [])); TOP = [k for k, v in svc_n.most_common(150)]
    NEG = {json.loads(l)['site'] for l in open(f'{A}/sites_neg2000.jsonl')}; rnd = set()
    rows = []
    for s, f in F.items():
        if 'real' in lc[s]: y = 1
        elif lc[s] & {'unjudged', 'unclear'} or 'pending' in st[s]: continue
        elif not st[s]:
            if s not in NEG: continue
            y = 0; rnd.add(s)
        else: y = 0
        kind = None
        if y: kind = 'wall' if (s in gate or (s in FJ and FJ[s]['manual'] == 'real' and FJ[s]['reason'] in wall_r)) else 'other'
        us = U.get(s, [])
        i0 = {'n_svc': len(us), 'n_req': sum(u['n'] for u in us)}
        for u in us:
            for t, c in u['types'].items(): i0['t_' + str(t)] = i0.get('t_' + str(t), 0) + c
            for t, c in u['cats'].items(): i0['c_' + str(t)] = i0.get('c_' + str(t), 0) + c
        i1 = {'s_' + u['svc']: 1 for u in us if u['svc'] in TOP}
        i2 = {k: v for k, v in f.items() if k.startswith('dom_') or k == 'html_len'}
        i3 = {k: v for k, v in f.items() if k.startswith(('inl_', 'js_'))}
        rows.append((s, y, kind, i0, i1, i2, i3))
    y = np.array([r[1] for r in rows]); kinds = [r[2] for r in rows]
    if os.environ.get('ROWS_DUMP'): json.dump(rows, open(os.environ['ROWS_DUMP'], 'w'))  # feature rows for other targets (mode_pred.py)
    def mat(idx):
        keys = sorted({k for r in rows for i in idx for k in r[3 + i]})
        X = np.array([[math.log1p(float(sum(r[3 + i].get(k, 0) for i in idx if k in r[3 + i]))) for k in keys] for r in rows]); return X, keys
    pc = lambda k, n: f'{k:,}/{n:,} ({100*k/n:.1f}%)' if n else '–'
    npos = int(y.sum()); nw = kinds.count('wall'); no = kinds.count('other')
    o = ['# 실행 전 입력으로 깨짐을 얼마나 맞히나 (빠른 측정)\n',
         f'단위는 사이트다. 원문(서버가 준 HTML + vanilla 방문의 비ATS 스크립트)을 저장해 둔 사이트 중 확정 라벨이 있는 {len(rows):,}개를 썼다: '
         f'차단 시 깨짐 {pc(npos, len(rows))} (경고창·벽 {nw}, 그 외 {no}), 안 깨짐 {pc(len(rows) - npos, len(rows))}. '
         f'안 깨짐 사이트는 두 종류다: 신호가 한 번은 켜졌지만 잡음으로 판정된 사이트 {len(rows) - npos - len(rnd):,}개와, v1 신호가 한 번도 켜지지 않은 사이트에서 무작위로 뽑은 {len(rnd):,}개. 5겹 교차검증, 예측은 모두 학습에 안 쓴 겹에서 나온 값이다.\n',
         '## 입력을 하나씩 더할 때\n',
         '| 입력 | 특징 수 | AUC | 평균 정밀도 | 재현율 50%일 때 정밀도 | 재현율 80%일 때 정밀도 | 깨짐 10%만 놓칠 때 안 깨짐 사이트를 걸러내는 비율 |', '|---|---|---|---|---|---|---|']
    skf = StratifiedKFold(5, shuffle=True, random_state=11); P = {}
    def score(p, yy):
        od = np.argsort(-p); tp = np.cumsum(yy[od]); prec = tp / np.arange(1, len(yy) + 1); rec = tp / yy.sum()
        at = lambda r: prec[np.searchsorted(rec, r)]
        k = np.searchsorted(rec, 0.9); tn = (len(yy) - k - 1) - (yy.sum() - tp[k]); return at(0.5), at(0.8), tn / (len(yy) - yy.sum())
    names = [('I0 필터 리스트 매칭', [0]), ('I1 + ATS 서비스 사전', [0, 1]), ('I2 + DOM', [0, 1, 2]), ('I3 + 1p·인라인 정적 분석', [0, 1, 2, 3]), ('정적 분석만', [3])]
    for name, idx in names:
        X, keys = mat(idx)
        p = cross_val_predict(RandomForestClassifier(400, min_samples_leaf=3, class_weight='balanced', random_state=0, n_jobs=2), X, y, cv=skf, method='predict_proba')[:, 1]
        P[name] = p; a5, a8, tnr = score(p, y)
        o.append(f'| {name} | {len(keys)} | {roc_auc_score(y, p):.3f} | {average_precision_score(y, p):.3f} | {100*a5:.1f}% | {100*a8:.1f}% | {100*tnr:.1f}% |')
    o.append(f'\n- 기준: 무작위로 찍으면 정밀도 {100*npos/len(rows):.1f}%, AUC 0.5.')
    p = P['I3 + 1p·인라인 정적 분석']
    if os.environ.get('PRED_DUMP'): json.dump({rows[i][0]: [float(p[i]), int(y[i])] for i in range(len(rows))}, open(os.environ['PRED_DUMP'], 'w'))  # out-of-fold site scores
    o += ['', '## 깨짐 종류별 (전체 입력 I3)\n', '| 종류 | 사이트 | AUC (안 깨짐과 구별) | 상위 예측 20% 안에 든 비율 |', '|---|---|---|---|']
    isr = np.array([r[0] in rnd for r in rows]); o_neg = ['', '## 안 깨짐 사이트 종류별 (전체 입력 I3)\n', '| 안 깨짐 사이트 | 사이트 | AUC (깨짐과 구별) |', '|---|---|---|']
    for nm, m in (('신호가 켜졌지만 잡음으로 판정', (y == 1) | ((y == 0) & ~isr)), ('신호가 켜진 적 없음 (무작위)', (y == 1) | isr)):
        o_neg.append(f'| {nm} | {int((m & (y == 0)).sum()):,} | {roc_auc_score(y[m], p[m]):.3f} |')
    thr = np.sort(p)[::-1][int(0.2 * len(p))]
    for k in ('wall', 'other'):
        m = np.array([kk == k or yy == 0 for kk, yy in zip(kinds, y)]); mk = np.array([kk == k for kk in kinds])
        o.append(f"| {'경고창·벽' if k == 'wall' else '그 외 (안 뜸·콘텐츠 손실)'} | {mk.sum()} | {roc_auc_score(y[m], p[m]):.3f} | {pc(int((p[mk] >= thr).sum()), int(mk.sum()))} |")
    o += o_neg
    # single rules
    o += ['', '## 단일 규칙 (학습 없음)\n', '| 규칙 | 걸린 사이트 | 그중 깨짐 (정밀도) | 깨짐 중 걸림 (재현율) | 경고창·벽 중 걸림 |', '|---|---|---|---|---|']
    W = np.array([k == 'wall' for k in kinds])
    def rule(name, fn):
        h = np.array([bool(fn(F[r[0]])) for r in rows]); o.append(f'| {name} | {pc(int(h.sum()), len(rows))} | {pc(int((h & (y == 1)).sum()), int(h.sum()))} | {pc(int((h & (y == 1)).sum()), npos)} | {pc(int((h & W).sum()), int(W.sum()))} |')
    g = lambda f, k: f.get('inl_' + k, 0) + f.get('js_' + k, 0)
    rule('코드에 "adblock" 문자열', lambda f: g(f, 'adblock'))
    rule('차단 탐지 라이브러리 이름', lambda f: g(f, 'blocklib'))
    rule('"광고 차단을 꺼 달라" 문구', lambda f: g(f, 'askoff'))
    rule('탐지 라이브러리 또는 끄기 문구', lambda f: g(f, 'blocklib') or g(f, 'askoff'))
    rule('미끼 요소 + 크기 검사', lambda f: g(f, 'bait') and g(f, 'baitchk'))
    rule('1p 코드가 googletag/adsbygoogle 참조', lambda f: any(f.get(f'{a}_g_{b}') for a in ('inl', 'js') for b in ('googletag', 'adsbygoogle')))
    rule('script onerror 처리', lambda f: g(f, 'onerror'))
    X, keys = mat([0, 1, 2, 3]); rf = RandomForestClassifier(400, min_samples_leaf=3, class_weight='balanced', random_state=0, n_jobs=2).fit(X, y)
    top = sorted(zip(rf.feature_importances_, keys), reverse=True)[:15]
    o += ['', '## 가장 많이 쓰인 특징 (전체 입력)\n'] + [f'- {k} ({100*v:.1f}%)' for v, k in top]
    o += ['', '## 한계\n', '- 사이트 단위 "깨지나"만 예측했다. 자원 단위 수준(API·callback / load 체크 / timeout / 응답 형식)과 content 종류 구별은 자원 단위 확정 라벨이 없어 아직 못 쟀다.',
          '- 정적 분석은 정규식 수준이다(문자열·패턴 유무). 번들·난독화된 코드는 놓친다.', '- 비ATS 스크립트 원문에는 실행 중에 동적으로 실린 것도 섞여 있다. 엄밀한 "실행 전" 입력보다 약간 유리하다.',
          '- 무작위 안 깨짐 사이트는 block 방문에서 v1 신호가 없었다는 것만 확인됐다. v2 신호와 수동 판정은 거치지 않았다.']
    os.makedirs('../reports/pred', exist_ok=True); open('../reports/pred/inputs.md', 'w').write('\n'.join(o) + '\n'); print('\n'.join(o))

if __name__ == '__main__': (feat if sys.argv[1] == 'feat' else ev)()
