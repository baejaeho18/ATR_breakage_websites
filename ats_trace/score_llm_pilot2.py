"""LLM patch pilot, full scoring: success, ATS containment, new breakage, re-patch signals, time."""
import json, gzip, os, argparse, collections
from urllib.parse import urlparse
ap = argparse.ArgumentParser(); ap.add_argument('--dir', required=True); ap.add_argument('--out', required=True); a = ap.parse_args()
D = a.dir
sel = json.load(open(f'{D}/llm_sel.json')); dec = json.load(open(f'{D}/llm_decisions.json'))
P2 = json.load(open(f'{D}/llm_patches2.json')); LINK = set(json.load(open(f'{D}/link_base.json')))
COS = set(json.load(open(f'{D}/clean_base.json')))

def load(run, site):
    p = f'{D}/{run}/patch/{site}.json.gz'
    return json.load(gzip.open(p)) if os.path.exists(p) else None

def runs(site):
    if site in LINK: return 'link_vanilla', 'link_base', 'link_patch'
    if site in COS: return 'llm_vanilla', 'llm_base_cos', 'llm_patch2'
    return 'llm_vanilla', 'llm_base', ('llm_patch2' if site in P2 else 'llm_patch')

def judge(d):
    if not d or not d.get('patch'): return None, {}
    P = d['patch']; res = []; info = {}
    for e in P.get('expect', []):
        if 'click' in e:
            c = e['click'] or {}; info['click'] = {k: c.get(k) for k in ('found', 'n_handlers', 'ran', 'threw', 'muts', 'new_errors')}
            res.append(bool(c.get('found') and c.get('ran') and not c.get('threw') and (c.get('muts') or 0) > 2))
        if 'js' in e:
            j = e['js']; info['js'] = j; res.append(bool(isinstance(j, dict) and j.get('ok')))
    if P.get('link'):
        info['link'] = P['link']; res.append(bool(P['link'].get('navigated')))
    return (all(res) if res else None), info

def host(u):
    try: return urlparse(u).hostname or ''
    except Exception: return ''

def etld(h):
    p = h.split('.'); return '.'.join(p[-3:]) if len(p) > 2 and len(p[-2]) <= 3 else '.'.join(p[-2:])

rows = []
for i in sel:
    s, cid = i['site'], i['case_id']; rv, rb, rp = runs(s)
    v, b, p = load(rv, s), load(rb, s), load(rp, s)
    ov, iv = judge(v); ob, ib = judge(b); op, ip = judge(p)
    r = dict(site=s, case=cid, pattern=i.get('pattern_hint'), kind=dec[cid].get('kind') or dec[cid].get('action'), round=dec[cid].get('round', 1),
             vanilla=ov, base=ob, patched=op, info_base=ib, info_patch=ip)
    if s in COS: r['vanilla'] = None  # cosmetic target: vanilla shows ads, not comparable
    r['valid'] = (r['vanilla'] is True or s in COS) and ob is False
    if p and b:
        sb = site_et = etld(host(s if '://' in s else 'https://' + s))
        hb = {host(n['url']) for n in b['net'] if n['ev'] == 'req'}; hp = {host(n['url']) for n in p['net'] if n['ev'] == 'req'}
        listed = {host(x['url']) for x in p['blocked']}
        new = sorted(h for h in hp - hb if h and etld(h) != sb and h not in listed)
        r['new_unlisted_hosts'] = new
        r['ats'] = {'base': dict(collections.Counter(x['action'] for x in b['blocked'])), 'patch': dict(collections.Counter(x['action'] for x in p['blocked']))}
        eb = {(x.get('text') or '')[:80] for x in b['exceptions']}; ep = [(x.get('text') or '')[:120] for x in p['exceptions'] if (x.get('text') or '')[:80] not in eb]
        r['new_exceptions'] = ep[:5]; r['n_exc'] = (len(b['exceptions']), len(p['exceptions']))
        r['patch_errors'] = (p['patch'].get('start_errors') or []) + [x.get('err') for x in p['patch'].get('applied', []) if x.get('ok') is False]
        r['ms'] = (v or {}).get('elapsed_ms'), b.get('elapsed_ms'), p.get('elapsed_ms')
        if 'js' in ib and isinstance(ib['js'], dict) and 'textlen' in ib['js'] and isinstance(ip.get('js'), dict):
            r['textlen'] = (ib['js'].get('textlen'), ip['js'].get('textlen'))
    rows.append(r)

def pct(n, d): return f'{n} / {d} ({100*n/d:.1f}%)' if d else f'{n} / 0'
N = len(rows); V = [r for r in rows if r['valid']]
L = ['# LLM patch pilot (patches written by hand in this session; no API)', '',
     '| step | count |', '|---|---|', f'| cases | {N} |',
     f'| valid (vanilla works or cosmetic target, and neutralized fails) | {pct(len(V), N)} |',
     f'| patched and fixed (valid) | {pct(sum(r["patched"] is True for r in V), len(V))} |',
     f'| patched and fixed (all, any baseline) | {pct(sum(r["patched"] is True for r in rows), N)} |',
     f'| patch threw an error | {pct(sum(bool(r.get("patch_errors")) for r in rows), N)} |',
     f'| patch added new unlisted third-party hosts | {pct(sum(bool(r.get("new_unlisted_hosts")) for r in rows), N)} |',
     f'| patch added new JS exceptions | {pct(sum(bool(r.get("new_exceptions")) for r in rows), N)} |', '',
     '| kind | valid | fixed |', '|---|---|---|']
for k, g in sorted(collections.defaultdict(list, {k: [r for r in V if r['kind'] == k] for k in {r['kind'] for r in rows}}).items()):
    L.append(f'| {k} | {len(g)} | {pct(sum(r["patched"] is True for r in g), len(g))} |')
L += ['', '| site | kind | round | vanilla | neutralized | patched | new hosts | new exc | ms (v/b/p) |', '|---|---|---|---|---|---|---|---|---|']
for r in rows:
    L.append(f'| {r["site"]} | {r["kind"]} | {r["round"]} | {r["vanilla"]} | {r["base"]} | {r["patched"]} | {",".join(r.get("new_unlisted_hosts") or [])[:60]} | {len(r.get("new_exceptions") or [])} | {r.get("ms")} |')
open(a.out, 'w').write('\n'.join(L) + '\n')
with open(a.out.replace('.md', '_rows.jsonl'), 'w') as f:
    for r in rows: f.write(json.dumps(r, default=str) + '\n')
print('\n'.join(L))
