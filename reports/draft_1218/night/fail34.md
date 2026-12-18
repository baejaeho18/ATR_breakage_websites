# Page-wide failures (34 cases on 26 sites): manual adjudication and the bait fix

Page-wide cases (G_gate, V_blank): 228. Restored by stub or shadow: 194 (85.1%). Not restored: 34.
Adjudicated by looking at vanilla, block and shadow screenshots of every one of the 26 sites, plus the shadow request log.

| cause (manual) | cases | sites |
|---|---|---|
| ad-block wall that survives shadow: detector requests bait ad URLs (gpt.js, adsbygoogle.js, ad.doubleclick.net/favicon.ico?ad=300x250) and inspects the response; shadow answers `{}` / 1x1 | 15 | cricket365, golf365, planetf1, loverugbyleague, tennis365 (one network), dumpert, fmodpro, mixrootmod |
| parked domain: the page *is* an ad feed (GoDaddy parking); blocking ads leaves nothing | 8 | acienciasgalilei, cutnet, docsach24, hqtv, ijubes, johnalwayssame, lewdsenpai, techypopat |
| label noise: block looks the same as vanilla, or a consent bar is the only difference | 10 | 4029tv, wdsu, wyff4 (consent bar), filmizip, japannews, journaldunet, novy.tv, redbolivision (2), twe.no (vanilla blank too) |
| app never loads (spinner) in block and shadow | 1 | zonerai |

Bait fix (crawl env SHADOW_BAIT=1): bait fetches of .js files get the real cookie-less file; bait images get a transparent image of the size written in the URL.
Re-run on the 8 wall sites + zonerai, one visit each (screenshots compared by eye):
wall gone on 6 / 8 sites = 11 / 15 cases (cricket365, golf365, planetf1, loverugbyleague, tennis365, dumpert). Still walled: fmodpro (fetches ad-rotator root URLs), mixrootmod (adsbygoogle runs; checks ad fill). zonerai unchanged.

Page-wide restoration with the bait rule: 194 + 11 = 205 / 228 (89.9%). Remaining 23: 8 parked, 10 label noise, 4 walls, 1 app.
