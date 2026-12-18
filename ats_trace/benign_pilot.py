#!/usr/bin/env python3
"""Single-digit pilot: can a benign region that went missing under blocking be (1) noticed from the
block visit alone, (2) located (does a container remain to put a stand-in on), (3) restored by
patching in place (late: blocked scripts re-run at load+1 s, cookie-less, egress faked) or only
from page start (shadow = reload with the same patch), (4) told apart from ATS content?
Uses existing visits of the main crawl (cdp, block, late, shadow, stub). usage: benign_pilot.py RUNS_V4 SITE...
"""
import collections, gzip, json, re, sys
from urllib.parse import urlsplit
RV = sys.argv[1]; SITES = sys.argv[2:]
host = lambda u: (urlsplit(u).hostname or '') if u else ''
def load(p):
    try: return json.load(gzip.open(p))
    except Exception: return None
def els(d):
    return [e for h in (d.get('hooks') or []) if isinstance(h, dict) and h.get('parent_url') is None and isinstance(h.get('snap'), dict) for e in (h['snap'].get('elements') or []) if isinstance(e, dict)]
key = lambda e: e.get('tag', '') + '|' + str(e.get('eid') or '') + '|' + '.'.join(str(e.get('cls') or '').split()[:2])
for s in SITES:
    V, B, L, S, T = (load(f'{RV}/{m}/{s}.json.gz') for m in ('cdp', 'block', 'late', 'shadow', 'stub'))
    if not V or not B: print(s, 'missing visits'); continue
    bk = collections.Counter(key(e) for e in els(B))
    seen = collections.Counter(); miss = []
    for e in els(V):
        b = e.get('box') or [0, 0, 0, 0]
        if b[2] * b[3] < 2000: continue
        k = key(e); seen[k] += 1
        if seen[k] > bk[k]: miss.append(e)
    big = sorted(miss, key=lambda e: -(e['box'][2] * e['box'][3]))[:12]
    owners = collections.Counter(host(e.get('owner')) for e in big)
    bscripts = {x.get('url') for x in B.get('scripts') or [] if x.get('url')}
    own_urls = {e.get('owner') for e in big if e.get('owner')}
    loaded = sum(1 for u in own_urls if u in bscripts)
    ex = [x.get('text', '').split('\n')[0][:110] for x in B.get('exceptions') or []]
    ex_own = [x.get('text', '').split('\n')[0][:110] for x in B.get('exceptions') or [] if any(u and u in x.get('text', '') for u in own_urls)]
    blocked = collections.Counter(b.get('category') for b in B.get('blocked') or [])
    def back(D):
        if not D: return None
        dk = collections.Counter(key(e) for e in els(D)); need = collections.Counter(key(e) for e in big)
        return sum(min(dk[k], n) for k, n in need.items()), sum(need.values())
    print(f'== {s}')
    print('  missing (largest):', [(e.get('tag'), str(e.get('cls') or '')[:30], host(e.get('owner')), [int(x) for x in e['box']]) for e in big[:4]])
    print('  owner hosts:', dict(owners), '| owner scripts loaded in block:', loaded, '/', len(own_urls))
    print('  block exceptions:', len(ex), '| from the owner script:', ex_own[:2] or ex[:2])
    print('  blocked by category:', dict(blocked))
    print('  restored (elements back / needed): late(in place)', back(L), ' shadow(from start)', back(S), ' stub', back(T))
