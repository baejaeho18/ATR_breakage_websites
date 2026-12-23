"""Element-level look at all L1 cases where stub fails, real code restores, and no error trace (bucket 6)."""
import json, gzip, re, collections
R = '/home/user/atr_data/runs_v4'; AN = '/home/user/atr_data/an_v4'
rows = json.load(open('reports/s1/l1_fail_rows.json'))
b6 = [x for x in rows if not x['res']['stub'] and (x['res']['shadow'] or x['res']['late'] or x['res']['fixed'])
      and not x['stub_err_cul'] and x['cul'] and x['cul_in_list'] and x['stub_exc'] <= x['block_exc']]
EV = {e['site']: e for e in map(json.loads, open(f'{AN}/eval.jsonl'))}
def load(site, m):
    try: return json.load(gzip.open(f'{R}/{m}/{site}.json.gz'))
    except Exception: return None
def blocked_hosts(v):
    return {u['url'].split('/')[2] for u in (v.get('blocked') or []) if isinstance(u, dict) and '//' in u.get('url', '')}
out = []
for x in b6:
    s = x['site']; lab = EV[s]['label'].get('F_func', {}); keys = lab.get('detail') or []
    V = {m: load(s, m) for m in ['cdp', 'block', 'stub', 'shadow']}
    if not all(V.values()): continue
    bh = blocked_hosts(V['block'])
    P = {m: {r['key']: r for r in (V[m].get('probe') or {}).get('results') or []} for m in V}
    for k in keys:
        r = {m: P[m].get(k) for m in V}
        c, st, sh = r['cdp'], r['stub'], r['shadow']
        who = (c or {}).get('who') or ''
        whoh = who.split('/')[2] if '//' in who else ''
        txt = k.split('|')[-1].strip().lower()
        if not c: kind = 'z vanilla probe missing'
        elif re.search(r'cookie|consent|privacy|preferen|do not sell|datenschutz|cookies', txt + k.lower()): kind = 'a consent/CMP control (the function is the ATS UI)'
        elif whoh and whoh in bh: kind = 'b handler owned by a blocked ATS script'
        elif not st or not st.get('found'): kind = 'c element absent under stub'
        elif (st.get('n_handlers') or 0) == 0 and (c.get('n_handlers') or 0) > 0: kind = 'd handler not attached under stub'
        elif st.get('threw'): kind = 'e handler threw under stub'
        elif (c.get('muts') or 0) == 0 and (c.get('requests') or 0) > 0: kind = 'f vanilla effect = requests only (no DOM change)'
        else: kind = 'g ran, no error, less effect under stub'
        out.append(dict(site=s, key=k, kind=kind, who=who[:120],
                        eff={m: None if not r[m] else [r[m].get('found'), r[m].get('n_handlers'), r[m].get('ran'), r[m].get('threw'), r[m].get('muts'), r[m].get('requests')] for m in r}))
json.dump(out, open('reports/s1/l1_b6_elements.json', 'w'), indent=0)
sites = {o['site'] for o in out}
print('bucket6 cases', len(b6), 'elements', len(out), 'sites', len(sites))
cnt = collections.Counter(o['kind'] for o in out)
site_kind = collections.Counter()
for s in sites:
    ks = sorted({o['kind'] for o in out if o['site'] == s}); site_kind[ks[0]] += 1
for k in sorted(cnt): print(f'{k}: elements {cnt[k]} ({100*cnt[k]/len(out):.1f}%), cases(first kind) {site_kind[k]}')
for k in sorted(cnt):
    print('\n##', k)
    for o in [o for o in out if o['kind'] == k][:6]: print(' ', o['site'], '|', o['key'][:70], '|', o['who'][:70], '|', o['eff'])
