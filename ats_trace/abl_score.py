"""Score the incremental-disclosure patch ablation (I0 generic kit, I1..I4) on the valid cases.

valid = vanilla passes the target check and the neutralized page (no patch) fails it.
success = the patched neutralized page passes it; also counted: new unlisted third-party hosts
(egress the patch caused), new JS exceptions, patch errors, body-text change, authoring time.
usage: abl_score.py screen | abl_score.py score
"""
import json, gzip, os, sys, collections, statistics as st
from urllib.parse import urlparse
D = '/home/user/atr_data/abl'
sel = json.load(open(f'{D}/sel.json'))

ADUI = {c['site'] for c in sel if c.get('target_class') == 'ats_ui'}
def load(run, s):
    if run in ('base', 'vanilla') and s in ADUI: run += '_adui'
    p = f'{D}/{run}/patch/{s}.json.gz'
    try: return json.load(gzip.open(p)) if os.path.exists(p) else None
    except Exception: return None

def judge(d):
    if not d or not d.get('patch'): return None
    P = d['patch']; res = []
    for e in P.get('expect', []):
        if 'click' in e:
            c = e['click'] or {}
            res.append(bool(c.get('found') and c.get('ran') and not c.get('threw') and (c.get('muts') or 0) > 2))
        if 'js' in e:
            j = e['js']; res.append(bool(isinstance(j, dict) and j.get('ok')))
    if P.get('link'): res.append(bool(P['link'].get('navigated')))
    return all(res) if res else None

def host(u):
    try: return urlparse(u).hostname or ''
    except Exception: return ''
def etld(h):
    p = h.split('.'); return '.'.join(p[-3:]) if len(p) > 2 and len(p[-2]) <= 3 and len(p[-1]) <= 2 else '.'.join(p[-2:])

if sys.argv[1] == 'screen':
    rows = []
    for c in sel:
        v, b = load('vanilla', c['site']), load('base', c['site'])
        rows.append((c['case_id'], c.get('target_class', c['kind']), judge(v), judge(b)))
    # ATS-UI targets: the check is "no visible dead residue"; vanilla shows the working ad UI, so
    # validity there = the neutralized page leaves a visible residue (base fails)
    valid = [r[0] for r in rows if (r[2] is True or r[1] == 'ats_ui') and r[3] is False]
    json.dump(valid, open(f'{D}/valid.json', 'w'))
    cnt = collections.Counter((r[1], r[2], r[3]) for r in rows)
    for k, n in sorted(cnt.items(), key=str): print(k, n)
    print('valid', len(valid), '/', len(rows)); sys.exit()

valid = json.load(open(f'{D}/valid.json')); V = [c for c in sel if c['case_id'] in valid]
meta = json.load(open(f'{D}/authoring.json')) if os.path.exists(f'{D}/authoring.json') else {}
LV = [('I0', 'p0'), ('I1', 'p1'), ('I2', 'p2'), ('I3', 'p3'), ('I4', 'p4'), ('R', 'pR'), ('N', 'pN')]
def pct(n, d): return f'{n} / {d} ({100 * n / d:.1f}%)' if d else '0 / 0'
out = {}
for lv, run in LV:
    pm = f'{D}/patches_{run}.json'
    if not os.path.exists(pm): continue
    PM = json.load(open(pm)); rs = []
    for c in V:
        s = c['site']; b = load('base', s); p = load(run, s)
        if s not in PM: rs.append(dict(case=c['case_id'], ok=False, skipped=True)); continue
        r = dict(case=c['case_id'], ok=judge(p) is True, ran=p is not None)
        if p and b:
            hb = {host(n['url']) for n in b['net'] if n['ev'] == 'req'}; hp = {host(n['url']) for n in p['net'] if n['ev'] == 'req'}
            listed = {host(x['url']) for x in p['blocked']}; se = etld(host('https://' + s))
            r['new_hosts'] = sorted(h for h in hp - hb if h and etld(h) != se and h not in listed)
            eb = {(x.get('text') or '')[:80] for x in b['exceptions']}
            r['new_exc'] = len([x for x in p['exceptions'] if (x.get('text') or '')[:80] not in eb])
            r['patch_err'] = (p['patch'].get('start_errors') or []) + [x.get('err') for x in p['patch'].get('applied', []) if x.get('ok') is False]
            r['ms'] = p.get('elapsed_ms')
        r['code_len'] = sum(len(x['code']) for x in PM[s])
        rs.append(r)
    out[lv] = rs
rowsets = out
L = ['# Patch input ablation (incremental disclosure)', '',
     f'Valid cases: {len(V)} (vanilla passes, neutralized fails). Patches written level by level; level k+1 input read only after all level-k patches were written.', '',
     '| input | fixed | new unlisted hosts | new JS exceptions | patch errors | input chars (median) | authoring min (total) | verify visit s (median) |', '|---|---|---|---|---|---|---|---|']
for lv, rs in rowsets.items():
    n = len(rs); ok = sum(r['ok'] for r in rs)
    nh = sum(bool(r.get('new_hosts')) for r in rs); ne = sum(bool(r.get('new_exc')) for r in rs); pe = sum(bool(r.get('patch_err')) for r in rs)
    m = meta.get(lv, {}); ms = [r['ms'] for r in rs if r.get('ms')]
    L.append(f'| {lv} | {pct(ok, n)} | {pct(nh, n)} | {pct(ne, n)} | {pct(pe, n)} | {m.get("input_chars_median", "-")} | {m.get("minutes", "-")} | {round(st.median(ms) / 1000, 1) if ms else "-"} |')
# cumulative: fixed at level <= k
L += ['', '| input | fixed at this level or any lower level |', '|---|---|']
acc = set()
for lv, rs in rowsets.items():
    acc |= {r['case'] for r in rs if r['ok']}; L.append(f'| ≤{lv} | {pct(len(acc), len(V))} |')
L += ['', '| case | kind | ' + ' | '.join(rowsets) + ' |', '|---|---|' + '---|' * len(rowsets)]
for c in V:
    cells = []
    for lv, rs in rowsets.items():
        r = next(x for x in rs if x['case'] == c['case_id'])
        cells.append(('✓' if r['ok'] else '✗') + (' +host' if r.get('new_hosts') else ''))
    L.append(f'| {c["case_id"]} | {c["kind"]} | ' + ' | '.join(cells) + ' |')
open(f'{D}/ablation.md', 'w').write('\n'.join(L) + '\n')
json.dump(rowsets, open(f'{D}/ablation_rows.json', 'w'))
print('\n'.join(L))
