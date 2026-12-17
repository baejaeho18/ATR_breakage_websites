#!/usr/bin/env python3
"""Which breakage kinds does each current-visit tactic fail to restore?

Reads eval.jsonl (eval_shadow.py output). For every labelled signal on a broken site and every
tactic X in stub / late / shadow (and fixed for reference), counts restored / not restored /
not measurable, and lists example sites that no tactic restores.
"""
import argparse, collections, json

ap = argparse.ArgumentParser()
ap.add_argument('--eval', required=True)
ap.add_argument('--out', required=True)
a = ap.parse_args()

T = ['fixed', 'stub', 'late', 'shadow']
KINDS = ['N_nav', 'V_blank', 'G_gate', 'V_layout', 'V_pixels', 'C_content', 'M_images', 'M_embeds', 'M_media', 'V_fonts', 'L_placeholder', 'P_perf', 'F_func']
C = {k: {x: collections.Counter() for x in T + ['ladder']} for k in KINDS}
none_fix = collections.defaultdict(list)
for l in open(a.eval):
    r = json.loads(l)
    for k in r['label']:
        if k not in C:
            continue
        got = {x: (r['restored'].get(x) or {}).get(k) for x in T}
        for x in T:
            C[k][x]['yes' if got[x] else 'na' if got[x] is None else 'no'] += 1
        lad = got['stub'] or got['late'] or got['shadow']
        C[k]['ladder']['yes' if lad else 'no'] += 1
        if not lad:
            none_fix[k].append(r['site'])

pc = lambda n, d: f'{n} / {d} ({100 * n / d:.1f}%)' if d else '–'
L = ['| kind | label sites | fixed | stub | late | shadow swap | stub→late→shadow |', '|---|---|---|---|---|---|---|']
for k in KINDS:
    n = sum(C[k]['ladder'].values())
    if not n:
        continue
    cell = lambda x: pc(C[k][x]['yes'], C[k][x]['yes'] + C[k][x]['no'])
    L.append(f'| {k} | {n} | ' + ' | '.join(cell(x) for x in T) + f' | {pc(C[k]["ladder"]["yes"], n)} |')
L.append('\nNot restored by any in-visit tactic (examples):')
for k in KINDS:
    if none_fix[k]:
        L.append(f'- {k} ({len(none_fix[k])}): ' + ', '.join(none_fix[k][:8]))
open(a.out, 'w').write('\n'.join(L) + '\n')
print('\n'.join(L))
