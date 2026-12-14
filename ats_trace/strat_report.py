#!/usr/bin/env python3
"""Summarise strategies.mjs output.

Reference content = elements present in BOTH vanilla visits (removes rotating ads/banners).
A strategy breaks a site if it loses >= 2% of the reference area. New errors = messages
seen in neither vanilla visit.

  python3 strat_report.py --runs runs_sample/strategies --groups strat_groups.json [--out strategies.md]
"""
import argparse
import glob
import json
import statistics as st

ap = argparse.ArgumentParser()
ap.add_argument('--runs', required=True)
ap.add_argument('--groups', required=True)
ap.add_argument('--out')
ap.add_argument('--thr', type=float, default=0.02)
ap.add_argument('--extra', help='dir of --only reruns; their runs are added with suffix _v2')
a = ap.parse_args()

groups = json.load(open(a.groups))
gof = {s: g for g, ss in groups.items() for s in ss}
STRATS = ['vanilla2', 'block', 'stub_named', 'stub_named_v2', 'stub_universal', 'stub_learned', 'noop', 'noop_stub', 'sink_guard', 'hold_1s', 'hold_3s']

rows = []
for f in sorted(glob.glob(f'{a.runs}/*.json')):
    d = json.load(open(f))
    R = d.get('runs', {})
    if a.extra:
        import os
        xf = os.path.join(a.extra, os.path.basename(f))
        if os.path.exists(xf):
            for k, v in json.load(open(xf)).get('runs', {}).items():
                R[f'{k}_v2'] = v
    v1, v2 = R.get('vanilla'), R.get('vanilla2')
    if not v1 or not v2 or v1.get('timeout') or v2.get('timeout') or v1.get('status') != 200 or not v1.get('elements') or d.get('v') != 2:
        continue
    if R.get('stub_learned', {}).get('same_as'):
        R['stub_learned'] = R['stub_universal']
    a1 = {}
    for e in v1['elements']:
        if e.get('ats'):
            continue
        a1[e['k']] = a1.get(e['k'], 0) + e['a']
    k2 = {e['k'] for e in v2['elements']}
    ref = {k: x for k, x in a1.items() if k in k2}
    tot = sum(ref.values()) or 1
    raw_tot = sum(a1.values()) or 1
    base_err = set(v1['errors']) | set(v2['errors'])
    row = {'site': d['site'], 'group': gof.get(d['site'], '?'), 'learned': d.get('learned') or [],
           'noise_raw': sum(x for k, x in a1.items() if k not in k2) / raw_tot}
    for s in STRATS:
        r = R.get(s)
        if not r or r.get('timeout'):
            continue
        have = {e['k'] for e in r['elements']}
        p1, p = v1.get('perf') or {}, r.get('perf') or {}
        row[s] = {
            'lost': sum(x for k, x in ref.items() if k not in have) / tot,
            'new_err': len(set(r['errors']) - base_err),
            'd_fcp': (p['fcp'] - p1['fcp']) if p.get('fcp') and p1.get('fcp') else None,
            'd_lcp': (p['lcp'] - p1['lcp']) if p.get('lcp') and p1.get('lcp') else None,
            'd_load': (p['load'] - p1['load']) if p.get('load') and p1.get('load') else None,
            'ats_req': r.get('ats_req', 0), 'sinks': r.get('tracking_sinks_sent', 0), 'ck3p': r.get('cookies_3p', 0),
        }
    row['vanilla'] = {'ats_req': v1.get('ats_req', 0), 'sinks': v1.get('tracking_sinks_sent', 0), 'ck3p': v1.get('cookies_3p', 0)}
    rows.append(row)


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(st.median(xs)) if xs else None


out = []
P = out.append
P(f'# Patch strategy comparison\n\nsites with two usable vanilla visits: {len(rows)} '
  f"(broken-under-block group {sum(r['group'] == 'broken' for r in rows)}, control {sum(r['group'] == 'control' for r in rows)})\n")
P(f"- visit-to-visit noise (area in vanilla but not vanilla2): median {st.median([r['noise_raw'] for r in rows]):.3f}, "
  f"sites ≥2%: {sum(r['noise_raw'] >= a.thr for r in rows)}/{len(rows)}\n")
for grp in ('broken', 'control'):
    G = [r for r in rows if r['group'] == grp]
    if not G:
        continue
    P(f'\n## group: {grp} ({len(G)} sites)\n')
    P('| strategy | sites losing ≥2% stable area | mean lost | sites w/ new JS errors | median ΔFCP ms | median ΔLCP ms | median Δload ms | median ATS req sent | median tracking sinks sent | median 3p cookies |')
    P('|---|---|---|---|---|---|---|---|---|---|')
    P(f"| vanilla | – | – | – | 0 | 0 | 0 | {med([r['vanilla']['ats_req'] for r in G])} | {med([r['vanilla']['sinks'] for r in G])} | {med([r['vanilla']['ck3p'] for r in G])} |")
    for s in STRATS:
        H = [r[s] for r in G if s in r]
        if not H:
            continue
        P(f"| {s} | {sum(h['lost'] >= a.thr for h in H)}/{len(H)} | {st.mean(h['lost'] for h in H):.3f} | {sum(h['new_err'] > 0 for h in H)} | "
          f"{med([h['d_fcp'] for h in H])} | {med([h['d_lcp'] for h in H])} | {med([h['d_load'] for h in H])} | {med([h['ats_req'] for h in H])} | {med([h['sinks'] for h in H])} | {med([h['ck3p'] for h in H])} |")

# repair accounting on sites broken under block in THIS run
B = [r for r in rows if 'block' in r and r['block']['lost'] >= a.thr]
P(f'\n## Repair of sites broken under block in this run ({len(B)} sites)\n')
P('| strategy | repaired (<2% lost) | still broken |')
P('|---|---|---|')
for s in ('stub_named', 'stub_named_v2', 'stub_universal', 'stub_learned', 'noop', 'noop_stub', 'sink_guard', 'hold_1s', 'hold_3s'):
    H = [r for r in B if s in r]
    P(f"| {s} | {sum(r[s]['lost'] < a.thr for r in H)}/{len(H)} | {', '.join(r['site'] for r in H if r[s]['lost'] >= a.thr)[:300]} |")
E = [r for r in rows if 'block' in r and r['block']['new_err'] > 0]
P(f'\nSites with new JS errors under block: {len(E)}; errors gone with stub_named {sum(r["stub_named"]["new_err"] == 0 for r in E if "stub_named" in r)}, stub_named_v2 {sum(r["stub_named_v2"]["new_err"] == 0 for r in E if "stub_named_v2" in r)}, '
  f'stub_universal {sum(r["stub_universal"]["new_err"] == 0 for r in E if "stub_universal" in r)}, stub_learned {sum(r["stub_learned"]["new_err"] == 0 for r in E if "stub_learned" in r)}, '
  f'noop {sum(r["noop"]["new_err"] == 0 for r in E if "noop" in r)}, noop_stub {sum(r["noop_stub"]["new_err"] == 0 for r in E if "noop_stub" in r)}, '
  f'sink_guard {sum(r["sink_guard"]["new_err"] == 0 for r in E if "sink_guard" in r)}')
learned = [n for r in rows for n in r['learned']]
P(f'\nNames learned from block errors: {len(learned)} on {sum(bool(r["learned"]) for r in rows)} sites: {", ".join(sorted(set(learned)))[:600]}\n')

text = '\n'.join(out)
print(text)
if a.out:
    open(a.out, 'w').write(text + '\n')
    json.dump(rows, open(a.out.replace('.md', '.json'), 'w'))
