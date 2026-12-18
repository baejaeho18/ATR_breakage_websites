#!/usr/bin/env python3
"""Re-split the layout/content cases (groups A1, A2) by WHO made the element that went missing.

For each case site: elements present (visible, >= 2,000 px^2) in the vanilla visit and absent in
the block visit (key = tag + first 2 classes / id). Each missing element has an owner (the
script that inserted it, from the DOM hook; None = static HTML). Classes:
  ats_ad     owner is a blocked ATS script and the element/owner is ad-like
  ats_ui     owner is a blocked ATS script, not ad-like (widget, consent, player...): ambiguous
  carried    owner is a non-ATS script that did not load in the block visit (an ATS loader brought it)
  site_ui    owner is a site script that DID load in the block visit: site code ran but did not
             build the element (stopped on a missing ATS)  -> nav / search / menus live here
  static     no owner (in the HTML): hidden by CSS / overlay, or page drift
usage: layout_recls.py RUNS_V4 CASE_UNITS_JSON OUT_JSON
"""
import collections, gzip, json, re, sys
from urllib.parse import urlsplit
RV, CU, OUT = sys.argv[1:4]
AD = re.compile(r'(^|[\s._#-])(ad|ads|adv|advert\w*|adslot\w*|adunit\w*|banner\w*|sponsor\w*|dfp|gpt|adsense|taboola|outbrain|teads|mgid|prebid|google_ads|div-gpt-ad|adsbygoogle)([\s._#-]|\d|$)', re.I)
UI = re.compile(r'(^|[\s._#-])(nav|navbar|navigation|menu|header|search\w*|topbar|masthead|footer|sidebar|toolbar|breadcrumb|tabs?)([\s._#-]|$)', re.I)
ADH = re.compile(r'doubleclick|googlesyndication|adservice|adnxs|taboola|outbrain|criteo|pubmatic|rubicon|amazon-adsystem|teads|mgid|adform|smartadserver|openx|33across|media\.net|sharethrough|yieldmo|vidoomy|ezoic|ad\.|ads\.|adserver|prebid', re.I)
host = lambda u: (urlsplit(u).hostname or '') if u else ''
def key(e): return e.get('tag', '') + '|' + str(e.get('eid') or '') + '|' + '.'.join(str(e.get('cls') or '').split()[:2])
def load(p):
    try: return json.load(gzip.open(p))
    except Exception: return None
cases = json.load(open(CU))
lay = [c for c in cases if c['grp'] in ('A1', 'A2')]
sites = sorted({c['site'] for c in lay})
res = {}
# hosts the filter list blocks anywhere in the crawl: an owner script on one of them is ATS even when,
# in this block visit, it never loaded (its loader was blocked first)
GB = set()
import glob, os
for f in glob.glob(f'{RV}/block/*.json.gz'):
    d = load(f)
    if d: GB.update(host(b['url']) for b in d.get('blocked') or [] if b.get('url'))
GB.discard('')
print('global blocked hosts', len(GB), flush=True)
for i, s in enumerate(sites):
    V, B = load(f'{RV}/cdp/{s}.json.gz'), load(f'{RV}/block/{s}.json.gz')
    if not V or not B: continue
    els = lambda d: [e for h in (d.get('hooks') or []) if isinstance(h, dict) and h.get('parent_url') is None and isinstance(h.get('snap'), dict) for e in (h['snap'].get('elements') or []) if isinstance(e, dict)]
    ve, be = els(V), els(B)
    if not ve: continue
    bk = collections.Counter(key(e) for e in be)
    bl = {host(b['url']) for b in B.get('blocked') or []}
    blu = {b['url'].split('#')[0] for b in B.get('blocked') or []}
    bscripts = {x.get('url') for x in B.get('scripts') or [] if x.get('url')}
    seen = collections.Counter(); out = collections.Counter(); ex = collections.defaultdict(list)
    for e in ve:
        b = e.get('box') or [0, 0, 0, 0]
        if b[2] * b[3] < 2000: continue
        k = key(e); seen[k] += 1
        if seen[k] <= bk[k]: continue
        o = e.get('owner'); oh = host(o)
        label = ' '.join(str(e.get(x) or '') for x in ('cls', 'eid', 'src'))
        CONS = re.compile(r'onetrust|cookie|consent|cmp|didomi|qc-cmp|truste|usercentrics|cookiebot|gdpr|sp_message|fc-consent|privacy-?banner|newsletter|popup|modal', re.I)
        if AD.search(label) or ADH.search(str(e.get('src') or '')) or re.search(r'^(zone_|google_ads|aswift|div-gpt)', str(e.get('eid') or '')): c = 'ats_ad'
        elif CONS.search(label) or CONS.search(oh): c = 'ats_ui'
        elif not o: c = 'static'
        elif o.split('#')[0] in blu or oh in bl or oh in GB:
            c = 'ats_ad' if (AD.search(label) or ADH.search(oh) or e.get('tag') == 'iframe' or ADH.search(str(e.get('src') or ''))) else 'ats_ui'
        elif o in bscripts: c = 'site_ui'
        else: c = 'carried'
        a = b[2] * b[3]; out[c] += a
        if len(ex[c]) < 4: ex[c].append((e.get('tag'), str(e.get('cls') or '')[:50], e.get('eid'), oh, [int(x) for x in b]))
        if c in ('site_ui', 'static', 'carried') and UI.search(label): out['ui_named_' + c] += 1
    if out: res[s] = {'area': dict(out), 'ex': dict(ex)}
    if i % 100 == 0: print(i, len(sites), flush=True)
json.dump(res, open(OUT, 'w'))
