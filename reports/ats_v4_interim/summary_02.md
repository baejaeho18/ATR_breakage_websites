# v4 interim report 02 (2026-12-17 08:20 UTC)

Crawl: 2,799 sites in all 4 base modes; 911 real-time sites with all six modes back to back.

## Incidents
- **Disk full at 06:47 UTC (ENOSPC).** The ext-mode Chromium profiles were never deleted and reached 56 GB (274 directories).
  - Fix (7bfcc94): delete the profile on close, and sweep leftovers at start.
  - One truncated file was removed (ext/blackandteal.com); the crawl was restarted at 06:52.
  - Profiles now stay at about 6 (one per worker), about 0.3 GB.

## Corrections applied since report 01
- **Shadow F_func excluded tracker-owned handlers** (e03c85d, `shadow_func_fp.md`).
  - F_func precision went from 39.5% to 81.1% on 426 sites. On 911 sites it is now 99 / 126 (78.6%).
  - The remaining F_func false positives are vanilla-instability cases: an element or link that also fails in one vanilla visit.
    - Sites: 19 / 27 (70.4%), counting sites whose false positives are only E2 (element fails) or only L1 (link fails).
    - These cannot be removed without a vanilla reference. A double probe in shadow is the candidate fix.

## Corrections identified, not applied (trade-offs)
- **C_content (shadow) precision is 18 / 50 (36.0%).** Single-visit noise: rotating feeds and carousels (deviantart.com, interpack.eu, cnews.cz).
  - Using shadow settle∩scrolled as a two-moment reference barely helps: 46 sites flagged, precision 18 / 46.
  - Option: count C_content, V_pixels and P_perf only together with a second signal. Site-level precision rises from 74.3% to 81.8%, recall falls from 78.3% to 67.8%.
  - Left as an operating-point choice.
- **Label false positive: full-page ad skins / takeovers** (fox56.com, NHTSA skin). The ad is a body background, not an element, so the ad_share mask misses it.
  - Needed: count body/html background-image from ad hosts in ad_share.
- **The shadow diff is blind where shadow itself is broken.** 147 of 192 missed signals (76.6%) also fail under shadow: ad data, egress-checked anti-adblock walls, feeds delivered by ATS.
  - Block-only rules cover these; A or B recall is 319 / 332 (96.1%).

## Results
- sites crawled in all 4 modes: 2799; both unblocked visits loaded: 1886 / 2799 (67.4%)
- with page-state captures in all modes: 1879 / 1886 (99.6%); with screenshots: 1875 / 1886 (99.4%) (pixel test skipped where ads fill >= 10% of the unblocked viewport: 700)
- **any breakage (excluding error-only)**: 688 / 1886 (36.5%); with a visible (non-interaction, non-timing) symptom: 444 / 1886 (23.5%)

| signal | meaning | sites | restored by `fixed` | first seen at load / settle / scrolled / interaction |
|---|---|---|---|---|
| N_nav | page does not load / error page / different final page | 7 / 1886 (0.4%) | 7 / 7 (100.0%) | 7 / 0 / 0 / 0 |
| V_blank | page (mostly) blank or covered by one element | 41 / 1886 (2.2%) | 19 / 41 (46.3%) | 23 / 12 / 6 / 0 |
| G_gate | page hidden, scroll locked or covered by a new overlay | 53 / 1886 (2.8%) | 26 / 53 (49.1%) | 35 / 15 / 3 / 0 |
| V_layout | layout differs (element grid / page height) | 174 / 1886 (9.2%) | 63 / 174 (36.2%) | 91 / 62 / 21 / 0 |
| V_pixels | screenshot differs beyond the unblocked-vs-unblocked noise | 107 / 1886 (5.7%) | 29 / 107 (27.1%) | 0 / 107 / 0 / 0 |
| C_content | text content or headings missing | 86 / 1886 (4.6%) | 33 / 86 (38.4%) | 47 / 23 / 16 / 0 |
| M_images | images broken or not loaded | 86 / 1886 (4.6%) | 28 / 86 (32.6%) | 44 / 30 / 12 / 0 |
| M_embeds | non-ATS embedded frame missing (video, map, widget) | 92 / 1886 (4.9%) | 55 / 92 (59.8%) | 35 / 17 / 40 / 0 |
| M_media | audio/video player missing or not playable | 95 / 1886 (5.0%) | 32 / 95 (33.7%) | 26 / 40 / 29 / 0 |
| V_fonts | web fonts / icon fonts fail | 18 / 1886 (1.0%) | 13 / 18 (72.2%) | 11 / 5 / 2 / 0 |
| L_placeholder | loading spinners/skeletons stay | 19 / 1886 (1.0%) | 12 / 19 (63.2%) | 6 / 5 / 8 / 0 |
| P_perf | first paint / largest paint much later, or big layout shift | 108 / 1886 (5.7%) | 88 / 108 (81.5%) | 74 / 14 / 20 / 0 |
| F_func | interaction or link breaks (extract_cases.py) | 313 / 1886 (16.6%) | 72 / 313 (23.0%) | 0 / 0 / 0 / 313 |
| E_error | new non-ATS JS error only (no other symptom) | 171 / 1886 (9.1%) | 0 / 171 (0.0%) | 171 / 0 / 0 / 0 |

| transient only at load (gone by settle; not counted above) | sites |
|---|---|
| M_images | 139 / 1886 (7.4%) |
| V_layout | 71 / 1886 (3.8%) |
| C_content | 52 / 1886 (2.8%) |
| V_blank | 22 / 1886 (1.2%) |
| L_placeholder | 21 / 1886 (1.1%) |
| G_gate | 21 / 1886 (1.1%) |
| M_embeds | 10 / 1886 (0.5%) |
| M_media | 9 / 1886 (0.5%) |
| V_fonts | 8 / 1886 (0.4%) |

| number of breakage kinds per broken site | sites |
|---|---|
| 1 | 413 / 688 (60.0%) |
| 2 | 137 / 688 (19.9%) |
| 3 | 75 / 688 (10.9%) |

- sites with labels and all six modes: 911; labelled broken (any kind except error-only): 332 / 911 (36.4%)
- shadow visit failed to load: 2 / 911 (0.2%)
- skipped: block and shadow visits more than 600 s apart (backfilled; page content drifts): 72

## Site level: does the detector flag the site (any kind)?

| detector | sites flagged | precision | recall |
|---|---|---|---|
| A. shadow diff (any signal) | 350 / 911 (38.4%) | 260 / 350 (74.3%) | 260 / 332 (78.3%) |
| A. shadow diff, excluding V_pixels / P_perf | 294 / 911 (32.3%) | 230 / 294 (78.2%) | 230 / 332 (69.3%) |
| B. block-only (any rule) | 679 / 911 (74.5%) | 277 / 679 (40.8%) | 277 / 332 (83.4%) |
| A and B | 284 / 911 (31.2%) | 218 / 284 (76.8%) | 218 / 332 (65.7%) |
| A or B | 745 / 911 (81.8%) | 319 / 745 (42.8%) | 319 / 332 (96.1%) |

## Per kind: shadow diff signal vs the same label

| kind | label sites | shadow flagged | precision | recall |
|---|---|---|---|---|
| N_nav | 2 | 3 | 2 / 3 (66.7%) | 2 / 2 (100.0%) |
| V_blank | 17 | 16 | 13 / 16 (81.2%) | 13 / 17 (76.5%) |
| G_gate | 26 | 24 | 20 / 24 (83.3%) | 20 / 26 (76.9%) |
| V_layout | 87 | 91 | 59 / 91 (64.8%) | 59 / 87 (67.8%) |
| V_pixels | 57 | 77 | 38 / 77 (49.4%) | 38 / 57 (66.7%) |
| C_content | 33 | 50 | 18 / 50 (36.0%) | 18 / 33 (54.5%) |
| M_images | 44 | 50 | 36 / 50 (72.0%) | 36 / 44 (81.8%) |
| M_embeds | 35 | 25 | 14 / 25 (56.0%) | 14 / 35 (40.0%) |
| M_media | 46 | 27 | 22 / 27 (81.5%) | 22 / 46 (47.8%) |
| V_fonts | 8 | 8 | 6 / 8 (75.0%) | 6 / 8 (75.0%) |
| L_placeholder | 11 | 13 | 8 / 13 (61.5%) | 8 / 11 (72.7%) |
| P_perf | 51 | 77 | 41 / 77 (53.2%) | 41 / 51 (80.4%) |
| F_func | 151 | 126 | 99 / 126 (78.6%) | 99 / 151 (65.6%) |

## Block-only rules vs "site broken (any kind)"

| rule | sites flagged | precision | recall |
|---|---|---|---|
| B_nav | 1 / 911 (0.1%) | 1 / 1 (100.0%) | 1 / 332 (0.3%) |
| B_err_ats | 4 / 911 (0.4%) | 3 / 4 (75.0%) | 3 / 332 (0.9%) |
| B_err_type | 264 / 911 (29.0%) | 112 / 264 (42.4%) | 112 / 332 (33.7%) |
| B_onload_blocked | 297 / 911 (32.6%) | 149 / 297 (50.2%) | 149 / 332 (44.9%) |
| B_hidden | 2 / 911 (0.2%) | 2 / 2 (100.0%) | 2 / 332 (0.6%) |
| B_gate | 175 / 911 (19.2%) | 81 / 175 (46.3%) | 81 / 332 (24.4%) |
| B_blank | 138 / 911 (15.1%) | 50 / 138 (36.2%) | 50 / 332 (15.1%) |
| B_spinner | 116 / 911 (12.7%) | 57 / 116 (49.1%) | 57 / 332 (17.2%) |
| B_img | 20 / 911 (2.2%) | 9 / 20 (45.0%) | 9 / 332 (2.7%) |
| B_deadclick | 201 / 911 (22.1%) | 68 / 201 (33.8%) | 68 / 332 (20.5%) |
| B_deadlink | 129 / 911 (14.2%) | 62 / 129 (48.1%) | 62 / 332 (18.7%) |

## When the shadow diff first flags a broken site

| moment | sites |
|---|---|
| load | 128 / 260 (49.2%) |
| settle | 49 / 260 (18.8%) |
| scrolled | 23 / 260 (8.8%) |
| interaction | 60 / 260 (23.1%) |

## Current-visit restoration of labelled breakage

A signal counts as restored when the page under that mode passes the same test against the two vanilla visits.

| kind | label sites | fixed (lists) | stub (templates, 0 ms, no network) | late (re-run blocked scripts in place at load+1 s, egress faked) | shadow swap (ATS code from the start, egress faked) |
|---|---|---|---|---|---|
| N_nav | 2 | 2 / 2 (100.0%) | 2 / 2 (100.0%) | 1 / 2 (50.0%) | 2 / 2 (100.0%) |
| V_blank | 17 | 7 / 16 (43.8%) | 11 / 16 (68.8%) | 3 / 16 (18.8%) | 11 / 16 (68.8%) |
| G_gate | 26 | 14 / 26 (53.8%) | 20 / 26 (76.9%) | 4 / 26 (15.4%) | 19 / 26 (73.1%) |
| V_layout | 87 | 32 / 86 (37.2%) | 35 / 86 (40.7%) | 35 / 86 (40.7%) | 59 / 86 (68.6%) |
| V_pixels | 57 | 18 / 57 (31.6%) | 19 / 57 (33.3%) | 14 / 57 (24.6%) | 34 / 57 (59.6%) |
| C_content | 33 | 9 / 33 (27.3%) | 8 / 33 (24.2%) | 13 / 33 (39.4%) | 18 / 33 (54.5%) |
| M_images | 44 | 14 / 44 (31.8%) | 20 / 44 (45.5%) | 20 / 44 (45.5%) | 35 / 44 (79.5%) |
| M_embeds | 35 | 15 / 35 (42.9%) | 15 / 35 (42.9%) | 16 / 35 (45.7%) | 24 / 35 (68.6%) |
| M_media | 46 | 20 / 46 (43.5%) | 19 / 46 (41.3%) | 19 / 46 (41.3%) | 24 / 46 (52.2%) |
| V_fonts | 8 | 6 / 8 (75.0%) | 5 / 8 (62.5%) | 6 / 8 (75.0%) | 7 / 8 (87.5%) |
| L_placeholder | 11 | 8 / 11 (72.7%) | 9 / 11 (81.8%) | 8 / 11 (72.7%) | 11 / 11 (100.0%) |
| P_perf | 51 | 42 / 50 (84.0%) | 35 / 49 (71.4%) | 39 / 50 (78.0%) | 43 / 50 (86.0%) |
| F_func | 151 | 31 / 151 (20.5%) | 21 / 151 (13.9%) | 82 / 151 (54.3%) | 94 / 151 (62.3%) |

| site fully restored (all its kinds) | sites |
|---|---|
| fixed (lists) | 105 / 332 (31.6%) |
| stub (templates, 0 ms, no network) | 102 / 332 (30.7%) |
| late (re-run blocked scripts in place at load+1 s, egress faked) | 152 / 332 (45.8%) |
| shadow swap (ATS code from the start, egress faked) | 204 / 332 (61.4%) |
| stub, then late if still broken (no swap) | 183 / 332 (55.1%) |
| stub, late, or shadow swap | 225 / 332 (67.8%) |
| stub fails to load on a site that is fine under block (new breakage) | 2 / 579 (0.3%) |
| late fails to load on a site that is fine under block (new breakage) | 1 / 579 (0.2%) |
| shadow fails to load on a site that is fine under block (new breakage) | 0 / 579 (0.0%) |

- shadow: ATS requests fetched (code: script/stylesheet/frame, sent without Referer/Cookie): 25976 / 69183 (37.5%); answered locally (never sent): 43207 / 69183 (62.5%)
- time between block and shadow visit of a site: median 47 s (sites crawled before shadow existed were backfilled later; their page content may have changed)

## Restoration by kind incl. ladder, and sites no tactic restores
| kind | label sites | fixed | stub | late | shadow swap | stub→late→shadow |
|---|---|---|---|---|---|---|
| N_nav | 2 | 2 / 2 (100.0%) | 2 / 2 (100.0%) | 1 / 2 (50.0%) | 2 / 2 (100.0%) | 2 / 2 (100.0%) |
| V_blank | 17 | 7 / 16 (43.8%) | 11 / 16 (68.8%) | 3 / 16 (18.8%) | 11 / 16 (68.8%) | 12 / 17 (70.6%) |
| G_gate | 26 | 14 / 26 (53.8%) | 20 / 26 (76.9%) | 4 / 26 (15.4%) | 19 / 26 (73.1%) | 21 / 26 (80.8%) |
| V_layout | 87 | 32 / 86 (37.2%) | 35 / 86 (40.7%) | 35 / 86 (40.7%) | 59 / 86 (68.6%) | 62 / 87 (71.3%) |
| V_pixels | 57 | 18 / 57 (31.6%) | 19 / 57 (33.3%) | 14 / 57 (24.6%) | 34 / 57 (59.6%) | 37 / 57 (64.9%) |
| C_content | 33 | 9 / 33 (27.3%) | 8 / 33 (24.2%) | 13 / 33 (39.4%) | 18 / 33 (54.5%) | 19 / 33 (57.6%) |
| M_images | 44 | 14 / 44 (31.8%) | 20 / 44 (45.5%) | 20 / 44 (45.5%) | 35 / 44 (79.5%) | 36 / 44 (81.8%) |
| M_embeds | 35 | 15 / 35 (42.9%) | 15 / 35 (42.9%) | 16 / 35 (45.7%) | 24 / 35 (68.6%) | 24 / 35 (68.6%) |
| M_media | 46 | 20 / 46 (43.5%) | 19 / 46 (41.3%) | 19 / 46 (41.3%) | 24 / 46 (52.2%) | 24 / 46 (52.2%) |
| V_fonts | 8 | 6 / 8 (75.0%) | 5 / 8 (62.5%) | 6 / 8 (75.0%) | 7 / 8 (87.5%) | 8 / 8 (100.0%) |
| L_placeholder | 11 | 8 / 11 (72.7%) | 9 / 11 (81.8%) | 8 / 11 (72.7%) | 11 / 11 (100.0%) | 11 / 11 (100.0%) |
| P_perf | 51 | 42 / 50 (84.0%) | 35 / 49 (71.4%) | 39 / 50 (78.0%) | 43 / 50 (86.0%) | 46 / 51 (90.2%) |
| F_func | 151 | 31 / 151 (20.5%) | 21 / 151 (13.9%) | 82 / 151 (54.3%) | 94 / 151 (62.3%) | 104 / 151 (68.9%) |

Not restored by any in-visit tactic (examples):
- V_blank (5): cricket365.com, hqtv.biz, redbolivision.tv.bo, tennis365.com, twe.no
- G_gate (5): cricket365.com, filmizip.com, journaldunet.com, redbolivision.tv.bo, tennis365.com
- V_layout (25): ad4msan.com, autoexpress.co.uk, corepoweryoga.com, cricket365.com, elbierzodigital.com, filmizip.com, fox56.com, hqtv.biz
- V_pixels (20): ad4msan.com, bitchute.com, corepoweryoga.com, fox56.com, golfroyale.io, ikitesurf.com, indexsubtitle.cc, journaldequebec.com
- C_content (14): anacondastores.com, centurylink.net, cricket365.com, foxrichmond.com, fptplay.vn, kinopoisk.ru, kpho.com, macombdaily.com
- M_images (8): canoe.com, cricket365.com, kpho.com, lifehacker.com, mathplayzone.com, netronline.com, taboolanews.com, tennis365.com
- M_embeds (11): beeline.ru, fox56.com, hclips.com, hdzog.com, hornyhill.com, hqtv.biz, local21news.com, myfox28columbus.com
- M_media (22): 983thesnake.com, ark-unity.com, bigescapegames.com, genshinlab.com, gofile.download, healthline.com, hornyhill.com, i.ua
- P_perf (5): apoteket.se, hqtv.biz, mapquest.com, shop-apotheke.com, twe.no
- F_func (47): abc7.com, accountkiller.com, benjaminellisbernard.fr, bigescapegames.com, cornwalllive.com, cricket365.com, cronachesalerno.it, eugene.kaspersky.ru
