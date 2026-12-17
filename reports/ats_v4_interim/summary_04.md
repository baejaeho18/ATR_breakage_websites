# v4 interim report 04 (2026-12-17 20:50 UTC)

Crawl: 4,969 sites in all 4 base modes at analysis time (5,054 at 20:50). Real-time set: 2,300 sites with all six modes, up from 1,685.

## Incident: container restart, crawl down about 1 h
- The watcher was removed at 18:27 to save tokens. After that, no background task was running in the session.
- The container was reclaimed at about 19:05, and the crawl and the supervisor died with it.
- 20:06: restarted. No truncated run files were found.
- Cause: the session's container stays alive only while a background task runs in the session. The watcher had been doing that job.
- Fix: a 2-hour keep-alive background task. It wakes the session once every 2 h, with a minimal restart and no report.

## Results (2,300 real-time sites; 857 labelled broken)

| measure | report 03 (1,685) | report 04 (2,300) |
|---|---|---|
| broken (any kind except error-only) | 599 / 1685 (35.5%) | 857 / 2300 (37.3%) |
| neutralize by default (shadow), fully restored | 365 / 599 (60.9%) | 526 / 857 (61.4%) |
| stub, late or shadow swap | 402 / 599 (67.1%) | 584 / 857 (68.1%) |
| still broken on the neutralized page | 229 / 1680 (13.6%) | 322 / 2287 (14.1%) |
| monitors on the neutralized page: precision | 186 / 1222 (15.2%) | 272 / 1679 (16.2%) |
| monitors on the neutralized page: recall | 186 / 229 (81.2%) | 272 / 322 (84.5%) |
| new load failure under shadow | 0 / 1086 (0.0%) | 4 / 1443 (0.3%) |
| ATS cases (LLM inputs generated) | 1,924 on 1,187 sites | 2,410 on 1,485 sites |
| LLM inputs with consumer code snippet | 1,018 / 1,924 (52.9%) | 1,271 / 2,410 (52.7%) |

## Open items
- **Monitors on the neutralized page are the weakest stage** (precision 16.2%).
  - Next step: count only signals linked to a neutralized ATS (error stack, faked onload, handler calling an ATS function).
- **Shadow F_func false positives**: 95 sites. Vanilla instability only (E2 or L1 alone): 57 / 95 (60.0%).
- **Shadow new load failures**: 4 sites. Not yet inspected.
- Ad skins (fox56.com); the C_content/V_pixels/P_perf operating point; the decision on re-crawling bot-blocked sites (headful) is pending.

---
# All-kind breakage signals (v4, interim)

- sites crawled in all 4 modes: 4969; both unblocked visits loaded: 3278 / 4969 (66.0%)
- with page-state captures in all modes: 3257 / 3278 (99.4%); with screenshots: 3249 / 3278 (99.1%) (pixel test skipped where ads fill >= 10% of the unblocked viewport: 1184)
- **any breakage (excluding error-only)**: 1214 / 3278 (37.0%); with a visible (non-interaction, non-timing) symptom: 786 / 3278 (24.0%)

| signal | meaning | sites | restored by `fixed` | first seen at load / settle / scrolled / interaction |
|---|---|---|---|---|
| N_nav | page does not load / error page / different final page | 20 / 3278 (0.6%) | 14 / 20 (70.0%) | 20 / 0 / 0 / 0 |
| V_blank | page (mostly) blank or covered by one element | 79 / 3278 (2.4%) | 39 / 79 (49.4%) | 50 / 22 / 7 / 0 |
| G_gate | page hidden, scroll locked or covered by a new overlay | 90 / 3278 (2.7%) | 43 / 90 (47.8%) | 60 / 26 / 4 / 0 |
| V_layout | layout differs (element grid / page height) | 316 / 3278 (9.6%) | 125 / 316 (39.6%) | 165 / 111 / 40 / 0 |
| V_pixels | screenshot differs beyond the unblocked-vs-unblocked noise | 200 / 3278 (6.1%) | 59 / 200 (29.5%) | 0 / 200 / 0 / 0 |
| C_content | text content or headings missing | 153 / 3278 (4.7%) | 60 / 153 (39.2%) | 84 / 42 / 27 / 0 |
| M_images | images broken or not loaded | 151 / 3278 (4.6%) | 53 / 151 (35.1%) | 88 / 41 / 22 / 0 |
| M_embeds | non-ATS embedded frame missing (video, map, widget) | 160 / 3278 (4.9%) | 94 / 160 (58.8%) | 57 / 33 / 70 / 0 |
| M_media | audio/video player missing or not playable | 166 / 3278 (5.1%) | 52 / 166 (31.3%) | 47 / 75 / 44 / 0 |
| V_fonts | web fonts / icon fonts fail | 33 / 3278 (1.0%) | 20 / 33 (60.6%) | 23 / 8 / 2 / 0 |
| L_placeholder | loading spinners/skeletons stay | 32 / 3278 (1.0%) | 22 / 32 (68.8%) | 12 / 9 / 11 / 0 |
| P_perf | first paint / largest paint much later, or big layout shift | 196 / 3278 (6.0%) | 159 / 196 (81.1%) | 134 / 24 / 38 / 0 |
| F_func | interaction or link breaks (extract_cases.py) | 543 / 3278 (16.6%) | 132 / 543 (24.3%) | 0 / 0 / 0 / 543 |
| E_error | new non-ATS JS error only (no other symptom) | 271 / 3278 (8.3%) | 0 / 271 (0.0%) | 271 / 0 / 0 / 0 |

| transient only at load (gone by settle; not counted above) | sites |
|---|---|
| M_images | 243 / 3278 (7.4%) |
| V_layout | 131 / 3278 (4.0%) |
| C_content | 90 / 3278 (2.7%) |
| L_placeholder | 41 / 3278 (1.3%) |
| V_blank | 39 / 3278 (1.2%) |
| G_gate | 35 / 3278 (1.1%) |
| M_embeds | 16 / 3278 (0.5%) |
| M_media | 16 / 3278 (0.5%) |
| V_fonts | 9 / 3278 (0.3%) |

| number of breakage kinds per broken site | sites |
|---|---|
| 1 | 717 / 1214 (59.1%) |
| 2 | 250 / 1214 (20.6%) |
| 3 | 125 / 1214 (10.3%) |
| 4 | 79 / 1214 (6.5%) |
| 5 | 28 / 1214 (2.3%) |
| 6 | 14 / 1214 (1.2%) |
| 7 | 1 / 1214 (0.1%) |

---

# Real-time detection (shadow / block-only) and current-visit restoration

- sites with labels and all six modes: 2300; labelled broken (any kind except error-only): 857 / 2300 (37.3%)
- shadow visit failed to load: 13 / 2300 (0.6%)
- skipped: block and shadow visits more than 600 s apart (backfilled; page content drifts): 75

## Site level: does the detector flag the site (any kind)?

| detector | sites flagged | precision | recall |
|---|---|---|---|
| A. shadow diff (any signal) | 882 / 2300 (38.3%) | 656 / 882 (74.4%) | 656 / 857 (76.5%) |
| A. shadow diff, excluding V_pixels / P_perf | 740 / 2300 (32.2%) | 579 / 740 (78.2%) | 579 / 857 (67.6%) |
| B. block-only (any rule) | 1736 / 2300 (75.5%) | 725 / 1736 (41.8%) | 725 / 857 (84.6%) |
| A and B | 734 / 2300 (31.9%) | 562 / 734 (76.6%) | 562 / 857 (65.6%) |
| A or B | 1884 / 2300 (81.9%) | 819 / 1884 (43.5%) | 819 / 857 (95.6%) |

## Per kind: shadow diff signal vs the same label

| kind | label sites | shadow flagged | precision | recall |
|---|---|---|---|---|
| N_nav | 15 | 11 | 10 / 11 (90.9%) | 10 / 15 (66.7%) |
| V_blank | 55 | 48 | 43 / 48 (89.6%) | 43 / 55 (78.2%) |
| G_gate | 63 | 59 | 52 / 59 (88.1%) | 52 / 63 (82.5%) |
| V_layout | 229 | 236 | 154 / 236 (65.3%) | 154 / 229 (67.2%) |
| V_pixels | 150 | 185 | 97 / 185 (52.4%) | 97 / 150 (64.7%) |
| C_content | 100 | 124 | 48 / 124 (38.7%) | 48 / 100 (48.0%) |
| M_images | 109 | 127 | 85 / 127 (66.9%) | 85 / 109 (78.0%) |
| M_embeds | 103 | 59 | 36 / 59 (61.0%) | 36 / 103 (35.0%) |
| M_media | 117 | 68 | 54 / 68 (79.4%) | 54 / 117 (46.2%) |
| V_fonts | 23 | 28 | 18 / 28 (64.3%) | 18 / 23 (78.3%) |
| L_placeholder | 24 | 29 | 17 / 29 (58.6%) | 17 / 24 (70.8%) |
| P_perf | 139 | 194 | 108 / 194 (55.7%) | 108 / 139 (77.7%) |
| F_func | 380 | 351 | 256 / 351 (72.9%) | 256 / 380 (67.4%) |

## Block-only rules vs "site broken (any kind)"

| rule | sites flagged | precision | recall |
|---|---|---|---|
| B_nav | 13 / 2300 (0.6%) | 13 / 13 (100.0%) | 13 / 857 (1.5%) |
| B_err_ats | 10 / 2300 (0.4%) | 8 / 10 (80.0%) | 8 / 857 (0.9%) |
| B_err_type | 628 / 2300 (27.3%) | 266 / 628 (42.4%) | 266 / 857 (31.0%) |
| B_onload_blocked | 747 / 2300 (32.5%) | 363 / 747 (48.6%) | 363 / 857 (42.4%) |
| B_hidden | 2 / 2300 (0.1%) | 2 / 2 (100.0%) | 2 / 857 (0.2%) |
| B_gate | 488 / 2300 (21.2%) | 227 / 488 (46.5%) | 227 / 857 (26.5%) |
| B_blank | 361 / 2300 (15.7%) | 146 / 361 (40.4%) | 146 / 857 (17.0%) |
| B_spinner | 289 / 2300 (12.6%) | 144 / 289 (49.8%) | 144 / 857 (16.8%) |
| B_img | 48 / 2300 (2.1%) | 24 / 48 (50.0%) | 24 / 857 (2.8%) |
| B_deadclick | 488 / 2300 (21.2%) | 174 / 488 (35.7%) | 174 / 857 (20.3%) |
| B_deadlink | 341 / 2300 (14.8%) | 175 / 341 (51.3%) | 175 / 857 (20.4%) |

## When the shadow diff first flags a broken site

| moment | sites |
|---|---|
| load | 333 / 656 (50.8%) |
| settle | 125 / 656 (19.1%) |
| scrolled | 52 / 656 (7.9%) |
| interaction | 146 / 656 (22.3%) |

## Current-visit restoration of labelled breakage

A signal counts as restored when the page under that mode passes the same test against the two vanilla visits.

| kind | label sites | fixed (lists) | stub (templates, 0 ms, no network) | late (re-run blocked scripts in place at load+1 s, egress faked) | shadow swap (ATS code from the start, egress faked) |
|---|---|---|---|---|---|
| N_nav | 15 | 8 / 15 (53.3%) | 12 / 15 (80.0%) | 7 / 15 (46.7%) | 10 / 15 (66.7%) |
| V_blank | 55 | 27 / 54 (50.0%) | 37 / 54 (68.5%) | 8 / 54 (14.8%) | 42 / 54 (77.8%) |
| G_gate | 63 | 30 / 62 (48.4%) | 50 / 62 (80.6%) | 9 / 62 (14.5%) | 50 / 62 (80.6%) |
| V_layout | 229 | 93 / 227 (41.0%) | 100 / 227 (44.1%) | 95 / 227 (41.9%) | 164 / 226 (72.6%) |
| V_pixels | 150 | 48 / 150 (32.0%) | 53 / 150 (35.3%) | 40 / 150 (26.7%) | 89 / 148 (60.1%) |
| C_content | 100 | 36 / 100 (36.0%) | 30 / 100 (30.0%) | 38 / 100 (38.0%) | 57 / 100 (57.0%) |
| M_images | 109 | 39 / 109 (35.8%) | 54 / 109 (49.5%) | 43 / 109 (39.4%) | 86 / 109 (78.9%) |
| M_embeds | 103 | 54 / 103 (52.4%) | 50 / 103 (48.5%) | 59 / 103 (57.3%) | 71 / 103 (68.9%) |
| M_media | 117 | 40 / 117 (34.2%) | 39 / 117 (33.3%) | 37 / 117 (31.6%) | 55 / 117 (47.0%) |
| V_fonts | 23 | 13 / 23 (56.5%) | 11 / 23 (47.8%) | 12 / 23 (52.2%) | 16 / 23 (69.6%) |
| L_placeholder | 24 | 18 / 24 (75.0%) | 16 / 24 (66.7%) | 17 / 24 (70.8%) | 22 / 24 (91.7%) |
| P_perf | 139 | 113 / 137 (82.5%) | 108 / 136 (79.4%) | 104 / 137 (75.9%) | 121 / 137 (88.3%) |
| F_func | 380 | 91 / 380 (23.9%) | 67 / 380 (17.6%) | 220 / 380 (57.9%) | 240 / 380 (63.2%) |

| site fully restored (all its kinds) | sites |
|---|---|
| fixed (lists) | 279 / 857 (32.6%) |
| stub (templates, 0 ms, no network) | 271 / 857 (31.6%) |
| late (re-run blocked scripts in place at load+1 s, egress faked) | 394 / 857 (46.0%) |
| shadow swap (ATS code from the start, egress faked) | 526 / 857 (61.4%) |
| stub, then late if still broken (no swap) | 479 / 857 (55.9%) |
| stub, late, or shadow swap | 584 / 857 (68.1%) |
| stub fails to load on a site that is fine under block (new breakage) | 5 / 1443 (0.3%) |
| late fails to load on a site that is fine under block (new breakage) | 8 / 1443 (0.6%) |
| shadow fails to load on a site that is fine under block (new breakage) | 4 / 1443 (0.3%) |

## First-visit mode: user sees the neutralized page; in-page monitors look for what is still broken

- sites: 2287; still broken on the neutralized page (any labelled kind not restored by shadow): 322 / 2287 (14.1%)

| monitor on the neutralized page | sites flagged | precision | recall |
|---|---|---|---|
| any monitor | 1679 / 2287 (73.4%) | 272 / 1679 (16.2%) | 272 / 322 (84.5%) |
| B_blank | 342 / 2287 (15.0%) | 46 / 342 (13.5%) | 46 / 322 (14.3%) |
| B_deadclick | 464 / 2287 (20.3%) | 53 / 464 (11.4%) | 53 / 322 (16.5%) |
| B_deadlink | 530 / 2287 (23.2%) | 120 / 530 (22.6%) | 120 / 322 (37.3%) |
| B_err_ats | 41 / 2287 (1.8%) | 18 / 41 (43.9%) | 18 / 322 (5.6%) |
| B_err_type | 826 / 2287 (36.1%) | 150 / 826 (18.2%) | 150 / 322 (46.6%) |
| B_gate | 486 / 2287 (21.3%) | 89 / 486 (18.3%) | 89 / 322 (27.6%) |
| B_img | 47 / 2287 (2.1%) | 10 / 47 (21.3%) | 10 / 322 (3.1%) |
| B_onload_blocked | 265 / 2287 (11.6%) | 62 / 265 (23.4%) | 62 / 322 (19.3%) |
| B_spinner | 298 / 2287 (13.0%) | 45 / 298 (15.1%) | 45 / 322 (14.0%) |
| any monitor except errors / onload | 1402 / 2287 (61.3%) | 235 / 1402 (16.8%) | 235 / 322 (73.0%) |

- shadow: ATS requests fetched (code: script/stylesheet/frame, sent without Referer/Cookie): 62610 / 165425 (37.8%); answered locally (never sent): 102815 / 165425 (62.2%)
- time between block and shadow visit of a site: median 48 s (sites crawled before shadow existed were backfilled later; their page content may have changed)

---

| kind | label sites | fixed | stub | late | shadow swap | stub→late→shadow |
|---|---|---|---|---|---|---|
| N_nav | 15 | 8 / 15 (53.3%) | 12 / 15 (80.0%) | 7 / 15 (46.7%) | 10 / 15 (66.7%) | 13 / 15 (86.7%) |
| V_blank | 55 | 27 / 54 (50.0%) | 37 / 54 (68.5%) | 8 / 54 (14.8%) | 42 / 54 (77.8%) | 44 / 55 (80.0%) |
| G_gate | 63 | 30 / 62 (48.4%) | 50 / 62 (80.6%) | 9 / 62 (14.5%) | 50 / 62 (80.6%) | 52 / 63 (82.5%) |
| V_layout | 229 | 93 / 227 (41.0%) | 100 / 227 (44.1%) | 95 / 227 (41.9%) | 164 / 226 (72.6%) | 174 / 229 (76.0%) |
| V_pixels | 150 | 48 / 150 (32.0%) | 53 / 150 (35.3%) | 40 / 150 (26.7%) | 89 / 148 (60.1%) | 99 / 150 (66.0%) |
| C_content | 100 | 36 / 100 (36.0%) | 30 / 100 (30.0%) | 38 / 100 (38.0%) | 57 / 100 (57.0%) | 61 / 100 (61.0%) |
| M_images | 109 | 39 / 109 (35.8%) | 54 / 109 (49.5%) | 43 / 109 (39.4%) | 86 / 109 (78.9%) | 90 / 109 (82.6%) |
| M_embeds | 103 | 54 / 103 (52.4%) | 50 / 103 (48.5%) | 59 / 103 (57.3%) | 71 / 103 (68.9%) | 73 / 103 (70.9%) |
| M_media | 117 | 40 / 117 (34.2%) | 39 / 117 (33.3%) | 37 / 117 (31.6%) | 55 / 117 (47.0%) | 55 / 117 (47.0%) |
| V_fonts | 23 | 13 / 23 (56.5%) | 11 / 23 (47.8%) | 12 / 23 (52.2%) | 16 / 23 (69.6%) | 18 / 23 (78.3%) |
| L_placeholder | 24 | 18 / 24 (75.0%) | 16 / 24 (66.7%) | 17 / 24 (70.8%) | 22 / 24 (91.7%) | 22 / 24 (91.7%) |
| P_perf | 139 | 113 / 137 (82.5%) | 108 / 136 (79.4%) | 104 / 137 (75.9%) | 121 / 137 (88.3%) | 128 / 139 (92.1%) |
| F_func | 380 | 91 / 380 (23.9%) | 67 / 380 (17.6%) | 220 / 380 (57.9%) | 240 / 380 (63.2%) | 272 / 380 (71.6%) |

Not restored by any in-visit tactic (examples):
- N_nav (2): qub.ca, ustream.to
- V_blank (11): acienciasgalilei.com, cricket365.com, docsach24.co, dumpert.nl, fmodpro.com, hqtv.biz, planetf1.com, redbolivision.tv.bo
- G_gate (11): 4029tv.com, cricket365.com, dumpert.nl, filmizip.com, fmodpro.com, japannews.yomiuri.co.jp, journaldunet.com, planetf1.com
- V_layout (55): acienciasgalilei.com, ad4msan.com, autoexpress.co.uk, avis.com, bookoffonline.co.jp, bostonglobe.com, boxofficeturkiye.com, bradleybraves.com
- V_pixels (51): acienciasgalilei.com, ad4msan.com, bitchute.com, bookoffonline.co.jp, bostonglobe.com, butcherbox.com, casabrutus.com, cnxxx.org
- C_content (39): 13tv.co.il, ally.com, anacondastores.com, avis.com, capitalgazette.com, centurylink.net, chattanoogacw.com, cnpics.org
- M_images (19): canoe.com, cricket365.com, ge-map-overlays.appspot.com, kpho.com, lifehacker.com, mathplayzone.com, myhermes.de, netronline.com
- M_embeds (30): aznude.com, beeline.ru, boxofficeturkiye.com, cnpics.org, corrieredellosport.it, docsach24.co, fox28savannah.com, fox56.com
- M_media (62): 4029tv.com, 983thesnake.com, ark-unity.com, bigescapegames.com, birminghammail.co.uk, chapintv.com, cnxxx.org, coventrytelegraph.net
- V_fonts (5): coventrytelegraph.net, edinburghlive.co.uk, emailnator.com, guidon40hyporadius9.com, uniladtech.com
- L_placeholder (2): ottawasun.com, wfsb.com
- P_perf (11): acienciasgalilei.com, apoteket.se, canadapost-postescanada.ca, docsach24.co, hqtv.biz, kopetnews.id, mapquest.com, shop-apotheke.com
- F_func (108): 1prime.ru, 2-berega.ru, 4029tv.com, abc7.com, accountkiller.com, autocentrum.pl, b-tu.de, benjaminellisbernard.fr

---

# ATS case catalog (v4, interim)

- sites with usable vanilla (cdp) and block visits: 3,347
- sites where at least one ATS request is blocked: 3,123 / 3,347 (93.3%)
- sites where at least one ATS script is blocked: 2,993 / 3,347 (89.4%)
- sites where non-ATS code depends on a blocked ATS (reads an undefined ATS global, waits on load/error of a blocked script, or throws naming an ATS global): 2,280 / 3,347 (68.1%)
- labelled sites (cdp and ext agree, see all.md): 3,260; blocked but no breakage (P15 only): 1,598 / 3,260 (49.0%)

## 1. What is blocked

| request type | blocked requests |
|---|---|
| script | 27,001 / 49,593 (54.4%) |
| fetch | 8,060 / 49,593 (16.3%) |
| xhr | 4,779 / 49,593 (9.6%) |
| ping | 4,032 / 49,593 (8.1%) |
| image | 3,754 / 49,593 (7.6%) |
| document | 985 / 49,593 (2.0%) |
| stylesheet | 500 / 49,593 (1.0%) |
| other | 475 / 49,593 (1.0%) |
| font | 6 / 49,593 (0.0%) |
| media | 1 / 49,593 (0.0%) |

| category | blocked requests |
|---|---|
| tracking | 38,195 / 49,593 (77.0%) |
| ads | 11,398 / 49,593 (23.0%) |

| blocked domain (top 30) | sites |
|---|---|
| googletagmanager.com | 2,191 / 3,347 (65.5%) |
| doubleclick.net | 800 / 3,347 (23.9%) |
| cloudflareinsights.com | 665 / 3,347 (19.9%) |
| googlesyndication.com | 660 / 3,347 (19.7%) |
| google-analytics.com | 357 / 3,347 (10.7%) |
| scorecardresearch.com | 306 / 3,347 (9.1%) |
| amazon-adsystem.com | 264 / 3,347 (7.9%) |
| googleapis.com | 261 / 3,347 (7.8%) |
| chartbeat.com | 246 / 3,347 (7.3%) |
| google.com | 228 / 3,347 (6.8%) |
| facebook.net | 212 / 3,347 (6.3%) |
| permutive.app | 192 / 3,347 (5.7%) |
| taboola.com | 174 / 3,347 (5.2%) |
| blueconic.net | 171 / 3,347 (5.1%) |
| amazonaws.com | 157 / 3,347 (4.7%) |
| bqstreamer.com | 155 / 3,347 (4.6%) |
| rubiconproject.com | 154 / 3,347 (4.6%) |
| htlbid.com | 134 / 3,347 (4.0%) |
| ketchcdn.com | 132 / 3,347 (3.9%) |
| clarity.ms | 130 / 3,347 (3.9%) |
| yandex.ru | 117 / 3,347 (3.5%) |
| cxense.com | 117 / 3,347 (3.5%) |
| minutemediacdn.com | 111 / 3,347 (3.3%) |
| adobedtm.com | 110 / 3,347 (3.3%) |
| optable.co | 106 / 3,347 (3.2%) |
| truescuba.com | 99 / 3,347 (3.0%) |
| typekit.net | 99 / 3,347 (3.0%) |
| liadm.com | 99 / 3,347 (3.0%) |
| youtube.com | 95 / 3,347 (2.8%) |
| sentry.io | 84 / 3,347 (2.5%) |

## 2. Who loads the blocked scripts (immediate loader of each blocked script request)

| loader | blocked script requests | sites |
|---|---|---|
| page/1p | 16,921 / 27,001 (62.7%) | 2,775 / 3,347 (82.9%) |
| 3p (non-ATS) | 4,774 / 27,001 (17.7%) | 1,423 / 3,347 (42.5%) |
| 1p script | 2,189 / 27,001 (8.1%) | 506 / 3,347 (15.1%) |
| other ATS | 1,339 / 27,001 (5.0%) | 413 / 3,347 (12.3%) |
| CMP | 917 / 27,001 (3.4%) | 127 / 3,347 (3.8%) |
| unknown | 748 / 27,001 (2.8%) | 87 / 3,347 (2.6%) |
| tag manager | 113 / 27,001 (0.4%) | 19 / 3,347 (0.6%) |

Same, measured in the vanilla visit (provenance of the scripts that block mode blocks):

| loader in vanilla | blocked script requests | sites |
|---|---|---|
| page/1p | 8,167 / 13,102 (62.3%) | 1,921 / 3,347 (57.4%) |
| other ATS | 1,848 / 13,102 (14.1%) | 602 / 3,347 (18.0%) |
| 1p script | 1,188 / 13,102 (9.1%) | 271 / 3,347 (8.1%) |
| CMP | 861 / 13,102 (6.6%) | 127 / 3,347 (3.8%) |
| 3p (non-ATS) | 744 / 13,102 (5.7%) | 225 / 3,347 (6.7%) |
| tag manager | 187 / 13,102 (1.4%) | 58 / 3,347 (1.7%) |
| unknown | 107 / 13,102 (0.8%) | 65 / 3,347 (1.9%) |

| ATS ancestors above a blocked script (vanilla chain) | blocked script requests |
|---|---|
| 0 | 9,949 / 13,102 (75.9%) |
| 1 | 2,291 / 13,102 (17.5%) |
| 2 | 516 / 13,102 (3.9%) |
| 3+ | 346 / 13,102 (2.6%) |

- sites where a blocked script, in the vanilla visit, loads non-ATS code (collateral: never loads under block): 933 / 3,347 (27.9%)

| collateral non-ATS domain (top 20) | sites |
|---|---|
| privacymanager.io | 133 / 3,347 (4.0%) |
| mrf.io | 82 / 3,347 (2.4%) |
| yastatic.net | 46 / 3,347 (1.4%) |
| cookielaw.org | 45 / 3,347 (1.3%) |
| 152media-ssp.com | 40 / 3,347 (1.2%) |
| ocmthood.com | 40 / 3,347 (1.2%) |
| google.com | 32 / 3,347 (1.0%) |
| yimg.jp | 32 / 3,347 (1.0%) |
| sbgi.net | 28 / 3,347 (0.8%) |
| googleapis.com | 27 / 3,347 (0.8%) |
| deeperdive.ai | 26 / 3,347 (0.8%) |
| rtbwise.com | 25 / 3,347 (0.7%) |
| inmobi.com | 20 / 3,347 (0.6%) |
| cookiebot.com | 20 / 3,347 (0.6%) |
| mail.ru | 18 / 3,347 (0.5%) |
| jsdelivr.net | 18 / 3,347 (0.5%) |
| mantis-intelligence.com | 17 / 3,347 (0.5%) |
| cloudfront.net | 16 / 3,347 (0.5%) |
| hs-scripts.com | 16 / 3,347 (0.5%) |
| sail-horizon.com | 15 / 3,347 (0.4%) |

## 3. Non-ATS code that depends on a blocked ATS

| evidence kind | occurrences |
|---|---|
| global_read | 10,792 / 15,379 (70.2%) |
| load_handler | 4,576 / 15,379 (29.8%) |
| error | 11 / 15,379 (0.1%) |

| ATS global read undefined or named in an error (top 20) | sites |
|---|---|
| googletag | 981 / 3,347 (29.3%) |
| __gpp | 657 / 3,347 (19.6%) |
| __tcfapi | 506 / 3,347 (15.1%) |
| __uspapi | 400 / 3,347 (12.0%) |
| OneTrust | 390 / 3,347 (11.7%) |
| gtag | 355 / 3,347 (10.6%) |
| adsbygoogle | 351 / 3,347 (10.5%) |
| ga | 340 / 3,347 (10.2%) |
| pbjs | 283 / 3,347 (8.5%) |
| _comscore | 281 / 3,347 (8.4%) |
| fbq | 259 / 3,347 (7.7%) |
| _fbq | 224 / 3,347 (6.7%) |
| clarity | 199 / 3,347 (5.9%) |
| google_tag_manager | 173 / 3,347 (5.2%) |
| apstag | 156 / 3,347 (4.7%) |
| ym | 128 / 3,347 (3.8%) |
| newrelic | 128 / 3,347 (3.8%) |
| chartbeat | 125 / 3,347 (3.7%) |
| NREUM | 121 / 3,347 (3.6%) |
| _sf_async_config | 119 / 3,347 (3.6%) |

## 4. Breakage cases by pattern

A case is one (site, signal) from the label. Pattern is assigned from evidence in the block visit (see catalog_ats.py). Restoration columns are over the cases that are in the real-time evaluation set (eval.jsonl).

| pattern | cases | sites | first: load / settle·scrolled / interaction | restored: fixed | stub | late | shadow swap | any tactic |
|---|---|---|---|---|---|---|---|---|
| P1 페이지 가림(anti-flicker)이 풀리지 않음 | 4 / 2,410 (0.2%) | 2 / 1,485 (0.1%) | 2 / 2 / 0 | 2 / 2 (100.0%) | 2 / 2 (100.0%) | 0 / 2 (0.0%) | 2 / 2 (100.0%) | 2 / 2 (100.0%) |
| P2 동의(CMP) 신호·UI 의존 (weak 2) | 4 / 2,410 (0.2%) | 4 / 1,485 (0.3%) | 2 / 2 / 0 | 1 / 3 (33.3%) | 1 / 3 (33.3%) | 1 / 3 (33.3%) | 1 / 3 (33.3%) | 1 / 3 (33.3%) |
| P3 레이아웃·광고 자리 의존 | 593 / 2,410 (24.6%) | 371 / 1,485 (25.0%) | 214 / 379 / 0 | 167 / 433 (38.6%) | 189 / 433 (43.6%) | 143 / 433 (33.0%) | 294 / 433 (67.9%) | 316 / 433 (73.0%) |
| P4 ATS 전역 미정의로 초기화 중단 (weak 92) | 133 / 2,410 (5.5%) | 133 / 1,485 (9.0%) | 0 / 0 / 133 | 21 / 96 (21.9%) | 9 / 96 (9.4%) | 59 / 96 (61.5%) | 73 / 96 (76.0%) | 78 / 96 (81.2%) |
| P5 로드 콜백 사슬 (onload/require) (weak 79) | 84 / 2,410 (3.5%) | 84 / 1,485 (5.7%) | 0 / 0 / 84 | 7 / 56 (12.5%) | 4 / 56 (7.1%) | 24 / 56 (42.9%) | 32 / 56 (57.1%) | 33 / 56 (58.9%) |
| P6 ATS 로더(태그 매니저·광고 로더) 하위 트리 소실 | 198 / 2,410 (8.2%) | 191 / 1,485 (12.9%) | 77 / 72 / 49 | 52 / 130 (40.0%) | 39 / 130 (30.0%) | 62 / 130 (47.7%) | 85 / 130 (65.4%) | 89 / 130 (68.5%) |
| P7 추적과 기능이 한 스크립트·호스트에 섞임 | 76 / 2,410 (3.2%) | 76 / 1,485 (5.1%) | 0 / 0 / 76 | 6 / 61 (9.8%) | 3 / 61 (4.9%) | 38 / 61 (62.3%) | 43 / 61 (70.5%) | 44 / 61 (72.1%) |
| P8 ATS 응답 데이터 의존 (weak 29) | 59 / 2,410 (2.4%) | 57 / 1,485 (3.8%) | 19 / 17 / 23 | 7 / 38 (18.4%) | 8 / 38 (21.1%) | 23 / 38 (60.5%) | 26 / 38 (68.4%) | 27 / 38 (71.1%) |
| P9 앱 부팅(하이드레이션) 중단 | 1 / 2,410 (0.0%) | 1 / 1,485 (0.1%) | 0 / 0 / 1 | – | – | – | – | – |
| P10 링크 이동이 추적에 걸림 | 131 / 2,410 (5.4%) | 131 / 1,485 (8.8%) | 0 / 0 / 131 | 39 / 86 (45.3%) | 41 / 86 (47.7%) | 39 / 86 (45.3%) | 34 / 86 (39.5%) | 53 / 86 (61.6%) |
| P11 폼 제출이 추적에 걸림 | 3 / 2,410 (0.1%) | 3 / 1,485 (0.2%) | 0 / 0 / 3 | 1 / 2 (50.0%) | 1 / 2 (50.0%) | 1 / 2 (50.0%) | 1 / 2 (50.0%) | 1 / 2 (50.0%) |
| P12 클릭 핸들러 중간 throw | 17 / 2,410 (0.7%) | 17 / 1,485 (1.1%) | 0 / 0 / 17 | 2 / 14 (14.3%) | 1 / 14 (7.1%) | 11 / 14 (78.6%) | 9 / 14 (64.3%) | 11 / 14 (78.6%) |
| P13 광고 SDK에 묶인 미디어 재생 | 60 / 2,410 (2.5%) | 60 / 1,485 (4.0%) | 15 / 45 / 0 | 16 / 42 (38.1%) | 14 / 42 (33.3%) | 13 / 42 (31.0%) | 24 / 42 (57.1%) | 24 / 42 (57.1%) |
| P16 콘솔 에러만 남음 | 271 / 2,410 (11.2%) | 271 / 1,485 (18.2%) | 271 / 0 / 0 | – | – | – | – | – |
| P17 정적 자원(이미지·폰트·임베드) 누락 | 448 / 2,410 (18.6%) | 406 / 1,485 (27.3%) | 199 / 249 / 0 | 130 / 309 (42.1%) | 140 / 309 (45.3%) | 138 / 309 (44.7%) | 204 / 309 (66.0%) | 212 / 309 (68.6%) |
| P18 느려짐 (타임아웃 대기) | 196 / 2,410 (8.1%) | 196 / 1,485 (13.2%) | 134 / 62 / 0 | 113 / 139 (81.3%) | 108 / 139 (77.7%) | 104 / 139 (74.8%) | 121 / 139 (87.1%) | 128 / 139 (92.1%) |
| P19 광고 차단 감지 벽 | 86 / 2,410 (3.6%) | 86 / 1,485 (5.8%) | 58 / 28 / 0 | 28 / 60 (46.7%) | 48 / 60 (80.0%) | 8 / 60 (13.3%) | 48 / 60 (80.0%) | 50 / 60 (83.3%) |
| P20 문서·이동 자체 차단 | 20 / 2,410 (0.8%) | 20 / 1,485 (1.3%) | 20 / 0 / 0 | 8 / 15 (53.3%) | 12 / 15 (80.0%) | 7 / 15 (46.7%) | 10 / 15 (66.7%) | 13 / 15 (86.7%) |
| P? 증거 부족 (기능 깨짐, 원인 미확정) (weak 26) | 26 / 2,410 (1.1%) | 26 / 1,485 (1.8%) | 0 / 0 / 26 | 10 / 21 (47.6%) | 7 / 21 (33.3%) | 18 / 21 (85.7%) | 16 / 21 (76.2%) | 19 / 21 (90.5%) |

- cases: 2,410 on 1,485 broken sites

## 5. Signal × pattern

| signal | P1 | P2 | P3 | P4 | P5 | P6 | P7 | P8 | P9 | P10 | P11 | P12 | P13 | P16 | P17 | P18 | P19 | P20 | P? |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C_content |  |  |  |  |  | 122 |  | 31 |  |  |  |  |  |  |  |  |  |  |  |
| E_error |  |  |  |  |  |  |  |  |  |  |  |  |  | 271 |  |  |  |  |  |
| F_func |  |  |  | 133 | 84 | 49 | 76 | 23 | 1 | 131 | 3 | 17 |  |  |  |  |  |  | 26 |
| G_gate | 2 | 2 |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 86 |  |  |
| L_placeholder |  |  |  |  |  | 27 |  | 5 |  |  |  |  |  |  |  |  |  |  |  |
| M_embeds |  | 2 |  |  |  |  |  |  |  |  |  |  |  |  | 158 |  |  |  |  |
| M_images |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 151 |  |  |  |  |
| M_media |  |  |  |  |  |  |  |  |  |  |  |  | 60 |  | 106 |  |  |  |  |
| N_nav |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 20 |  |
| P_perf |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 196 |  |  |  |
| V_blank | 2 |  | 77 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| V_fonts |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 33 |  |  |  |  |
| V_layout |  |  | 316 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| V_pixels |  |  | 200 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

---

# LLM patch inputs: one per ATS breakage case

- cases: 2,410 (from catalog rows; skipped for missing block record: 0)
- `input` holds only what the browser knows during the visit. `_eval` (vanilla label) is for scoring only.

| field filled | cases |
|---|---|
| blocked code request (script/frame/stylesheet) | 2,329 / 2,410 (96.6%) |
| suspect named (culprit evidence) | 549 / 2,410 (22.8%) |
| loader chain of a blocked code request | 2,329 / 2,410 (96.6%) |
| consumer (page code that waited / read / threw) | 2,087 / 2,410 (86.6%) |
| consumer code snippet obtained | 1,271 / 2,410 (52.7%) |
| site has the real-time runs (shadow/stub/late) | 1,692 / 2,410 (70.2%) |
| of those: site flagged by a runtime detector | 1,591 / 1,692 (94.0%) |
| of those: this signal flagged by the shadow diff | 978 / 1,692 (57.8%) |
| of those: in-visit tactic outcomes recorded | 1,692 / 1,692 (100.0%) |

| pattern | cases | suspect | chain | consumer code |
|---|---|---|---|---|
| P3 | 593 | 0 / 593 (0.0%) | 575 / 593 (97.0%) | 300 / 593 (50.6%) |
| P17 | 448 | 0 / 448 (0.0%) | 437 / 448 (97.5%) | 236 / 448 (52.7%) |
| P16 | 271 | 0 / 271 (0.0%) | 264 / 271 (97.4%) | 156 / 271 (57.6%) |
| P6 | 198 | 198 / 198 (100.0%) | 198 / 198 (100.0%) | 103 / 198 (52.0%) |
| P18 | 196 | 0 / 196 (0.0%) | 177 / 196 (90.3%) | 78 / 196 (39.8%) |
| P4 | 133 | 126 / 133 (94.7%) | 133 / 133 (100.0%) | 82 / 133 (61.7%) |
| P10 | 131 | 0 / 131 (0.0%) | 119 / 131 (90.8%) | 67 / 131 (51.1%) |
| P19 | 86 | 0 / 86 (0.0%) | 85 / 86 (98.8%) | 46 / 86 (53.5%) |
| P5 | 84 | 83 / 84 (98.8%) | 84 / 84 (100.0%) | 61 / 84 (72.6%) |
| P7 | 76 | 76 / 76 (100.0%) | 76 / 76 (100.0%) | 41 / 76 (53.9%) |
| P13 | 60 | 60 / 60 (100.0%) | 60 / 60 (100.0%) | 45 / 60 (75.0%) |
| P8 | 59 | 0 / 59 (0.0%) | 59 / 59 (100.0%) | 37 / 59 (62.7%) |
| P? | 26 | 0 / 26 (0.0%) | 23 / 26 (88.5%) | 0 / 26 (0.0%) |
| P20 | 20 | 0 / 20 (0.0%) | 11 / 20 (55.0%) | 0 / 20 (0.0%) |
| P12 | 17 | 0 / 17 (0.0%) | 17 / 17 (100.0%) | 14 / 17 (82.4%) |
| P1 | 4 | 4 / 4 (100.0%) | 4 / 4 (100.0%) | 0 / 4 (0.0%) |
| P2 | 4 | 2 / 4 (50.0%) | 3 / 4 (75.0%) | 4 / 4 (100.0%) |
| P11 | 3 | 0 / 3 (0.0%) | 3 / 3 (100.0%) | 1 / 3 (33.3%) |
| P9 | 1 | 0 / 1 (0.0%) | 1 / 1 (100.0%) | 0 / 1 (0.0%) |

---

```
sites where shadow flags F_func: 351; label F_func: 256; false positive sites: 95

false-positive probe hits by cause (element / link):
  E1 tracker_handler: 90 / 222 (40.5%)
  E2 vanilla_dead: 79 / 222 (35.6%)
  E3 request_only: 3 / 222 (1.4%)
  E4 block_missing: 20 / 222 (9.0%)
  E5 other: 11 / 222 (5.0%)
  L1 vanilla_dead: 18 / 222 (8.1%)
  L2 slow_only: 1 / 222 (0.5%)

true-positive element hits whose shadow handler is ATS-owned (would be lost by an E1 filter): 0 / 278 (0.0%)

false-positive sites by cause set:
  E2 vanilla_dead: 45 / 95 (47.4%)
  L1 vanilla_dead: 12 / 95 (12.6%)
  E1 tracker_handler + E2 vanilla_dead: 9 / 95 (9.5%)
  E4 block_missing: 8 / 95 (8.4%)
  E1 tracker_handler + E5 other: 7 / 95 (7.4%)
  E1 tracker_handler + E4 block_missing: 4 / 95 (4.2%)
  E1 tracker_handler + L1 vanilla_dead: 3 / 95 (3.2%)
  E1 tracker_handler + E3 request_only: 2 / 95 (2.1%)
  E3 request_only: 1 / 95 (1.1%)
  E4 block_missing + E5 other: 1 / 95 (1.1%)
  L2 slow_only: 1 / 95 (1.1%)
  E2 vanilla_dead + E4 block_missing: 1 / 95 (1.1%)
  E5 other: 1 / 95 (1.1%)
```
