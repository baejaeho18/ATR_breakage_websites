"""Offline facade (snapshot from an earlier vanilla visit) vs same-visit facade."""
import json, gzip, os, collections, argparse
ap = argparse.ArgumentParser(); ap.add_argument('--dir', required=True); ap.add_argument('--out', required=True); a = ap.parse_args()
D = a.dir
cases = json.load(open(f'{D}/cases.json')); snaps = json.load(open(f'{D}/snaps.json'))
old = {(r['site'], r['key']): r for r in map(json.loads, open(f'{D}/facade_pilot_rows.jsonl'))}
C = collections.Counter(); H = collections.defaultdict(collections.Counter); rows = []
for s, ks in cases.items():
    p = f'{D}/runs2/swap/{s}.json.gz'
    d = json.load(gzip.open(p)) if os.path.exists(p) else None
    if not d or d.get('error') or not d.get('swap'): C['no_run'] += len(ks); continue
    sw = d['swap']; fac = sw.get('facade') or {}; info = ((d.get('domlog') or {}).get('facade_info')) or {}
    for k, how in ks.items():
        if (s, k) not in old: continue
        o = fac.get(k) if isinstance(fac, dict) else None
        r = {'site': s, 'key': k, 'how': how, 'outcome': o, 'had_snap': k in snaps.get(s, {}), 'old': old[(s, k)]['facade']}
        vis = bool(o) and (o == 'present' or (o.startswith(('snapshot', 'offline')) and not o.endswith('_invisible')))
        r['looks_intact'] = vis
        fi = info.get(k)
        if fi and fi.get('vanilla') and o and o.startswith('offline') and not o.endswith('_invisible'):
            x, y, w, h = fi['rect']; x0, y0, w0, h0 = fi['vanilla']
            r['same_place'] = abs(x - x0) <= 40 and abs(y - y0) <= 80 and (w0 == 0 or 0.7 <= w / max(w0, 1) <= 1.3) and (h0 == 0 or 0.7 <= h / max(h0, 1) <= 1.3)
        sk = sw.get('swap') or {}; r['real_after_patch'] = bool((sk.get(k) or {}).get('real')) if isinstance(sk, dict) else None
        rows.append(r); C['n'] += 1
        H['outcome'][o] += 1; H['how'][(how, vis)] += 1
def pct(n, d): return f'{n} / {d} ({100*n/d:.1f}%)' if d else f'{n} / 0'
N = len(rows)
old_int = sum(1 for r in rows if old[(r['site'], r['key'])]['facade'] == 'present' or (old[(r['site'], r['key'])]['facade'] or '').startswith('snapshot') and not (old[(r['site'], r['key'])]['facade'] or '').endswith('_invisible'))
L = ['# Offline facade (vanilla snapshot from an earlier visit) vs same-visit facade', '',
     f'- cases with a run: {N}; vanilla snapshot available (element visible in the earlier vanilla visit): {pct(sum(r["had_snap"] for r in rows), N)}', '',
     '| outcome at load + 1 s | cases |', '|---|---|']
for o, n in H['outcome'].most_common(): L.append(f'| {o} | {pct(n, N)} |')
off = [r for r in rows if (r['outcome'] or '').startswith('offline')]
offv = [r for r in off if not r['outcome'].endswith('_invisible')]
L += ['', f'- offline facade inserted: {pct(len(off), N)}; visible: {pct(len(offv), N)}; at the vanilla position (±40 px x, ±80 px y, size ±30%): {pct(sum(1 for r in offv if r.get("same_place")), len(offv))}',
      f'- looks intact at load + 1 s: same-visit only (first pilot) {pct(old_int, N)} → with offline snapshots {pct(sum(r["looks_intact"] for r in rows), N)}', '',
      '| how it failed | cases | looks intact (offline) | looks intact (same-visit, first pilot) |', '|---|---|---|---|']
for h in ('element_missing', 'no_handler', 'handler_no_effect'):
    g = [r for r in rows if r['how'] == h]
    go = sum(1 for r in g if old[(r['site'], r['key'])]['facade'] == 'present' or ((old[(r['site'], r['key'])]['facade'] or '').startswith('snapshot') and not (old[(r['site'], r['key'])]['facade'] or '').endswith('_invisible')))
    L.append(f'| {h} | {len(g)} | {pct(sum(r["looks_intact"] for r in g), len(g))} | {pct(go, len(g))} |')
open(a.out, 'w').write('\n'.join(L) + '\n')
with open(a.out.replace('.md', '_rows.jsonl'), 'w') as f:
    for r in rows: f.write(json.dumps(r) + '\n')
print('\n'.join(L))
