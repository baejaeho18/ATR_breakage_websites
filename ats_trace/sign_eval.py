"""In-visit breakage signs evaluated on recorded visits. No comparison visit is used by the rules.
Ground truth: confirmed breakage labels (types_v2.py head). Writes reports/p3/sign_detect.{md,json}.
"""
import json, re, collections, sys, os
A = '/home/user/atr_data'
src = open('types_v2.py').read(); exec(src[:src.index('# ---------- units')])
bys = collections.defaultdict(list)
for c in real: bys[c['site']].append(c)
solved = {s for s in rsites if all(c['res']['stub'] for c in bys[s])}
cand = {c['site'] for c in C}
noise = {s for s in cand - set(rsites) if all(status((c['site'], c['sig'])) in ('noise', 'dropped', 'nofire') for c in C if c['site'] == s)} if False else None
by_site_st = collections.defaultdict(set)
for c in C: by_site_st[c['site']].add(c['st'])
noise = {s for s, v in by_site_st.items() if s not in rsites and v <= {'noise', 'dropped', 'nofire'}}

TXT = re.compile(r"ad[\s\-_]?block|ads?[\s\-]?blocker|adblocker|block(ing|ed)? ads|disable .{0,30}(ad|block)|turn off .{0,30}(ad|block)|whitelist|allow ads|"
                 r"광고\s*차단|애드\s*블록|広告ブロック|アドブロック|广告拦截|廣告攔截|去广告|"
                 r"bloqueador|bloqueur|blocco (degli )?annunci|werbeblocker|adblok|блокировщик|блокиратор|"
                 r"reklam engelle|chặn quảng cáo|مانع ال[إا]علانات|حاجب ال[إا]علانات|pemblokir iklan|antireklam|reklamblok", re.I)
CONSENT = re.compile(r"cookie|consent|privacy|gdpr|subscribe|newsletter|sign in|log in|age verif|18\+", re.I)
def zi(z):
    try: return int(z)
    except Exception: return 0
def signs(r):
    o = {k: False for k in ('wall_text_big', 'wall_text', 'wall_geo', 'blank', 'exc_name', 'exc_shape', 'ok')}
    sn = [r['snaps'][k] for k in ('settle', 'scrolled') if k in r['snaps']]
    if not sn or not (200 <= (r['status'] or 0) < 300): return o
    o['ok'] = True
    for s in sn:
        for v in s['ov']:
            t = bool(TXT.search(v.get('text') or ''))
            if t: o['wall_text'] = True
            if t and v['area'] >= 0.3: o['wall_text_big'] = True
            if v['area'] >= 0.5 and zi(v['z']) >= 100 and s['lock']: o['wall_geo'] = True
    s = r['snaps'].get('settle') or sn[0]
    o['blank'] = bool(200 <= (r['status'] or 0) < 300 and not s['errp'] and (((s['blank'] or 0) >= 0.9 and (s['tlen'] or 0) < 100) or s['op'] < 0.1 or 'hidden' in s['vis']))
    o['exc_name'] = any(e['g'] for e in r['ex']); o['exc_shape'] = any(e['g'] and e['fn'] for e in r['ex'])
    o['wall'] = o['wall_text'] or o['wall_geo']
    o['any'] = o['wall'] or o['blank'] or o['exc_shape']
    return o
F = {m: {} for m in ('block', 'stub')}
for m in F:
    for l in open(f'{A}/sign/v4_{m}.jsonl'):
        r = json.loads(l); F[m][r['site']] = signs(r); F[m][r['site']]['raw'] = r
fr = lambda k, n: f'{k:,}/{n:,} ({100*k/n:.1f}%)' if n else '–'
RULES = [('wall_text_big', '큰 고정 요소(화면 30% 이상) + 차단기 문구'), ('wall_text', '고정 요소(5% 이상) + 차단기 문구'), ('wall_geo', '화면 절반 이상 고정 요소 + 스크롤 잠김 (문구 없이)'),
         ('wall', '경고창: 문구 또는 모양'), ('blank', '빈 화면'), ('exc_name', '예외 문구에 가짜 API 이름'), ('exc_shape', '가짜 API 이름 + 모양 오류'), ('any', '경고창·빈 화면·모양 오류 중 하나')]
def row(name, ss, m, rules=RULES):
    ok = [s for s in ss if s in F[m] and F[m][s]['ok']]
    return f"| {name} | {len(ok)} | " + ' | '.join(fr(sum(F[m][s][k] for s in ok), len(ok)) for k, _ in rules) + ' |'
kinds = collections.defaultdict(list)
for s in rsites: kinds[site_kind(s)].append(s)
KO = sorted(kinds, key=lambda k: -len(kinds[k]))
hdr = '| 사이트 묶음 | 기록 있음 | ' + ' | '.join(n for _, n in RULES) + ' |'
sep = '|' + '---|' * (len(RULES) + 2)
o = ['# 방문 중 깨짐 징후 탐지: 기록된 방문으로 잰 결과\n',
     '징후 규칙은 그 방문 하나의 기록만 본다. 차단하지 않은 방문과의 비교는 규칙에 쓰지 않고, 정답(확정 깨짐 라벨)에만 쓰였다.', '',
     '## 1. 단순 차단 방문에서: 확정 깨짐 사이트를 징후가 잡는가\n', hdr, sep]
for k in KO: o.append(row(k, kinds[k], 'block'))
o.append(row('합계', rsites, 'block'))
o += ['', '## 2. 가짜 API 스크립트 + 가짜 응답 방문에서\n', hdr, sep]
still = [s for s in rsites if s not in solved]
for k in KO: o.append(row('아직 깨짐: ' + k, [s for s in kinds[k] if s not in solved], 'stub'))
o.append(row('아직 깨짐 합계', still, 'stub'))
o.append(row('해결됨 (확정 깨짐이 전부 사라짐)', sorted(solved), 'stub'))
clean = sorted(set(F['stub']) - cand)
o.append(row('깨짐 후보가 없던 사이트', clean, 'stub'))
o.append(row('후보는 있었으나 깨짐 아님으로 판정', sorted(noise), 'stub'))
gate = {c['site']: c['res']['stub'] for c in real if c['sig'] == 'G_gate'}
wk = kinds['차단 경고창·안내']
WR = [r_ for r_ in RULES if r_[0] in ('wall_text', 'wall_geo', 'wall')]
o += ['', '## 2-1. 경고창만 따로: 가짜 API 스크립트 + 가짜 응답 방문에서 경고창이 실제로 남았는가\n',
      '위 표의 "아직 깨짐"은 그 사이트의 확정 깨짐 항목 중 하나라도 남은 경우다. 경고창 사이트에서는 경고창 자체는 사라지고 다른 차이(콘텐츠·화면 차이)만 남은 경우가 섞여 있다. 그래서 경고창 항목이 남았는지로 다시 나눴다.', '',
      '| 사이트 묶음 | 기록 있음 | ' + ' | '.join(n for _, n in WR) + ' |', '|---|---|---|---|---|',
      row('경고창 항목이 남음', [s for s in wk if s in gate and not gate[s]], 'stub', WR), row('경고창 항목이 사라짐', [s for s in wk if s in gate and gate[s]], 'stub', WR), row('경고창 항목 기록 없음', [s for s in wk if s not in gate], 'stub', WR)]
o += ['', '## 3. 단순 차단 방문에서 안 깨진 사이트의 오탐\n', hdr, sep, row('깨짐 후보가 없던 사이트', sorted(set(F['block']) - cand), 'block'), row('후보는 있었으나 깨짐 아님으로 판정', sorted(noise), 'block')]
open('../reports/p3/sign_detect.md', 'w').write('\n'.join(o) + '\n'); print('\n'.join(o))
dump = {'still_missed_wall': [s for s in still if s in F['stub'] and F['stub'][s]['ok'] and '경고창' in site_kind(s) and not F['stub'][s]['wall']],
        'clean_fp_wall': [s for s in clean if F['stub'][s]['ok'] and F['stub'][s]['wall']],
        'solved_fire': [s for s in solved if s in F['stub'] and F['stub'][s]['any']]}
json.dump(dump, open('../reports/p3/sign_detect.json', 'w'), indent=1)
if len(sys.argv) > 1:
    for k, v in dump.items():
        print('\n##', k, len(v))
        for s in v[:int(sys.argv[1])]:
            r = F['stub'][s]['raw']; sn = r['snaps'].get('settle') or {}
            print(s, '| lock', sn.get('lock'), '| blank', sn.get('blank'), sn.get('tlen'), '|', [(v_['area'], v_['z'], (v_['text'] or '')[:60].replace('\n', ' ')) for v_ in sn.get('ov', []) if v_['area'] >= 0.3][:3], '|', [e['t'][:80] for e in r['ex'] if e['g']][:2])
