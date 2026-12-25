#!/usr/bin/env python3
"""P3: how much tracking each mode still lets out (identifier leakage), same sites, same method.

Three passes per mode (runs_p3/a1, a2, b1): profile A first visit, profile A second visit (storage
carried over), profile B first visit. A token is a USER IDENTIFIER of (site, mode) when it
  - is 8..200 chars, not a timestamp, not a URL/path fragment of the page,
  - leaves the browser in both A visits (stable for one user), and
  - never appears in B's visit (differs between users).
Only requests that actually went to the network count (CDP requestWillBeSentExtraInfo exists).
Sources of tokens: query values, path segments, POST bodies, the real Cookie header.

Per mode:
  ATS requests that left / with Cookie / with Referer (Referer = the page URL leaks to the ATS)
  sites where an identifier reaches an ATS domain; to a third party at all; to the first party
  identifier synced: one identifier sent to >= 2 different third-party domains
  stored identifiers: cookies / localStorage values that are identifiers (1p vs 3p cookie domain)
usage: p3_eval.py --runs /home/user/atr_data/runs_p3 --out reports/p3/p3.md
"""
import argparse, collections, gzip, json, os, re, time
from urllib.parse import urlsplit, parse_qsl, unquote

ap = argparse.ArgumentParser()
ap.add_argument('--runs', default='/home/user/atr_data/runs_p3')
ap.add_argument('--units', default='/home/user/atr_data/pred_units.jsonl')
ap.add_argument('--modes', default='cdp,block,shadow,pre0')
ap.add_argument('--out', required=True)
a = ap.parse_args()
MODES = a.modes.split(',')

def reg(h):
    p = (h or '').split('.')
    return '.'.join(p[-3:]) if len(p) > 2 and len(p[-1]) == 2 and p[-2] in ('co', 'com', 'ne', 'or', 'ac', 'go') else '.'.join(p[-2:])
ATS = {json.loads(l)['svc'] for l in open(a.units)}
NOW = time.time()
TOK = re.compile(r'[A-Za-z0-9._\-]{8,200}')
def is_ts(t):
    if t.isdigit() and len(t) in (10, 13):
        x = int(t) / (1000 if len(t) == 13 else 1)
        return abs(x - NOW) < 3 * 365 * 86400
    return False
def tokens(s):
    out = set()
    for t in TOK.findall(unquote(s or '')):
        t = t.strip('.-_')
        if len(t) < 8 or is_ts(t) or len(set(t)) < 4 or re.fullmatch(r'[a-z]+', t) or '.' in t and re.fullmatch(r'[\w\-]+(\.[\w\-]+)+', t) and not re.search(r'\d{4}', t): continue
        out.add(t)
    return out
def req_tokens(url, body, cookie):
    sp = urlsplit(url)
    t = set()
    for k, v in parse_qsl(sp.query, keep_blank_values=True): t |= tokens(v)
    for seg in sp.path.split('/'): t |= tokens(seg) if re.search(r'\d', seg) else set()
    if body: t |= tokens(re.sub(r'[{}\[\]":,&=;]', ' ', body))
    if cookie:
        for kv in cookie.split(';'):
            if '=' in kv: t |= tokens(kv.split('=', 1)[1])
    return t

def load(p, m, s):
    f = os.path.join(a.runs, p, m, s + '.json.gz')
    try: return json.load(gzip.open(f))
    except Exception: return None

def visit(v, site):
    """-> list of (dest reg domain, is_ats, has_cookie, has_ref, tokens) for requests that left"""
    url = {x['id']: x['url'] for x in v.get('net') or [] if x.get('ev') == 'req'}
    body = collections.defaultdict(str)
    for x in v.get('post') or []: body[x['id']] += x['body']
    out = []
    for x in v.get('xinfo') or []:
        u = url.get(x['id'])
        if not u or not u.startswith('http'): continue
        d = reg(urlsplit(u).hostname)
        out.append((d, d in ATS and d != reg(site), bool(x.get('cookie')), bool(x.get('ref')), req_tokens(u, body.get(x['id']), x.get('cookie'))))
    for x in v.get('clean') or []:  # SHADOW_CLEAN: fetched outside the browser, no cookie, no referer
        d = reg(urlsplit(x['url']).hostname)
        out.append((d, d in ATS and d != reg(site), False, False, req_tokens(x['url'], None, None)))
    return out
def stored(v):
    st = v.get('leak_store') or {}
    return [(c['d'].lstrip('.'), c['v']) for c in st.get('cookies') or []] + [('(localStorage)', x) for x in (st.get('ls') or {}).values()]

sites = sorted(f[:-8] for f in os.listdir(os.path.join(a.runs, 'b1', MODES[0])) if f.endswith('.json.gz'))
R = {m: collections.defaultdict(list) for m in MODES}
n_sites = collections.Counter()
for s in sites:
    for m in MODES:
        A1, A2, B1 = load('a1', m, s), load('a2', m, s), load('b1', m, s)
        if not (A1 and A2 and B1) or any((v.get('nav') or {}).get('error') or v.get('error') for v in (A1, A2, B1)): continue
        n_sites[m] += 1
        r = R[m]
        q1, q2, qb = visit(A1, s), visit(A2, s), visit(B1, s)
        allb = set().union(*(x[4] for x in qb)) if qb else set()
        for _, val in stored(B1): allb |= tokens(val)
        t2 = set().union(*(x[4] for x in q2)) if q2 else set()
        ids = {t for x in q1 for t in x[4] if t in t2 and t not in allb}
        ats = [x for x in q1 if x[1]]
        r['ats_req'].append(len(ats)); r['ats_cookie'].append(sum(x[2] for x in ats)); r['ats_ref'].append(sum(x[3] for x in ats))
        site1p = reg(s)
        to_ats = {t for x in q1 if x[1] for t in x[4] & ids}
        to_3p = {t for x in q1 if x[0] != site1p for t in x[4] & ids}
        to_1p = {t for x in q1 if x[0] == site1p for t in x[4] & ids}
        dests = collections.defaultdict(set)
        for x in q1:
            if x[0] != site1p:
                for t in x[4] & ids: dests[t].add(x[0])
        r['id_ats'].append(bool(to_ats)); r['id_3p'].append(bool(to_3p)); r['id_1p'].append(bool(to_1p))
        r['n_id_ats'].append(len(to_ats)); r['sync'].append(any(len(d) >= 2 for d in dests.values()))
        st2 = set()
        for _, val in stored(A2): st2 |= tokens(val)
        sid = [(d, t) for d, val in stored(A1) for t in tokens(val) if t in st2 and t not in allb]
        r['stored_1p'].append(any(d == '(localStorage)' or reg(d) == site1p for d, _ in sid)); r['stored_3p'].append(any(d != '(localStorage)' and reg(d) != site1p for d, _ in sid))

f = lambda xs: f'{sum(xs):,} / {len(xs):,} ({100*sum(xs)/len(xs):.1f}%)' if xs else '–'
tot = lambda m, k: sum(R[m][k])
L = ['# P3 추적 차단 측정: 모드별 식별자 유출', '',
     'Sites per mode (all three passes loaded): ' + ', '.join(f'{m} {n_sites[m]:,}' for m in MODES), '',
     '| 지표 | ' + ' | '.join(MODES) + ' |', '|---|' + '---|' * len(MODES)]
L.append('| 브라우저 밖으로 나간 ATS 요청 (합계) | ' + ' | '.join(f'{tot(m, "ats_req"):,}' for m in MODES) + ' |')
L.append('| └ Cookie 달고 나감 | ' + ' | '.join(f'{tot(m, "ats_cookie"):,} ({100*tot(m, "ats_cookie")/max(1, tot(m, "ats_req")):.1f}%)' for m in MODES) + ' |')
L.append('| └ Referer(페이지 주소) 달고 나감 | ' + ' | '.join(f'{tot(m, "ats_ref"):,} ({100*tot(m, "ats_ref")/max(1, tot(m, "ats_req")):.1f}%)' for m in MODES) + ' |')
for lab, k in [('사용자 식별자가 ATS 도메인에 도달한 사이트', 'id_ats'), ('식별자가 제3자에 도달한 사이트', 'id_3p'), ('식별자가 1p 서버로 나간 사이트', 'id_1p'),
               ('식별자 동기화(같은 값이 제3자 2곳 이상)', 'sync'), ('1p 저장소에 식별자 저장 (쿠키·localStorage)', 'stored_1p'), ('3p 쿠키에 식별자 저장', 'stored_3p')]:
    L.append(f'| {lab} | ' + ' | '.join(f(R[m][k]) for m in MODES) + ' |')
L += ['', '- 식별자: 같은 사용자 두 방문에서 같고, 다른 사용자 방문에는 없는 8자 이상 값 (쿼리·경로·POST 본문·실제 Cookie 헤더).',
      '- "나간 요청" = CDP requestWillBeSentExtraInfo가 있는 요청. 로컬 가짜 응답과 차단은 나가지 않는다.',
      '- 1p로 나간 식별자에는 사이트 자체 세션 값도 섞인다. vanilla(cdp)와의 차이로 읽는다.']
os.makedirs(os.path.dirname(a.out), exist_ok=True)
open(a.out, 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))
