#!/usr/bin/env python3
"""Extract functional-breakage cases from v3 runs (cdp, block, fixed, ext per site).

A case is one thing a user can do that works without blocking and does not work with it:
  - element case : a probed element whose interaction "works" (found, and a handler ran or the
                   DOM changed or a request went out) in BOTH unblocked visits (cdp, ext) but not
                   under block
  - link case    : the probed same-site link navigates in both unblocked visits but not under
                   block (or takes > 2 s and > 3x longer)
  - init case    : a non-ATS script throws a new error under block (not in cdp) during load
Each case gets evidence, an automatic type (F1-F7, see docs/functional_breakage.md), and whether
`fixed` (the site's real fix rules) restores it.

  python3 extract_cases.py --runs /home/user/atr_data/runs_v3 --out cases.jsonl --summary summary.md
"""
from linknav import annotate
import argparse
import collections
import gzip
import json
import os
import re
from urllib.parse import urlsplit

ap = argparse.ArgumentParser()
ap.add_argument('--runs', required=True)
ap.add_argument('--out')
ap.add_argument('--summary')
a = ap.parse_args()

MODES = ['cdp', 'block', 'fixed', 'ext']
ATS_UI = re.compile(r'(^|[\s#|._-])(ad|ads|adv|advert\w*|adhesion|dfp|gpt|banner|sponsor\w*)([\s|._-]|$)|google_ads|adsbygoogle|adfox|taboola|trc_|outbrain|teads|criteo|onetrust|ot-|optanon|didomi|cookiebot|axeptio|qc-cmp|sp_message|cmp|consent|cookie|gdpr|privacy|attentive|klaviyo|/plugin/plugin/|sbn-branding|grippy|exp-ui__sticky|playBtn|video-label|^ins\||/plugin/library/|primis|ex\.co/|tldw|permutive|geniee|pbs|axept\.io|yastatic\.net/partner-code', re.I)
bare = lambda u: (u or '').split('#')[0].split('?')[0]
norm = lambda m: re.sub(r'\d+', 'N', re.sub(r'https?://\S+', 'URL', str(m or '')))[:160]


def load(m, f):
    try:
        return annotate(json.load(gzip.open(os.path.join(a.runs, m, f))))
    except Exception:
        return None


def ok(v):
    return v and not v.get('error') and (v.get('nav') or {}).get('status') == 200


def events(v):
    out = []
    for h in v.get('hooks') or []:
        s = h.get('snap')
        if isinstance(s, dict) and (s.get('meta') or {}).get('is_top'):
            out.extend(s.get('events') or [])
    return out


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


files = sorted(f for f in os.listdir(os.path.join(a.runs, 'ext')) if f.endswith('.json.gz'))
S = collections.Counter()
cases = []
site_rows = []
for f in files:
    V = {m: load(m, f) for m in MODES}
    if any(V[m] is None for m in MODES):
        continue
    S['sites_crawled'] += 1
    if not all(ok(V[m]) for m in MODES):
        S['sites_not_usable'] += 1
        continue
    S['sites_usable'] += 1
    site = V['cdp']['site']
    blocked = {bare(b['url']): b for b in V['block'].get('blocked', [])}
    fixed_allowed = {bare(x['url']): x for x in V['fixed'].get('fixed_allowed', [])}
    fix_targets = {bare(x['url']): x for x in V['cdp'].get('fix_targets', [])}
    ev_b = events(V['block'])
    load_h = [e for e in ev_b if e.get('kind') == 'load_handler' and bare(e.get('src')) in blocked]
    rej = [e for e in ev_b if e.get('kind') == 'js_rejection']
    blocked_hosts = {urlsplit(u).hostname for u in blocked}
    is_ats_who = lambda w: bare(w) in blocked or bool(ATS_UI.search(w or ''))
    hosts = {m: {urlsplit(r.get('url') or '').hostname for r in (V[m].get('net') or []) if r.get('ev') == 'req'} for m in MODES}
    site_host = urlsplit(V['cdp'].get('url') or '').hostname or ''
    site_base = '.'.join(site_host.split('.')[-2:])
    # third-party hosts that load in both unblocked visits but never under block: downstream of ATS
    ats_dep_hosts = {h for h in (hosts['cdp'] & hosts['ext']) - hosts['block'] if h and not h.endswith(site_base)}
    ats_host = lambda w: (urlsplit(w or '').hostname or '') in (blocked_hosts | ats_dep_hosts) or bool(ATS_UI.search(w or ''))
    site_cases = []

    # element cases
    P = {m: {r['key']: r for r in ((V[m].get('probe') or {}).get('results') or []) if r.get('key')} for m in MODES}
    for k, rv in P['cdp'].items():
        if ATS_UI.search(k) or is_ats_who(rv.get('who') or ''):
            S['probe_elements_ats_ui'] += 1
            continue
        S['probe_elements'] += 1
        if not (works(rv) and works(P['ext'].get(k))):
            continue
        S['probe_elements_work_unblocked'] += 1
        rb, rf = P['block'].get(k), P['fixed'].get(k)
        if works(rb):
            continue
        how = 'element_missing' if not (rb and rb.get('found')) else 'no_handler' if not rb.get('n_handlers') else 'handler_threw' if rb.get('threw') else 'handler_no_effect'
        site_cases.append({'kind': 'element', 'key': k, 'who': bare(rv.get('who'))[:160], 'how': how, 'err': (rb or {}).get('err'),
                           'fixed_restores': works(rf)})

    # link case
    lv, lx, lb, lf = [(V[m].get('probe') or {}).get('link') for m in MODES[0:1] + ['ext', 'block', 'fixed']]
    if lv and link_ok(lv) and link_ok(lx):
        S['links_work_unblocked'] += 1
        if link_ok(lb, lv) is False:
            site_cases.append({'kind': 'link', 'href': ((lv.get('picked') or {}).get('href') or '')[:160], 'nav_ms_cdp': lv.get('nav_ms'), 'nav_ms_block': lb.get('nav_ms'),
                               'navigated_block': lb.get('navigated'), 'fixed_restores': bool(link_ok(lf, lv))})

    # init cases: new exceptions under block in non-ATS scripts
    vm = {norm(e['text'].split('\n')[0]) for e in V['cdp'].get('exceptions', [])}
    fm = {norm(e['text'].split('\n')[0]) for e in V['fixed'].get('exceptions', [])}
    seen = set()
    for e in V['block'].get('exceptions', []):
        msg = e['text'].split('\n')[0]
        n = norm(msg)
        url = e.get('url') or next((x.get('url') for x in e.get('stack') or [] if x.get('url')), '') or ''
        if n in vm or (n, bare(url)) in seen or bare(url) in blocked:
            continue
        seen.add((n, bare(url)))
        site_cases.append({'kind': 'init_error', 'msg': msg[:160], 'full': e['text'][:240], 'script': bare(url)[:160],
                           'cross_origin': (urlsplit(url).hostname or '') != (urlsplit(V['block']['nav']['final_url']).hostname or ''),
                           'async': [x.get('async') for x in e.get('stack') or [] if x.get('async')][:2], 'fixed_restores': n not in fm})

    # type each case (first matching evidence wins)
    lh_scripts = {bare(e.get('who')) for e in load_h}
    for c in site_cases:
        t = []
        text = (c.get('full') or c.get('msg') or c.get('err') or '')
        if c['kind'] == 'link':
            t.append('F1')
        if (c.get('script') and c['script'] in lh_scripts) or (c.get('who') and c['who'] in lh_scripts) or re.search(r'in promise', text) and lh_scripts:
            t.append('F2')
        if re.search(r'is not defined|is not a function|is not a constructor|of undefined|of null', text):
            t.append('F3')
        if c['kind'] == 'element' and ats_host(c.get('who')):
            t.append('F6')
        elif c['kind'] == 'element' and c['how'] in ('element_missing', 'no_handler') and not text:
            t.append('F4')
        c['type'] = t or ['unclassified']
        c['evidence'] = {'blocked_n': len(blocked), 'blocked_fix_targets': sorted(u[:120] for u in blocked if u in fix_targets)[:5],
                         'fixed_allowed': sorted(u[:120] for u in fixed_allowed)[:5],
                         'load_handlers_on_blocked': [(bare(e.get('who'))[-60:], e.get('type'), bare(e.get('src'))[:80]) for e in load_h][:5]}
        c['site'] = site
    cases.extend(site_cases)
    func = [c for c in site_cases if c['kind'] in ('element', 'link')]
    site_rows.append({'site': site, 'n_element': sum(c['kind'] == 'element' for c in site_cases), 'n_link': sum(c['kind'] == 'link' for c in site_cases),
                      'n_init': sum(c['kind'] == 'init_error' for c in site_cases), 'functional': bool(func),
                      'fixed_restores_all': bool(func) and all(c['fixed_restores'] for c in func), 'has_fix_target_blocked': any(u in fix_targets for u in blocked)})

U = S['sites_usable'] or 1
pct = lambda n, d: f'{n} / {d} ({100 * n / d:.1f}%)' if d else f'{n} / 0'
fs_ = [r for r in site_rows if r['functional']]
lines = [f"# Functional breakage cases (v3, interim)\n",
         f"- sites crawled in all 4 modes: {S['sites_crawled']}; usable (HTTP 200 in all 4): {pct(S['sites_usable'], S['sites_crawled'])}",
         f"- probed elements (non-ATS): {S['probe_elements']} (ATS/CMP UI skipped: {S['probe_elements_ats_ui']}); working in both unblocked visits: {pct(S['probe_elements_work_unblocked'], S['probe_elements'])}",
         f"- links working in both unblocked visits: {pct(S['links_work_unblocked'], U)}",
         '', '| signal | sites | cases |', '|---|---|---|']
for kind, label in (('element', 'element stops working under block'), ('link', 'link stops navigating under block'), ('init_error', 'new non-ATS error under block')):
    cs = [c for c in cases if c['kind'] == kind]
    lines.append(f"| {label} | {pct(len({c['site'] for c in cs}), U)} | {len(cs)} |")
lines.append(f"| any functional (element or link) | {pct(len(fs_), U)} | {sum(r['n_element'] + r['n_link'] for r in site_rows)} |")
lines += ['', '| functional sites restored by `fixed` (all cases) | ' + pct(sum(r['fixed_restores_all'] for r in fs_), len(fs_)) + ' |', '|---|---|']
ec = [c for c in cases if c['kind'] == 'element']
lines += ['', '| how an element case fails | cases |', '|---|---|'] + [f'| {k} | {pct(v, len(ec))} |' for k, v in collections.Counter(c['how'] for c in ec).most_common()]
fc = [c for c in cases if c['kind'] in ('element', 'link')]
lines += ['', '| type (functional cases) | cases |', '|---|---|'] + [f'| {k} | {pct(v, len(fc))} |' for k, v in collections.Counter(t for c in fc for t in c['type']).most_common()]
ic = [c for c in cases if c['kind'] == 'init_error']
lines += ['', '| type (init errors) | cases |', '|---|---|'] + [f'| {k} | {pct(v, len(ic))} |' for k, v in collections.Counter(t for c in ic for t in c['type']).most_common()]
lines += ['', f"- init errors from cross-origin scripts: {pct(sum(c['cross_origin'] for c in ic), len(ic))}", '', '## Functional cases', '']
for c in fc[:60]:
    lines.append(f"- {c['site']} [{c['kind']}/{c.get('how', '')}] {', '.join(c['type'])} fixed={'restores' if c['fixed_restores'] else 'no'} :: {(c.get('key') or c.get('href') or '')[:70]} :: {(c.get('who') or '')[-60:]} {('err: ' + c['err']) if c.get('err') else ''}")
txt = '\n'.join(lines)
print(txt)
if a.out:
    with open(a.out, 'w') as o:
        for c in cases:
            o.write(json.dumps(c) + '\n')
if a.summary:
    open(a.summary, 'w').write(txt + '\n')
