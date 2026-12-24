#!/usr/bin/env python3
"""Loader treatment test, step 1: the benign children of ATS loaders, from existing shadow visits.

Child = a request in the shadow visit that is not ATS itself, whose nearest external script in the
initiator stack is an ATS script (direct child), and that the block visit never made (lost).
Output: KIDS_MAP {site: [{url, type}]} (scripts and stylesheets: what can be loaded directly),
sites file for the crawl, and counts by type.
"""
import json, gzip, collections, os, sys
A = '/home/user/atr_data'
C = json.load(open('../reports/s1/dep_levels_cases.json'))
LC = {(l['site'], l['sig']): l for l in json.load(open('../reports/noise/labels_confirmed.json'))}
FJ = {j['site']: j for j in json.load(open('../reports/noise/full_judgments.json'))}
NW = {'page_blank', 'app_fails', 'app_data_fail', 'css_lost'}
real = [c for c in C if LC.get((c['site'], c['sig']), {}).get('status') == 'real']
t4 = {c['site'] for c in real if c['lv'] == 'X2' and c['pat'] == 'P6'}
nonwall = {s for s, j in FJ.items() if j['manual'] == 'real' and j['reason'] not in ('wall', 'adblock_notice', 'wall_t1', 'consent_wall_under_block')}
sites = sorted(t4 | nonwall)
def load(m, s):
    for r in ('runs_v4_rekey', 'runs_v4'):
        try: return json.load(gzip.open(f'{A}/{r}/{m}/{s}.json.gz'))
        except Exception: pass
bare = lambda u: u.split('?')[0].split('#')[0]
K = {}; stat = []; ty = collections.Counter(); tys = collections.Counter()
for s in sites:
    sh, bl = load('shadow', s), load('block', s)
    if not sh or not bl or not sh.get('net'): stat.append((s, None)); continue
    ats = {bare(b['url']) for b in sh.get('blocked') or [] if isinstance(b, dict)}
    inblock = {bare(r['url']) for r in bl.get('net') or [] if r.get('ev') == 'req'}
    page = {bare(r['url']) for r in sh['net'] if r.get('ev') == 'req' and r.get('type') == 'Document'}
    kids = []; seen = set()
    for r in sh['net']:
        if r.get('ev') != 'req' or not r['url'].startswith('http'): continue
        u = bare(r['url'])
        if u in ats or u in inblock or u in seen: continue
        ini = r.get('initiator') or {}
        fr = [f.get('url') for f in ini.get('stack') or []] if ini.get('type') == 'script' else [ini.get('url')] if ini.get('type') == 'parser' else []
        near = next((bare(f) for f in fr if f and f.startswith('http') and bare(f) not in page), None)
        if near and near in ats:
            seen.add(u); kids.append({'url': r['url'], 'type': r.get('type'), 'by': near})
    for k in kids: ty[k['type']] += 1
    for t in {k['type'] for k in kids}: tys[t] += 1
    inj = [{'url': k['url'], 'type': k['type']} for k in kids if k['type'] in ('Script', 'Stylesheet')][:40]
    if inj: K[s] = inj
    stat.append((s, len(kids), len(inj)))
json.dump(K, open(f'{A}/kids_map.json', 'w'))
with open(f'{A}/sites_kids.jsonl', 'w') as f:
    for s in sites: f.write(json.dumps({'site': s}) + '\n')
ok = [x for x in stat if x[1] is not None]
json.dump({'sites': sites, 't4': sorted(t4), 'nonwall': sorted(nonwall), 'stat': stat, 'types': ty, 'type_sites': tys}, open(f'{A}/kids_build.json', 'w'))
print(len(sites), 't4', len(t4), 'nonwall', len(nonwall), 'with records', len(ok), 'any child', sum(1 for x in ok if x[1]), 'injectable', len(K)); print(ty.most_common()); print(tys.most_common())
