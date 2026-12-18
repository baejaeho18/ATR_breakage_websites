#!/usr/bin/env python3
"""Real-time detection and current-visit restoration, scored against vanilla labels.

Ground truth (offline only): extract_all.py labels = signals where both unblocked visits
(cdp, ext) agree and block differs. The detectors below see only what a browser that blocks
could see during the visit:

  A. shadow diff : the user's (blocked) page vs a shadow execution of the same page in which
                   ATS code runs but nothing it sends leaves the browser (crawl mode `shadow`).
                   Same page-state tests as the labels, with shadow as the single reference.
  B. block-only  : rules on the blocked visit alone (errors naming ATS globals, handlers on
                   blocked scripts, hidden page / overlays / blank / spinners, dead clicks,
                   broken non-ATS images, failed navigation).

Restoration: for every labelled breakage, does the page under `fixed` (existing fix rules),
`shadow` (show the shadow execution to the user) or `stub` (generic templates, no network)
look like vanilla again (same tests, vanilla references)?

usage: eval_shadow.py --runs RUNS_V4 --shots SHOTS_V4 --labels all.jsonl --cases cases.jsonl --out eval.jsonl --summary eval.md
"""
from linknav import annotate
import argparse, collections, gzip, json, os, re, sys
from urllib.parse import urlsplit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from signals import TESTS, t_embeds, ad_mask, ad_share, pixel_diff  # noqa: E402

try:
    import numpy as np
    from PIL import Image
except Exception:
    np = None

ap = argparse.ArgumentParser()
ap.add_argument('--runs', required=True)
ap.add_argument('--shots')
ap.add_argument('--labels', required=True)
ap.add_argument('--cases')
ap.add_argument('--out', required=True)
ap.add_argument('--summary', required=True)
ap.add_argument('--max-gap', type=float, default=600, help='seconds between block and shadow visit; larger gaps are skipped (page content drifts)')
a = ap.parse_args()

MODES = ['cdp', 'ext', 'block', 'fixed', 'shadow', 'stub']
OPT = ['late']  # added later in the crawl; restoration reported over the sites that have it
FIX = ['fixed', 'stub', 'late', 'shadow']
FIXNAME = {'fixed': 'fixed (lists)', 'stub': 'stub (templates, 0 ms, no network)', 'late': 'late (re-run blocked scripts in place at load+1 s, egress faked)', 'shadow': 'shadow swap (ATS code from the start, egress faked)'}
MOMENTS = ['load', 'settle', 'scrolled']
HERE = os.path.dirname(os.path.abspath(__file__))
ATS_GLOBALS = re.findall(r"'([\w$]+)'", open(os.path.join(HERE, 'lib/ats_globals.mjs')).read().split('[', 1)[1])
ATS_RE = re.compile(r'(?<![\w$.])(' + '|'.join(re.escape(g) for g in sorted(ATS_GLOBALS, key=len, reverse=True)) + r')(?![\w$])')
ATS_UI = re.compile(r'(^|[\s#|._-])(ad|ads|adv|advert\w*|adhesion|dfp|gpt|banner|sponsor\w*)([\s|._-]|$)|google_ads|adsbygoogle|adfox|taboola|trc_|outbrain|teads|criteo|onetrust|ot-|optanon|didomi|cookiebot|axeptio|qc-cmp|sp_message|cmp|consent|cookie|gdpr|privacy|attentive|klaviyo|/plugin/plugin/|sbn-branding|grippy|exp-ui__sticky|playBtn|video-label|^ins\||/plugin/library/|primis|ex\.co/|tldw|permutive|geniee|pbs|axept\.io|yastatic\.net/partner-code', re.I)
TYPEERR = re.compile(r'is not defined|is not a function|is not a constructor|of undefined|of null|Script error for|Failed to fetch|dynamic import|Loading chunk')
bare = lambda u: (u or '').split('#')[0].split('?')[0]


def load(m, f):
    p = os.path.join(a.runs, m, f)
    try:
        return annotate(json.load(gzip.open(p))) if os.path.exists(p) else None
    except Exception:
        return None


def ok(v):
    n = (v or {}).get('nav') or {}
    return bool(v) and not v.get('error') and not n.get('error') and (n.get('status') or 0) < 400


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


def shot(m, site):
    if not (a.shots and np):
        return None
    p = os.path.join(a.shots, m, site + '.jpg')
    try:
        return np.asarray(Image.open(p).convert('L').resize((96, 64)), dtype=np.float32) if os.path.exists(p) else None
    except Exception:
        return None


def good(s):
    return s and not s.get('err') and not s.get('timeout')


def events(v):
    out = []
    for h in v.get('hooks') or []:
        s = h.get('snap')
        if isinstance(s, dict) and (s.get('meta') or {}).get('is_top'):
            out.extend(s.get('events') or [])
    return out


def final_host(v):
    return urlsplit(((v or {}).get('nav') or {}).get('final_url') or '').hostname


# ---------------- detector A: shadow diff (single reference) ----------------
def shadow_detect(Sh, B, blocked_hosts, im_s, im_b, blocked=frozenset()):
    out = {}
    if ok(Sh) and not ok(B):
        out['N_nav'] = 'load'
        return out
    if ok(Sh) and final_host(Sh) and final_host(B) and final_host(Sh) != final_host(B):
        out['N_nav'] = 'load'
        return out
    ss, sb = Sh.get('state') or {}, B.get('state') or {}
    for name, fn in TESTS + [('M_embeds', None)]:
        at = []
        for mo in MOMENTS:
            r, b = ss.get(mo), sb.get(mo)
            if not (good(r) and good(b)):
                continue
            hit = t_embeds(r, r, b, blocked_hosts)[0] if name == 'M_embeds' else fn(r, r, b)[0]
            if hit:
                at.append(mo)
        if at and (at != ['load'] or name == 'P_perf'):
            out[name] = at[0]
    if im_s is not None and im_b is not None and good(ss.get('settle')):
        dd = pixel_diff(im_s, im_b, ad_mask(ss['settle'].get('grid'))) if ad_share(ss['settle'].get('grid')) < 0.1 else None
        if dd is not None and dd >= 15:
            out['V_pixels'] = 'settle'
    ps = {r['key']: r for r in ((Sh.get('probe') or {}).get('results') or []) if r.get('key')}
    pb = {r['key']: r for r in ((B.get('probe') or {}).get('results') or []) if r.get('key')}
    # skip handlers owned by ATS code (the tracker's own click listener runs only in shadow);
    # the label applies the same exclusion (extract_cases.is_ats_who)
    own = lambda r: not (bare(r.get('who')) in blocked or ATS_UI.search(r.get('who') or ''))
    if any(works(r) and not works(pb.get(k)) and not ATS_UI.search(k) and own(r) for k, r in ps.items()):
        out['F_func'] = 'interaction'
    ls, lb = (Sh.get('probe') or {}).get('link'), (B.get('probe') or {}).get('link')
    if link_ok(ls) and link_ok(lb, ls) is False:
        out['F_func'] = 'interaction'
    return out


# ---------------- detector B: block-only rules ----------------
def block_detect(B, blocked):
    out = {}
    if not ok(B):
        out['B_nav'] = 'load'
        return out
    st = (B.get('state') or {})
    s = st.get('scrolled') if good(st.get('scrolled')) else st.get('settle')
    blocked_hosts = {urlsplit(u).hostname for u in blocked}
    # errors in non-ATS code naming an ATS global, or of the missing-dependency kind
    for e in B.get('exceptions') or []:
        url = e.get('url') or next((x.get('url') for x in e.get('stack') or [] if x.get('url')), '') or ''
        if bare(url) in blocked:
            continue
        t = (e.get('text') or '').split('\n')[0]
        if ATS_RE.search(t) and TYPEERR.search(t):
            out['B_err_ats'] = 'load'
        elif TYPEERR.search(t):
            out['B_err_type'] = 'load'
    ev = events(B)
    if any(x.get('kind') == 'load_handler' and bare(x.get('src')) in blocked for x in ev):
        out['B_onload_blocked'] = 'load'
    if good(s):
        d = s.get('doc') or {}
        if d.get('html_opacity') == 0 or d.get('body_opacity') == 0 or d.get('html_vis') == 'hidden' or d.get('body_vis') == 'hidden' or d.get('hide_class'):
            out['B_hidden'] = 'settle'
        if d.get('scroll_lock') or max([o['area'] for o in (s.get('overlays') or []) if not ATS_UI.search(o.get('k') or '')] + [0]) >= 0.3:
            out['B_gate'] = 'settle'
        g = s.get('grid') or []
        dom = collections.Counter(g).most_common(1)[0][1] / len(g) if g else 0
        if (s.get('blank_ratio') or 0) >= 0.6 or dom >= 0.8:
            out['B_blank'] = 'settle'
        if ((s.get('placeholders') or {}).get('n') or 0) >= 2:
            out['B_spinner'] = 'settle'
        im = s.get('images') or {}
        bs = [u for u in im.get('broken_src') or [] if (urlsplit(u).hostname or '') not in blocked_hosts]
        if im.get('in_view_broken', 0) >= 1 and bs:
            out['B_img'] = 'settle'
    for r in (B.get('probe') or {}).get('results') or []:
        if r.get('found') and r.get('n_handlers') and not works(r) and not ATS_UI.search(r.get('key') or ''):
            out['B_deadclick'] = 'interaction'
        if r.get('threw') and not ATS_UI.search(r.get('key') or ''):
            out['B_deadclick'] = 'interaction'
    lb = (B.get('probe') or {}).get('link')
    if lb and lb.get('found') and not lb.get('navigated'):
        out['B_deadlink'] = 'interaction'
    return out


# ---------------- restoration of a labelled signal under mode X ----------------
def restored(name, lab, V, X, site, cases, blocked_hosts, im):
    if name == 'N_nav':
        return ok(V[X]) and final_host(V[X]) == final_host(V['cdp'])
    if not ok(V[X]):
        return False
    if name == 'F_func':
        PX = {r['key']: r for r in ((V[X].get('probe') or {}).get('results') or []) if r.get('key')}
        for c in cases:
            if c['kind'] == 'element' and not works(PX.get(c['key'])):
                return False
            if c['kind'] == 'link' and not link_ok((V[X].get('probe') or {}).get('link'), (V['cdp'].get('probe') or {}).get('link')):
                return False
        return True
    if name == 'V_pixels':
        if im.get(X) is None:
            return None
        g = [(V[m].get('state') or {}).get('settle') or {} for m in ('cdp', 'ext')]
        cells = ad_mask(g[0].get('grid'), g[1].get('grid'))
        noise = pixel_diff(im['cdp'], im['ext'], cells) if ad_share(g[0].get('grid'), g[1].get('grid')) < 0.1 else None
        if noise is None:
            return None
        return min(pixel_diff(im['cdp'], im[X], cells), pixel_diff(im['ext'], im[X], cells)) < max(12.0, 2.5 * noise)
    u1, u2, x = [(V[m].get('state') or {}).get('settle') for m in ('cdp', 'ext', X)]
    if not (good(u1) and good(u2) and good(x)):
        return None
    fn = dict(TESTS).get(name)
    r = t_embeds(u1, u2, x, blocked_hosts) if name == 'M_embeds' else fn(u1, u2, x)
    return not r[0]


labels = {}
for l in open(a.labels):
    r = json.loads(l)
    labels[r['site']] = r['signals']
cases = collections.defaultdict(list)
if a.cases and os.path.exists(a.cases):
    for l in open(a.cases):
        c = json.loads(l)
        if c['kind'] in ('element', 'link'):
            cases[c['site']].append(c)

S = collections.Counter()
rows = []
for f in sorted(os.listdir(os.path.join(a.runs, 'shadow'))):
    if not f.endswith('.json.gz'):
        continue
    V = {m: load(m, f) for m in MODES + OPT}
    if any(V[m] is None for m in MODES):
        continue
    site = V['cdp'].get('site') or f[:-8]
    if site not in labels:
        continue
    if abs((V['shadow'].get('started') or 0) - (V['block'].get('started') or 0)) / 1000 > a.max_gap:
        S['skipped_gap'] += 1
        continue
    S['sites'] += 1
    if not ok(V['shadow']):
        S['shadow_failed'] += 1
    lab = {k: v for k, v in labels[site].items() if k != 'E_error'}
    blocked = {bare(b['url']) for b in V['block'].get('blocked', [])}
    bh = {urlsplit(u).hostname or '' for u in blocked}
    im = {m: shot(m, site) for m in ('cdp', 'ext', 'block', 'shadow', 'stub', 'fixed', 'late')}
    A = shadow_detect(V['shadow'], V['block'], bh, im['shadow'], im['block'], blocked) if ok(V['shadow']) else {}
    Bd = block_detect(V['block'], blocked)
    # first-visit operating mode: the user sees the neutralized (shadow) page; only in-page monitors run on it
    sh_fake = {bare(x['url']) for x in V['shadow'].get('blocked') or [] if x.get('action') == 'fake'}
    Ms = block_detect(V['shadow'], sh_fake)
    res = {}
    for X in FIX:
        if V.get(X) is not None:
            res[X] = {k: restored(k, v, V, X, site, cases[site], bh, im) for k, v in lab.items()}
    sb = V['shadow'].get('blocked') or []
    egress = {'run': sum(1 for x in sb if x.get('action') == 'run'), 'fake': sum(1 for x in sb if x.get('action') == 'fake')}
    rows.append({'site': site, 'label': lab, 'shadow_det': A, 'block_det': Bd, 'shadow_monitor': Ms, 'restored': res, 'shadow_ok': ok(V['shadow']), 'stub_ok': ok(V['stub']), 'late_ok': ok(V['late']) if V.get('late') else None,
                 'shadow_requests': egress, 'gap_s': round(((V['shadow'].get('started') or 0) - (V['block'].get('started') or 0)) / 1000)})

with open(a.out, 'w') as fo:
    for r in rows:
        fo.write(json.dumps(r) + '\n')

pc = lambda n, d: f'{n} / {d} ({100 * n / d:.1f}%)' if d else f'{n} / 0'
N = len(rows)
pos = [r for r in rows if r['label']]
L = ['# Real-time detection (shadow / block-only) and current-visit restoration', '',
     f'- sites with labels and all six modes: {N}; labelled broken (any kind except error-only): {pc(len(pos), N)}',
     f"- shadow visit failed to load: {pc(S['shadow_failed'], N)}",
     f"- skipped: block and shadow visits more than {a.max_gap:.0f} s apart (backfilled; page content drifts): {S['skipped_gap']}", '']


def prf(pred, truth, rows_):
    tp = sum(1 for r in rows_ if pred(r) and truth(r))
    fp = sum(1 for r in rows_ if pred(r) and not truth(r))
    fn = sum(1 for r in rows_ if not pred(r) and truth(r))
    return tp, fp, fn


def line(name, pred, truth, rows_=None):
    rows_ = rows_ if rows_ is not None else rows
    tp, fp, fn = prf(pred, truth, rows_)
    p = f'{tp} / {tp + fp} ({100 * tp / (tp + fp):.1f}%)' if tp + fp else '-'
    rc = f'{tp} / {tp + fn} ({100 * tp / (tp + fn):.1f}%)' if tp + fn else '-'
    return f'| {name} | {pc(tp + fp, len(rows_))} | {p} | {rc} |'


anyl = lambda r: bool(r['label'])
L += ['## Site level: does the detector flag the site (any kind)?', '',
      '| detector | sites flagged | precision | recall |', '|---|---|---|---|',
      line('A. shadow diff (any signal)', lambda r: bool(r['shadow_det']), anyl),
      line('A. shadow diff, excluding V_pixels / P_perf', lambda r: bool(set(r['shadow_det']) - {'V_pixels', 'P_perf'}), anyl),
      line('B. block-only (any rule)', lambda r: bool(r['block_det']), anyl),
      line('A and B', lambda r: bool(r['shadow_det']) and bool(r['block_det']), anyl),
      line('A or B', lambda r: bool(r['shadow_det']) or bool(r['block_det']), anyl), '']
KINDS = ['N_nav', 'V_blank', 'G_gate', 'V_layout', 'V_pixels', 'C_content', 'M_images', 'M_embeds', 'M_media', 'V_fonts', 'L_placeholder', 'P_perf', 'F_func']
L += ['## Per kind: shadow diff signal vs the same label', '', '| kind | label sites | shadow flagged | precision | recall |', '|---|---|---|---|---|']
for k in KINDS:
    tp, fp, fn = prf(lambda r: k in r['shadow_det'], lambda r: k in r['label'], rows)
    L.append(f"| {k} | {tp + fn} | {tp + fp} | {pc(tp, tp + fp) if tp + fp else '-'} | {pc(tp, tp + fn) if tp + fn else '-'} |")
BR = ['B_nav', 'B_err_ats', 'B_err_type', 'B_onload_blocked', 'B_hidden', 'B_gate', 'B_blank', 'B_spinner', 'B_img', 'B_deadclick', 'B_deadlink']
L += ['', '## Block-only rules vs "site broken (any kind)"', '', '| rule | sites flagged | precision | recall |', '|---|---|---|---|']
for k in BR:
    L.append(line(k, lambda r, k=k: k in r['block_det'], anyl))
first = collections.Counter(min((v for v in r['shadow_det'].values()), key=lambda m: ['load', 'settle', 'scrolled', 'interaction'].index(m)) for r in pos if r['shadow_det'])
L += ['', '## When the shadow diff first flags a broken site', '', '| moment | sites |', '|---|---|'] + [f'| {m} | {pc(first[m], sum(first.values()))} |' for m in ['load', 'settle', 'scrolled', 'interaction']]

L += ['', '## Current-visit restoration of labelled breakage', '',
      'A signal counts as restored when the page under that mode passes the same test against the two vanilla visits.', '',
      '| kind | label sites | ' + ' | '.join(FIXNAME[X] for X in FIX) + ' |', '|---|---|' + '---|' * len(FIX)]
for k in KINDS:
    rs = [r for r in pos if k in r['label']]
    cells = []
    for X in FIX:
        v = [r['restored'][X].get(k) for r in rs if X in r['restored']]
        cells.append(pc(sum(1 for x in v if x), sum(1 for x in v if x is not None)))
    L.append(f'| {k} | {len(rs)} | ' + ' | '.join(cells) + ' |')
site_rest = lambda r, X: X in r['restored'] and all(r['restored'][X].get(k) for k in r['label'])
L += ['', '| site fully restored (all its kinds) | sites |', '|---|---|']
for X in FIX:
    rs = [r for r in pos if X in r['restored']]
    L.append(f'| {FIXNAME[X]} | {pc(sum(1 for r in rs if site_rest(r, X)), len(rs))} |')
rs = [r for r in pos if 'late' in r['restored']]
L.append(f"| stub, then late if still broken (no swap) | {pc(sum(1 for r in rs if site_rest(r, 'stub') or site_rest(r, 'late')), len(rs))} |")
L.append(f"| stub, late, or shadow swap | {pc(sum(1 for r in rs if site_rest(r, 'stub') or site_rest(r, 'late') or site_rest(r, 'shadow')), len(rs))} |")
nb = [r for r in rows if not r['label']]
for X in ('stub', 'late', 'shadow'):
    xs = [r for r in nb if r.get(X + '_ok') is not None]
    L.append(f"| {X} fails to load on a site that is fine under block (new breakage) | {pc(sum(1 for r in xs if r[X + '_ok'] is False), len(xs))} |")

# ---- first-visit operating mode: neutralize by default, then only in-page monitors (no second page, no vanilla)
nr = [r for r in rows if r['shadow_ok'] and (not r['label'] or 'shadow' in r['restored'])]
resid = lambda r: bool(r['label']) and not site_rest(r, 'shadow')
L += ['', '## First-visit mode: user sees the neutralized page; in-page monitors look for what is still broken', '',
      f"- sites: {len(nr)}; still broken on the neutralized page (any labelled kind not restored by shadow): {pc(sum(1 for r in nr if resid(r)), len(nr))}", '',
      '| monitor on the neutralized page | sites flagged | precision | recall |', '|---|---|---|---|',
      line('any monitor', lambda r: bool(r.get('shadow_monitor')), resid, nr)]
for k in sorted({k for r in nr for k in r.get('shadow_monitor') or {}}):
    L.append(line(k, lambda r, k=k: k in (r.get('shadow_monitor') or {}), resid, nr))
L.append(line('any monitor except errors / onload', lambda r: bool({k for k in r.get('shadow_monitor') or {} if k not in ('B_err_type', 'B_onload_blocked')}), resid, nr))
eg = [r['shadow_requests'] for r in rows if r['shadow_ok']]
tot_run, tot_fake = sum(e['run'] for e in eg), sum(e['fake'] for e in eg)
L += ['', f'- shadow: ATS requests fetched (code: script/stylesheet/frame, sent without Referer/Cookie): {pc(tot_run, tot_run + tot_fake)}; answered locally (never sent): {pc(tot_fake, tot_run + tot_fake)}']
gaps = sorted(r['gap_s'] for r in rows)
if gaps:
    L.append(f'- time between block and shadow visit of a site: median {gaps[len(gaps) // 2]} s (sites crawled before shadow existed were backfilled later; their page content may have changed)')
open(a.summary, 'w').write('\n'.join(L) + '\n')
print('\n'.join(L))
