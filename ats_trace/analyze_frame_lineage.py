"""Shadow with vs without frame-lineage containment: leakage from ATS iframes and element restoration."""
import json, gzip, os, collections, argparse
ap = argparse.ArgumentParser(); ap.add_argument('--dir', required=True); ap.add_argument('--out', required=True); a = ap.parse_args()
D = a.dir; cases = json.load(open(f'{D}/cases.json'))
def works(r): return bool(r and r.get('found') and (r.get('ran') or (r.get('muts') or 0) > 0 or (r.get('requests') or 0) > 0))
def load(run, s):
    p = f'{D}/{run}/shadow/{s}.json.gz'
    try: return json.load(gzip.open(p)) if os.path.exists(p) else None
    except Exception: return None
def leak(d):
    burls = {b['url'] for b in d['blocked']}; reqs = [n for n in d['net'] if n['ev'] == 'req']
    fr = {n.get('frame') for n in reqs if n.get('type') == 'Document' and n['url'][:500] in burls}
    return [n for n in reqs if n.get('frame') in fr and n['url'][:500] not in burls and n.get('type') != 'Document']
C = collections.Counter(); hows = collections.defaultdict(collections.Counter)
for s, ks in cases.items():
    nl, fl = load('runs_nl', s), load('runs_fl', s)
    if not nl or not fl or nl.get('error') or fl.get('error'): C['missing'] += 1; continue
    C['sites'] += 1
    for name, d in (('nl', nl), ('fl', fl)):
        lk = leak(d); C[name + '_leak_req'] += len(lk); C[name + '_leak_site'] += bool(lk)
        C[name + '_ats_frame'] += sum(1 for b in d['blocked'] if b.get('category') == 'ats_frame')
        C[name + '_exc'] += len(d.get('exceptions') or [])
        P = {r['key']: r for r in ((d.get('probe') or {}).get('results') or []) if r.get('key')}
        for k, h in ks.items():
            ok = works(P.get(k)); C[name + '_el_ok'] += ok; hows[(name, h)]['ok'] += ok; hows[(name, h)]['n'] += 1
            if name == 'nl': C['el_n'] += 1
        C[name + '_load_ms'] += (d.get('nav') or {}).get('load_ms') or 0
def pct(n, d): return f'{n} / {d} ({100*n/d:.1f}%)' if d else f'{n} / 0'
S = C['sites']; E = C['el_n']
L = ['# Shadow: frame-lineage containment on vs off (same time, same 100 pilot sites)', '', f'- sites with both runs: {S}', '',
     '| | lineage off | lineage on |', '|---|---|---|',
     f'| sites with requests leaving from ATS iframes (unclassified) | {pct(C["nl_leak_site"], S)} | {pct(C["fl_leak_site"], S)} |',
     f'| such requests | {C["nl_leak_req"]} | {C["fl_leak_req"]} |',
     f'| requests caught by lineage | {C["nl_ats_frame"]} | {C["fl_ats_frame"]} |',
     f'| pilot elements that work | {pct(C["nl_el_ok"], E)} | {pct(C["fl_el_ok"], E)} |',
     f'| JS exceptions (all sites) | {C["nl_exc"]} | {C["fl_exc"]} |',
     f'| mean load ms | {C["nl_load_ms"]//max(S,1)} | {C["fl_load_ms"]//max(S,1)} |', '',
     '| how | lineage off | lineage on |', '|---|---|---|']
for h in ('element_missing', 'no_handler', 'handler_no_effect'):
    L.append(f'| {h} | {pct(hows[("nl",h)]["ok"], hows[("nl",h)]["n"])} | {pct(hows[("fl",h)]["ok"], hows[("fl",h)]["n"])} |')
open(a.out, 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))
