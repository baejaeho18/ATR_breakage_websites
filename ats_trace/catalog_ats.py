#!/usr/bin/env python3
"""ATS case catalog: every blocked ATS resource and every breakage case, with pattern, source and chain.

Part 1 (all crawled sites with usable cdp+block visits): what is blocked, who loads it (chain),
and which non-ATS code depends on it (global reads of undefined ATS globals, load/error handlers
on blocked scripts, errors naming an ATS global).

Part 2 (sites whose label says the block visit broke, see extract_all.py): each (site, signal) is
assigned one pattern P1..P20 from the evidence in the block visit, with the implicated blocked
resource (culprit), the consumer code location and the loader chain of the culprit. Restoration
by tactic is joined from eval_shadow.py output.

Output: --out catalog.jsonl (one row per site-signal case), --summary catalog.md, --exemplars exemplars.jsonl
"""
import argparse, collections, gzip, json, os, re
from urllib.parse import urlsplit

ap = argparse.ArgumentParser()
ap.add_argument('--runs', required=True)
ap.add_argument('--labels', required=True)   # all.jsonl
ap.add_argument('--cases', required=True)    # cases.jsonl
ap.add_argument('--eval', required=True)     # eval.jsonl
ap.add_argument('--out', required=True)
ap.add_argument('--summary', required=True)
ap.add_argument('--exemplars', required=True)
ap.add_argument('--prevalence', required=True)  # per-site prevalence rows (jsonl)
ap.add_argument('--descendants', required=True)  # vanilla descendants of blocked scripts: written if --desc-class is absent
ap.add_argument('--desc-class', default=None)    # classify_urls.mjs output for --descendants
a = ap.parse_args()

HERE = os.path.dirname(os.path.abspath(__file__))
ATS_GLOBALS = re.findall(r"'([\w$]+)'", open(os.path.join(HERE, 'lib/ats_globals.mjs')).read().split('[', 1)[1])
ATS_RE = re.compile(r'(?<![\w$.])(' + '|'.join(re.escape(g) for g in sorted(ATS_GLOBALS, key=len, reverse=True)) + r')(?![\w$])')
TYPEERR = re.compile(r'is not defined|is not a function|is not a constructor|of undefined|of null')
CMP = re.compile(r'cookielaw|onetrust|didomi|consensu|cookiebot|quantcast|usercentrics|trustarc|sourcepoint|privacy-mgmt|sp-prod|axeptio|iubenda|cookieyes|termly|osano|cookie-script|consentmanager|__tcfapi|__cmp|__gpp|Optanon|OneTrust', re.I)
TAGMGR = re.compile(r'googletagmanager\.com/gtm\.js|googletagmanager\.com/gtag/js|tiqcdn\.com/utag|adobedtm\.com|ensighten|tagcommander|tag\.aticdn|segment\.(com|io)/analytics\.js|tagmanager', re.I)
ADVIDEO = re.compile(r'imasdk|ima3|/ima/|videojs-ads|vjs.*ads|freewheel|fwmrm|spotx|springserve|jwpltx|aniview|connatix|primis|vidazoo|imasdk\.googleapis|doubleclick\.net/instream|pubads\.g\.doubleclick\.net/gampad/ads|vast', re.I)
ANTIAB = re.compile(r'ad ?-?block|adblock|ad blocker|disable.{0,30}(block|extension)|whitelist|allowlist|bloqueur|werbeblocker|reklam engel|bloqueador|blocco|adblocker|광고 ?차단|広告ブロック|блокировщик|ad-?free', re.I)
FRAMEWORK = re.compile(r'hydrat|Minified React error|_next/static|__NEXT|nuxt|ChunkLoadError|Loading chunk', re.I)
SUBMIT = re.compile(r'^(form|input|button)\|.*(submit|search|send|subscribe|newsletter|login|signin)', re.I)
AD_IMG = re.compile(r'(^|[./-])(ad|ads|adserver|adimg|banner)s?[./-]|doubleclick|googlesyndication|valuecommerce|a8\.net|moshimo|affiliate|rakuten.*(ad|hb)', re.I)

PATTERNS = {
    'P1': '페이지 가림(anti-flicker)이 풀리지 않음',
    'P2': '동의(CMP) 신호·UI 의존',
    'P3': '레이아웃·광고 자리 의존',
    'P4': 'ATS 전역 미정의로 초기화 중단',
    'P5': '로드 콜백 사슬 (onload/require)',
    'P6': 'ATS 로더(태그 매니저·광고 로더) 하위 트리 소실',
    'P7': '추적과 기능이 한 스크립트·호스트에 섞임',
    'P8': 'ATS 응답 데이터 의존',
    'P9': '앱 부팅(하이드레이션) 중단',
    'P10': '링크 이동이 추적에 걸림',
    'P11': '폼 제출이 추적에 걸림',
    'P12': '클릭 핸들러 중간 throw',
    'P13': '광고 SDK에 묶인 미디어 재생',
    'P14': '결제·로그인 서버 검증 (측정 안 됨)',
    'P15': '전송 전용, 무해',
    'P16': '콘솔 에러만 남음',
    'P17': '정적 자원(이미지·폰트·임베드) 누락',
    'P18': '느려짐 (타임아웃 대기)',
    'P19': '광고 차단 감지 벽',
    'P20': '문서·이동 자체 차단',
    'P?': '증거 부족 (기능 깨짐, 원인 미확정)',
}


def load(m, site):
    p = os.path.join(a.runs, m, site + '.json.gz')
    try:
        return json.load(gzip.open(p)) if os.path.exists(p) else None
    except Exception:
        return None


def ok(v):
    n = (v or {}).get('nav') or {}
    return bool(v) and not v.get('error') and not n.get('error') and (n.get('status') or 0) < 400


def bare(u):
    return (u or '').split('#')[0]


TWO = {'co.uk', 'com.au', 'co.jp', 'com.br', 'ne.jp', 'or.jp', 'co.kr', 'com.tr', 'com.mx', 'co.in', 'com.cn', 'co.za', 'com.ar', 'com.tw', 'co.nz', 'org.uk', 'ac.uk', 'gov.uk', 'com.pl', 'com.ua', 'com.sg', 'co.il', 'co.id', 'com.vn', 'com.my', 'com.hk', 'com.es', 'net.au'}


def reg(host):
    host = (host or '').lower().strip('.')
    p = host.split('.')
    if len(p) >= 3 and '.'.join(p[-2:]) in TWO:
        return '.'.join(p[-3:])
    return '.'.join(p[-2:])


def host(u):
    try:
        return urlsplit(u).hostname or ''
    except Exception:
        return ''


def events(v):
    out = []
    for h in v.get('hooks') or []:
        s = h.get('snap')
        if isinstance(s, dict) and (s.get('meta') or {}).get('is_top'):
            out.extend(s.get('events') or [])
    return out


def state(v):
    st = v.get('state') or {}
    for m in ('scrolled', 'settle', 'load'):
        s = st.get(m)
        if s and not s.get('err') and not s.get('timeout'):
            return s
    return {}


labels = {}
for l in open(a.labels):
    d = json.loads(l)
    labels[d['site']] = d['signals']
cases = collections.defaultdict(list)
for l in open(a.cases):
    d = json.loads(l)
    cases[d['site']].append(d)
evals = {}
for l in open(a.eval):
    d = json.loads(l)
    evals[d['site']] = d

sites = sorted(f[:-8] for f in os.listdir(os.path.join(a.runs, 'block')) if f.endswith('.json.gz'))
GLOBAL_ATS = collections.Counter()   # registrable domains blocked on any site (pass 1)
for site in sites:
    B = load('block', site)
    if ok(B):
        for r in {reg(host(x['url'])) for x in B.get('blocked') or []}:
            GLOBAL_ATS[r] += 1
ATS_DOM = {r for r, n in GLOBAL_ATS.items() if r}
DESC_ATS = None
if a.desc_class and os.path.exists(a.desc_class):
    DESC_ATS = {}
    for l in open(a.desc_class):
        d = json.loads(l)
        DESC_ATS[d['url']] = d['category']
desc_out = None if DESC_ATS is not None else open(a.descendants, 'w')
COLL_S = collections.Counter()     # sites with non-ATS descendants of a blocked script (vanilla chain)
COLL_H = collections.Counter()     # host of those descendants -> sites
DEPTH = collections.Counter()      # chain depth of blocked scripts in vanilla (ATS ancestors)
VLOADER = collections.Counter()
VLOADER_S = collections.defaultdict(set)

P = collections.Counter()          # prevalence counters (site-level)
REQ_T = collections.Counter()      # blocked requests by type
REQ_C = collections.Counter()      # by category
HOST_S = collections.Counter()     # registrable domain -> sites
LOADER = collections.Counter()     # loader class of blocked scripts (requests)
LOADER_S = collections.defaultdict(set)
DEP_G = collections.Counter()      # ATS global -> sites where non-ATS code reads it undefined
DEP_KIND = collections.Counter()
ROWS = []
EX = collections.defaultdict(list)
prev_out = open(a.prevalence, 'w')


def loader_class(chain, site_host, blocked_regs):
    if not chain:
        return 'unknown'
    last = chain[-1] or ''
    h = host(last)
    if TAGMGR.search(last):
        return 'tag manager'
    if CMP.search(last):
        return 'CMP'
    if reg(h) in blocked_regs and reg(h) != reg(site_host):
        return 'other ATS'
    if reg(h) == reg(site_host):
        return 'page/1p' if len(chain) == 1 else '1p script'
    return '3p (non-ATS)'


for site in sites:
    B = load('block', site)
    V = load('cdp', site)
    if ok(V) and not ok(B) and (labels.get(site) or {}).get('N_nav'):
        ev_ = evals.get(site) or {}
        rest = {m: (ev_.get('restored') or {}).get(m, {}).get('N_nav') for m in ('fixed', 'stub', 'late', 'shadow')} if 'N_nav' in (ev_.get('label') or {}) else None
        bl = [x['url'] for x in (B or {}).get('blocked') or [] if x.get('type') == 'document']
        row = {'site': site, 'signal': 'N_nav', 'pattern': 'P20', 'why': 'block visit failed to load', 'weak': False, 'init_errors': [], 'first': 'load', 'fixed_label': labels[site]['N_nav'].get('fixed'),
               'culprit': bl[:3], 'errors': [], 'deps': [], 'cmp_blocked': [], 'tm_blocked': [], 'chains': {}, 'restored': rest, 'n_blocked': len((B or {}).get('blocked') or []), 'nav_error': ((B or {}).get('nav') or {}).get('error') or ((B or {}).get('nav') or {}).get('status')}
        ROWS.append(row)
        EX['P20'].append((1, row))
    if not (ok(B) and ok(V)):
        continue
    P['sites'] += 1
    site_host = host((B.get('nav') or {}).get('final_url') or B.get('url'))
    blocked = B.get('blocked') or []
    bset = {bare(x['url']) for x in blocked}
    bregs = {reg(host(x['url'])) for x in blocked}
    bhosts = {host(x['url']) for x in blocked}
    if blocked:
        P['sites_blocked'] += 1
    for x in blocked:
        REQ_T[x.get('type') or '?'] += 1
        REQ_C[x.get('category') or '?'] += 1
    for r in bregs:
        HOST_S[r] += 1
    if any((x.get('type') == 'script') for x in blocked):
        P['sites_blocked_script'] += 1
    ev = events(B)
    # loader chain of each blocked script
    chain_of = {}
    for e in ev:
        if e.get('kind') in ('set_src', 'insert_resource'):
            u = bare(e.get('url') or (e.get('el') or {}).get('src'))
            if u in bset and u not in chain_of:
                chain_of[u] = e.get('chain') or ([e['who']] if e.get('who') else [])
    for x in blocked:
        if x.get('type') != 'script':
            continue
        u = bare(x['url'])
        if u not in chain_of:
            # fall back to the network initiator stack
            for n in B.get('net') or []:
                if n.get('ev') == 'req' and bare(n.get('url')) == u:
                    st = (n.get('initiator') or {}).get('stack') or []
                    urls = []
                    for f in reversed(st):
                        if f.get('url') and (not urls or urls[-1] != f['url']):
                            urls.append(f['url'])
                    chain_of[u] = urls or ([(B.get('nav') or {}).get('final_url') or ''] if (n.get('initiator') or {}).get('type') == 'parser' else [])
                    break
        lc = loader_class(chain_of.get(u), site_host, bregs)
        LOADER[lc] += 1
        LOADER_S[lc].add(site)
    # dependency edges from non-ATS code
    deps = []
    for e in ev:
        who = e.get('who') or ''
        if reg(host(who)) in bregs and reg(host(who)) != reg(site_host):
            continue
        if e.get('kind') == 'global_read' and e.get('defined') is False and e.get('g') in ATS_GLOBALS and e.get('g') not in ('dataLayer',):
            deps.append(('global_read', e['g'], who, e.get('loc'), e.get('cur')))
        elif e.get('kind') == 'load_handler' and bare(e.get('src')) in bset:
            deps.append(('load_handler', bare(e.get('src')), who, e.get('loc'), e.get('cur')))
    errs = []
    vt = {(x.get('text') or '').split('\n')[0] for x in V.get('exceptions') or []}
    for x in B.get('exceptions') or []:
        t = (x.get('text') or '').split('\n')[0]
        if t in vt:
            continue
        st = [f for f in x.get('stack') or [] if f.get('url') and f['url'] != '__ats_hooks__']
        cons = st[0] if st else {'url': x.get('url'), 'line': x.get('line'), 'col': None}
        if reg(host(cons.get('url'))) in bregs and reg(host(cons.get('url'))) != reg(site_host):
            continue
        errs.append({'msg': t, 'url': cons.get('url'), 'line': cons.get('line'), 'col': cons.get('col'), 'fetch': 'atsFetch' in (x.get('text') or '') or 'Failed to fetch' in t})
        m = ATS_RE.search(t)
        if m and TYPEERR.search(t):
            deps.append(('error', m.group(1), cons.get('url'), f"{cons.get('line')}:{cons.get('col')}", None))
    # vanilla (cdp) provenance: loader and depth of each blocked script, and what else it loaded
    vch = {}
    for e in events(V):
        if e.get('kind') in ('set_src', 'insert_resource'):
            u = bare(e.get('url') or (e.get('el') or {}).get('src'))
            if u and u.startswith('http') and u not in vch:
                vch[u] = [c for c in (e.get('chain') or []) if c and c.startswith('http')]
    for x in blocked:
        if x.get('type') != 'script':
            continue
        u = bare(x['url'])
        ch = vch.get(u)
        if ch is None:
            continue
        lc = loader_class(ch, site_host, ATS_DOM - {reg(site_host)})
        VLOADER[lc] += 1
        VLOADER_S[lc].add(site)
        DEPTH[min(sum(1 for c in ch if reg(host(c)) in ATS_DOM and reg(host(c)) != reg(site_host)), 3)] += 1
    coll = set()
    vurl = (V.get('nav') or {}).get('final_url') or V.get('url')
    for u, ch in vch.items():
        if any(bare(c) in bset for c in ch) and u not in bset:
            if desc_out:
                desc_out.write(json.dumps({'url': u, 'src': vurl}) + '\n')
            elif DESC_ATS.get(u) is None and reg(host(u)):
                coll.add(reg(host(u)))
    if coll:
        COLL_S['sites'] += 1
        for r in coll:
            COLL_H[r] += 1
    for k, g, *_ in deps:
        DEP_KIND[k] += 1
    for g in {d[1] for d in deps if d[0] in ('global_read', 'error')}:
        DEP_G[g] += 1
    if deps:
        P['sites_dep'] += 1
    prev_out.write(json.dumps({'site': site, 'n_blocked': len(blocked), 'regs': sorted(bregs), 'deps': deps[:20], 'broken': site in labels and bool(labels[site])}) + '\n')

    # ---------------- breakage cases ----------------
    lab = labels.get(site)
    if lab is None:
        continue
    P['sites_labelled'] += 1
    if blocked and not lab:
        P['sites_blocked_unbroken'] += 1
        continue
    if not lab:
        continue
    s = state(B)
    sv = state(V)
    doc = s.get('doc') or {}
    hidden = doc.get('html_opacity') == 0 or doc.get('body_opacity') == 0 or doc.get('html_vis') == 'hidden' or doc.get('body_vis') == 'hidden' or doc.get('hide_class')
    ov_txt = ' '.join((o.get('text') or '') + ' ' + (o.get('k') or '') for o in s.get('overlays') or [])
    ov_txt_v = ' '.join((o.get('text') or '') for o in sv.get('overlays') or [])
    antiab = bool(ANTIAB.search(ov_txt)) and not ANTIAB.search(ov_txt_v)
    cmp_blocked = [u for u in bset if CMP.search(u)]
    cmp_err = [e for e in errs if CMP.search(e['msg'])]
    tm_blocked = [u for u in bset if TAGMGR.search(u)]
    advid = [u for u in bset if ADVIDEO.search(u)]
    ad_blocked = [x['url'] for x in blocked if x.get('category') == 'ads' and x.get('type') in ('script', 'stylesheet', 'fetch', 'xhr')]
    fetch_err = [e for e in errs if e['fetch']]
    fw_err = [e for e in errs if FRAMEWORK.search(e['msg']) or FRAMEWORK.search(e.get('url') or '')]
    g_err = [d for d in deps if d[0] in ('error', 'global_read')]
    lh = [d for d in deps if d[0] == 'load_handler']
    req_err = [e for e in errs if 'Script error for' in e['msg'] or 'require' in e['msg'].lower()]
    vev = events(V)
    # provenance of handler owners in the vanilla visit (to see tag-manager-injected code)
    vchain = {}
    for e in vev:
        if e.get('kind') in ('set_src', 'insert_resource'):
            u = bare(e.get('url') or (e.get('el') or {}).get('src'))
            if u and u not in vchain:
                vchain[u] = e.get('chain') or []
    cs = cases.get(site, [])
    ie = [c for c in cs if c['kind'] == 'init_error']
    ie_f3 = [c for c in ie if 'F3' in (c.get('type') or [])]
    ie_f2 = [c for c in ie if 'F2' in (c.get('type') or [])]
    ie_fetch = [c for c in ie if 'Failed to fetch' in (c.get('msg') or '')]

    def culprit_for(pat):
        if pat == 'P1':
            return [u for u in bset if re.search(r'optimize|vwo|optimizely|adobedtm|target|abtasty|kameleoon|convert|googletagmanager', u, re.I)][:3]
        if pat == 'P2':
            return (cmp_blocked or [])[:3]
        if pat in ('P4',):
            return [d[1] for d in g_err][:3]
        if pat == 'P5':
            return [d[1] for d in lh][:3]
        if pat == 'P7':
            return [bare(c.get('who')) for c in cs if 'F6' in (c.get('type') or [])][:3]
        if pat == 'P6':
            own = [bare(x) for c in cs for x in (vchain.get(bare(c.get('who'))) or []) if bare(x) in bset]
            return (own or tm_blocked)[:3]
        if pat == 'P13':
            return advid[:3]
        return []

    for sig, v in lab.items():
        pat, why, weak = None, '', False
        if sig == 'N_nav':
            pat, why = 'P20', 'document or redirect URL is on a list'
        elif sig == 'G_gate' or (sig == 'V_blank' and hidden):
            if antiab:
                pat, why = 'P19', 'overlay text asks to disable the ad blocker'
            elif hidden:
                pat, why = 'P1', 'html/body hidden (opacity/visibility/hide class)'
            elif cmp_blocked or cmp_err:
                pat, why = 'P2', 'CMP blocked or CMP API error'
            elif ad_blocked:
                pat, why = 'P19', 'gate without wall text; ad script blocked (bait/egress check)'
            else:
                pat, why = 'P2', 'overlay/scroll lock without CMP evidence (weak)'
        elif sig in ('V_layout', 'V_pixels', 'V_blank'):
            pat, why = 'P3', 'layout/pixels differ'
        elif sig == 'P_perf':
            pat, why = 'P18', 'FCP/LCP/CLS worse'
        elif sig == 'M_media':
            pat, why = ('P13', 'ad video SDK blocked') if advid else ('P17', 'player missing, no ad SDK evidence')
        elif sig in ('M_images', 'V_fonts'):
            pat, why = 'P17', 'resource missing'
        elif sig == 'M_embeds':
            pat, why = ('P2', 'embed lost, CMP blocked') if (cmp_blocked or cmp_err) else ('P17', 'embed lost')
        elif sig in ('L_placeholder', 'C_content'):
            if fetch_err:
                pat, why = 'P8', 'non-ATS code failed to fetch ATS data'
            elif tm_blocked:
                pat, why = 'P6', 'content lost, tag manager blocked'
            else:
                pat, why = 'P8', 'content/spinner differs (weak)'
        elif sig == 'E_error':
            others = [k for k in lab if k not in ('E_error',)]
            pat, why = ('P16', 'new error only, nothing else breaks') if not others else ('P4' if ie_f3 else ('P5' if (ie_f2 or req_err) else 'P16'), 'error accompanying other breakage')
        elif sig == 'F_func':
            fc = [c for c in cs if c['kind'] in ('element', 'link')]
            kinds = collections.Counter()
            for c in fc:
                if c['kind'] == 'link':
                    kinds['P10'] += 1
                elif 'F6' in (c.get('type') or []):
                    kinds['P7'] += 1
                elif c.get('how') == 'handler_no_effect':
                    kinds['P11' if SUBMIT.search(c.get('key') or '') else 'P12'] += 1
                else:
                    who = bare(c.get('who'))
                    ch = vchain.get(who) or []
                    if who and any(bare(x) in bset for x in ch):
                        kinds['P6'] += 1   # the handler owner was loaded by a script that block mode blocks
                    elif fw_err and (c.get('key') or '').startswith(('body', 'html', 'div|__next', 'div|app', 'div|root')):
                        kinds['P9'] += 1
                    elif ie_f3 or [d for d in deps if d[0] == 'error']:
                        kinds['P4'] += 1
                    elif ie_f2 or req_err:
                        kinds['P5'] += 1
                    elif fetch_err or ie_fetch:
                        kinds['P8'] += 1
                    elif lh:
                        kinds['P5~'] += 1
                    elif g_err:
                        kinds['P4~'] += 1
                    elif tm_blocked and not who:
                        kinds['P6'] += 1
                    else:
                        kinds['P?'] += 1
            if kinds:
                strong = [k for k, _ in kinds.most_common() if not k.endswith('~') and k != 'P?']
                pat = strong[0] if strong else kinds.most_common(1)[0][0].rstrip('~')
                weak = not strong
                why = 'element/link cases: ' + ', '.join(f'{k}×{n}' for k, n in kinds.most_common())
            else:
                pat, why = 'P?', 'no case rows'
        else:
            pat, why = 'P?', sig
        ev_ = evals.get(site)
        rest = None
        if ev_ and sig in (ev_.get('label') or {}):
            rest = {m: (ev_.get('restored') or {}).get(m, {}).get(sig) for m in ('fixed', 'stub', 'late', 'shadow')}
        if 'weak' in why:
            weak = True
        row = {'site': site, 'signal': sig, 'pattern': pat, 'why': why, 'weak': weak, 'init_errors': [{'msg': c.get('msg'), 'type': c.get('type'), 'script': c.get('script'), 'full': (c.get('full') or '')[:600]} for c in ie[:4]], 'first': v.get('first'), 'fixed_label': v.get('fixed'),
               'culprit': culprit_for(pat), 'errors': errs[:4], 'deps': deps[:6], 'cmp_blocked': cmp_blocked[:3], 'tm_blocked': tm_blocked[:2],
               'chains': {u: chain_of.get(u) for u in (culprit_for(pat) or [])[:3] if u in chain_of},
               'restored': rest, 'n_blocked': len(blocked)}
        ROWS.append(row)
        # exemplar score: concrete consumer location
        score = 0
        if errs and any(e.get('line') is not None for e in errs):
            score += 2
        if deps:
            score += 2
        if row['chains']:
            score += 1
        if rest and any(rest.values()):
            score += 1
        EX[pat].append((score, row))

prev_out.close()
if desc_out:
    desc_out.close()
with open(a.out, 'w') as f:
    for r in ROWS:
        f.write(json.dumps(r) + '\n')
with open(a.exemplars, 'w') as f:
    for pat, lst in EX.items():
        seen = set()
        for sc, r in sorted(lst, key=lambda x: -x[0]):
            if r['site'] in seen:
                continue
            seen.add(r['site'])
            f.write(json.dumps({'pattern': pat, 'score': sc, **r}) + '\n')
            if len(seen) >= 8:
                break

# ---------------- summary ----------------
def pc(n, d):
    return f'{n:,} / {d:,} ({100 * n / d:.1f}%)' if d else f'{n:,} / 0'


S = P['sites']
L = ['# ATS case catalog (v4, interim)', '',
     f"- sites with usable vanilla (cdp) and block visits: {S:,}",
     f"- sites where at least one ATS request is blocked: {pc(P['sites_blocked'], S)}",
     f"- sites where at least one ATS script is blocked: {pc(P['sites_blocked_script'], S)}",
     f"- sites where non-ATS code depends on a blocked ATS (reads an undefined ATS global, waits on load/error of a blocked script, or throws naming an ATS global): {pc(P['sites_dep'], S)}",
     f"- labelled sites (cdp and ext agree, see all.md): {P['sites_labelled']:,}; blocked but no breakage (P15 only): {pc(P['sites_blocked_unbroken'], P['sites_labelled'])}",
     '', '## 1. What is blocked', '', '| request type | blocked requests |', '|---|---|']
T = sum(REQ_T.values())
for k, n in REQ_T.most_common(10):
    L.append(f'| {k} | {pc(n, T)} |')
L += ['', '| category | blocked requests |', '|---|---|']
for k, n in REQ_C.most_common():
    L.append(f'| {k} | {pc(n, T)} |')
L += ['', '| blocked domain (top 30) | sites |', '|---|---|']
for k, n in HOST_S.most_common(30):
    L.append(f'| {k} | {pc(n, S)} |')
L += ['', '## 2. Who loads the blocked scripts (immediate loader of each blocked script request)', '', '| loader | blocked script requests | sites |', '|---|---|---|']
TL = sum(LOADER.values())
for k, n in LOADER.most_common():
    L.append(f'| {k} | {pc(n, TL)} | {pc(len(LOADER_S[k]), S)} |')
L += ['', 'Same, measured in the vanilla visit (provenance of the scripts that block mode blocks):', '', '| loader in vanilla | blocked script requests | sites |', '|---|---|---|']
TV = sum(VLOADER.values())
for k, n in VLOADER.most_common():
    L.append(f'| {k} | {pc(n, TV)} | {pc(len(VLOADER_S[k]), S)} |')
L += ['', '| ATS ancestors above a blocked script (vanilla chain) | blocked script requests |', '|---|---|']
TDp = sum(DEPTH.values())
for k in sorted(DEPTH):
    L.append(f"| {k if k < 3 else '3+'} | {pc(DEPTH[k], TDp)} |")
L += ['', f"- sites where a blocked script, in the vanilla visit, loads non-ATS code (collateral: never loads under block): {pc(COLL_S['sites'], S)}", '', '| collateral non-ATS domain (top 20) | sites |', '|---|---|']
for k, n in COLL_H.most_common(20):
    L.append(f'| {k} | {pc(n, S)} |')
L += ['', '## 3. Non-ATS code that depends on a blocked ATS', '', '| evidence kind | occurrences |', '|---|---|']
TD = sum(DEP_KIND.values())
for k, n in DEP_KIND.most_common():
    L.append(f'| {k} | {pc(n, TD)} |')
L += ['', '| ATS global read undefined or named in an error (top 20) | sites |', '|---|---|']
for k, n in DEP_G.most_common(20):
    L.append(f'| {k} | {pc(n, S)} |')

L += ['', '## 4. Breakage cases by pattern', '',
      'A case is one (site, signal) from the label. Pattern is assigned from evidence in the block visit (see catalog_ats.py). Restoration columns are over the cases that are in the real-time evaluation set (eval.jsonl).', '',
      '| pattern | cases | sites | first: load / settle·scrolled / interaction | restored: fixed | stub | late | shadow swap | any tactic |', '|---|---|---|---|---|---|---|---|---|']
BP = collections.defaultdict(list)
for r in ROWS:
    BP[r['pattern']].append(r)
NC = len(ROWS)
NS = len({r['site'] for r in ROWS})
order = sorted(BP, key=lambda k: (k == 'P?', int(k[1:]) if k[1:].isdigit() else 99))
for k in order:
    rs = BP[k]
    sites_k = {r['site'] for r in rs}
    fl = collections.Counter(('load' if r['first'] == 'load' else 'interaction' if r['first'] == 'interaction' else 'later') for r in rs)
    ev_rs = [r for r in rs if r['restored']]
    def rc(m):
        n = sum(1 for r in ev_rs if r['restored'].get(m))
        return pc(n, len(ev_rs)) if ev_rs else '–'
    anyr = sum(1 for r in ev_rs if any(r['restored'].get(m) for m in ('stub', 'late', 'shadow')))
    nweak = sum(1 for r in rs if r.get('weak'))
    L.append(f"| {k} {PATTERNS[k]}{f' (weak {nweak})' if nweak else ''} | {pc(len(rs), NC)} | {pc(len(sites_k), NS)} | {fl['load']} / {fl['later']} / {fl['interaction']} | {rc('fixed')} | {rc('stub')} | {rc('late')} | {rc('shadow')} | {pc(anyr, len(ev_rs)) if ev_rs else '–'} |")
L += ['', f'- cases: {NC:,} on {NS:,} broken sites', '']
L += ['## 5. Signal × pattern', '', '| signal | ' + ' | '.join(order) + ' |', '|---|' + '---|' * len(order)]
SIGP = collections.Counter((r['signal'], r['pattern']) for r in ROWS)
for sg in sorted({r['signal'] for r in ROWS}):
    L.append(f'| {sg} | ' + ' | '.join(str(SIGP[(sg, k)] or '') for k in order) + ' |')
open(a.summary, 'w').write('\n'.join(L) + '\n')
print('\n'.join(L[:12]))
