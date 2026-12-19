# Headful recrawl of sites whose unblocked visit failed (2026-12-19)

Real browser (`--headful`, under Xvfb), cdp mode only, 2 workers, run 06:49-14:30 UTC. Input: the 2,021 sites whose unblocked (cdp) visit failed in the main v4 crawl; the 5 "unreachable" sites (DNS / connection / TLS error) were left out. Loaded = navigation succeeded with HTTP status < 400 (`analyze.mjs` `pageStatus` = ok).

| original failure (headless) | sites | loads headful |
|---|---|---|
| 403 / 429 | 1,027 | 387 / 1,027 (37.7%) |
| navigation error | 488 | 77 / 488 (15.8%) |
| 5xx | 390 | 129 / 390 (33.1%) |
| 4xx (other) | 72 | 5 / 72 (6.9%) |
| crawler error | 44 | 13 / 44 (29.5%) |
| **all** | **2,021** | **611 / 2,021 (30.2%)** |

What the rest returned under headful:
- 403 / 429: still 403/429 on 577 / 1,027 (56.2%); navigation error 47, other 16.
- 5xx: now unreachable (DNS / connection) on 127 / 390 (32.6%), so many of these domains are gone; still 5xx 72, navigation error 43.
- Navigation error: still a navigation error on 388 / 488 (79.5%).

Only 1 of the 611 loaded pages has a bot-challenge style title (regex on title: "just a moment", "access denied", "captcha", ...); not hand-checked.

Matches the 75-site pilot (headful 27.5% on 403/429, 26.7% on 5xx vs 0% for a headless re-visit): part of the blocking is aimed at headless Chromium, not at our IP. These 611 sites have only a cdp visit so far; to use them, they need block / fixed / ext / shadow / stub / late visits headful too (about 611 x 7 visits, ~3 h at 4 workers).
