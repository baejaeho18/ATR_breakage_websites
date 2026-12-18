"""Build one LLM patch input per ATS breakage case (every row of catalog.jsonl).

Only information the browser has during the visit itself goes into `input`:
the blocked requests, their loader chains, the page code that waited on / read / threw
because of them, the runtime detector signals and the in-visit tactics already tried.
The vanilla comparison (what the page should look like) is NOT available in real time;
it is kept apart under `_eval` for scoring only and must not be given to the model.

Code snippets: the crawl stores script hashes, not sources, so the consumer code is fetched
now (--fetch) into a cache and cut around the recorded line:col. It may differ from the
version seen during the crawl; `code.fetched_now` marks this. A real-time client has the
exact source in memory.

usage: llm_inputs.py --catalog C --eval E --cases F --runs R --cache DIR --out O --summary S [--fetch]
"""
import argparse, collections, concurrent.futures as cf, gzip, hashlib, json, os, re, urllib.request
from urllib.parse import urlsplit

ap = argparse.ArgumentParser()
for k in ('catalog', 'eval', 'cases', 'runs', 'cache', 'out', 'summary'):
    ap.add_argument('--' + k, required=True)
ap.add_argument('--fetch', action='store_true')
a = ap.parse_args()
CODE_T = {'script', 'sub_frame', 'subdocument', 'stylesheet', 'document', 'main_frame'}
W = 400


def load(m, site):
    p = os.path.join(a.runs, m, site + '.json.gz')
    try:
        return json.load(gzip.open(p)) if os.path.exists(p) else None
    except Exception:
        return None


def bare(u):
    return (u or '').split('#')[0]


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


def clean_chain(c):
    out = []
    for u in c or []:
        if u and not u.startswith('__ats') and (not out or out[-1] != u):
            out.append(u)
    return out


def cpath(u):
    return os.path.join(a.cache, hashlib.md5(u.encode()).hexdigest())


def fetch(u):
    p = cpath(u)
    if os.path.exists(p):
        return
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={'Accept-Encoding': 'identity'}), timeout=20) as r:
            b = r.read(3_000_000)
        open(p, 'wb').write(b)
    except Exception as e:
        open(p + '.err', 'w').write(str(e)[:200])
        open(p, 'wb').write(b'')


def snippet(u, loc, needle=None):
    """code around line:col (1-based), or around the first occurrence of needle"""
    if not u or u.startswith('__ats') or not u.startswith('http'):
        return None
    p = cpath(u)
    if not os.path.exists(p) or os.path.getsize(p) == 0:
        return {'url': u, 'loc': loc, 'code': None, 'why': 'not fetched' if not os.path.exists(p) else 'fetch failed'}
    t = open(p, encoding='utf-8', errors='replace').read()
    code = None
    if loc and re.match(r'^\d+:\d+$', str(loc)):
        ln, col = map(int, str(loc).split(':'))
        L = t.split('\n')
        if 0 < ln <= len(L):
            s = L[ln - 1]
            if col - 1 <= len(s):
                code = s[max(0, col - 1 - W):col - 1] + '⟦HERE⟧' + s[col - 1:col - 1 + W]
    how = 'line:col'
    if (code is None or (needle and needle not in code)) and needle:
        i = t.find(needle)
        if i >= 0:
            code, how = t[max(0, i - W):i] + '⟦HERE⟧' + t[i:i + W], 'search:' + needle
    return {'url': u, 'loc': loc, 'code': code, 'how': how if code else None, 'fetched_now': True}


cat = [json.loads(l) for l in open(a.catalog)]
EV = {}
for l in open(a.eval):
    r = json.loads(l)
    EV[r['site']] = r
FC = collections.defaultdict(list)
for l in open(a.cases):
    r = json.loads(l)
    FC[r['site']].append(r)

# ---- pass 1: per-site runtime facts from the block visit, and the code URLs we need
SITE = {}
need = set()
for site in sorted({r['site'] for r in cat}):
    B = load('block', site)
    if not B:
        continue
    page = (B.get('nav') or {}).get('final_url') or B.get('url')
    blocked = B.get('blocked') or []
    ev = events(B)
    bset = {bare(x['url']) for x in blocked}
    chain = {}
    for e in ev:
        if e.get('kind') in ('set_src', 'insert_resource'):
            u = bare(e.get('url') or (e.get('el') or {}).get('src'))
            if u in bset and u not in chain:
                chain[u] = (e.get('chain') or ([e['who']] if e.get('who') else [])) + [u]
    for x in blocked:
        u = bare(x['url'])
        if u in chain or x.get('type') not in CODE_T:
            continue
        for n in B.get('net') or []:
            if n.get('ev') == 'req' and bare(n.get('url')) == u:
                ini = n.get('initiator') or {}
                urls = []
                for f in reversed(ini.get('stack') or []):
                    if f.get('url') and (not urls or urls[-1] != f['url']):
                        urls.append(f['url'])
                chain[u] = (urls or ([page] if ini.get('type') == 'parser' else [])) + [u]
                break
    SITE[site] = {'page': page, 'blocked': blocked, 'chain': chain,
                  'n_requests': sum(1 for n in B.get('net') or [] if n.get('ev') == 'req'),
                  'exceptions': [(x.get('text') or '')[:300] for x in B.get('exceptions') or []][:10]}
    if page:
        need.add(page)

for r in cat:
    for d in r.get('deps') or []:
        u = d[4] if d[4] and str(d[4]).startswith('http') else d[2]
        if u and str(u).startswith('http'):
            need.add(u)
    for e in r.get('init_errors') or []:
        for m in re.finditer(r'\((https?://[^\s)]+?):(\d+):(\d+)\)', e.get('full') or ''):
            need.add(m.group(1))
for s, L in FC.items():
    for c in L:
        if c.get('who', '').startswith('http'):
            need.add(c['who'])

os.makedirs(a.cache, exist_ok=True)
if a.fetch:
    todo = [u for u in need if not os.path.exists(cpath(u))]
    with cf.ThreadPoolExecutor(16) as ex:
        list(ex.map(fetch, todo))

# ---- pass 2: one input per case
STAT = collections.Counter()
PAT = collections.Counter()
PAT_OK = collections.Counter()
with open(a.out, 'w') as out:
    for r in cat:
        site, sig = r['site'], r['signal']
        S = SITE.get(site)
        if not S:
            STAT['no_block_record'] += 1
            continue
        E = EV.get(site)
        blocked = S['blocked']
        code_b = [x for x in blocked if x.get('type') in CODE_T]
        types = collections.Counter(x.get('type') or '?' for x in blocked)
        cul = [bare(u) for u in (r.get('culprit') or [])]
        consumers = []
        for e in r.get('init_errors') or []:
            frames = re.findall(r'\((https?://[^\s)]+?):(\d+):(\d+)\)', e.get('full') or '')
            fr = next(((u, f'{l}:{c}') for u, l, c in frames if host(u) not in {host(x['url']) for x in blocked}), None)
            consumers.append({'kind': 'error', 'msg': (e.get('msg') or '')[:200], 'error_type': e.get('type'),
                              'at': snippet(fr[0], fr[1]) if fr else None})
        seen = set()
        for d in r.get('deps') or []:
            k = (d[0], d[1], d[3])
            if k in seen:
                continue
            seen.add(k)
            u = d[4] if d[4] and str(d[4]).startswith('http') else d[2]
            consumers.append({'kind': d[0], 'target': d[1], 'by': d[2] or d[4],
                              'at': snippet(u, d[3], needle=d[1] if d[0] == 'global_read' else None)})
        dead = []
        if sig == 'F_func':
            # what the user clicked and what failed: known in the visit (the click and its outcome)
            for c in FC.get(site, [])[:6]:
                dead.append({'kind': 'dead_' + c['kind'], 'element': c.get('key'), 'href': c.get('href'), 'how': c.get('how'),
                             'err': c.get('err'), 'handler': c.get('who'), 'at': None})
        consumers = dead + consumers[:max(2, 8 - len(dead))]
        det = None
        if E:
            det = {'shadow_diff': E.get('shadow_det') or {}, 'block_rules': E.get('block_det') or {}}
        tried = None
        if E and E.get('restored'):
            tried = {m: (v or {}).get(sig) for m, v in E['restored'].items() if m != 'fixed'}
        inp = {
            'case_id': f'{site}#{sig}',
            'site': site, 'page_url': S['page'],
            'pattern_hint': r['pattern'], 'pattern_weak': r.get('weak'),
            'runtime_symptoms': det,
            'blocked_code': [{'url': x['url'], 'type': x.get('type'), 'category': x.get('category'), 'filter': x.get('filter'),
                              'chain': clean_chain(S['chain'].get(bare(x['url']))), 'suspect': bare(x['url']) in cul}
                             for x in sorted(code_b, key=lambda x: bare(x['url']) not in cul)][:12],
            'blocked_other': dict(types - collections.Counter({t: types[t] for t in CODE_T})),
            'tag_manager_blocked': r.get('tm_blocked'), 'cmp_blocked': r.get('cmp_blocked'),
            'consumers': consumers,
            'new_errors': (r.get('errors') or [])[:6],
            'tried_in_visit': tried,
        }
        lab = (E or {}).get('label', {}).get(sig) if E else None
        rec = {'input': inp, '_eval': {'label_signal': sig, 'label_first': r.get('first'), 'label_detail': (lab or {}).get('detail'),
                                       'restored_by_lists': r.get('fixed_label')}}
        out.write(json.dumps(rec, ensure_ascii=False) + '\n')
        # completeness stats
        STAT['cases'] += 1
        PAT[r['pattern']] += 1
        has_code = any((c.get('at') or {}).get('code') for c in consumers)
        has_chain = any(b['chain'] for b in inp['blocked_code'])
        flagged = bool(det and (det['shadow_diff'] or det['block_rules']))
        sig_flag = bool(det and (sig in det['shadow_diff']))
        for k, v in (('has_blocked_code', bool(code_b)), ('has_suspect', bool(cul)), ('has_chain', has_chain),
                     ('has_consumer', bool(consumers)), ('has_consumer_code', has_code), ('has_runtime_eval', bool(E)),
                     ('site_flagged_at_runtime', flagged), ('signal_flagged_by_shadow', sig_flag),
                     ('has_tried', bool(tried))):
            STAT[k] += v
            if v:
                PAT_OK[(r['pattern'], k)] += 1


def pc(n, d):
    return f'{n:,} / {d:,} ({100 * n / d:.1f}%)' if d else f'{n} / 0'


N = STAT['cases']
E_N = STAT['has_runtime_eval']
L = ['# LLM patch inputs: one per ATS breakage case', '',
     f'- cases: {N:,} (from catalog rows; skipped for missing block record: {STAT["no_block_record"]})',
     '- `input` holds only what the browser knows during the visit. `_eval` (vanilla label) is for scoring only.', '',
     '| field filled | cases |', '|---|---|',
     f'| blocked code request (script/frame/stylesheet) | {pc(STAT["has_blocked_code"], N)} |',
     f'| suspect named (culprit evidence) | {pc(STAT["has_suspect"], N)} |',
     f'| loader chain of a blocked code request | {pc(STAT["has_chain"], N)} |',
     f'| consumer (page code that waited / read / threw) | {pc(STAT["has_consumer"], N)} |',
     f'| consumer code snippet obtained | {pc(STAT["has_consumer_code"], N)} |',
     f'| site has the real-time runs (shadow/stub/late) | {pc(E_N, N)} |',
     f'| of those: site flagged by a runtime detector | {pc(STAT["site_flagged_at_runtime"], E_N)} |',
     f'| of those: this signal flagged by the shadow diff | {pc(STAT["signal_flagged_by_shadow"], E_N)} |',
     f'| of those: in-visit tactic outcomes recorded | {pc(STAT["has_tried"], E_N)} |', '',
     '| pattern | cases | suspect | chain | consumer code |', '|---|---|---|---|---|']
for p, n in sorted(PAT.items(), key=lambda x: -x[1]):
    L.append(f'| {p} | {n:,} | {pc(PAT_OK[(p, "has_suspect")], n)} | {pc(PAT_OK[(p, "has_chain")], n)} | {pc(PAT_OK[(p, "has_consumer_code")], n)} |')
open(a.summary, 'w').write('\n'.join(L) + '\n')
print('\n'.join(L))
