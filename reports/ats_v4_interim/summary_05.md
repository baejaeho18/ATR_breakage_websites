# v4 interim report 05 (2026-12-18 03:00 UTC)

Crawl: 6,113 sites in all 4 base modes at analysis time (02:10); 4,824 / 9,366 (51.5%) in all 7 modes at 03:00. Real-time set: 3,079 sites with all six modes, up from 2,300.

## Health
- Worker restart at about 00:05 UTC killed the crawl and the supervisor; restarted 00:06, at most about 5 minutes lost. No other DEAD lines since.
- Disk 25%.
- A pilot crawl at 01:53 used the same browser-profile folder as the main crawl, and its startup cleanup tried to delete the main crawl's profiles. It crashed before the headless pass. The main crawl's ext visits kept loading. Fix: `CRAWL_PROF_ROOT` (commit 630ecb1); a second crawl now uses its own profile folder.

## Headful recrawl of failed sites (user approved 12/18)
Vanilla load failures among 6,029 sites with cdp and ext: 2,026 (33.6%).

| failure | sites |
|---|---|
| 403/429 | 1,027 / 6,029 (17.0%) |
| navigation error | 488 / 6,029 (8.1%) |
| 5xx | 390 / 6,029 (6.5%) |
| other 4xx | 72 / 6,029 (1.2%) |
| crawler error | 44 / 6,029 (0.7%) |
| unreachable | 5 / 6,029 (0.1%) |

Pilot: 75 failed sites, cdp mode, headless re-visit and headful (`--headful` under Xvfb) at the same hour.

| original failure | sites | loads headless (re-visit) | loads headful |
|---|---|---|---|
| 403/429 | 40 | 0 / 40 (0.0%) | 11 / 40 (27.5%) |
| 5xx | 15 | 0 / 15 (0.0%) | 4 / 15 (26.7%) |
| navigation error | 20 | 3 / 20 (15.0%) | 1 / 20 (5.0%) |

- Headful successes are real pages (73–4,204 requests each), not challenge pages.
- Plan: once the main crawl is done, recrawl the 403/429 and 5xx sites in all 7 modes with `--headful` into a separate run directory. Expected gain at this rate: about 380 sites of the 1,417 so far.

## Results (3,079 real-time sites; 1,168 labelled broken)

| measure | report 04 (2,300) | report 05 (3,079) |
|---|---|---|
| broken (any kind except error-only) | 857 / 2300 (37.3%) | 1168 / 3079 (37.9%) |
| neutralize by default (shadow), fully restored | 526 / 857 (61.4%) | 719 / 1168 (61.6%) |
| stub, late or shadow swap | 584 / 857 (68.1%) | 798 / 1168 (68.3%) |
| still broken on the neutralized page | 322 / 2287 (14.1%) | 438 / 3060 (14.3%) |
| monitors on the neutralized page: precision | 272 / 1679 (16.2%) | 374 / 2260 (16.5%) |
| monitors on the neutralized page: recall | 272 / 322 (84.5%) | 374 / 438 (85.4%) |
| new load failure under shadow | 4 / 1443 (0.3%) | 8 / 1911 (0.4%) |
| ATS cases (LLM inputs generated) | 2,410 on 1,485 sites | 3,026 on 1,862 sites |
| LLM inputs with consumer code snippet | 1,271 / 2,410 (52.7%) | 1,603 / 3,026 (53.0%) |

## Shadow load failures, inspected
19 sites fail to load under shadow (any label). 6 of them also fail under block (3 redirect loops, 2 × 502, 1 timeout), so shadow only failed to fix them. 13 are new under shadow.

| cause (shadow) | sites | also fails under block | judgement |
|---|---|---|---|
| ERR_TOO_MANY_REDIRECTS | 4 / 19 (21.1%) | 3 (qub.ca, tvaplus.ca, matchtv.ru) | journaldequebec.com is new under shadow; it and qub.ca, tvaplus.ca are one publisher (Quebecor), whose redirect check seems to need an ATS cookie or flag. Shadow fetches ATS code without cookies. To check. |
| 5xx / 429 | 7 / 19 (36.8%) | 1 (youmath.it) | server side, most likely transient |
| page.goto timeout 30 s or site timeout | 8 / 19 (42.1%) | 2 (dizzylab.net, ustream.to) | slow server or slow neutralized load; to compare with block load time |

## Open items
- Monitors on the neutralized page remain the weakest stage (precision 16.5%). Next: count only signals linked to a neutralized ATS.
- Shadow F_func false positives: 119 sites (report 04: 95).
- Redirect loop under block and shadow on Quebecor sites (qub.ca, tvaplus.ca, journaldequebec.com), above.
- Ad skins (fox56.com); the C_content/V_pixels/P_perf operating point.

---
# All-kind breakage signals (v4, interim)

- sites crawled in all 4 modes: 6113; both unblocked visits loaded: 4057 / 6113 (66.4%)
- with page-state captures in all modes: 4032 / 4057 (99.4%); with screenshots: 4022 / 4057 (99.1%) (pixel test skipped where ads fill >= 10% of the unblocked viewport: 1462)
- **any breakage (excluding error-only)**: 1525 / 4057 (37.6%); with a visible (non-interaction, non-timing) symptom: 998 / 4057 (24.6%)

| signal | meaning | sites | restored by `fixed` | first seen at load / settle / scrolled / interaction |
|---|---|---|---|---|
| N_nav | page does not load / error page / different final page | 24 / 4057 (0.6%) | 16 / 24 (66.7%) | 24 / 0 / 0 / 0 |
| V_blank | page (mostly) blank or covered by one element | 95 / 4057 (2.3%) | 46 / 95 (48.4%) | 58 / 27 / 10 / 0 |
| G_gate | page hidden, scroll locked or covered by a new overlay | 110 / 4057 (2.7%) | 52 / 110 (47.3%) | 72 / 33 / 5 / 0 |
| V_layout | layout differs (element grid / page height) | 394 / 4057 (9.7%) | 160 / 394 (40.6%) | 205 / 139 / 50 / 0 |
| V_pixels | screenshot differs beyond the unblocked-vs-unblocked noise | 255 / 4057 (6.3%) | 79 / 255 (31.0%) | 0 / 255 / 0 / 0 |
| C_content | text content or headings missing | 192 / 4057 (4.7%) | 75 / 192 (39.1%) | 104 / 53 / 35 / 0 |
| M_images | images broken or not loaded | 200 / 4057 (4.9%) | 72 / 200 (36.0%) | 117 / 53 / 30 / 0 |
| M_embeds | non-ATS embedded frame missing (video, map, widget) | 197 / 4057 (4.9%) | 114 / 197 (57.9%) | 72 / 38 / 87 / 0 |
| M_media | audio/video player missing or not playable | 214 / 4057 (5.3%) | 69 / 214 (32.2%) | 56 / 101 / 57 / 0 |
| V_fonts | web fonts / icon fonts fail | 43 / 4057 (1.1%) | 23 / 43 (53.5%) | 29 / 11 / 3 / 0 |
| L_placeholder | loading spinners/skeletons stay | 44 / 4057 (1.1%) | 29 / 44 (65.9%) | 17 / 14 / 13 / 0 |
| P_perf | first paint / largest paint much later, or big layout shift | 239 / 4057 (5.9%) | 194 / 239 (81.2%) | 161 / 35 / 43 / 0 |
| F_func | interaction or link breaks (extract_cases.py) | 682 / 4057 (16.8%) | 156 / 682 (22.9%) | 0 / 0 / 0 / 682 |
| E_error | new non-ATS JS error only (no other symptom) | 337 / 4057 (8.3%) | 0 / 337 (0.0%) | 337 / 0 / 0 / 0 |

| transient only at load (gone by settle; not counted above) | sites |
|---|---|
| M_images | 295 / 4057 (7.3%) |
| V_layout | 155 / 4057 (3.8%) |
| C_content | 105 / 4057 (2.6%) |
| L_placeholder | 50 / 4057 (1.2%) |
| V_blank | 48 / 4057 (1.2%) |
| G_gate | 44 / 4057 (1.1%) |
| M_embeds | 21 / 4057 (0.5%) |
| M_media | 19 / 4057 (0.5%) |
| V_fonts | 10 / 4057 (0.2%) |

| number of breakage kinds per broken site | sites |
|---|---|
| 1 | 895 / 1525 (58.7%) |
| 2 | 321 / 1525 (21.0%) |
| 3 | 156 / 1525 (10.2%) |
| 4 | 102 / 1525 (6.7%) |
| 5 | 32 / 1525 (2.1%) |
| 6 | 17 / 1525 (1.1%) |
| 7 | 2 / 1525 (0.1%) |

---

# Real-time detection (shadow / block-only) and current-visit restoration

- sites with labels and all six modes: 3079; labelled broken (any kind except error-only): 1168 / 3079 (37.9%)
- shadow visit failed to load: 19 / 3079 (0.6%)
- skipped: block and shadow visits more than 600 s apart (backfilled; page content drifts): 75

## Site level: does the detector flag the site (any kind)?

| detector | sites flagged | precision | recall |
|---|---|---|---|
| A. shadow diff (any signal) | 1197 / 3079 (38.9%) | 895 / 1197 (74.8%) | 895 / 1168 (76.6%) |
| A. shadow diff, excluding V_pixels / P_perf | 1007 / 3079 (32.7%) | 796 / 1007 (79.0%) | 796 / 1168 (68.2%) |
| B. block-only (any rule) | 2330 / 3079 (75.7%) | 992 / 2330 (42.6%) | 992 / 1168 (84.9%) |
| A and B | 998 / 3079 (32.4%) | 768 / 998 (77.0%) | 768 / 1168 (65.8%) |
| A or B | 2529 / 3079 (82.1%) | 1119 / 2529 (44.2%) | 1119 / 1168 (95.8%) |

## Per kind: shadow diff signal vs the same label

| kind | label sites | shadow flagged | precision | recall |
|---|---|---|---|---|
| N_nav | 19 | 15 | 13 / 15 (86.7%) | 13 / 19 (68.4%) |
| V_blank | 71 | 64 | 58 / 64 (90.6%) | 58 / 71 (81.7%) |
| G_gate | 83 | 79 | 71 / 79 (89.9%) | 71 / 83 (85.5%) |
| V_layout | 307 | 324 | 210 / 324 (64.8%) | 210 / 307 (68.4%) |
| V_pixels | 205 | 262 | 134 / 262 (51.1%) | 134 / 205 (65.4%) |
| C_content | 139 | 169 | 73 / 169 (43.2%) | 73 / 139 (52.5%) |
| M_images | 158 | 183 | 123 / 183 (67.2%) | 123 / 158 (77.8%) |
| M_embeds | 140 | 90 | 58 / 90 (64.4%) | 58 / 140 (41.4%) |
| M_media | 165 | 91 | 76 / 91 (83.5%) | 76 / 165 (46.1%) |
| V_fonts | 33 | 36 | 25 / 36 (69.4%) | 25 / 33 (75.8%) |
| L_placeholder | 36 | 42 | 25 / 42 (59.5%) | 25 / 36 (69.4%) |
| P_perf | 182 | 254 | 141 / 254 (55.5%) | 141 / 182 (77.5%) |
| F_func | 519 | 462 | 343 / 462 (74.2%) | 343 / 519 (66.1%) |

## Block-only rules vs "site broken (any kind)"

| rule | sites flagged | precision | recall |
|---|---|---|---|
| B_nav | 15 / 3079 (0.5%) | 15 / 15 (100.0%) | 15 / 1168 (1.3%) |
| B_err_ats | 14 / 3079 (0.5%) | 10 / 14 (71.4%) | 10 / 1168 (0.9%) |
| B_err_type | 848 / 3079 (27.5%) | 365 / 848 (43.0%) | 365 / 1168 (31.2%) |
| B_onload_blocked | 1007 / 3079 (32.7%) | 504 / 1007 (50.0%) | 504 / 1168 (43.2%) |
| B_hidden | 2 / 3079 (0.1%) | 2 / 2 (100.0%) | 2 / 1168 (0.2%) |
| B_gate | 657 / 3079 (21.3%) | 307 / 657 (46.7%) | 307 / 1168 (26.3%) |
| B_blank | 481 / 3079 (15.6%) | 196 / 481 (40.7%) | 196 / 1168 (16.8%) |
| B_spinner | 392 / 3079 (12.7%) | 188 / 392 (48.0%) | 188 / 1168 (16.1%) |
| B_img | 69 / 3079 (2.2%) | 36 / 69 (52.2%) | 36 / 1168 (3.1%) |
| B_deadclick | 643 / 3079 (20.9%) | 239 / 643 (37.2%) | 239 / 1168 (20.5%) |
| B_deadlink | 464 / 3079 (15.1%) | 237 / 464 (51.1%) | 237 / 1168 (20.3%) |

## When the shadow diff first flags a broken site

| moment | sites |
|---|---|
| load | 449 / 895 (50.2%) |
| settle | 182 / 895 (20.3%) |
| scrolled | 70 / 895 (7.8%) |
| interaction | 194 / 895 (21.7%) |

## Current-visit restoration of labelled breakage

A signal counts as restored when the page under that mode passes the same test against the two vanilla visits.

| kind | label sites | fixed (lists) | stub (templates, 0 ms, no network) | late (re-run blocked scripts in place at load+1 s, egress faked) | shadow swap (ATS code from the start, egress faked) |
|---|---|---|---|---|---|
| N_nav | 19 | 10 / 19 (52.6%) | 13 / 19 (68.4%) | 9 / 19 (47.4%) | 13 / 19 (68.4%) |
| V_blank | 71 | 34 / 70 (48.6%) | 50 / 70 (71.4%) | 14 / 70 (20.0%) | 56 / 70 (80.0%) |
| G_gate | 83 | 39 / 82 (47.6%) | 65 / 82 (79.3%) | 14 / 82 (17.1%) | 68 / 82 (82.9%) |
| V_layout | 307 | 128 / 305 (42.0%) | 132 / 305 (43.3%) | 131 / 305 (43.0%) | 223 / 304 (73.4%) |
| V_pixels | 205 | 68 / 205 (33.2%) | 70 / 205 (34.1%) | 57 / 205 (27.8%) | 122 / 203 (60.1%) |
| C_content | 139 | 51 / 139 (36.7%) | 42 / 139 (30.2%) | 58 / 139 (41.7%) | 81 / 139 (58.3%) |
| M_images | 158 | 58 / 158 (36.7%) | 81 / 158 (51.3%) | 65 / 158 (41.1%) | 128 / 158 (81.0%) |
| M_embeds | 140 | 74 / 140 (52.9%) | 67 / 140 (47.9%) | 78 / 140 (55.7%) | 105 / 140 (75.0%) |
| M_media | 165 | 57 / 165 (34.5%) | 53 / 165 (32.1%) | 52 / 165 (31.5%) | 80 / 165 (48.5%) |
| V_fonts | 33 | 16 / 33 (48.5%) | 14 / 33 (42.4%) | 17 / 33 (51.5%) | 22 / 33 (66.7%) |
| L_placeholder | 36 | 25 / 36 (69.4%) | 23 / 36 (63.9%) | 23 / 36 (63.9%) | 30 / 36 (83.3%) |
| P_perf | 182 | 148 / 180 (82.2%) | 138 / 179 (77.1%) | 136 / 180 (75.6%) | 156 / 180 (86.7%) |
| F_func | 519 | 115 / 519 (22.2%) | 85 / 519 (16.4%) | 290 / 519 (55.9%) | 319 / 519 (61.5%) |

| site fully restored (all its kinds) | sites |
|---|---|
| fixed (lists) | 370 / 1168 (31.7%) |
| stub (templates, 0 ms, no network) | 353 / 1168 (30.2%) |
| late (re-run blocked scripts in place at load+1 s, egress faked) | 532 / 1168 (45.5%) |
| shadow swap (ATS code from the start, egress faked) | 719 / 1168 (61.6%) |
| stub, then late if still broken (no swap) | 643 / 1168 (55.1%) |
| stub, late, or shadow swap | 798 / 1168 (68.3%) |
| stub fails to load on a site that is fine under block (new breakage) | 6 / 1911 (0.3%) |
| late fails to load on a site that is fine under block (new breakage) | 11 / 1911 (0.6%) |
| shadow fails to load on a site that is fine under block (new breakage) | 8 / 1911 (0.4%) |

## First-visit mode: user sees the neutralized page; in-page monitors look for what is still broken

- sites: 3060; still broken on the neutralized page (any labelled kind not restored by shadow): 438 / 3060 (14.3%)

| monitor on the neutralized page | sites flagged | precision | recall |
|---|---|---|---|
| any monitor | 2260 / 3060 (73.9%) | 374 / 2260 (16.5%) | 374 / 438 (85.4%) |
| B_blank | 463 / 3060 (15.1%) | 59 / 463 (12.7%) | 59 / 438 (13.5%) |
| B_deadclick | 612 / 3060 (20.0%) | 76 / 612 (12.4%) | 76 / 438 (17.4%) |
| B_deadlink | 723 / 3060 (23.6%) | 162 / 723 (22.4%) | 162 / 438 (37.0%) |
| B_err_ats | 55 / 3060 (1.8%) | 24 / 55 (43.6%) | 24 / 438 (5.5%) |
| B_err_type | 1097 / 3060 (35.8%) | 204 / 1097 (18.6%) | 204 / 438 (46.6%) |
| B_gate | 666 / 3060 (21.8%) | 122 / 666 (18.3%) | 122 / 438 (27.9%) |
| B_img | 64 / 3060 (2.1%) | 12 / 64 (18.8%) | 12 / 438 (2.7%) |
| B_onload_blocked | 379 / 3060 (12.4%) | 82 / 379 (21.6%) | 82 / 438 (18.7%) |
| B_spinner | 397 / 3060 (13.0%) | 61 / 397 (15.4%) | 61 / 438 (13.9%) |
| any monitor except errors / onload | 1892 / 3060 (61.8%) | 318 / 1892 (16.8%) | 318 / 438 (72.6%) |

- shadow: ATS requests fetched (code: script/stylesheet/frame, sent without Referer/Cookie): 83901 / 220444 (38.1%); answered locally (never sent): 136543 / 220444 (61.9%)
- time between block and shadow visit of a site: median 48 s (sites crawled before shadow existed were backfilled later; their page content may have changed)

---

| kind | label sites | fixed | stub | late | shadow swap | stub→late→shadow |
|---|---|---|---|---|---|---|
| N_nav | 19 | 10 / 19 (52.6%) | 13 / 19 (68.4%) | 9 / 19 (47.4%) | 13 / 19 (68.4%) | 17 / 19 (89.5%) |
| V_blank | 71 | 34 / 70 (48.6%) | 50 / 70 (71.4%) | 14 / 70 (20.0%) | 56 / 70 (80.0%) | 59 / 71 (83.1%) |
| G_gate | 83 | 39 / 82 (47.6%) | 65 / 82 (79.3%) | 14 / 82 (17.1%) | 68 / 82 (82.9%) | 70 / 83 (84.3%) |
| V_layout | 307 | 128 / 305 (42.0%) | 132 / 305 (43.3%) | 131 / 305 (43.0%) | 223 / 304 (73.4%) | 237 / 307 (77.2%) |
| V_pixels | 205 | 68 / 205 (33.2%) | 70 / 205 (34.1%) | 57 / 205 (27.8%) | 122 / 203 (60.1%) | 136 / 205 (66.3%) |
| C_content | 139 | 51 / 139 (36.7%) | 42 / 139 (30.2%) | 58 / 139 (41.7%) | 81 / 139 (58.3%) | 87 / 139 (62.6%) |
| M_images | 158 | 58 / 158 (36.7%) | 81 / 158 (51.3%) | 65 / 158 (41.1%) | 128 / 158 (81.0%) | 133 / 158 (84.2%) |
| M_embeds | 140 | 74 / 140 (52.9%) | 67 / 140 (47.9%) | 78 / 140 (55.7%) | 105 / 140 (75.0%) | 107 / 140 (76.4%) |
| M_media | 165 | 57 / 165 (34.5%) | 53 / 165 (32.1%) | 52 / 165 (31.5%) | 80 / 165 (48.5%) | 80 / 165 (48.5%) |
| V_fonts | 33 | 16 / 33 (48.5%) | 14 / 33 (42.4%) | 17 / 33 (51.5%) | 22 / 33 (66.7%) | 25 / 33 (75.8%) |
| L_placeholder | 36 | 25 / 36 (69.4%) | 23 / 36 (63.9%) | 23 / 36 (63.9%) | 30 / 36 (83.3%) | 31 / 36 (86.1%) |
| P_perf | 182 | 148 / 180 (82.2%) | 138 / 179 (77.1%) | 136 / 180 (75.6%) | 156 / 180 (86.7%) | 168 / 182 (92.3%) |
| F_func | 519 | 115 / 519 (22.2%) | 85 / 519 (16.4%) | 290 / 519 (55.9%) | 319 / 519 (61.5%) | 364 / 519 (70.1%) |

Not restored by any in-visit tactic (examples):
- N_nav (2): qub.ca, ustream.to
- V_blank (12): acienciasgalilei.com, cricket365.com, docsach24.co, dumpert.nl, fmodpro.com, hqtv.biz, mixrootmod.com, planetf1.com
- G_gate (13): 4029tv.com, cricket365.com, dumpert.nl, filmizip.com, fmodpro.com, golf365.com, japannews.yomiuri.co.jp, journaldunet.com
- V_layout (70): acienciasgalilei.com, ad4msan.com, ai18.pics, autoexpress.co.uk, avis.com, bookoffonline.co.jp, bostonglobe.com, boxofficeturkiye.com
- V_pixels (69): acienciasgalilei.com, ad4msan.com, ai18.pics, arhplyrics.in, bitchute.com, bookoffonline.co.jp, bostonglobe.com, butcherbox.com
- C_content (52): 13tv.co.il, ally.com, anacondastores.com, avis.com, baltimoresun.com, capitalgazette.com, centurylink.net, chattanoogacw.com
- M_images (25): canoe.com, cricket365.com, dtf.ru, fisslermagaza.com.tr, ge-map-overlays.appspot.com, golf365.com, kpho.com, lifehacker.com
- M_embeds (33): 100percentfedup.com, ai18.pics, aznude.com, beeline.ru, boxofficeturkiye.com, cnpics.org, corrieredellosport.it, docsach24.co
- M_media (85): 4029tv.com, 983thesnake.com, ai18.pics, androidadult.com, ark-unity.com, baddiehub.com, besthdgayporn.com, bigescapegames.com
- V_fonts (8): coventrytelegraph.net, edinburghlive.co.uk, emailnator.com, grimsbytelegraph.co.uk, guidon40hyporadius9.com, play.spotify.com, uniladtech.com, xe.com
- L_placeholder (5): dtf.ru, ottawasun.com, r7.com, seznam.cz, wfsb.com
- P_perf (14): acienciasgalilei.com, all.accor.com, apoteket.se, canadapost-postescanada.ca, creator.fronius.com, docsach24.co, hqtv.biz, kopetnews.id
- F_func (155): 1prime.ru, 2-berega.ru, 4029tv.com, abc7.com, accountkiller.com, androidpolice.com, autocentrum.pl, b-tu.de

---

# ATS case catalog (v4, interim)

- sites with usable vanilla (cdp) and block visits: 4,156
- sites where at least one ATS request is blocked: 3,875 / 4,156 (93.2%)
- sites where at least one ATS script is blocked: 3,728 / 4,156 (89.7%)
- sites where non-ATS code depends on a blocked ATS (reads an undefined ATS global, waits on load/error of a blocked script, or throws naming an ATS global): 2,811 / 4,156 (67.6%)
- labelled sites (cdp and ext agree, see all.md): 4,037; blocked but no breakage (P15 only): 1,948 / 4,037 (48.3%)

## 1. What is blocked

| request type | blocked requests |
|---|---|
| script | 33,763 / 61,270 (55.1%) |
| fetch | 9,951 / 61,270 (16.2%) |
| xhr | 5,781 / 61,270 (9.4%) |
| ping | 4,947 / 61,270 (8.1%) |
| image | 4,516 / 61,270 (7.4%) |
| document | 1,201 / 61,270 (2.0%) |
| stylesheet | 624 / 61,270 (1.0%) |
| other | 478 / 61,270 (0.8%) |
| font | 6 / 61,270 (0.0%) |
| media | 3 / 61,270 (0.0%) |

| category | blocked requests |
|---|---|
| tracking | 47,168 / 61,270 (77.0%) |
| ads | 14,102 / 61,270 (23.0%) |

| blocked domain (top 30) | sites |
|---|---|
| googletagmanager.com | 2,731 / 4,156 (65.7%) |
| doubleclick.net | 989 / 4,156 (23.8%) |
| cloudflareinsights.com | 837 / 4,156 (20.1%) |
| googlesyndication.com | 798 / 4,156 (19.2%) |
| google-analytics.com | 450 / 4,156 (10.8%) |
| scorecardresearch.com | 371 / 4,156 (8.9%) |
| googleapis.com | 328 / 4,156 (7.9%) |
| amazon-adsystem.com | 324 / 4,156 (7.8%) |
| chartbeat.com | 302 / 4,156 (7.3%) |
| google.com | 279 / 4,156 (6.7%) |
| facebook.net | 273 / 4,156 (6.6%) |
| permutive.app | 234 / 4,156 (5.6%) |
| taboola.com | 214 / 4,156 (5.1%) |
| blueconic.net | 214 / 4,156 (5.1%) |
| amazonaws.com | 194 / 4,156 (4.7%) |
| bqstreamer.com | 190 / 4,156 (4.6%) |
| rubiconproject.com | 185 / 4,156 (4.5%) |
| htlbid.com | 169 / 4,156 (4.1%) |
| clarity.ms | 166 / 4,156 (4.0%) |
| ketchcdn.com | 163 / 4,156 (3.9%) |
| cxense.com | 150 / 4,156 (3.6%) |
| yandex.ru | 142 / 4,156 (3.4%) |
| minutemediacdn.com | 139 / 4,156 (3.3%) |
| adobedtm.com | 137 / 4,156 (3.3%) |
| typekit.net | 130 / 4,156 (3.1%) |
| optable.co | 128 / 4,156 (3.1%) |
| liadm.com | 125 / 4,156 (3.0%) |
| youtube.com | 117 / 4,156 (2.8%) |
| truescuba.com | 115 / 4,156 (2.8%) |
| sentry.io | 113 / 4,156 (2.7%) |

## 2. Who loads the blocked scripts (immediate loader of each blocked script request)

| loader | blocked script requests | sites |
|---|---|---|
| page/1p | 21,240 / 33,763 (62.9%) | 3,451 / 4,156 (83.0%) |
| 3p (non-ATS) | 5,897 / 33,763 (17.5%) | 1,784 / 4,156 (42.9%) |
| 1p script | 2,744 / 33,763 (8.1%) | 626 / 4,156 (15.1%) |
| other ATS | 1,652 / 33,763 (4.9%) | 516 / 4,156 (12.4%) |
| CMP | 1,107 / 33,763 (3.3%) | 158 / 4,156 (3.8%) |
| unknown | 988 / 33,763 (2.9%) | 110 / 4,156 (2.6%) |
| tag manager | 135 / 33,763 (0.4%) | 23 / 4,156 (0.6%) |

Same, measured in the vanilla visit (provenance of the scripts that block mode blocks):

| loader in vanilla | blocked script requests | sites |
|---|---|---|
| page/1p | 10,216 / 16,270 (62.8%) | 2,383 / 4,156 (57.3%) |
| other ATS | 2,300 / 16,270 (14.1%) | 772 / 4,156 (18.6%) |
| 1p script | 1,511 / 16,270 (9.3%) | 342 / 4,156 (8.2%) |
| CMP | 1,031 / 16,270 (6.3%) | 157 / 4,156 (3.8%) |
| 3p (non-ATS) | 851 / 16,270 (5.2%) | 265 / 4,156 (6.4%) |
| tag manager | 225 / 16,270 (1.4%) | 73 / 4,156 (1.8%) |
| unknown | 136 / 16,270 (0.8%) | 83 / 4,156 (2.0%) |

| ATS ancestors above a blocked script (vanilla chain) | blocked script requests |
|---|---|
| 0 | 12,342 / 16,270 (75.9%) |
| 1 | 2,872 / 16,270 (17.7%) |
| 2 | 677 / 16,270 (4.2%) |
| 3+ | 379 / 16,270 (2.3%) |

- sites where a blocked script, in the vanilla visit, loads non-ATS code (collateral: never loads under block): 1,165 / 4,156 (28.0%)

| collateral non-ATS domain (top 20) | sites |
|---|---|
| privacymanager.io | 166 / 4,156 (4.0%) |
| mrf.io | 103 / 4,156 (2.5%) |
| yastatic.net | 62 / 4,156 (1.5%) |
| cookielaw.org | 56 / 4,156 (1.3%) |
| ocmthood.com | 52 / 4,156 (1.3%) |
| 152media-ssp.com | 47 / 4,156 (1.1%) |
| google.com | 43 / 4,156 (1.0%) |
| yimg.jp | 40 / 4,156 (1.0%) |
| sbgi.net | 34 / 4,156 (0.8%) |
| googleapis.com | 31 / 4,156 (0.7%) |
| rtbwise.com | 30 / 4,156 (0.7%) |
| deeperdive.ai | 29 / 4,156 (0.7%) |
| cookiebot.com | 27 / 4,156 (0.6%) |
| cloudfront.net | 24 / 4,156 (0.6%) |
| inmobi.com | 24 / 4,156 (0.6%) |
| jsdelivr.net | 24 / 4,156 (0.6%) |
| mantis-intelligence.com | 23 / 4,156 (0.6%) |
| mail.ru | 21 / 4,156 (0.5%) |
| hs-scripts.com | 19 / 4,156 (0.5%) |
| consentmanager.net | 19 / 4,156 (0.5%) |

## 3. Non-ATS code that depends on a blocked ATS

| evidence kind | occurrences |
|---|---|
| global_read | 13,689 / 19,402 (70.6%) |
| load_handler | 5,702 / 19,402 (29.4%) |
| error | 11 / 19,402 (0.1%) |

| ATS global read undefined or named in an error (top 20) | sites |
|---|---|
| googletag | 1,198 / 4,156 (28.8%) |
| __gpp | 825 / 4,156 (19.9%) |
| __tcfapi | 652 / 4,156 (15.7%) |
| __uspapi | 508 / 4,156 (12.2%) |
| OneTrust | 486 / 4,156 (11.7%) |
| gtag | 445 / 4,156 (10.7%) |
| adsbygoogle | 430 / 4,156 (10.3%) |
| ga | 424 / 4,156 (10.2%) |
| pbjs | 350 / 4,156 (8.4%) |
| _comscore | 341 / 4,156 (8.2%) |
| fbq | 332 / 4,156 (8.0%) |
| _fbq | 291 / 4,156 (7.0%) |
| clarity | 251 / 4,156 (6.0%) |
| google_tag_manager | 216 / 4,156 (5.2%) |
| apstag | 192 / 4,156 (4.6%) |
| newrelic | 170 / 4,156 (4.1%) |
| ym | 162 / 4,156 (3.9%) |
| chartbeat | 159 / 4,156 (3.8%) |
| NREUM | 158 / 4,156 (3.8%) |
| _sf_async_config | 150 / 4,156 (3.6%) |

## 4. Breakage cases by pattern

A case is one (site, signal) from the label. Pattern is assigned from evidence in the block visit (see catalog_ats.py). Restoration columns are over the cases that are in the real-time evaluation set (eval.jsonl).

| pattern | cases | sites | first: load / settle·scrolled / interaction | restored: fixed | stub | late | shadow swap | any tactic |
|---|---|---|---|---|---|---|---|---|
| P1 페이지 가림(anti-flicker)이 풀리지 않음 | 4 / 3,026 (0.1%) | 2 / 1,862 (0.1%) | 2 / 2 / 0 | 2 / 2 (100.0%) | 2 / 2 (100.0%) | 0 / 2 (0.0%) | 2 / 2 (100.0%) | 2 / 2 (100.0%) |
| P2 동의(CMP) 신호·UI 의존 (weak 2) | 6 / 3,026 (0.2%) | 6 / 1,862 (0.3%) | 2 / 4 / 0 | 2 / 5 (40.0%) | 2 / 5 (40.0%) | 2 / 5 (40.0%) | 3 / 5 (60.0%) | 3 / 5 (60.0%) |
| P3 레이아웃·광고 자리 의존 | 742 / 3,026 (24.5%) | 469 / 1,862 (25.2%) | 262 / 480 / 0 | 229 / 582 (39.3%) | 251 / 582 (43.1%) | 202 / 582 (34.7%) | 400 / 582 (68.7%) | 431 / 582 (74.1%) |
| P4 ATS 전역 미정의로 초기화 중단 (weak 115) | 161 / 3,026 (5.3%) | 161 / 1,862 (8.6%) | 0 / 0 / 161 | 23 / 124 (18.5%) | 11 / 124 (8.9%) | 76 / 124 (61.3%) | 91 / 124 (73.4%) | 99 / 124 (79.8%) |
| P5 로드 콜백 사슬 (onload/require) (weak 103) | 109 / 3,026 (3.6%) | 109 / 1,862 (5.9%) | 0 / 0 / 109 | 15 / 81 (18.5%) | 7 / 81 (8.6%) | 39 / 81 (48.1%) | 48 / 81 (59.3%) | 50 / 81 (61.7%) |
| P6 ATS 로더(태그 매니저·광고 로더) 하위 트리 소실 | 250 / 3,026 (8.3%) | 241 / 1,862 (12.9%) | 94 / 93 / 63 | 70 / 182 (38.5%) | 54 / 182 (29.7%) | 86 / 182 (47.3%) | 115 / 182 (63.2%) | 124 / 182 (68.1%) |
| P7 추적과 기능이 한 스크립트·호스트에 섞임 | 99 / 3,026 (3.3%) | 99 / 1,862 (5.3%) | 0 / 0 / 99 | 9 / 84 (10.7%) | 4 / 84 (4.8%) | 54 / 84 (64.3%) | 61 / 84 (72.6%) | 62 / 84 (73.8%) |
| P8 ATS 응답 데이터 의존 (weak 38) | 75 / 3,026 (2.5%) | 72 / 1,862 (3.9%) | 27 / 22 / 26 | 13 / 54 (24.1%) | 14 / 54 (25.9%) | 32 / 54 (59.3%) | 36 / 54 (66.7%) | 38 / 54 (70.4%) |
| P9 앱 부팅(하이드레이션) 중단 | 1 / 3,026 (0.0%) | 1 / 1,862 (0.1%) | 0 / 0 / 1 | – | – | – | – | – |
| P10 링크 이동이 추적에 걸림 | 157 / 3,026 (5.2%) | 157 / 1,862 (8.4%) | 0 / 0 / 157 | 45 / 112 (40.2%) | 49 / 112 (43.8%) | 44 / 112 (39.3%) | 42 / 112 (37.5%) | 63 / 112 (56.2%) |
| P11 폼 제출이 추적에 걸림 | 4 / 3,026 (0.1%) | 4 / 1,862 (0.2%) | 0 / 0 / 4 | 2 / 3 (66.7%) | 1 / 3 (33.3%) | 1 / 3 (33.3%) | 2 / 3 (66.7%) | 2 / 3 (66.7%) |
| P12 클릭 핸들러 중간 throw | 20 / 3,026 (0.7%) | 20 / 1,862 (1.1%) | 0 / 0 / 20 | 3 / 17 (17.6%) | 1 / 17 (5.9%) | 13 / 17 (76.5%) | 12 / 17 (70.6%) | 14 / 17 (82.4%) |
| P13 광고 SDK에 묶인 미디어 재생 | 76 / 3,026 (2.5%) | 76 / 1,862 (4.1%) | 16 / 60 / 0 | 23 / 58 (39.7%) | 18 / 58 (31.0%) | 18 / 58 (31.0%) | 35 / 58 (60.3%) | 35 / 58 (60.3%) |
| P16 콘솔 에러만 남음 | 337 / 3,026 (11.1%) | 337 / 1,862 (18.1%) | 337 / 0 / 0 | – | – | – | – | – |
| P17 정적 자원(이미지·폰트·임베드) 누락 | 574 / 3,026 (19.0%) | 521 / 1,862 (28.0%) | 257 / 317 / 0 | 181 / 435 (41.6%) | 196 / 435 (45.1%) | 193 / 435 (44.4%) | 298 / 435 (68.5%) | 308 / 435 (70.8%) |
| P18 느려짐 (타임아웃 대기) | 239 / 3,026 (7.9%) | 239 / 1,862 (12.8%) | 161 / 78 / 0 | 148 / 182 (81.3%) | 138 / 182 (75.8%) | 136 / 182 (74.7%) | 156 / 182 (85.7%) | 168 / 182 (92.3%) |
| P19 광고 차단 감지 벽 | 106 / 3,026 (3.5%) | 106 / 1,862 (5.7%) | 70 / 36 / 0 | 37 / 80 (46.2%) | 63 / 80 (78.8%) | 13 / 80 (16.2%) | 66 / 80 (82.5%) | 68 / 80 (85.0%) |
| P20 문서·이동 자체 차단 | 24 / 3,026 (0.8%) | 24 / 1,862 (1.3%) | 24 / 0 / 0 | 10 / 19 (52.6%) | 13 / 19 (68.4%) | 9 / 19 (47.4%) | 13 / 19 (68.4%) | 17 / 19 (89.5%) |
| P? 증거 부족 (기능 깨짐, 원인 미확정) (weak 42) | 42 / 3,026 (1.4%) | 42 / 1,862 (2.3%) | 0 / 0 / 42 | 11 / 37 (29.7%) | 9 / 37 (24.3%) | 26 / 37 (70.3%) | 23 / 37 (62.2%) | 30 / 37 (81.1%) |

- cases: 3,026 on 1,862 broken sites

## 5. Signal × pattern

| signal | P1 | P2 | P3 | P4 | P5 | P6 | P7 | P8 | P9 | P10 | P11 | P12 | P13 | P16 | P17 | P18 | P19 | P20 | P? |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C_content |  |  |  |  |  | 152 |  | 40 |  |  |  |  |  |  |  |  |  |  |  |
| E_error |  |  |  |  |  |  |  |  |  |  |  |  |  | 337 |  |  |  |  |  |
| F_func |  |  |  | 161 | 109 | 63 | 99 | 26 | 1 | 157 | 4 | 20 |  |  |  |  |  |  | 42 |
| G_gate | 2 | 2 |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 106 |  |  |
| L_placeholder |  |  |  |  |  | 35 |  | 9 |  |  |  |  |  |  |  |  |  |  |  |
| M_embeds |  | 4 |  |  |  |  |  |  |  |  |  |  |  |  | 193 |  |  |  |  |
| M_images |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 200 |  |  |  |  |
| M_media |  |  |  |  |  |  |  |  |  |  |  |  | 76 |  | 138 |  |  |  |  |
| N_nav |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 24 |  |
| P_perf |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 239 |  |  |  |
| V_blank | 2 |  | 93 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| V_fonts |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 43 |  |  |  |  |
| V_layout |  |  | 394 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| V_pixels |  |  | 255 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

---

# LLM patch inputs: one per ATS breakage case

- cases: 3,026 (from catalog rows; skipped for missing block record: 0)
- `input` holds only what the browser knows during the visit. `_eval` (vanilla label) is for scoring only.

| field filled | cases |
|---|---|
| blocked code request (script/frame/stylesheet) | 2,933 / 3,026 (96.9%) |
| suspect named (culprit evidence) | 693 / 3,026 (22.9%) |
| loader chain of a blocked code request | 2,933 / 3,026 (96.9%) |
| consumer (page code that waited / read / threw) | 2,608 / 3,026 (86.2%) |
| consumer code snippet obtained | 1,603 / 3,026 (53.0%) |
| site has the real-time runs (shadow/stub/late) | 2,308 / 3,026 (76.3%) |
| of those: site flagged by a runtime detector | 2,179 / 2,308 (94.4%) |
| of those: this signal flagged by the shadow diff | 1,350 / 2,308 (58.5%) |
| of those: in-visit tactic outcomes recorded | 2,308 / 2,308 (100.0%) |

| pattern | cases | suspect | chain | consumer code |
|---|---|---|---|---|
| P3 | 742 | 0 / 742 (0.0%) | 722 / 742 (97.3%) | 377 / 742 (50.8%) |
| P17 | 574 | 0 / 574 (0.0%) | 562 / 574 (97.9%) | 303 / 574 (52.8%) |
| P16 | 337 | 0 / 337 (0.0%) | 327 / 337 (97.0%) | 192 / 337 (57.0%) |
| P6 | 250 | 250 / 250 (100.0%) | 250 / 250 (100.0%) | 132 / 250 (52.8%) |
| P18 | 239 | 0 / 239 (0.0%) | 219 / 239 (91.6%) | 95 / 239 (39.7%) |
| P4 | 161 | 153 / 161 (95.0%) | 161 / 161 (100.0%) | 104 / 161 (64.6%) |
| P10 | 157 | 0 / 157 (0.0%) | 143 / 157 (91.1%) | 82 / 157 (52.2%) |
| P5 | 109 | 107 / 109 (98.2%) | 109 / 109 (100.0%) | 82 / 109 (75.2%) |
| P19 | 106 | 0 / 106 (0.0%) | 105 / 106 (99.1%) | 54 / 106 (50.9%) |
| P7 | 99 | 99 / 99 (100.0%) | 99 / 99 (100.0%) | 51 / 99 (51.5%) |
| P13 | 76 | 76 / 76 (100.0%) | 76 / 76 (100.0%) | 58 / 76 (76.3%) |
| P8 | 75 | 0 / 75 (0.0%) | 75 / 75 (100.0%) | 47 / 75 (62.7%) |
| P? | 42 | 0 / 42 (0.0%) | 38 / 42 (90.5%) | 0 / 42 (0.0%) |
| P20 | 24 | 0 / 24 (0.0%) | 13 / 24 (54.2%) | 2 / 24 (8.3%) |
| P12 | 20 | 0 / 20 (0.0%) | 20 / 20 (100.0%) | 17 / 20 (85.0%) |
| P2 | 6 | 4 / 6 (66.7%) | 5 / 6 (83.3%) | 6 / 6 (100.0%) |
| P1 | 4 | 4 / 4 (100.0%) | 4 / 4 (100.0%) | 0 / 4 (0.0%) |
| P11 | 4 | 0 / 4 (0.0%) | 4 / 4 (100.0%) | 1 / 4 (25.0%) |
| P9 | 1 | 0 / 1 (0.0%) | 1 / 1 (100.0%) | 0 / 1 (0.0%) |

---

```
sites where shadow flags F_func: 462; label F_func: 343; false positive sites: 119

false-positive probe hits by cause (element / link):
  E1 tracker_handler: 121 / 284 (42.6%)
  E2 vanilla_dead: 105 / 284 (37.0%)
  E3 request_only: 4 / 284 (1.4%)
  E4 block_missing: 13 / 284 (4.6%)
  E5 other: 16 / 284 (5.6%)
  L1 vanilla_dead: 24 / 284 (8.5%)
  L2 slow_only: 1 / 284 (0.4%)

true-positive element hits whose shadow handler is ATS-owned (would be lost by an E1 filter): 0 / 398 (0.0%)

false-positive sites by cause set:
  E2 vanilla_dead: 62 / 119 (52.1%)
  L1 vanilla_dead: 15 / 119 (12.6%)
  E1 tracker_handler + E2 vanilla_dead: 11 / 119 (9.2%)
  E1 tracker_handler + E5 other: 10 / 119 (8.4%)
  E4 block_missing: 5 / 119 (4.2%)
  E1 tracker_handler + L1 vanilla_dead: 4 / 119 (3.4%)
  E3 request_only: 2 / 119 (1.7%)
  E5 other: 2 / 119 (1.7%)
  E1 tracker_handler + E3 request_only: 2 / 119 (1.7%)
  E4 block_missing + L1 vanilla_dead: 1 / 119 (0.8%)
  E4 block_missing + E5 other: 1 / 119 (0.8%)
  L2 slow_only: 1 / 119 (0.8%)
  E1 tracker_handler + E5 other + L1 vanilla_dead: 1 / 119 (0.8%)
  E1 tracker_handler + E4 block_missing: 1 / 119 (0.8%)
  E2 vanilla_dead + E4 block_missing: 1 / 119 (0.8%)
```
