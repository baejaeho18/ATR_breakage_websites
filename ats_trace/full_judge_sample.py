#!/usr/bin/env python3
"""Montages for a full manual pass over clean cases on sites without an adblock wall. One row per site:
[t0 vanilla | t0 block || t1 vanilla | t1 block], signals in the caption. 5 sites per image.
F_func / N_nav cannot be judged from screenshots and are left out; sites judged before keep that verdict."""
import collections, json, os, random, sys
from PIL import Image, ImageDraw
D = '/home/user/atr_data'; OUT = sys.argv[1]
R = json.load(open('../reports/noise/relabel_v2.json'))
cl = [r for r in R if r['v'] == 'clean' and not r.get('gate')]
by = collections.defaultdict(list)
for r in cl:
    if r['sig'] not in ('F_func', 'N_nav'): by[r['site']].append(r['sig'])
print('cases', len(cl), 'shot-judgeable', sum(map(len, by.values())), 'sites', len(by),
      'F/N only cases', sum(1 for r in cl if r['sig'] in ('F_func', 'N_nav')))
S = [{'i': i, 'site': s, 'sigs': sorted(g)} for i, (s, g) in enumerate(sorted(by.items(), key=lambda x: random.Random(5).random()))]
random.Random(5).shuffle(S)
for i, r in enumerate(S): r['i'] = i
def tile(p, w=320, h=211):
    try: return Image.open(p).convert('RGB').resize((w, h))
    except Exception:
        im = Image.new('RGB', (w, h), (90, 90, 90)); ImageDraw.Draw(im).text((10, 10), 'missing', fill=(255, 255, 255)); return im
for g in range(0, len(S), 5):
    im = Image.new('RGB', (4 * 320 + 30, 5 * 233), (255, 255, 255))
    for k, r in enumerate(S[g:g + 5]):
        s = r['site']; t1 = 'shots_v4_rekey' if os.path.exists(f'{D}/shots_v4_rekey/block/{s}.jpg') else 'shots_v4_rep1'
        for j, (d, m) in enumerate((('shots_v4', 'cdp'), ('shots_v4', 'block'), (t1, 'cdp'), (t1, 'block'))):
            im.paste(tile(f'{D}/{d}/{m}/{s}.jpg'), (j * 320 + (30 if j >= 2 else 0), k * 233 + 22))
        ImageDraw.Draw(im).text((4, k * 233 + 4), f"#{r['i']} {s}  {' '.join(x.split('_')[1] for x in r['sigs'])}", fill=(0, 0, 0))
    im.save(f'{OUT}/g{g // 5:03d}.jpg', quality=78)
json.dump(S, open(f'{OUT}/sample.json', 'w'), indent=1)
