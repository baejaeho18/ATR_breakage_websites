#!/usr/bin/env python3
"""What do the new JS errors under blocking actually break, and when?

For every site with a usable vanilla (cdp) and block visit:
  1. new exceptions = CDP Runtime.exceptionThrown in block whose normalised message is not in vanilla
  2. each is classified by
       cause   : missing ATS global / missing member of an ATS object / failed load (rejected
                 promise, script/fetch error) / other
       trigger : synchronous script evaluation, promise/await, timer, event handler (from the
                 async label of the CDP stack)
       when    : ms from navigation, and phase (before DCL / DCL-load / after load)
       thrower : inline 1p / external 1p / 3p non-ATS / ATS / CMP, and whether it is
                 cross-origin (an extension's window.onerror would see only "Script error.")
  3. consequence = did the throwing script do less work under blocking than in vanilla
       (listeners registered, DOM insertions, resource insertions, non-ATS requests: hook events
       attributed to that script). A script that throws during initialisation and then registers
       no click handlers is a functional breakage even when nothing visible disappears.

  python3 breakage_deep.py --runs /home/user/atr_data/runs_sample --lists /home/user/atr_data/lists --out deep.json
"""
import argparse
import collections
import gzip
import json
import os
import re
import statistics as st
from urllib.parse import urlsplit

ap = argparse.ArgumentParser()
ap.add_argument('--runs', required=True)
ap.add_argument('--facts', help='site_facts.jsonl (for ATS script URLs per site)')
ap.add_argument('--out')
a = ap.parse_args()

CMP_RE = re.compile(r'onetrust|cookielaw|didomi|cookiebot|consensu|quantcast|privacy-center|privacymanager|sourcepoint|trustarc|usercentrics|cmp', re.I)
ACT = {'listen': 'listeners', 'insert_element': 'dom_insert', 'insert_resource': 'res_insert', 'set_src': 'res_insert',
       'xhr': 'requests', 'fetch': 'requests', 'beacon': 'requests', 'global_write': 'global_write'}
norm = lambda m: re.sub(r'\d+', 'N', re.sub(r'https?://\S+', 'URL', str(m or '')))[:160]
bare = lambda u: (u or '').split('#')[0].split('?')[0]


def site1(host):
    p = host.split('.')
    return '.'.join(p[-3:]) if len(p) > 2 and len(p[-1]) == 2 and p[-2] in ('co', 'com', 'org', 'net', 'ac', 'gov', 'or', 'ne') else '.'.join(p[-2:])


def load(mode, site):
    f = os.path.join(a.runs, mode, f'{site}.json.gz')
    try:
        return json.load(gzip.open(f))
    except Exception:
        return None


def ok(v):
    return v and not v.get('error') and (v.get('nav') or {}).get('status') == 200


def nav_wall(v):
    for n in v.get('net', []):
        if n.get('ev') == 'req' and n.get('type') == 'Document':
            return n['wall'] * 1000
    return v.get('started')


def top_events(v):
    for h in v.get('hooks') or []:
        s = h.get('snap')
        if isinstance(s, dict) and (s.get('meta') or {}).get('is_top'):
            return s.get('events', [])
    return []


def milestones(v):
    m = {}
    for e in top_events(v):
        if e.get('kind') == 'milestone':
            m[e.get('name')] = e.get('at') or e.get('t')
    return m


def ats_urls(v, facts_site):
    # ATS script URLs in this visit: from the facts file (vanilla) plus everything blocked
    s = set(bare(b['url']) for b in v.get('blocked', []))
    return s | facts_site


def activity(events):
    c = collections.defaultdict(collections.Counter)
    for e in events:
        k = ACT.get(e.get('kind'))
        if k and e.get('who'):
            c[bare(e['who'])][k] += 1
    return c


facts_ats = collections.defaultdict(set)
if a.facts:
    import csv
    csv.field_size_limit(1 << 30)
    p = os.path.join(os.path.dirname(a.facts), 'ats_scripts.csv')
    for r in csv.DictReader(open(p)):
        facts_ats[r['site']].add(bare(r['url']))

sites = sorted(f[:-8] for f in os.listdir(os.path.join(a.runs, 'block')) if f.endswith('.json.gz'))
errs = []
per_site = {}
for site in sites:
    v, b = load('cdp', site), load('block', site)
    if not ok(v) or not ok(b):
        continue
    page = b['nav']['final_url']
    ph = urlsplit(page).hostname or ''
    ats = ats_urls(b, facts_ats[site])
    vmsgs = {norm(e['text'].split('\n')[0]) for e in v.get('exceptions', [])}
    vacts, bacts = activity(top_events(v)), activity(top_events(b))
    t0 = nav_wall(b)
    ms = milestones(b)
    seen = set()
    new = []
    for e in b.get('exceptions', []):
        k = norm(e['text'].split('\n')[0])
        key = (k, bare(e.get('url') or ''))
        if k in vmsgs or key in seen:
            continue
        seen.add(key)
        new.append(e)
    site_errs = []
    for e in new:
        url = e.get('url') or next((f['url'] for f in e.get('stack', []) if f.get('url')), '')
        u = bare(url)
        host = urlsplit(url).hostname or ''
        if not url:
            kind = 'unknown'
        elif u == bare(page):
            kind = 'inline_1p'
        elif u in ats:
            kind = 'ats'
        elif CMP_RE.search(url):
            kind = 'cmp'
        elif site1(host) == site1(ph):
            kind = 'external_1p'
        else:
            kind = 'external_3p'
        cross = bool(host) and host != ph
        msg = e['text'].split('\n')[0]
        full = e['text']
        if re.search(r'is not defined', full):
            cause = 'missing_global'
        elif re.search(r'is not a function|is not a constructor|Cannot read propert(y|ies) of (undefined|null)|undefined is not an object', full):
            cause = 'missing_member'
        elif re.search(r'in promise', full) or re.search(r'Failed to fetch|Load failed|NetworkError|error loading script|Failed to load|ChunkLoadError|Loading chunk', full, re.I):
            cause = 'failed_load'
        else:
            cause = 'other'
        asyncs = [f.get('async') for f in e.get('stack', []) if f.get('async')]
        trig = 'sync_eval'
        if asyncs:
            x = asyncs[0]
            trig = 'promise' if x in ('await', 'Promise.then', 'Promise.catch', 'Promise.finally', 'Promise.resolve', 'async function') else 'timer' if 'setTimeout' in x or 'setInterval' in x or 'requestAnimationFrame' in x or 'requestIdleCallback' in x else 'event' if x else 'other'
            if trig == 'other' or trig == 'event':
                trig = 'event' if re.match(r'^[a-z]+$', x) else 'other'
        elif 'in promise' in msg:
            trig = 'promise'
        t = (e['t'] - t0) if t0 else None
        phase = None
        if t is not None and ms:
            dcl, ld = ms.get('dcl'), ms.get('load')
            ta = e['t']
            phase = 'before_dcl' if dcl and ta < dcl else 'dcl_to_load' if ld and ta < ld else 'after_load'
        va, ba = vacts.get(u, collections.Counter()), bacts.get(u, collections.Counter())
        vtot, btot = sum(va.values()), sum(ba.values())
        rec = {'site': site, 'msg': msg[:160], 'full': full[:300], 'script': u[:160], 'kind': kind, 'cross_origin': cross,
               'cause': cause, 'trigger': trig, 'async': asyncs[:3], 't': round(t) if t is not None else None, 'phase': phase,
               'act_vanilla': dict(va), 'act_block': dict(ba),
               'lost_listeners': max(0, va['listeners'] - ba['listeners']), 'activity_drop': (vtot - btot) / vtot if vtot else None}
        errs.append(rec)
        site_errs.append(rec)
    # site-level: non-ATS scripts that lost >=50% of their activity (with >=5 actions in vanilla)
    truncated = []
    for s_, va in vacts.items():
        if s_ in ats or CMP_RE.search(s_):
            continue
        vt = sum(va.values())
        bt = sum(bacts.get(s_, collections.Counter()).values())
        if vt >= 5 and bt <= 0.5 * vt:
            truncated.append({'script': s_[:160], 'vanilla': vt, 'block': bt, 'lost_listeners': max(0, va['listeners'] - bacts.get(s_, collections.Counter())['listeners'])})
    trunc_noise = []
    x = load('ext', site)
    if ok(x):
        xacts = activity(top_events(x))
        for s_, va in vacts.items():
            if s_ in ats or CMP_RE.search(s_):
                continue
            vt = sum(va.values()); xt = sum(xacts.get(s_, collections.Counter()).values())
            if vt >= 5 and xt <= 0.5 * vt:
                trunc_noise.append(s_)
    per_site[site] = {'has_ext': ok(x), 'truncated_noise': len(trunc_noise),'n_new_errors': len(site_errs), 'truncated_scripts': truncated,
                      'error_scripts_truncated': sorted({r['script'] for r in site_errs if r['activity_drop'] is not None and r['activity_drop'] >= 0.5})}

# ------------------------------------------------------------- summary
N = len(per_site)
S = {'sites': N, 'sites_with_new_errors': sum(1 for x in per_site.values() if x['n_new_errors']), 'new_errors': len(errs)}
C = lambda key, rows=errs: dict(collections.Counter(r[key] for r in rows).most_common())
S['by_cause'] = C('cause'); S['by_trigger'] = C('trigger'); S['by_kind'] = C('kind'); S['by_phase'] = C('phase')
S['cross_origin_share'] = round(sum(r['cross_origin'] for r in errs) / len(errs), 3) if errs else None
ts = [r['t'] for r in errs if r['t'] is not None]
S['t_ms'] = {'p25': sorted(ts)[len(ts) // 4], 'p50': st.median(ts), 'p75': sorted(ts)[3 * len(ts) // 4]} if ts else None
# consequence: did the throwing (non-ATS) script lose activity?
nonats = [r for r in errs if r['kind'] not in ('ats', 'unknown')]
withv = [r for r in nonats if r['activity_drop'] is not None]
S['thrower_nonats'] = len(nonats)
S['thrower_had_activity_in_vanilla'] = len(withv)
S['thrower_lost_ge50pct_activity'] = sum(1 for r in withv if r['activity_drop'] >= 0.5)
S['thrower_lost_listeners'] = sum(1 for r in withv if r['lost_listeners'] > 0)
S['sites_with_truncated_nonats_script'] = sum(1 for x in per_site.values() if x['truncated_scripts'])
E_ = [x for x in per_site.values() if x['has_ext']]
S['noise_floor'] = {'sites_with_ext_visit': len(E_), 'sites_truncated_vanilla_vs_ext': sum(1 for x in E_ if x['truncated_noise']),
                    'sites_truncated_vanilla_vs_block': sum(1 for x in E_ if x['truncated_scripts'])}
S['sites_with_truncated_script_that_threw'] = sum(1 for x in per_site.values() if x['error_scripts_truncated'])
S['sites_errors_only_no_truncation'] = sum(1 for x in per_site.values() if x['n_new_errors'] and not x['error_scripts_truncated'])
# cause x consequence
cc = collections.defaultdict(lambda: [0, 0])
for r in withv:
    cc[r['cause']][0] += 1
    cc[r['cause']][1] += r['activity_drop'] >= 0.5
S['cause_vs_truncation'] = {k: {'errors': v[0], 'thrower_truncated': v[1]} for k, v in cc.items()}
S['examples_truncated'] = [{k: r[k] for k in ('site', 'msg', 'script', 'kind', 'cause', 'trigger', 't', 'act_vanilla', 'act_block')}
                           for r in withv if r['activity_drop'] >= 0.5][:25]
print(json.dumps({k: v for k, v in S.items() if k != 'examples_truncated'}, indent=1))
if a.out:
    json.dump({'summary': S, 'errors': errs, 'sites': per_site}, open(a.out, 'w'), indent=1)

# ------------------------------------------------------------- lost interaction handlers
# (element, event type) pairs that a non-ATS script made interactive in vanilla but not under block.
ATS_UI = re.compile(r'(^|[\s#._-])(ad|ads|adv|advert\w*|dfp|gpt|banner|sponsor\w*|sticker-banner)([\s._-]|$)|google_ads|adsbygoogle|adfox|taboola|trc_|outbrain|teads|criteo|onetrust|ot-|optanon|didomi|cookiebot|axeptio|qc-cmp|sp_message|cmp|consent|cookie|gdpr|privacy|attentive|klaviyo|ShadowRoot|CookieStore|category-filter-handler|hosts-groups|/plugin/plugin/|axept\.io|yastatic\.net/partner-code', re.I)
INTER = {'click', 'submit', 'input', 'change', 'keydown', 'keyup', 'mousedown', 'touchstart', 'pointerdown', 'focus'}


def handlers(v, ats):
    out = {}
    for e in top_events(v):
        if e.get('kind') != 'listen' or e.get('type') not in INTER:
            continue
        w = bare(e.get('who') or '')
        if not w or w in ats or CMP_RE.search(w) or 'ats_hooks' in w:
            continue
        el = e.get('el') or {}
        tgt = f"{el.get('tag')}#{el.get('eid') or ''}.{(el.get('cls') or '').split(' ')[0]}" if el else e.get('target')
        out[(str(tgt), e['type'])] = w
    return out


H = {'sites': 0, 'sites_lost_handlers': 0, 'sites_lost_handlers_noise': 0, 'lost_pairs': 0, 'noise_pairs': 0}
lost_by_script = collections.Counter()
examples = []
for site in per_site:
    v, b, x = load('cdp', site), load('block', site), load('ext', site)
    if not ok(x):
        continue
    ats = ats_urls(b, facts_ats[site])
    hv, hb, hx = handlers(v, ats), handlers(b, ats), handlers(x, ats)
    H['sites'] += 1
    lost = {k: w for k, w in hv.items() if k not in hb and k in hx}  # stable in both unblocked visits, gone under block
    ui = {k: w for k, w in lost.items() if ATS_UI.search(k[0]) or ATS_UI.search(w)}
    lost = {k: w for k, w in lost.items() if k not in ui}
    H['ats_ui_pairs'] = H.get('ats_ui_pairs', 0) + len(ui)
    noise = {k for k in hv if k not in hx and not ATS_UI.search(k[0])}
    H['lost_pairs'] += len(lost)
    H['noise_pairs'] += len(noise)
    if lost:
        H['sites_lost_handlers'] += 1
        for k, w in lost.items():
            lost_by_script[re.sub(r'^https?://', '', w)[:80]] += 1
        examples.append((site, len(lost), sorted({re.sub(r'^https?://', '', w)[:70] for w in lost.values()})[:3], sorted(lost)[:4]))
    if noise:
        H['sites_lost_handlers_noise'] += 1
S['lost_handlers'] = H
S['lost_handlers_top_scripts'] = lost_by_script.most_common(30)
S['lost_handlers_examples'] = sorted(examples, key=lambda e: -e[1])[:40]
print(json.dumps(H, indent=1))
for e in S['lost_handlers_examples'][:40]:
    print(e)
if a.out:
    json.dump({'summary': S, 'errors': errs, 'sites': per_site}, open(a.out, 'w'), indent=1)
