#!/usr/bin/env python3
"""How reusable are patches across sites, and how much time does a patch have?

A "patch need" is one (site, consumer script, ATS global) dependency edge where the
consumer is not ATS code (probing scripts excluded). A patch for it is keyed by the
consumer script, so it can be reused on another site that loads the same consumer.

  python3 reuse.py --an /home/user/atr_data/an_full_snap [--out reuse.json]
"""
import argparse
import csv
import json
import random
import re
from collections import defaultdict
from urllib.parse import urlsplit

ap = argparse.ArgumentParser()
ap.add_argument('--an', required=True)
ap.add_argument('--out')
a = ap.parse_args()

csv.field_size_limit(1 << 30)
SITE_SPECIFIC = {'inline_1p', 'anonymous_eval'}


def keys(row):
    """Return (exact key, loose key) for the consumer script."""
    u = row['consumer']
    if row['consumer_kind'] in SITE_SPECIFIC or not u.startswith('http'):
        k = f"{row['site']}|{row['consumer_kind']}"
        return k, k
    s = urlsplit(u)
    exact = f'{s.netloc}{s.path}'
    base = re.sub(r'[.-][0-9a-f]{6,}(?=\.)|\d+\.\d+(\.\d+)*', '*', s.path.rsplit('/', 1)[-1])
    return exact, f'{s.netloc}/{base}'


needs = {}  # (site, exact, global) -> (loose, kind, first t, party)
for r in csv.DictReader(open(f'{a.an}/dependency_edges.csv')):
    if r['consumer_kind'] in ('ats', 'tag_manager') or r['probe'] == '1' or r['top'] != 'true':
        continue
    ex, lo = keys(r)
    k = (r['site'], ex, r['global'])
    t = float(r['t']) if r['t'] else None
    if k not in needs or (t is not None and (needs[k][2] is None or t < needs[k][2])):
        needs[k] = (lo, r['consumer_kind'], t)

sites = sorted({k[0] for k in needs})
out = {'n_needs': len(needs), 'n_sites': len(sites)}

# 1. cross-site recurrence of the consumer script
for label, idx in (('exact', 1), ('loose', None)):
    sites_per = defaultdict(set)
    for (s, ex, g), (lo, kind, t) in needs.items():
        sites_per[ex if idx else lo].add(s)
    rec = {}
    for th in (2, 5, 10, 50):
        rec[f'>={th}_sites'] = round(sum(1 for (s, ex, g), v in needs.items() if len(sites_per[ex if idx else v[0]]) >= th) / len(needs), 3)
    out[f'recurrence_{label}'] = rec
    if label == 'loose':
        out['top_consumers'] = sorted(((k, len(v)) for k, v in sites_per.items() if '|' not in k), key=lambda x: -x[1])[:20]

# by consumer kind
kind_n = defaultdict(int)
for v in needs.values():
    kind_n[v[1]] += 1
out['needs_by_kind'] = dict(kind_n)

# 2. cache simulation: visit sites in random order; a need is a hit if (loose consumer, global)
# was already patched on an earlier site. Site fully covered if all its needs hit.
by_site = defaultdict(list)
for (s, ex, g), (lo, kind, t) in needs.items():
    by_site[s].append((lo, g))
curves = []
for seed in range(5):
    order = sites[:]
    random.Random(seed).shuffle(order)
    seen = set()
    hits = tot = full = 0
    pts = {}
    for i, s in enumerate(order, 1):
        ks = by_site[s]
        h = sum(1 for k in ks if k in seen)
        hits += h
        tot += len(ks)
        full += h == len(ks)
        seen.update(ks)
        if i in (100, 250, 500, 1000, len(order)):
            pts[i] = {'need_hit': round(hits / tot, 3), 'site_full_hit': round(full / i, 3)}
    curves.append(pts)
out['cache_curve_seed0'] = curves[0]
last = len(sites)
out['cache_final_mean'] = {k: round(sum(c[last][k] for c in curves) / len(curves), 3) for k in ('need_hit', 'site_full_hit')}
# steady-state: hit rate among the last 20% of sites
def steady(seed):
    order = sites[:]
    random.Random(seed).shuffle(order)
    cut = int(len(order) * 0.8)
    seen = {k for s in order[:cut] for k in by_site[s]}
    ks = [k for s in order[cut:] for k in by_site[s]]
    full = sum(all(k in seen for k in by_site[s]) for s in order[cut:])
    return sum(k in seen for k in ks) / len(ks), full / (len(order) - cut)
st = [steady(i) for i in range(5)]
out['steady_state_last20pct'] = {'need_hit': round(sum(x[0] for x in st) / 5, 3), 'site_full_hit': round(sum(x[1] for x in st) / 5, 3)}

# 3. time budget: when does each need first get exercised (ms from navigation)?
ts = sorted(v[2] for v in needs.values() if v[2] is not None)
def frac_after(x):
    return round(sum(1 for t in ts if t >= x) / len(ts), 3)
out['need_first_use_after'] = {f'{x}ms': frac_after(x) for x in (500, 1000, 2000, 3000, 5000, 10000)}
site_first = defaultdict(lambda: float('inf'))
for (s, ex, g), v in needs.items():
    if v[2] is not None:
        site_first[s] = min(site_first[s], v[2])
sf = list(site_first.values())
out['site_earliest_need_after'] = {f'{x}ms': round(sum(1 for t in sf if t >= x) / len(sf), 3) for x in (500, 1000, 2000, 3000, 5000)}

print(json.dumps(out, indent=1))
if a.out:
    json.dump(out, open(a.out, 'w'), indent=1)

# 4. reuse keyed by the ATS interface (global) instead of the consumer script
g_sites = defaultdict(set)
for (s, ex, g) in needs:
    g_sites[g].add(s)
rank = [g for g, _ in sorted(g_sites.items(), key=lambda x: -len(x[1]))]
iface = {}
for K in (5, 10, 20, 40):
    top = set(rank[:K])
    iface[f'top{K}'] = {
        'need_cov': round(sum(1 for (s, ex, g) in needs if g in top) / len(needs), 3),
        'site_full_cov': round(sum(1 for s in sites if all(g in top for (_, g) in by_site[s])) / len(sites), 3),
    }
iface['n_globals'] = len(rank)
iface['top_globals'] = rank[:20]
out['interface_keyed'] = iface
print(json.dumps(iface, indent=1))
if a.out:
    json.dump(out, open(a.out, 'w'), indent=1)
