"""Score the LLM patch pilot: vanilla vs neutralized (no patch) vs neutralized + patch."""
import json, gzip, os, sys, argparse
ap = argparse.ArgumentParser()
ap.add_argument('--dir', required=True); ap.add_argument('--out', required=True)
a = ap.parse_args()
D = a.dir
sel = json.load(open(f'{D}/llm_sel.json')); dec = json.load(open(f'{D}/llm_decisions.json'))

def load(run, site):
    p = f'{D}/{run}/patch/{site}.json.gz'
    return json.load(gzip.open(p)) if os.path.exists(p) else None

def ok(d):
    """True / False / None (no measurement)."""
    if not d or d.get('error') or not d.get('patch'): return None
    ex = [e for e in d['patch'].get('expect', []) if e]
    if not ex: return None
    res = []
    for e in ex:
        if 'click' in e:
            c = e['click'] or {}
            res.append(bool(c.get('found') and c.get('ran') and not c.get('threw')))
        if 'link' in e or 'link' in d['patch']:
            l = e.get('link') or d['patch'].get('link') or {}
            res.append(bool(l.get('navigated')))
        if 'js' in e:
            j = e['js']; res.append(bool(isinstance(j, dict) and j.get('ok')))
        if 'element_present' in e: res.append(e['element_present'] is True)
    return all(res) if res else None

rows = []
for i in sel:
    s, cid = i['site'], i['case_id']
    v, b, p = load('llm_vanilla', s), load('llm_base', s), load('llm_patch', s)
    r = dict(site=s, case=cid, pattern=i.get('pattern_hint'), decision=dec[cid]['decision'], action=dec[cid].get('action'),
             why=dec[cid]['why'], vanilla=ok(v), base=ok(b), patched=ok(p) if dec[cid]['decision'] == 'patch' else None,
             patch_err=(p or {}).get('patch', {}).get('start_errors') if p else None,
             applied=[x.get('ok') for x in (p or {}).get('patch', {}).get('applied', [])] if p else None)
    r['valid'] = r['vanilla'] is True and r['base'] is False
    rows.append(r)

def pct(n, d): return f'{n} / {d} ({100*n/d:.1f}%)' if d else f'{n} / 0'
N = len(rows); valid = [r for r in rows if r['valid']]
L = ['# LLM patch pilot (patches written by hand in this session; no API)', '',
     '| step | count |', '|---|---|',
     f'| selected cases | {N} |',
     f'| target works in vanilla | {pct(sum(r["vanilla"] is True for r in rows), N)} |',
     f'| target fails on neutralized page (no patch) | {pct(sum(r["base"] is False for r in rows), N)} |',
     f'| valid (vanilla works and neutralized fails) | {pct(len(valid), N)} |',
     f'| patch written (all selected) | {pct(sum(r["decision"]=="patch" for r in rows), N)} |',
     f'| patch written (valid only) | {pct(sum(r["decision"]=="patch" for r in valid), len(valid))} |',
     f'| patch fixes target (valid, patched) | {pct(sum(r["patched"] is True for r in valid if r["decision"]=="patch"), sum(r["decision"]=="patch" for r in valid))} |',
     f'| patch fixes target (all patched, any baseline) | {pct(sum(r["patched"] is True for r in rows), sum(r["decision"]=="patch" for r in rows))} |',
     '', '| site | case | decision | action | vanilla | neutralized | patched | why |', '|---|---|---|---|---|---|---|---|']
for r in rows:
    L.append(f'| {r["site"]} | {r["case"].split("#")[-1]} | {r["decision"]} | {r["action"] or ""} | {r["vanilla"]} | {r["base"]} | {r["patched"]} | {r["why"]} |')
open(a.out, 'w').write('\n'.join(L) + '\n')
with open(a.out.replace('.md', '_rows.jsonl'), 'w') as f:
    for r in rows: f.write(json.dumps(r) + '\n')
print('\n'.join(L[:14]))
