"""Incremental-disclosure ablation: print the LLM input of each valid case at one level only.

I1  target + symptoms (what broke, where, when)
I2  I1 + blocked ATS code (url, category, loader chain), tag manager / CMP blocked
I3  I2 + consumer code (site code that reads/waits on ATS, with snippet) + new JS errors
I4  I3 + verification signals from the neutralized run (target found? handlers? errors there;
    hosts vanilla requested that the neutralized page did not)
The author writes all patches of level k before reading level k+1, so lower levels are blind
to the information added later.
"""
import json, gzip, os, sys
from urllib.parse import urlparse
D = '/home/user/atr_data/abl'; lvl = int(sys.argv[1]); only = set(sys.argv[2:])
sel = json.load(open(f'{D}/sel.json')); valid = set(json.load(open(f'{D}/valid.json')))

def host(u):
    try: return urlparse(u).hostname or ''
    except Exception: return ''
ADUI = {c['site'] for c in sel if c.get('target_class') == 'ats_ui'}
def load(run, s):
    if run in ('base', 'vanilla') and s in ADUI: run += '_adui'
    p = f'{D}/{run}/patch/{s}.json.gz'
    return json.load(gzip.open(p)) if os.path.exists(p) else None

for c in sel:
    if c['case_id'] not in valid or (only and c['site'] not in only): continue
    i = c['input']
    print(f'=== {c["case_id"]}  url={i["page_url"]}  target={json.dumps(c["expect"])[:160] if "js" not in c["expect"] else "page usable (no overlay covering viewport, scroll not locked)"}')
    print('  symptoms', json.dumps(i['runtime_symptoms']), 'pattern_hint', i.get('pattern_hint'))
    if lvl >= 2:
        for b in (i.get('blocked_code') or [])[:12]:
            print(f'  blocked {b["category"]:9s} {b["url"][:110]}  chain={" > ".join(host(x) for x in b.get("chain", [])[1:-1])}')
        if len(i.get('blocked_code') or []) > 12: print(f'  (+{len(i["blocked_code"]) - 12} more blocked)')
        print('  tm_blocked', i.get('tag_manager_blocked'), 'cmp_blocked', i.get('cmp_blocked'))
    if lvl >= 3:
        for x in (i.get('consumers') or [])[:6]:
            at = x.get('at') or {}
            print(f'  consumer {x["kind"]} {x.get("target")} by {str(x.get("by"))[:80]} {at.get("loc")}')
            if at.get('code'): print('    code:', at['code'][:300].replace('\n', ' '))
        for e in (i.get('new_errors') or [])[:4]: print('  error', str(e)[:200])
    if lvl >= 4:
        b = load('base', c['site']); v = load('vanilla', c['site'])
        if b:
            for e in b['patch'].get('expect', []): print('  neutralized check', json.dumps({k: v2 for k, v2 in e.items()})[:300])
            if b['patch'].get('link'): print('  neutralized link', b['patch']['link'])
            print('  neutralized errors', [(x.get('text') or '')[:120] for x in b['exceptions']][:4])
        if b and v:
            hv = {host(n['url']) for n in v['net'] if n['ev'] == 'req'}; hb = {host(n['url']) for n in b['net'] if n['ev'] == 'req'}
            print('  vanilla-only hosts', sorted(hv - hb)[:15])
            for e in v['patch'].get('expect', []): print('  vanilla check', json.dumps(e)[:300])
