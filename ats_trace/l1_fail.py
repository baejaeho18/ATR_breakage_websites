"""Why the template stub fails on L1 cases (existence/API/callback dependency)."""
import json, gzip, re, collections, sys
sys.path.insert(0, 'ats_trace')
AN = '/home/user/atr_data/an_v4'; RUNS = '/home/user/atr_data/runs_v4'
G = set(re.findall(r"'([A-Za-z_$][\w$]*)'", open('ats_trace/lib/ats_globals.mjs').read()))
C = [c for c in json.load(open('reports/s1/dep_levels_cases.json')) if c['lv'] == 'L1']
CAT = {}
for l in open(f'{AN}/catalog.jsonl'):
    r = json.loads(l); CAT[(r['site'], r['signal'])] = r
EV = {e['site']: e for e in map(json.loads, open(f'{AN}/eval.jsonl'))}
def exc(site, mode):
    try: v = json.load(gzip.open(f'{RUNS}/{mode}/{site}.json.gz'))
    except Exception: return None
    return [(x.get('text') or '') + ' ' + json.dumps(x.get('stack') or '')[:300] for x in v.get('exceptions') or []]
rows = []
for c in C:
    r = CAT.get((c['site'], c['sig']), {})
    cul = r.get('culprit') or []
    ex_stub = exc(c['site'], 'stub') or []
    ex_block = exc(c['site'], 'block') or []
    cul_in_list = [g for g in cul if g in G]
    stub_err_cul = [e for e in ex_stub if any(re.search(r'\b' + re.escape(g) + r'\b', e) for g in cul)]
    stub_new = [e for e in ex_stub if e.split(' at ')[0] not in {b.split(' at ')[0] for b in ex_block}]
    rows.append(dict(site=c['site'], pat=c['pat'], weak=r.get('weak', c.get('weak')), cul=cul, cul_in_list=bool(cul_in_list) if cul else None,
                     res=c['res'], stub_err_cul=len(stub_err_cul), stub_exc=len(ex_stub), block_exc=len(ex_block), stub_new=stub_new[:3],
                     tm=bool(r.get('tm_blocked')), deps=[d[0] for d in r.get('deps') or []], errs=len(r.get('errors') or []),
                     detail=str((EV.get(c['site'], {}).get('label', {}).get(c['sig']) or {}).get('detail'))[:200]))
json.dump(rows, open('reports/s1/l1_fail_rows.json', 'w'))
N = len(rows); f = lambda k, n: f'{k:,} / {n:,} ({100*k/n:.1f}%)' if n else '–'
fail = [x for x in rows if not x['res']['stub']]
print('L1', N, 'stub fail', len(fail))
print('weak (no error, only global read/handler):', f(sum(1 for x in rows if x['weak']), N), '| among stub-fail', f(sum(1 for x in fail if x['weak']), len(fail)))
# buckets for stub fails
b = collections.Counter()
for x in fail:
    r = x['res']
    nofix = not (r['shadow'] or r['late'] or r['fixed'])
    if nofix: k = '1 no mode restores (label noise / hard)'
    elif x['stub_err_cul']: k = '2 stub: error still names the culprit (template shape wrong)'
    elif not x['cul']: k = '3 no culprit global recorded'
    elif x['cul_in_list'] is False: k = '4 culprit not in the stub name list'
    elif x['stub_exc'] > x['block_exc']: k = '5 stub adds new errors'
    else: k = '6 no error trace; real code (shadow/late) restores'
    b[k] += 1
for k, v in sorted(b.items()): print(k, f(v, len(fail)))
print('pattern among stub-fail', collections.Counter(x['pat'] for x in fail).most_common())
print('culprit among stub-fail', collections.Counter(g for x in fail for g in x['cul']).most_common(20))
print('stub-success weak share', f(sum(1 for x in rows if x['res']['stub'] and x['weak']), sum(1 for x in rows if x['res']['stub'])))
print('tag manager blocked among stub-fail', f(sum(x['tm'] for x in fail), len(fail)))
print('sample stub errors naming culprit:')
for x in [x for x in fail if x['stub_err_cul']][:0]: pass
