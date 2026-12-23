"""P2 predictor ground truth, unit = (site, blocked ATS service).

Service = registrable domain of a blocked request in the block visit.
Label per unit:
  safe      site has no labelled breakage at all -> blocking every service on it is safe (L0)
  harm:LV   the service is named by evidence for a case of level LV (dep_levels): catalog culprit
            (script URL, or ATS global mapped to its vendor domain) or the step-2 attribution of a lost
            resource (direct or through the initiator chain)
  unknown   service on a broken site, not named by any evidence (excluded from training and scoring)
"""
import json, gzip, collections, argparse, re
from urllib.parse import urlsplit

ap = argparse.ArgumentParser()
ap.add_argument('--an', default='/home/user/atr_data/an_v4')
ap.add_argument('--runs', default='/home/user/atr_data/runs_v4')
ap.add_argument('--levels', default='reports/s1/dep_levels_cases.json')
ap.add_argument('--step2', default='reports/noise/step2.json')
ap.add_argument('--out', required=True)
a = ap.parse_args()

def reg(h):
    p = (h or '').split('.')
    return '.'.join(p[-3:]) if len(p) > 2 and len(p[-1]) == 2 and p[-2] in ('co', 'com', 'ne', 'or', 'ac', 'go') else '.'.join(p[-2:])
host = lambda u: urlsplit(u).hostname or '' if isinstance(u, str) and '//' in u else ''
# ATS global -> vendor registrable domains (top globals in catalog §3 cover most global culprits)
G2D = {'googletag': ['doubleclick.net', 'googletagservices.com', 'googlesyndication.com'], 'adsbygoogle': ['googlesyndication.com'],
       'gtag': ['googletagmanager.com', 'google-analytics.com'], 'ga': ['google-analytics.com', 'googletagmanager.com'],
       'google_tag_manager': ['googletagmanager.com'], 'google_tag_data': ['googletagmanager.com'], 'dataLayer': ['googletagmanager.com'],
       'GoogleAnalyticsObject': ['google-analytics.com'], 'fbq': ['facebook.net'], '_fbq': ['facebook.net'], 'pbjs': ['prebid.org'],
       'apstag': ['amazon-adsystem.com'], '_comscore': ['scorecardresearch.com'], 'clarity': ['clarity.ms'], 'newrelic': ['nr-data.net', 'newrelic.com'],
       'NREUM': ['nr-data.net', 'newrelic.com'], 'ym': ['yandex.ru'], 'chartbeat': ['chartbeat.com'], '_sf_async_config': ['chartbeat.com'],
       'OneTrust': ['cookielaw.org', 'onetrust.com'], 'Optanon': ['cookielaw.org', 'onetrust.com'], 'Didomi': ['privacy-center.org', 'didomi.io'],
       '_satellite': ['adobedtm.com'], 'Sentry': ['sentry-cdn.com', 'sentry.io'], 'hj': ['hotjar.com'], '_hsq': ['hs-analytics.net', 'hubspot.com'],
       'twq': ['ads-twitter.com'], 'ttq': ['tiktok.com'], 'criteo_q': ['criteo.net'], '_tfa': ['taboola.com'], 'Taboola': ['taboola.com']}
CMP = {'__tcfapi', '__gpp', '__uspapi', '__cmp'}
LV = {(c['site'], c['sig']): c['lv'] for c in json.load(open(a.levels))}
CAT = [json.loads(l) for l in open(f'{a.an}/catalog.jsonl')]
S2 = json.load(open(a.step2))
E = {e['site']: e for e in map(json.loads, open(f'{a.an}/eval.jsonl'))}

blocked = {}
for s in E:
    try: v = json.load(gzip.open(f'{a.runs}/block/{s}.json.gz'))
    except Exception: continue
    d = collections.defaultdict(lambda: {'n': 0, 'types': collections.Counter(), 'cats': collections.Counter(), 'urls': []})
    for x in v.get('blocked') or []:
        if not isinstance(x, dict): continue
        r = reg(host(x['url']));
        if not r: continue
        u = d[r]; u['n'] += 1; u['types'][x.get('type')] += 1; u['cats'][x.get('category')] += 1
        if len(u['urls']) < 5: u['urls'].append(x['url'][:300])
    blocked[s] = d

harm = collections.defaultdict(set)  # (site, service) -> levels
for c in CAT:
    lv = LV.get((c['site'], c['signal']))
    if not lv: continue
    svc = blocked.get(c['site'], {})
    for x in c.get('culprit') or []:
        if x.startswith('http'): ds = [reg(host(x))]
        elif x in CMP: ds = [r for r in svc if svc[r]['cats'].get('tracking') and re.search(r'consen|cmp|cookie|privacy|onetrust|didomi|quantcast|sourcepoint|trustarc|usercentrics', r)]
        else: ds = G2D.get(x, [])
        for r in ds:
            if r in svc: harm[(c['site'], r)].add(lv)
for r in S2:
    if r['v'] not in ('cause_direct', 'cause_indirect'): continue
    lv = LV.get((r['site'], r['sig']))
    why = r.get('why') or ''
    d = reg(why) if '.' in why and '/' not in why else reg(host(why)) if why.startswith('http') else ''
    if lv and d and d in blocked.get(r['site'], {}): harm[(r['site'], d)].add(lv)

ORDER = ['L4', 'L3', 'X3', 'L1', 'L2', 'E', 'X2', 'X1', '?']
rows = []
for s, svc in blocked.items():
    broken = bool(E[s]['label'])
    for r, u in svc.items():
        h = harm.get((s, r))
        lab = 'safe' if not broken else ('harm:' + min(h, key=ORDER.index) if h else 'unknown')
        rows.append({'site': s, 'svc': r, 'label': lab, 'n': u['n'], 'types': dict(u['types']), 'cats': dict(u['cats']), 'urls': u['urls']})
with open(a.out, 'w') as f:
    for x in rows: f.write(json.dumps(x) + '\n')
c = collections.Counter(x['label'] for x in rows)
N = len(rows)
print('sites', len(blocked), 'units', N)
for k, v in c.most_common(): print(f'  {k}: {v} ({100*v/N:.1f}%)')
cases_named = sum(1 for (s, sig) in LV if any((s, r) in harm for r in blocked.get(s, {})))
print('broken sites with >=1 harmful unit:', len({s for (s, r) in harm}), '/', sum(1 for s in E if E[s]['label']))
