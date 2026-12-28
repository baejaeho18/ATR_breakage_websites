"""Extract in-visit breakage-sign features from recorded visits (no baseline visit used).
Usage: python3 sign_feat.py <run_dir> <mode> <out.jsonl>
"""
import gzip, json, glob, os, re, sys

RUN, MODE, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib/ats_globals.mjs')).read()
GL = sorted(set(re.findall(r"'([A-Za-z_$][\w$]*)'", src)), key=len, reverse=True)
GL = [g for g in GL if len(g) >= 4]
GRE = re.compile(r'(?<![\w$])(' + '|'.join(map(re.escape, GL)) + r')(?![\w$])')
done = set()
if os.path.exists(OUT):
    done = {json.loads(l)['site'] for l in open(OUT)}
out = open(OUT, 'a')
for f in sorted(glob.glob(f'{RUN}/{MODE}/*.json.gz')):
    site = os.path.basename(f)[:-8]
    if site in done: continue
    try: d = json.load(gzip.open(f))
    except Exception: continue
    st = d.get('state') or {}
    r = {'site': site, 'err': d.get('error'), 'status': (d.get('nav') or {}).get('status'), 'snaps': {}}
    for k in ('load', 'settle', 'scrolled'):
        s = st.get(k)
        if not s or 'doc' not in s: continue
        dc = s['doc']
        r['snaps'][k] = {'ov': s.get('overlays') or [], 'lock': dc.get('scroll_lock'), 'hide': dc.get('hide_class'),
                         'op': min(1 if dc.get('html_opacity') is None else dc['html_opacity'], 1 if dc.get('body_opacity') is None else dc['body_opacity']), 'vis': [dc.get('html_vis'), dc.get('body_vis')],
                         'errp': dc.get('error_page'), 'blank': s.get('blank_ratio'), 'tlen': s.get('text_len'),
                         'rendered': (s.get('els') or {}).get('rendered'), 'title': (s.get('title') or '')[:120]}
    ex = []
    for e in d.get('exceptions') or []:
        t = (e.get('text') or '').split('\n')[0][:200]
        ex.append({'t': t, 'g': sorted(set(GRE.findall(t))), 'fn': bool(re.search(r'is not a function|is not a constructor|is not iterable|Cannot read properties|is not defined', t))})
    r['ex'] = ex
    r['faked'] = sum(1 for b in d.get('blocked') or [] if b.get('action') == 'fake')
    r['blocked'] = len(d.get('blocked') or [])
    out.write(json.dumps(r, ensure_ascii=False) + '\n')
out.close()
