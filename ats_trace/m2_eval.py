#!/usr/bin/env python3
"""Compare three visits per site: base (stages 1+2), +pa names, tag-manager pass-through.
Usage: m2_eval.py <m2 dir> <out json>"""
import gzip, json, os, sys
from urllib.parse import urlparse

D, OUT = sys.argv[1], sys.argv[2]
GTM = 'www.googletagmanager.com'


def load(c, s):
    p = f'{D}/{c}/stub/{s}.json.gz'
    if not os.path.exists(p):
        return None
    try:
        r = json.load(gzip.open(p))
    except Exception:
        return None
    if not r.get('nav') or r['nav'].get('error') or r.get('error'):
        return None
    return r


def host(u):
    try:
        return urlparse(u).hostname or ''
    except Exception:
        return ''


def summ(r):
    rem = r.get('remedy') or {}
    b = rem.get('before') or {}
    a = rem.get('after') or b
    fl = r.get('fake_log') or {}
    blocked = r.get('blocked') or []
    reqs = [e for e in r.get('net') or [] if e.get('ev') == 'req' and str(e.get('url', '')).startswith('http')]
    fa = [x for x in r.get('fix_allowed') or [] if x.get('why') != 'fp']
    return {
        'text': a.get('text_len', 0), 'blank': bool(a.get('blank')), 'wall': bool((rem.get('signs') or {}).get('wall_text')),
        'wall_n': b.get('wall_n', 0), 'exc': len(r.get('exceptions') or []),
        'imgs': sum(1 for e in reqs if e.get('type') == 'Image'),
        'n_req': len(reqs), 'n_fake': len(blocked),
        'fake_hosts': sorted({host(x['url']) for x in blocked}),
        'gtm_fake': sum(1 for x in blocked if host(x['url']) == GTM),
        'gtm_pass': [x['url'][:200] for x in fa if host(x['url']) == GTM],
        'pa': [e for e in fl.get('log') or [] if str(e.get('p', '')).split('.')[0] in ('pa', 'pianoAnalytics')],
        'pa_repl': [x['name'] for x in fl.get('replaced') or [] if x.get('name') in ('pa', 'pianoAnalytics')],
        'errs': [str(e.get('m', e))[:160] for e in fl.get('errs') or []][:5],
        'steps': [s.get('what') for s in rem.get('steps') or []],
    }


sites = sorted({f[:-8] for c in ('base', 'pa', 'gtm') if os.path.isdir(f'{D}/{c}/stub') for f in os.listdir(f'{D}/{c}/stub')})
rows = {}
for s in sites:
    rs = {c: load(c, s) for c in ('base', 'pa', 'gtm')}
    rows[s] = {c: (summ(r) if r else None) for c, r in rs.items()}
json.dump(rows, open(OUT, 'w'))
ok = [s for s in sites if all(rows[s].values())]
print('sites', len(sites), 'all three ok', len(ok))
pa_t = [s for s in ok if rows[s]['pa']['pa'] or rows[s]['pa']['pa_repl']]
print('pa touched', len(pa_t), pa_t)
g_fake = [s for s in ok if rows[s]['base']['gtm_fake']]
g_pass = [s for s in ok if rows[s]['gtm']['gtm_pass']]
print('gtm faked in base', len(g_fake), 'gtm passed', len(g_pass))
