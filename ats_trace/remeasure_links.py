"""Re-label link breakage with commit-based navigation, from stored crawl records (no recrawl).
Old rule: navigated = URL changed AND new page reached 'load' within 5 s; plus 'slow' (nav_ms > 2 s and > 3x vanilla) counts as broken.
New rule: committed = old navigated OR the URL read 5 s after the click differs from the start URL (navigation started; load was slow)."""
import json, gzip, os, sys, argparse, collections
from multiprocessing import Pool
ap = argparse.ArgumentParser(); ap.add_argument('--runs', required=True); ap.add_argument('--out', required=True)
ap.add_argument('--modes', default='cdp,ext,block,shadow,fixed'); a = ap.parse_args()
MODES = a.modes.split(',')

def norm(u): return (u or '').split('#')[0].rstrip('/')

def one(site):
    r = {'site': site}
    for m in MODES:
        p = os.path.join(a.runs, m, site)
        if not os.path.exists(p): continue
        try: d = json.load(gzip.open(p))
        except Exception: continue
        l = (d.get('probe') or {}).get('link')
        if not l or not l.get('found'): r[m] = None; continue
        start = (d.get('nav') or {}).get('final_url') or d.get('url')
        r[m] = {'nav': bool(l.get('navigated')), 'ms': l.get('nav_ms'), 'to_diff': bool(l.get('to')) and norm(l['to']) != norm(start)}
    return r

def ok_old(l, ref=None):
    if not l: return None
    if not l['nav']: return False
    if ref and ref.get('ms') and l.get('ms') and l['ms'] > 2000 and l['ms'] > 3 * ref['ms']: return False
    return True

def ok_new(l, ref=None):
    if not l: return None
    return l['nav'] or l['to_diff']

if __name__ == '__main__':
    sites = sorted(f for f in os.listdir(os.path.join(a.runs, 'cdp')) if f.endswith('.json.gz'))
    with Pool(4) as pool: rows = pool.map(one, sites, chunksize=50)
    with open(a.out.replace('.md', '.jsonl'), 'w') as f:
        for r in rows: f.write(json.dumps(r) + '\n')
    C = collections.Counter()
    for r in rows:
        lv, lx, lb, ls = r.get('cdp'), r.get('ext'), r.get('block'), r.get('shadow')
        for name, ok in (('old', ok_old), ('new', ok_new)):
            if lv and lx and ok(lv) and ok(lx):
                C[name, 'vanilla_ok'] += 1
                if 'block' in r and lb is not None:
                    if ok(lb, lv) is False:
                        C[name, 'block_dead'] += 1
                        if 'shadow' in r and ls is not None:
                            C[name, 'block_dead_shadow_seen'] += 1
                            if ok(ls, lv) is False: C[name, 'block_dead_shadow_dead'] += 1
        if lb and not lb['nav']:
            C['block_raw_not_loaded'] += 1
            if lb['to_diff']: C['block_raw_committed_late'] += 1
        if lb and lb['nav'] and lv and ok_old(lb, lv) is False: C['block_slow_rule'] += 1
    def pct(n, d): return f'{n} / {d} ({100*n/d:.1f}%)' if d else f'{n} / 0'
    L = ['# Link labels: load-based (old) vs commit-based (new)', '', f'- sites with a cdp record: {len(rows)}', '',
         '| | old | new |', '|---|---|---|']
    L.append(f'| link works in both vanilla modes (cdp, ext) | {C["old","vanilla_ok"]} | {C["new","vanilla_ok"]} |')
    L.append(f'| of those, dead under block (link case) | {pct(C["old","block_dead"], C["old","vanilla_ok"])} | {pct(C["new","block_dead"], C["new","vanilla_ok"])} |')
    L.append(f'| of block-dead with a shadow record, still dead under shadow | {pct(C["old","block_dead_shadow_dead"], C["old","block_dead_shadow_seen"])} | {pct(C["new","block_dead_shadow_dead"], C["new","block_dead_shadow_seen"])} |')
    L += ['', f'- block visits where the link was not counted as navigated: {C["block_raw_not_loaded"]}; of those the URL had already changed (navigation committed, load slow): {pct(C["block_raw_committed_late"], C["block_raw_not_loaded"])}',
          f'- block visits that navigated but were counted broken by the slow rule (> 2 s and > 3x vanilla): {C["block_slow_rule"]}']
    open(a.out, 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))
