#!/usr/bin/env python3
"""Why does the shadow diff flag F_func (interaction) on sites the label calls unbroken?

For every probed element / link where the shadow detector fires (works in shadow, not in block)
and the label has no matching case, assign the first matching cause:

  E1 tracker_handler   the handler that ran in shadow belongs to an ATS script (blocked URL or
                       ATS-dependent host). The label skips such elements: the tracker's own
                       click listener, not site function.
  E2 vanilla_dead      the element does not work in at least one vanilla visit (cdp or ext):
                       flaky or state-dependent element, not blocking-induced.
  E3 request_only      shadow "works" only because the click issued network requests (no handler
                       run, no DOM mutation): click-tracking beacons that only exist with ATS.
  E4 block_missing     element not found under block (DOM differs; e.g. widget never rendered)
                       while vanilla works -- but the label still did not fire (one vanilla run
                       failed the criteria differently); listed separately.
  E5 other             everything else.
Links: L1 vanilla_dead (a vanilla visit also fails), L2 slow_only (navigated but slow), L3 other.
"""
from linknav import annotate
import argparse, collections, gzip, json, os, re, sys
from urllib.parse import urlsplit

sys.path.insert(0, os.path.dirname(__file__))
ap = argparse.ArgumentParser()
ap.add_argument('--runs', required=True)
ap.add_argument('--eval', required=True)
ap.add_argument('--cases', required=True)
ap.add_argument('--out', required=True)
a = ap.parse_args()

ATS_UI = re.compile(r'(^|[\s#|._-])(ad|ads|adv|advert\w*|adhesion|dfp|gpt|banner|sponsor\w*)([\s|._-]|$)|google_ads|adsbygoogle|adfox|taboola|trc_|outbrain|teads|criteo|onetrust|ot-|optanon|didomi|cookiebot|axeptio|qc-cmp|sp_message|cmp|consent|cookie|gdpr|privacy|attentive|klaviyo|/plugin/plugin/|sbn-branding|grippy|exp-ui__sticky|playBtn|video-label|^ins\||/plugin/library/|primis|ex\.co/|tldw|permutive|geniee|pbs|axept\.io|yastatic\.net/partner-code', re.I)
bare = lambda u: (u or '').split('#')[0].split('?')[0]


def load(m, site):
    p = os.path.join(a.runs, m, site + '.json.gz')
    return annotate(json.load(gzip.open(p))) if os.path.exists(p) else None


def works(r):
    return bool(r and r.get('found') and (r.get('ran') or (r.get('muts') or 0) > 0 or (r.get('requests') or 0) > 0))


def link_ok(l, ref=None):
    if not l or not l.get('found'):
        return None
    if not l.get('navigated'):
        return False
    if ref and ref.get('nav_ms') and l.get('nav_ms') and l['nav_ms'] > 2000 and l['nav_ms'] > 3 * ref['nav_ms']:
        return False
    return True


labelled = collections.defaultdict(set)
for l in open(a.cases):
    c = json.loads(l)
    if c['kind'] == 'element':
        labelled[c['site']].add(c['key'])
    elif c['kind'] == 'link':
        labelled[c['site']].add('__link__')

rows, C, CL = [], collections.Counter(), collections.Counter()
site_fp, site_fp_cause = 0, collections.Counter()
how = collections.Counter()
for l in open(a.eval):
    r = json.loads(l)
    if 'F_func' not in r['shadow_det']:
        continue
    lab = 'F_func' in r['label']
    site = r['site']
    V = {m: load(m, site) for m in ('cdp', 'ext', 'block', 'shadow')}
    blocked = {bare(b['url']) for b in V['block'].get('blocked', [])}
    bh = {urlsplit(u).hostname or '' for u in blocked}
    sh_req_hosts = {urlsplit(x.get('url') or '').hostname for x in V['shadow'].get('net') or [] if x.get('ev') == 'req'}
    # same rule the label uses (extract_cases.is_ats_who): handler script blocked, or ATS-UI-looking URL
    is_ats = lambda w: bare(w) in blocked or bool(ATS_UI.search(w or ''))
    P = {m: {x['key']: x for x in ((V[m].get('probe') or {}).get('results') or []) if x.get('key')} for m in V}
    hits = []
    for k, rs in P['shadow'].items():
        if not (works(rs) and not works(P['block'].get(k)) and not ATS_UI.search(k)):
            continue
        if k in labelled[site]:
            hits.append(('TP', k, {'who': bare(rs.get('who'))[:120], 'who_ats': is_ats(rs.get('who'))}))
            continue
        rv, rx, rb = P['cdp'].get(k), P['ext'].get(k), P['block'].get(k)
        if is_ats(rs.get('who')):
            cause = 'E1 tracker_handler'
        elif not (works(rv) and works(rx)):
            cause = 'E2 vanilla_dead'
        elif not rs.get('ran') and not (rs.get('muts') or 0) and (rs.get('requests') or 0) > 0:
            cause = 'E3 request_only'
        elif not (rb and rb.get('found')):
            cause = 'E4 block_missing'
        else:
            cause = 'E5 other'
        ev = 'ran' if rs.get('ran') else 'muts' if rs.get('muts') else 'requests'
        hb = 'missing' if not (rb and rb.get('found')) else 'no_handler' if not rb.get('n_handlers') else 'threw' if rb.get('threw') else 'no_effect'
        hits.append((cause, k, {'who': bare(rs.get('who'))[:120], 'shadow_evidence': ev, 'muts': rs.get('muts'), 'req': rs.get('requests'),
                                'block': hb, 'cdp_works': works(rv), 'ext_works': works(rx)}))
    ls, lb, lv, lx = [(V[m].get('probe') or {}).get('link') for m in ('shadow', 'block', 'cdp', 'ext')]
    if link_ok(ls) and link_ok(lb, ls) is False:
        if '__link__' in labelled[site]:
            hits.append(('TP', '__link__', None))
        else:
            cause = 'L1 vanilla_dead' if not (link_ok(lv) and link_ok(lx)) else 'L2 slow_only' if lb.get('navigated') else 'L3 other'
            hits.append((cause, '__link__', {'nav_ms': {m: (x or {}).get('nav_ms') for m, x in (('cdp', lv), ('ext', lx), ('block', lb), ('shadow', ls))},
                                             'navigated_block': lb.get('navigated')}))
    fp = [h for h in hits if h[0] != 'TP']
    for h in fp:
        C[h[0]] += 1
    if not lab:
        site_fp += 1
        # site cause = the "most benign" explanation that covers all its fp hits
        causes = sorted({h[0] for h in fp})
        site_fp_cause[' + '.join(causes)] += 1
    rows.append({'site': site, 'label_F_func': lab, 'hits': hits})

with open(a.out, 'w') as fo:
    for r in rows:
        fo.write(json.dumps(r) + '\n')
pc = lambda n, d: f'{n} / {d} ({100 * n / d:.1f}%)' if d else f'{n} / 0'
n_sites = len(rows)
print(f'sites where shadow flags F_func: {n_sites}; label F_func: {sum(r["label_F_func"] for r in rows)}; false positive sites: {site_fp}')
tot = sum(C.values())
print('\nfalse-positive probe hits by cause (element / link):')
for k, v in sorted(C.items()):
    print(f'  {k}: {pc(v, tot)}')
tp = [h for r in rows for h in r['hits'] if h[0] == 'TP' and h[1] != '__link__']
print(f'\ntrue-positive element hits whose shadow handler is ATS-owned (would be lost by an E1 filter): {pc(sum(h[2]["who_ats"] for h in tp), len(tp))}')
print('\nfalse-positive sites by cause set:')
for k, v in site_fp_cause.most_common():
    print(f'  {k}: {pc(v, site_fp)}')
