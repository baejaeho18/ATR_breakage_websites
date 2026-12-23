"""Label-noise step 2: does each labelled case trace to a blocked request? (offline, existing runs)

For every (site, signal) case in eval.jsonl labels (E_error excluded) one verdict:
  cause_direct    the lost thing is itself a blocked request (URL or host blocked in the block visit)
  cause_indirect  the lost thing was requested in vanilla by a blocked script/host (initiator blocked)
  no_cause        what was lost is identified, but neither it nor its initiator was blocked
  margin_weak     signal with a noise baseline whose margin over that baseline is small (pixels, perf)
  needs_repeat    the signal has no offline causal evidence; only the repeat visits (step 1) can decide
Also: ats_content = the blocked thing is an ad/tracking product itself (X1), not a site resource.
F_func is left to the re-keyed recrawl (element-key artifact) and marked needs_repeat here.
"""
import json, gzip, re, collections, argparse
from urllib.parse import urlsplit

ap = argparse.ArgumentParser()
ap.add_argument('--an', default='/home/user/atr_data/an_v4')
ap.add_argument('--runs', default='/home/user/atr_data/runs_v4')
ap.add_argument('--out', required=True)
a = ap.parse_args()

host = lambda u: (urlsplit(u).hostname or '') if isinstance(u, str) and '//' in u else ''
def reg(h):
    p = h.split('.')
    return '.'.join(p[-3:]) if len(p) > 2 and len(p[-1]) == 2 and p[-2] in ('co', 'com', 'ne', 'or', 'ac', 'go') else '.'.join(p[-2:])
def load(m, s):
    try: return json.load(gzip.open(f'{a.runs}/{m}/{s}.json.gz'))
    except Exception: return None
MEDIA = re.compile(r'imasdk|ima3|jwplayer|jwpcdn|brightcove|bcove|vjs|videojs|player|brid\.tv|primis|connatix|vidazoo|aniview|teads|dailymotion|vimeo|youtube|jwp|kaltura|ex\.co|avplayer', re.I)
WALL = re.compile(r'adblock|ad-block|ab-|abm|blocker|disable|whitelist|uBO|wall|paywall|cmp|consent|cookie|onetrust|optanon|didomi|sp_message|qc-cmp|fc-|truste', re.I)

E = [json.loads(l) for l in open(f'{a.an}/eval.jsonl')]
rows = []
for e in E:
    s = e['site']; lab = {k: v for k, v in e['label'].items() if k != 'E_error'}
    if not lab: continue
    b = load('block', s); c = load('cdp', s)
    if not b or not c:
        for k in lab: rows.append(dict(site=s, sig=k, v='needs_repeat', why='run missing', ats=None))
        continue
    BL = [x for x in b.get('blocked') or [] if isinstance(x, dict)]
    burls = {x['url'] for x in BL}; bhosts = {host(u) for u in burls}; bregs = {reg(h) for h in bhosts if h}
    cat = {}
    for x in BL: cat.setdefault(host(x['url']), x.get('category'))
    # parents of a request: initiator url + every script url on the initiator stack + whoever made its frame
    made = {f['frame']: ([x.get('url') for x in f.get('made_by') or []], f.get('parent')) for f in c.get('frames') or []}
    par = collections.defaultdict(set); docs = collections.defaultdict(list)
    for r in c.get('net') or []:
        if r.get('ev') != 'req': continue
        ini = r.get('initiator') or {}
        ps = {ini.get('url')} | {x.get('url') for x in ini.get('stack') or []}
        fr, n = r.get('frame'), 0
        while fr in made and n < 6:
            ps |= set(made[fr][0]); fr = made[fr][1]; n += 1
        par[r['url']] |= {x for x in ps if x and x.startswith('http') and x != r['url']}
        if r.get('type') == 'Document': docs[host(r['url'])].append(r['url'])
    def anc(u):
        seen, todo = set(), [u]
        while todo and len(seen) < 200:
            x = todo.pop()
            for p_ in par.get(x, ()):
                if p_ not in seen: seen.add(p_); todo.append(p_)
        return seen
    def trace(u):
        h = host(u)
        if u in burls or h in bhosts: return 'cause_direct', cat.get(h) == 'ads' or None
        hit = [x for x in anc(u) if x in burls or host(x) in bhosts]
        if hit: return 'cause_indirect', cat.get(host(hit[0])) == 'ads' or None
        return 'no_cause', None
    for k, d in lab.items():
        det = d.get('detail') if isinstance(d, dict) else None
        v, why, ats = 'needs_repeat', '', None
        if k == 'M_images':
            src = (det or {}).get('src') or []
            if src:
                t = [trace(u) for u in src]; vs = [x[0] for x in t]
                v = 'cause_direct' if 'cause_direct' in vs else 'cause_indirect' if 'cause_indirect' in vs else 'no_cause'
                ats = any(x[1] for x in t); why = host(src[0])
            else: why = 'no src recorded'
        elif k == 'M_embeds':
            lost = (det or {}).get('lost') or []
            if lost:
                vs = []
                for h in lost:
                    if h in bhosts: vs.append('cause_direct'); ats = ats or cat.get(h) == 'ads'; continue
                    t = [trace(u) for u in docs.get(h, [])]
                    vs.append('cause_indirect' if any(x[0] != 'no_cause' for x in t) else 'no_cause')
                    ats = ats or any(x[1] for x in t)
                v = 'cause_direct' if 'cause_direct' in vs else 'cause_indirect' if 'cause_indirect' in vs else 'no_cause'; why = lost[0]
            else: why = 'no host recorded'
        elif k == 'V_fonts':
            fonts = [r['url'] for r in c.get('net') or [] if r.get('ev') == 'req' and r.get('type') in ('Font', 'Stylesheet')]
            t = [trace(u) for u in fonts]
            v = 'cause_direct' if any(x[0] == 'cause_direct' for x in t) else 'cause_indirect' if any(x[0] == 'cause_indirect' for x in t) else 'no_cause'
            why = ','.join((det or {}).get('fam') or [])[:60]
        elif k == 'M_media':
            m = [u for u in burls if MEDIA.search(u)]
            mi = [u for u in par if MEDIA.search(u) and trace(u)[0] == 'cause_indirect'] if not m else []
            v = 'cause_direct' if m else 'cause_indirect' if mi else 'no_cause'
            why = host(m[0]) if m else host(mi[0]) if mi else 'no media/ad-SDK request blocked or loaded by blocked code'
            ats = bool(m) and any(re.search(r'ima|ads|vast|teads|aniview|vidazoo|connatix|primis|ex\.co', u, re.I) for u in m)
        elif k == 'N_nav':
            doc = c.get('url') or ''; fin = (c.get('nav') or {}).get('final_url') or ''
            if any(u in burls for u in (doc, fin)) or host(fin) in bhosts: v, why = 'cause_direct', 'document blocked'
            else: v, why = 'no_cause', str((det or {}).get('error') or (det or {}).get('final'))[:60]
        elif k == 'P_perf':
            vals = [x for x in (det or {}).values() if isinstance(x, list) and len(x) == 3 and None not in x]
            if not vals: v, why = 'needs_repeat', 'never / cls only'
            else:
                ok = False
                for x, y, z in vals:
                    if z - max(x, y) >= 3 * abs(x - y): ok = True
                v, why = ('needs_repeat' if ok else 'margin_weak'), str(vals[0])
        elif k == 'V_pixels':
            n, df = (det or {}).get('noise'), (det or {}).get('diff')
            v, why = (('needs_repeat' if df >= 5 * max(n, 2.4) else 'margin_weak'), f'diff {df} / noise {n}') if n is not None and df is not None else ('needs_repeat', '')
        elif k == 'V_layout':
            sh = (det or {}).get('ad_share') or 0
            ats = sh >= 0.5; v, why = 'needs_repeat', f'ad_share {sh}'
        elif k == 'G_gate':
            ok_ = (det or {}).get('overlay_k') or []
            ats = any(WALL.search(x) for x in ok_) or None; v, why = 'needs_repeat', ','.join(ok_)[:60]
        rows.append(dict(site=s, sig=k, v=v, why=why, ats=ats))

json.dump(rows, open(a.out.replace('.md', '.json'), 'w'))
N = len(rows); f = lambda k, n: f'{k:,} / {n:,} ({100*k/n:.1f}%)' if n else '–'
V = ['cause_direct', 'cause_indirect', 'no_cause', 'margin_weak', 'needs_repeat']
by = collections.defaultdict(list)
for r in rows: by[r['sig']].append(r)
L = ['# 라벨 잡음 2단계: 원인 연결 검사 (기존 방문 기록, 오프라인)', '',
     f'Cases: {N:,} (eval labels, E_error 제외). Script: ats_trace/noise_step2.py (판정 정의는 docstring).', '',
     '| 신호 | cases | ' + ' | '.join(V) + ' | ATS 제품 자체(X1) |', '|---|---|' + '---|' * len(V) + '---|']
for k in sorted(by, key=lambda k: -len(by[k])):
    rs = by[k]; n = len(rs); cn = collections.Counter(r['v'] for r in rs)
    L.append(f'| {k} | {n:,} | ' + ' | '.join(f(cn[x], n) if cn[x] else '' for x in V) + f' | {f(sum(1 for r in rs if r["ats"]), n)} |')
cn = collections.Counter(r['v'] for r in rows)
L.append(f'| all | {N:,} | ' + ' | '.join(f(cn[x], N) for x in V) + f' | {f(sum(1 for r in rows if r["ats"]), N)} |')
L += ['', '## no_cause 예 (신호별 5개)']
for k in sorted(by):
    ex = [r for r in by[k] if r['v'] in ('no_cause', 'margin_weak')][:5]
    if ex: L.append(f'- {k}: ' + '; '.join(f"{r['site']} ({r['why']})" for r in ex))
open(a.out, 'w').write('\n'.join(L) + '\n')
print('\n'.join(L))
