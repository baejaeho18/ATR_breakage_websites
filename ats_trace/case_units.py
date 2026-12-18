"""Case-level and ATS-level recount for the advisor draft (E1, E2).

Unit = breakage case: one (site, signal) the label marks broken in the block visit
(both vanilla visits agree; console-only errors are not a label signal). F_func cases are
also counted per element/link. Restoration of a case = the same signal is gone in that mode.

Groups merge the 19 catalog patterns by what broke, which decides the remedy:
  A  resource/slot lost     P3 P6 P13 P17   (A1 the ATS itself was the content: P3 P13;
                                             A2 the ATS carried non-ATS content: P6 P17)
  B  site code depends on ATS  P2 P4 P5 P7 P8 P9
  C  ATS controls the page  P1 P19
  D  user action routed through tracking  P10 P11 P12
  E  side effect            P18 P20 (P16 is console-only, not in the label)
  ?  evidence missing       P?
"""
import json, gzip, os, collections, argparse, datetime
from urllib.parse import urlparse

ap = argparse.ArgumentParser()
ap.add_argument('--an', default='/home/user/atr_data/an_v4')
ap.add_argument('--runs', default='/home/user/atr_data/runs_v4')
ap.add_argument('--out', required=True)
a = ap.parse_args()

G = {'P3': 'A1', 'P13': 'A1', 'P6': 'A2', 'P17': 'A2', 'P2': 'B', 'P4': 'B', 'P5': 'B', 'P7': 'B', 'P8': 'B', 'P9': 'B',
     'P1': 'C', 'P19': 'C', 'P10': 'D', 'P11': 'D', 'P12': 'D', 'P18': 'E', 'P20': 'E', 'P16': 'E', 'P?': '?'}
GN = {'A1': 'A1 ATS 자체가 콘텐츠(광고 자리·광고 미디어)', 'A2': 'A2 ATS가 비-ATS 콘텐츠를 실어 나름', 'B': 'B 사이트 코드가 ATS에 의존',
      'C': 'C ATS가 페이지를 직접 통제(숨김·벽)', 'D': 'D 사용자 행동이 추적을 경유', 'E': 'E 부수 증상(대기·문서 차단)', '?': '? 증거 부족'}
ORDER = ['A1', 'A2', 'B', 'C', 'D', 'E', '?']
MODES = ['fixed', 'stub', 'late', 'shadow']

E = {e['site']: e for e in map(json.loads, open(f'{a.an}/eval.jsonl'))}
CAT = {(r['site'], r['signal']): r for r in map(json.loads, open(f'{a.an}/catalog.jsonl'))}
INP = {}
for l in open(f'{a.an}/llm_inputs.jsonl'):
    r = json.loads(l); INP[r['input']['case_id']] = r['input']

cases = []
for s, e in E.items():
    for sig, d in e['label'].items():
        c = CAT[(s, sig)]
        n_el = len(d.get('detail') or []) if sig == 'F_func' and isinstance(d.get('detail'), list) else 1
        cases.append(dict(site=s, sig=sig, pat=c['pattern'], grp=G[c['pattern']], first=d.get('first'),
                          res={m: bool(e['restored'].get(m, {}).get(sig)) for m in MODES}, n_el=n_el, weak=c.get('weak')))

def pct(n, d): return f'{n:,} / {d:,} ({100 * n / d:.1f}%)' if d else '0 / 0'
L = ['# Case-level and ATS-level recount (E1, E2)', '',
     f'Real-time set: {len(E):,} sites; broken sites {sum(1 for e in E.values() if e["label"]):,}; breakage cases {len(cases):,}.',
     'A case is one (site, signal). Restored = that signal is gone in the mode, case by case.', '']

# E1: groups x timing
L += ['## 1. Groups (by what broke) x when it first shows', '',
      '| group | cases | F_func elements | load | settle | scrolled | interaction |', '|---|---|---|---|---|---|---|']
N = len(cases)
for g in ORDER:
    cs = [c for c in cases if c['grp'] == g]
    t = collections.Counter(c['first'] for c in cs)
    L.append(f'| {GN[g]} | {pct(len(cs), N)} | {sum(c["n_el"] for c in cs if c["sig"] == "F_func"):,} | ' + ' | '.join(pct(t[k], len(cs)) for k in ('load', 'settle', 'scrolled', 'interaction')) + ' |')
t = collections.Counter(c['first'] for c in cases)
L.append(f'| all | {N:,} | {sum(c["n_el"] for c in cases if c["sig"] == "F_func"):,} | ' + ' | '.join(pct(t[k], N) for k in ('load', 'settle', 'scrolled', 'interaction')) + ' |')
L += ['', '| group | patterns (cases) |', '|---|---|']
for g in ORDER:
    pc = collections.Counter(c['pat'] for c in cases if c['grp'] == g)
    L.append(f'| {g} | ' + ', '.join(f'{p} {n}' for p, n in sorted(pc.items(), key=lambda x: -x[1])) + ' |')
L += ['', '| signal | cases |', '|---|---|'] + [f'| {k} | {pct(v, N)} |' for k, v in collections.Counter(c['sig'] for c in cases).most_common()]

# visible at once vs latent
vis = [c for c in cases if c['first'] in ('load',)]; later = [c for c in cases if c['first'] in ('settle', 'scrolled')]; inter = [c for c in cases if c['first'] == 'interaction']
L += ['', f'- visible at load: {pct(len(vis), N)}; appears later without input (settle/scroll): {pct(len(later), N)}; only on interaction: {pct(len(inter), N)}', '']

# E2: restoration per case by method, by group
L += ['## 2. Case restoration by method (single method per visit)', '',
      '| group | cases | ' + ' | '.join(MODES) + ' | rule: C→stub, else shadow | oracle (best of 4) |', '|---|---|' + '---|' * (len(MODES) + 2)]
def rule(c): return c['res']['stub'] if c['grp'] == 'C' else c['res']['shadow']
for g in ORDER + ['all']:
    cs = cases if g == 'all' else [c for c in cases if c['grp'] == g]
    if not cs: continue
    L.append(f'| {GN.get(g, g)} | {len(cs):,} | ' + ' | '.join(pct(sum(c['res'][m] for c in cs), len(cs)) for m in MODES) +
             f' | {pct(sum(rule(c) for c in cs), len(cs))} | {pct(sum(any(c["res"].values()) for c in cs), len(cs))} |')
L += ['', '| first shows | cases | ' + ' | '.join(MODES) + ' |', '|---|---|' + '---|' * len(MODES)]
for k in ('load', 'settle', 'scrolled', 'interaction'):
    cs = [c for c in cases if c['first'] == k]
    L.append(f'| {k} | {len(cs):,} | ' + ' | '.join(pct(sum(c['res'][m] for c in cs), len(cs)) for m in MODES) + ' |')

# template hold-out: stub record written after the last template change and site never used while building templates
cut = datetime.datetime(2026, 12, 17, 1, 42, tzinfo=datetime.timezone.utc).timestamp()
dev = set()
for d in ('/home/user/atr_data/runs_sample/cdp', '/home/user/atr_data/runs_v3/cdp'):
    if os.path.isdir(d): dev |= {f.split('.json')[0] for f in os.listdir(d)}
def held(s):
    p = f'{a.runs}/stub/{s}.json.gz'
    return os.path.exists(p) and os.path.getmtime(p) > cut and s not in dev
L += ['', '## 3. Template generality: hold-out', '',
      f'Templates (lib/stubs.js) last changed 2026-12-17 01:42 UTC; development sites = sample-400 and v3 crawls ({len(dev):,} sites).', '',
      '| group | stub, development or before change | stub, held-out sites |', '|---|---|---|']
for g in ORDER + ['all']:
    cs = cases if g == 'all' else [c for c in cases if c['grp'] == g]
    h = [c for c in cs if held(c['site'])]; o = [c for c in cs if not held(c['site'])]
    L.append(f'| {GN.get(g, g)} | {pct(sum(c["res"]["stub"] for c in o), len(o))} | {pct(sum(c["res"]["stub"] for c in h), len(h))} |')

# ATS unit
def host(u):
    try: return urlparse(u).hostname or ''
    except Exception: return ''
def etld(h):
    p = h.split('.'); return '.'.join(p[-3:]) if len(p) > 2 and len(p[-2]) <= 3 and len(p[-1]) <= 2 else '.'.join(p[-2:])
L += ['', '## 4. ATS unit', '']
per_ats_cases = collections.Counter(); per_ats_sites = collections.defaultdict(set); per_ats_culprit = collections.Counter()
blocked_req = 0; n_sites = set()
cons = collections.Counter()
for c in cases:
    i = INP.get(f'{c["site"]}#{c["sig"]}')
    if not i: continue
    hs = {etld(host(b['url'])) for b in i.get('blocked_code') or []}
    for h in hs: per_ats_cases[h] += 1; per_ats_sites[h].add(c['site'])
    for b in i.get('blocked_code') or []:
        if b.get('suspect'): per_ats_culprit[etld(host(b['url']))] += 1
    if c['site'] not in n_sites:
        n_sites.add(c['site']); blocked_req += len({b['url'] for b in i.get('blocked_code') or []})
    for x in i.get('consumers') or []:
        if x.get('kind') == 'global_read': cons[x.get('target')] += 1
L += [f'- blocked ATS code requests (script/frame/stylesheet) on the broken sites: {blocked_req:,}; distinct ATS (eTLD+1): {len(per_ats_sites):,}', '',
      '| ATS (eTLD+1) | broken sites where blocked | breakage cases on those sites | named as suspect |', '|---|---|---|---|']
for h, n in per_ats_cases.most_common(20):
    L.append(f'| {h} | {len(per_ats_sites[h]):,} | {n:,} | {per_ats_culprit[h]:,} |')
L += ['', '| ATS global the site code read (consumer) | cases |', '|---|---|'] + [f'| {k} | {v:,} |' for k, v in cons.most_common(15)]

open(a.out, 'w').write('\n'.join(L) + '\n')
json.dump(cases, open(a.out.replace('.md', '_cases.json'), 'w'))
print('\n'.join(L[:80]))
