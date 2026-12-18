#!/usr/bin/env python3
"""Manual-adjudication dossier: for each sampled case, what the vanilla page shows that the
blocked page does not (same-time visits, crawl env ADJ=1): visible text lines, iframes, broken
images, large fixed overlays, page height, plus the F_func targets and who handles them.
usage: adj_diff.py ADJ_DIR CASES_JSONL > dossier.txt"""
import collections, gzip, json, os, sys
from urllib.parse import urlsplit

A, CJ = sys.argv[1:3]
S = json.load(open(os.path.join(A, 'sample.json')))
cases = collections.defaultdict(list)
for l in open(CJ):
    c = json.loads(l)
    cases[c['site']].append(c)


def load(m, s):
    p = os.path.join(A, 'runs', m, s + '.json.gz')
    return json.load(gzip.open(p)) if os.path.exists(p) else None


def lines(t):
    return [x.strip() for x in (t or '').split('\n') if len(x.strip()) >= 12]


for i, r in enumerate(S):
    s = r['site']
    V, B = load('cdp', s), load('block', s)
    print(f"\n=== #{i} {s} {r['grp']} {r['sig']} {r['pat']} first={r['first']}")
    if not V or not B or not V.get('adj') or not B.get('adj'):
        print('  (missing visit)', bool(V), bool(B))
        continue
    va, ba = V['adj'], B['adj']
    if va.get('err') or ba.get('err') or va.get('timeout') or ba.get('timeout'):
        print('  adj error', va.get('err') or va.get('timeout'), ba.get('err') or ba.get('timeout'))
        continue
    lv, lb = lines(va['text']), set(lines(ba['text']))
    lost = [x for x in lv if x not in lb]
    gained = [x for x in lines(ba['text']) if x not in set(lv)]
    print(f"  text lines vanilla {len(lv)} block {len(lb)}; only in vanilla {len(lost)}; only in block {len(gained)}; height {va['doc']['h']} -> {ba['doc']['h']}")
    for x in lost[:12]:
        print('   - ', x[:110])
    for x in gained[:5]:
        print('   + ', x[:110])
    fv = collections.Counter(urlsplit(f['src']).hostname for f in va['frames'] if f['w'] > 30 and f['h'] > 30)
    fb = collections.Counter(urlsplit(f['src']).hostname for f in ba['frames'] if f['w'] > 30 and f['h'] > 30)
    print('  frames only in vanilla:', dict(fv - fb), '| only in block:', dict(fb - fv))
    print('  broken imgs in block:', [u[:80] for u in ba['broken_imgs'][:5]])
    print('  overlays vanilla:', [o[:110] for o in va['overlays'][:3]])
    print('  overlays block  :', [o[:110] for o in ba['overlays'][:3]])
    print('  doc block:', ba['doc'])
    if r['sig'] == 'F_func':
        for c in cases[s][:6]:
            print('  func:', c.get('kind'), (c.get('key') or '')[:60], '| who', (c.get('who') or '')[-70:], '|', c.get('how'), '|', (c.get('err') or '')[:80])
        for m, v in (('vanilla', V), ('block', B)):
            pr = (v.get('probe') or {}).get('results') or []
            if pr:
                print(f'  probe {m}:', [(x.get('key', '')[:40], x.get('found'), x.get('ran'), x.get('muts'), x.get('requests')) for x in pr[:5]])
