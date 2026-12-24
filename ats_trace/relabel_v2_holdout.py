#!/usr/bin/env python3
"""Hold-out check of the v2 recount: a fresh sample of cases from sites that were not in the step 3
sample (the rules were written from that one), for manual verdicts.
  60 clean cases, signals in proportion to the clean set; 30 dropped cases.
Output: sample.json and montages g##.jpg (4 cases each) [t0 vanilla | t0 block || t1 vanilla | t1 block].
"""
import collections, json, os, random, sys
from PIL import Image, ImageDraw
D = '/home/user/atr_data'; OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
R = json.load(open('../reports/noise/relabel_v2.json'))
used = {j['site'] for j in json.load(open('../reports/noise/step3_judgments.json'))}
random.seed(11)
def pick(v, n):
    xs = [r for r in R if r['v'] == v and r['site'] not in used and r['sig'] not in ('F_func', 'N_nav')]
    random.shuffle(xs); out, seen = [], set()
    for r in xs:  # one case per site
        if r['site'] in seen: continue
        seen.add(r['site']); out.append(r)
        if len(out) == n: break
    return out
S = pick('clean', 60) + pick('dropped', 30)
random.shuffle(S)   # verdict hidden from the order
def tile(p, w=320, h=211):
    try: return Image.open(p).convert('RGB').resize((w, h))
    except Exception:
        im = Image.new('RGB', (w, h), (90, 90, 90)); ImageDraw.Draw(im).text((10, 10), 'missing', fill=(255, 255, 255)); return im
for g in range(0, len(S), 4):
    im = Image.new('RGB', (4 * 320 + 30, 4 * 233), (255, 255, 255))
    for k, r in enumerate(S[g:g + 4]):
        i = g + k; r['i'] = i; s = r['site']; t1 = 'shots_v4_rekey' if os.path.exists(f'{D}/shots_v4_rekey/block/{s}.jpg') else 'shots_v4_rep1'
        for j, (d, m) in enumerate((('shots_v4', 'cdp'), ('shots_v4', 'block'), (t1, 'cdp'), (t1, 'block'))):
            im.paste(tile(f'{D}/{d}/{m}/{s}.jpg'), (j * 320 + (30 if j >= 2 else 0), k * 233 + 22))
        ImageDraw.Draw(im).text((4, k * 233 + 4), f"#{i} {s} {r['sig']}   t0 vanilla | t0 block || t1 vanilla | t1 block", fill=(0, 0, 0))
    im.save(f'{OUT}/g{g // 4:02d}.jpg', quality=80)
json.dump(S, open(f'{OUT}/sample.json', 'w'), indent=1)
print(len(S), collections.Counter((r['v'], r['sig']) for r in S))
