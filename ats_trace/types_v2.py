#!/usr/bin/env python3
"""Re-count on the confirmed label set with the single need axis (T0-T8).

Need of non-ATS code from an ATS resource (one resource can have several):
  T1 slot        the ATS is visible content itself (ad slot, ad video, consent UI)      old X1
  T2 load signal the site only checks that it loaded / waits for it (onload, timeout)  old L2, E
  T3 API         the site calls its global or waits for its callback                   old L1
  T4 children    the ATS loads non-ATS resources (loader: tag manager, ad loader)      old X2 / P6
  T5 response    the site reads fields of its response                                 old L3
  T6 server      a server verifies what it sent                                        old L4
  T7 mixed       tracking and function in one script                                   old X3
  T8 allow       not ATS at all: site content on a listed host                         old X2 / P17, P20
  T0 nothing                                                                            old L0
Writes reports/types/{composite,loader,recount}.md and /home/user/atr_data/pred_units_c.jsonl.
"""
import json, gzip, re, collections, os, sys
from urllib.parse import urlsplit
A = '/home/user/atr_data'
C = json.load(open('../reports/s1/dep_levels_cases.json')); CAT = [json.loads(l) for l in open(f'{A}/an_v4/catalog.jsonl')]
S2 = {(r['site'], r['sig']): r for r in json.load(open('../reports/noise/step2.json'))}
R = {(r['site'], r['sig']): r for r in json.load(open('../reports/noise/relabel_v2.json'))}
LC = {(l['site'], l['sig']): l for l in json.load(open('../reports/noise/labels_confirmed.json'))}
FJ = {j['site']: j for j in json.load(open('../reports/noise/full_judgments.json'))}
TN = {'T1': 'T1 자리', 'T2': 'T2 로드 신호', 'T3': 'T3 API·콜백', 'T4': 'T4 자식(loader)', 'T5': 'T5 응답 형태', 'T6': 'T6 서버 검증', 'T7': 'T7 섞임', 'T8': 'T8 전체 허용', '?': '? 증거 부족'}
def T(c):
    lv, p = c['lv'], c['pat']
    return {'L1': 'T3', 'L2': 'T2', 'E': 'T2', 'L3': 'T5', 'L4': 'T6', 'X1': 'T1', 'X3': 'T7', '?': '?'}.get(lv) or ('T4' if p == 'P6' else 'T8')
def status(k):
    if k in LC: return LC[k]['status']            # real / noise / unclear / unjudged
    if k in R: return R[k]['v']                   # dropped / weak / pending
    return 'nofire'                               # the v2 signal does not fire
WALLR = {'wall', 'wall_t1', 'adblock_notice', 'consent_wall_under_block'}
gate_sites = {l['site'] for l in LC.values() if l['src'] == 'wall_site'}
def site_kind(s):
    j = FJ.get(s)
    if j and j['manual'] == 'real':
        r = j['reason']
        if r in ('wall', 'adblock_notice'): return '차단 경고창·안내'
        if r == 'wall_t1': return '차단 경고창 (재방문에서만)'
        if r == 'consent_wall_under_block': return '동의·구독 벽'
        if r in ('page_blank', 'app_fails', 'app_data_fail', 'css_lost'): return '페이지·앱이 안 뜸'
        return '콘텐츠 일부 손실'
    return '차단 경고창·안내'
for c in C: c['T'] = T(c); c['st'] = status((c['site'], c['sig']))
real = [c for c in C if c['st'] == 'real']; rsites = sorted({c['site'] for c in real})
pc = lambda k, n: f'{k:,} ({100*k/n:.1f}%)' if n else '0'
fr = lambda k, n: f'{k:,}/{n:,} ({100*k/n:.1f}%)' if n else '–'
os.makedirs('../reports/types', exist_ok=True)
ORD = ['T1', 'T2', 'T3', 'T4', 'T5', 'T6', 'T7', 'T8', '?']

# ---------- units (site, service) with need sets ----------
def reg(h):
    p = (h or '').split('.')
    return '.'.join(p[-3:]) if len(p) > 2 and len(p[-1]) == 2 and p[-2] in ('co', 'com', 'ne', 'or', 'ac', 'go') else '.'.join(p[-2:])
host = lambda u: urlsplit(u).hostname or '' if isinstance(u, str) and '//' in u else ''
sys.path.insert(0, '.')
src = open('pred_gt.py').read(); G2D = eval(src[src.index('G2D = ') + 6: src.index("CMP = {")].strip()); CMPG = {'__tcfapi', '__gpp', '__uspapi', '__cmp'}
U = [json.loads(l) for l in open(f'{A}/pred_units.jsonl')]
svc = collections.defaultdict(dict)
for u in U: svc[u['site']][u['svc']] = u
CT = {(c['site'], c['sig']): c for c in C}
need = collections.defaultdict(lambda: collections.defaultdict(set))   # (site, svc) -> T -> {sig}
for c in CAT:
    k = (c['site'], c['signal']); cc = CT.get(k)
    if not cc or cc['T'] == '?': continue
    sv = svc.get(c['site'], {})
    for x in c.get('culprit') or []:
        if x.startswith('http'): ds = [reg(host(x))]
        elif x in CMPG: ds = [r for r in sv if sv[r]['cats'].get('tracking') and re.search(r'consen|cmp|cookie|privacy|onetrust|didomi|quantcast|sourcepoint|trustarc|usercentrics', r)]
        else: ds = G2D.get(x, [])
        for r in ds:
            if r in sv: need[(c['site'], r)][cc['T']].add(c['signal'])
for k, r in S2.items():
    if r['v'] not in ('cause_direct', 'cause_indirect') or k not in CT or CT[k]['T'] == '?': continue
    why = r.get('why') or ''; d = reg(why) if '.' in why and '/' not in why else reg(host(why)) if why.startswith('http') else ''
    if d and d in svc.get(k[0], {}): need[(k[0], d)][CT[k]['T']].add(k[1])

def combos(filt, title, o):
    sets = {}
    for (s, r), ts in need.items():
        t = frozenset(t for t, sigs in ts.items() if any(filt(CT[(s, g)]) for g in sigs))
        if t: sets[(s, r)] = t
    n = len(sets); multi = {k: v for k, v in sets.items() if len(v) > 1}
    o += [f'### {title}\n', f'- 필요가 하나라도 붙은 (사이트, 서비스) 단위: {n:,}개. 그중 2개 이상: {pc(len(multi), n)}, 3개 이상: {pc(sum(1 for v in multi.values() if len(v) > 2), n)}.', '',
          '| 필요 개수 | 단위 |', '|---|---|'] + [f'| {i} | {pc(v, n)} |' for i, v in sorted(collections.Counter(len(v) for v in sets.values()).items())]
    o += ['', '| 조합 | 단위 | 사이트 |', '|---|---|---|']
    cc = collections.Counter('+'.join(sorted(v)) for v in multi.values())
    for k, v in cc.most_common(15): o.append(f"| {' + '.join(TN[t] for t in k.split('+'))} | {pc(v, len(multi))} | {len({s for (s, r), t in multi.items() if '+'.join(sorted(t)) == k}):,} |")
    o += ['', '| shadow 하나로 안 풀리는 조합 | 단위 | 사이트 | 이유 |', '|---|---|---|---|']
    hard = [('자리 + API (T1+T3)', lambda t: {'T1', 'T3'} <= t, '실제 코드를 돌리면 광고가 그려진다. API만 살리고 자리는 접어야 한다'),
            ('loader + 응답 형태 (T4+T5)', lambda t: {'T4', 'T5'} <= t, '자식은 실어도 빈 응답으로는 1p 코드가 실패한다'),
            ('loader + 섞임 (T4+T7)', lambda t: {'T4', 'T7'} <= t, '자식을 실으려면 실행해야 하는데 같은 파일이 추적도 한다'),
            ('서버 검증 포함 (T6+무엇이든)', lambda t: 'T6' in t and len(t) > 1, '위조가 통하지 않는다'), ('서버 검증 단독 (T6)', lambda t: t == {'T6'}, '위조가 통하지 않는다')]
    for name, f, why in hard:
        ks = [k for k, t in sets.items() if f(t)]; o.append(f'| {name} | {len(ks):,} | {len({s for s, r in ks}):,} | {why} |')
    o.append('')
    return sets
o = ['# 복합 사례: 한 (사이트, 서비스)에 필요가 여러 개 붙는 경우\n',
     '단위는 (사이트, 차단된 ATS 서비스의 등록 도메인)이다. case의 원인 증거(catalog의 culprit, 2단계 원인 연결)가 서비스를 지목한 경우에만 필요를 붙였다. '
     '지목 증거가 없는 case가 많아서(아래) 절대 건수는 하한이다.\n']
named = {(s, g) for ts in need.values() for sigs in ts.values() for g in sigs for s in [None]}
nk = {(s, g) for (s, r), ts in need.items() for sigs in ts.values() for g in sigs}
o.append(f'- 서비스가 지목된 case: 전체 v1 case {fr(len(nk), len(C))}, 확정 real case {fr(sum(1 for c in real if (c["site"], c["sig"]) in nk), len(real))}.\n')
combos(lambda c: True, '전체 v1 라벨 (3,936건, 잡음 포함)', o)
combos(lambda c: c['st'] == 'real', '확정 real만 (867건)', o)
# site-level union of needs, confirmed
o += ['### 사이트 단위 (확정 real case의 필요를 사이트로 합침)\n', '서비스 지목이 없어도 셀 수 있다. 다만 같은 사이트의 서로 다른 서비스가 섞인다.\n', '| 필요 조합 | 사이트 |', '|---|---|']
ss = collections.defaultdict(set)
for c in real:
    if c['T'] != '?': ss[c['site']].add(c['T'])
for k, v in collections.Counter('+'.join(sorted(v)) for v in ss.values()).most_common(15): o.append(f"| {' + '.join(TN[t] for t in k.split('+'))} | {pc(v, len(ss))} |")
o += ['', '- 주의: 경고창 사이트에서는 벽이 화면 전체를 바꾸므로 화면 신호(T1 자리로 분류됨)가 함께 켜진다. 사이트 단위 T1+T2, T1+T6 조합의 대부분은 필요가 둘인 것이 아니라 벽 하나의 결과다.']
open('../reports/types/composite.md', 'w').write('\n'.join(o) + '\n'); print('\n'.join(o))

# ---------- loader ----------
o = ['\n# loader 유실은 실제로 몇 건인가\n', '## 옛 X2 1,260건을 다시 나눔\n',
     '패턴으로 원인 가설을 나누고(P6 = loader 하위 트리 소실, P17 = 정적 자원 누락, P20 = 문서 차단), 확정 라벨의 최종 상태를 붙였다.\n',
     '| 옛 X2의 패턴 | 건수 | 확정 real | noise (수동) | v2 규칙이 제외 | v2 신호 미발화 | 보류 |', '|---|---|---|---|---|---|---|']
x2 = [c for c in C if c['lv'] == 'X2']
def strow(name, xs):
    k = collections.Counter(c['st'] for c in xs); n = len(xs)
    o.append(f"| {name} | {n:,} | {pc(k['real'], n)} | {pc(k['noise'], n)} | {pc(k['dropped'] + k['weak'], n)} | {pc(k['nofire'], n)} | {pc(k['unclear'] + k['unjudged'] + k['pending'], n)} |")
for p, nm in (('P6', 'P6 loader 하위 트리 소실'), ('P17', 'P17 정적 자원 누락 (이미지·임베드·미디어·폰트)'), ('P20', 'P20 문서·이동 차단')): strow(nm, [c for c in x2 if c['pat'] == p])
strow('합계', x2)
xr = [c for c in x2 if c['st'] == 'real']
o += ['', f'확정 real {len(xr)}건을 사이트의 깨짐 종류와 2단계 원인 연결로 다시 보면:\n', '| 구분 | 건수 | 사이트 |', '|---|---|---|']
def cls(c):
    k = site_kind(c['site'])
    if k not in ('페이지·앱이 안 뜸', '콘텐츠 일부 손실'): return '경고창·벽 사이트의 부수 신호 (원인은 벽)'
    s2 = S2.get((c['site'], c['sig']), {})
    if s2.get('ats'): return '광고·추적 자체가 사라진 것'
    if c['pat'] == 'P6' or s2.get('v') == 'cause_indirect': return '진짜 loader 유실 (정상 자식이 안 실림)'
    if s2.get('v') == 'cause_direct': return '리스트 오탐 (정상 자원이 직접 걸림)'
    return '원인 미확인'
kk = collections.defaultdict(list)
for c in xr: kk[cls(c)].append(c)
for k, v in sorted(kk.items(), key=lambda x: -len(x[1])): o.append(f'| {k} | {pc(len(v), len(xr))} | {len({c["site"] for c in v})} |')
ns = collections.Counter(FJ[c['site']]['reason'] for c in x2 if c['st'] == 'noise' and c['site'] in FJ)
o += ['', f"- noise로 판정된 옛 X2 {sum(ns.values())}건의 이유: " + ', '.join(f'{k} {v}' for k, v in ns.most_common(8)) + '.']
# non-wall broken sites
nw = [s for s in rsites if site_kind(s) in ('페이지·앱이 안 뜸', '콘텐츠 일부 손실')]
o += ['', f'## 경고창이 아닌 깨짐 {len(nw)}개 사이트의 원인 자원\n', '| 사이트 | 깨짐 | 확정 case의 필요 | 지목된 서비스 | shadow 복구 | stub 복구 |', '|---|---|---|---|---|---|']
agg = collections.Counter(); aggs = collections.Counter(); rec = collections.Counter()
for s in nw:
    cs = [c for c in real if c['site'] == s]; ts = sorted({c['T'] for c in cs})
    sv = sorted({r for (ss_, r), t in need.items() if ss_ == s and any(g in {c['sig'] for c in cs} for sigs in t.values() for g in sigs)})
    s2c = {S2.get((s, c['sig']), {}).get('v') for c in cs}
    how = 'loader(자식)' if ('T4' in ts or 'cause_indirect' in s2c) else '직접 차단' if 'cause_direct' in s2c else '미확인'
    sh = all(c['res']['shadow'] for c in cs); stb = all(c['res']['stub'] for c in cs)
    for t in ts: agg[t] += 1
    aggs[how] += 1; rec['shadow'] += sh; rec['stub'] += stb
    o.append(f"| {s} | {FJ[s]['reason']} | {', '.join(ts)} | {', '.join(sv[:3]) or '–'} | {'O' if sh else 'X'} | {'O' if stb else 'X'} |")
o += ['', '| 요약 | 사이트 |', '|---|---|'] + [f'| 필요에 {TN[t]} 포함 | {pc(agg[t], len(nw))} |' for t in ORD if agg[t]]
o += [f'| 원인 경로: {k} | {pc(v, len(nw))} |' for k, v in aggs.most_common()] + [f"| shadow로 전부 복구 | {pc(rec['shadow'], len(nw))} |", f"| stub으로 전부 복구 | {pc(rec['stub'], len(nw))} |"]
o += ['', '- "필요"는 신호와 패턴에서 자동으로 붙인 것이다(화면 신호 → T1 자리). 이 40개에서는 화면이 실제로 깨진 것이므로 T1은 "원인 미확인"으로 읽어야 한다. 원인 자원을 확정하려면 사이트별로 자원을 하나씩 풀어 보는 측정이 필요하다.']
open('../reports/types/loader.md', 'w').write('\n'.join(o) + '\n'); print('\n'.join(o))

# ---------- recount ----------
o = ['\n# 확정 라벨로 다시 계산한 유형별 건수와 복구율\n', f'확정 real {len(real):,}건, {len(rsites)}개 사이트. 복구는 같은 방문의 각 모드에서 그 신호가 사라졌는지다(v1 신호 기준 기록).\n',
     '## case 단위\n', '| 필요 | 옛 이름 | 전체 v1 | 확정 real | 사이트 | stub 복구 | shadow 복구 | fixed(허용) 복구 | 어느 것으로든 |', '|---|---|---|---|---|---|---|---|---|']
OLD = {'T1': 'X1', 'T2': 'L2, E', 'T3': 'L1', 'T4': 'X2 (P6)', 'T5': 'L3', 'T6': 'L4', 'T7': 'X3', 'T8': 'X2 (P17·P20)', '?': '?'}
for t in ORD:
    xs = [c for c in real if c['T'] == t]; n = len(xs); allv = sum(1 for c in C if c['T'] == t)
    g = lambda m: fr(sum(1 for c in xs if c['res'][m]), n)
    o.append(f"| {TN[t]} | {OLD[t]} | {allv:,} | {pc(n, allv)} | {len({c['site'] for c in xs})} | {g('stub')} | {g('shadow')} | {g('fixed')} | {fr(sum(1 for c in xs if any(c['res'].values())), n)} |")
n = len(real); o.append(f"| 합계 | | {len(C):,} | {pc(n, len(C))} | {len(rsites)} | {fr(sum(c['res']['stub'] for c in real), n)} | {fr(sum(c['res']['shadow'] for c in real), n)} | {fr(sum(c['res']['fixed'] for c in real), n)} | {fr(sum(any(c['res'].values()) for c in real), n)} |")
o += ['', '## 사이트 단위 (그 사이트의 확정 case가 전부 사라져야 복구)\n', '| 깨짐 종류 | 사이트 | stub | shadow | fixed(허용) | 어느 것으로든 |', '|---|---|---|---|---|---|']
bys = collections.defaultdict(list)
for c in real: bys[c['site']].append(c)
kinds = collections.defaultdict(list)
for s in rsites: kinds[site_kind(s)].append(s)
def srow(name, ss_):
    n = len(ss_); g = lambda m: fr(sum(all(c['res'][m] for c in bys[s]) for s in ss_), n)
    o.append(f"| {name} | {n} | {g('stub')} | {g('shadow')} | {g('fixed')} | {fr(sum(any(all(c['res'][m] for c in bys[s]) for m in ('stub', 'shadow', 'fixed', 'late')) for s in ss_), n)} |")
for k, v in sorted(kinds.items(), key=lambda x: -len(x[1])): srow(k, v)
srow('합계', rsites)
o += ['', '- 주의: 재방문에서만 벽이 뜬 사이트는 첫 방문 기록의 복구 여부가 벽과 무관할 수 있다.']
open('../reports/types/recount.md', 'w').write('\n'.join(o) + '\n'); print('\n'.join(o))

# ---------- P2 units on confirmed labels ----------
st_site = collections.defaultdict(set)
for k in CT: st_site[k[0]].add(CT[k]['st'])
out = open(f'{A}/pred_units_c.jsonl', 'w'); cnt = collections.Counter()
for u in U:
    s = u['site']; sts = st_site.get(s, set())
    if 'real' in sts:
        ts = {t for t, sigs in need.get((s, u['svc']), {}).items() if any(CT[(s, g)]['st'] == 'real' for g in sigs)}
        lab = 'harm:' + '+'.join(sorted(ts)) if ts else 'unknown'
    elif sts & {'unclear', 'unjudged', 'pending'}: lab = 'unknown'
    else: lab = 'safe'
    cnt[lab.split(':')[0]] += 1; out.write(json.dumps({**u, 'label': lab}) + '\n')
out.close(); print('units_c', dict(cnt))
