# v4 interim report 06 (2026-12-18 09:10 UTC)

Crawl: 7,195 sites in all 4 base modes at analysis time (08:10); at 09:09, 7,345 / 9,366 (78.4%) in 4 modes and 5,930 / 9,366 (63.3%) in all 7 modes. Real-time set: 3,811 sites with all six modes, up from 3,079. Main crawl ETA about 19 h (around 12/19 04:00 UTC), then the 1,412-site recrawl and the headful recrawl.

## Health
- No DEAD lines since 00:06 (2 in total, both container/worker restarts). Disk 29%.

## Results (3,811 real-time sites; 1,442 labelled broken)

| measure | report 05 (3,079) | report 06 (3,811) |
|---|---|---|
| broken (any kind except error-only) | 1168 / 3079 (37.9%) | 1442 / 3811 (37.8%) |
| neutralize by default (shadow), fully restored | 719 / 1168 (61.6%) | 889 / 1442 (61.7%) |
| stub, late or shadow swap | 798 / 1168 (68.3%) | 987 / 1442 (68.4%) |
| still broken on the neutralized page | 438 / 3060 (14.3%) | 537 / 3785 (14.2%) |
| monitors on the neutralized page: precision | 374 / 2260 (16.5%) | 464 / 2802 (16.6%) |
| monitors on the neutralized page: recall | 374 / 438 (85.4%) | 464 / 537 (86.4%) |
| new load failure under shadow | 8 / 1911 (0.4%) | 10 / 2369 (0.4%) |
| ATS cases (LLM inputs generated) | 3,026 on 1,862 sites | 3,589 on 2,204 sites |
| LLM inputs with consumer code snippet | 1,603 / 3,026 (53.0%) | 1,886 / 3,589 (52.5%) |

Numbers are stable across four interim reports (1,685 → 3,811 real-time sites): full restoration by neutralizing stays at 60.9–61.7%.

## Quebecor redirect loop: not a shadow bug
journaldequebec.com, qub.ca and tvaplus.ca go through a server-side login redirect chain (anonymous id → SSO authorize → waiting-room bypass, repeated) of 14 to 20+ document hops before any script runs. Chrome stops at 20 redirects. Whether a visit succeeds is luck, in every mode:

| mode | journaldequebec.com | qub.ca | tvaplus.ca |
|---|---|---|---|
| cdp (vanilla) | 200 | 200 | 200 |
| block | 200 | loop | loop |
| fixed | 200 | 200 | loop |
| stub | loop | loop | 200 |
| late | 200 | loop | loop |
| shadow | loop | loop | loop |

- Shadow cannot affect these: the loop happens before the first response, and only top-level documents are involved (they always pass).
- The N_nav labels of qub.ca and tvaplus.ca are noise (vanilla passed by chance). To exclude: sites whose vanilla redirect chain is 14+ hops.

## Shadow F_func false positives
141 sites (report 05: 119). Vanilla instability (cause set includes E2 or L1): 112 / 141 (79.4%).

## Advisor report
`reports/prof_interim_1218/index.html`: UX (facade, hold and replay), LLM input/output, full pipeline with re-patch and feedback. Based on report 05 numbers.

## Open items
- Monitors on the neutralized page: precision 16.6%. Next: count only ATS-linked signals.
- Facade inference: not measured. Proposed DOM insertion/removal logging for the recrawl (awaiting user decision).
- LLM patch success rate and latency: not measured.
- Ad skins (fox56.com); the C_content/V_pixels/P_perf operating point.

---
# All-kind breakage signals (v4, interim)

- sites crawled in all 4 modes: 7195; both unblocked visits loaded: 4789 / 7195 (66.6%)
- with page-state captures in all modes: 4759 / 4789 (99.4%); with screenshots: 4748 / 4789 (99.1%) (pixel test skipped where ads fill >= 10% of the unblocked viewport: 1745)
- **any breakage (excluding error-only)**: 1799 / 4789 (37.6%); with a visible (non-interaction, non-timing) symptom: 1172 / 4789 (24.5%)

| signal | meaning | sites | restored by `fixed` | first seen at load / settle / scrolled / interaction |
|---|---|---|---|---|
| N_nav | page does not load / error page / different final page | 29 / 4789 (0.6%) | 17 / 29 (58.6%) | 29 / 0 / 0 / 0 |
| V_blank | page (mostly) blank or covered by one element | 116 / 4789 (2.4%) | 56 / 116 (48.3%) | 70 / 36 / 10 / 0 |
| G_gate | page hidden, scroll locked or covered by a new overlay | 133 / 4789 (2.8%) | 66 / 133 (49.6%) | 86 / 42 / 5 / 0 |
| V_layout | layout differs (element grid / page height) | 463 / 4789 (9.7%) | 190 / 463 (41.0%) | 242 / 160 / 61 / 0 |
| V_pixels | screenshot differs beyond the unblocked-vs-unblocked noise | 290 / 4789 (6.1%) | 91 / 290 (31.4%) | 0 / 290 / 0 / 0 |
| C_content | text content or headings missing | 219 / 4789 (4.6%) | 89 / 219 (40.6%) | 115 / 61 / 43 / 0 |
| M_images | images broken or not loaded | 242 / 4789 (5.1%) | 93 / 242 (38.4%) | 140 / 62 / 40 / 0 |
| M_embeds | non-ATS embedded frame missing (video, map, widget) | 230 / 4789 (4.8%) | 129 / 230 (56.1%) | 83 / 46 / 101 / 0 |
| M_media | audio/video player missing or not playable | 261 / 4789 (5.4%) | 88 / 261 (33.7%) | 62 / 124 / 75 / 0 |
| V_fonts | web fonts / icon fonts fail | 48 / 4789 (1.0%) | 26 / 48 (54.2%) | 32 / 12 / 4 / 0 |
| L_placeholder | loading spinners/skeletons stay | 52 / 4789 (1.1%) | 33 / 52 (63.5%) | 19 / 17 / 16 / 0 |
| P_perf | first paint / largest paint much later, or big layout shift | 284 / 4789 (5.9%) | 227 / 284 (79.9%) | 187 / 49 / 48 / 0 |
| F_func | interaction or link breaks (extract_cases.py) | 817 / 4789 (17.1%) | 190 / 817 (23.3%) | 0 / 0 / 0 / 817 |
| E_error | new non-ATS JS error only (no other symptom) | 405 / 4789 (8.5%) | 0 / 405 (0.0%) | 405 / 0 / 0 / 0 |

| transient only at load (gone by settle; not counted above) | sites |
|---|---|
| M_images | 351 / 4789 (7.3%) |
| V_layout | 181 / 4789 (3.8%) |
| C_content | 130 / 4789 (2.7%) |
| L_placeholder | 63 / 4789 (1.3%) |
| V_blank | 56 / 4789 (1.2%) |
| G_gate | 49 / 4789 (1.0%) |
| M_media | 25 / 4789 (0.5%) |
| M_embeds | 24 / 4789 (0.5%) |
| V_fonts | 14 / 4789 (0.3%) |

| number of breakage kinds per broken site | sites |
|---|---|
| 1 | 1056 / 1799 (58.7%) |
| 2 | 374 / 1799 (20.8%) |
| 3 | 189 / 1799 (10.5%) |
| 4 | 115 / 1799 (6.4%) |
| 5 | 40 / 1799 (2.2%) |
| 6 | 22 / 1799 (1.2%) |
| 7 | 3 / 1799 (0.2%) |

---

# Real-time detection (shadow / block-only) and current-visit restoration

- sites with labels and all six modes: 3811; labelled broken (any kind except error-only): 1442 / 3811 (37.8%)
- shadow visit failed to load: 26 / 3811 (0.7%)
- skipped: block and shadow visits more than 600 s apart (backfilled; page content drifts): 75

## Site level: does the detector flag the site (any kind)?

| detector | sites flagged | precision | recall |
|---|---|---|---|
| A. shadow diff (any signal) | 1479 / 3811 (38.8%) | 1106 / 1479 (74.8%) | 1106 / 1442 (76.7%) |
| A. shadow diff, excluding V_pixels / P_perf | 1250 / 3811 (32.8%) | 988 / 1250 (79.0%) | 988 / 1442 (68.5%) |
| B. block-only (any rule) | 2890 / 3811 (75.8%) | 1231 / 2890 (42.6%) | 1231 / 1442 (85.4%) |
| A and B | 1236 / 3811 (32.4%) | 953 / 1236 (77.1%) | 953 / 1442 (66.1%) |
| A or B | 3133 / 3811 (82.2%) | 1384 / 3133 (44.2%) | 1384 / 1442 (96.0%) |

## Per kind: shadow diff signal vs the same label

| kind | label sites | shadow flagged | precision | recall |
|---|---|---|---|---|
| N_nav | 24 | 16 | 13 / 16 (81.2%) | 13 / 24 (54.2%) |
| V_blank | 92 | 87 | 75 / 87 (86.2%) | 75 / 92 (81.5%) |
| G_gate | 106 | 104 | 92 / 104 (88.5%) | 92 / 106 (86.8%) |
| V_layout | 376 | 403 | 256 / 403 (63.5%) | 256 / 376 (68.1%) |
| V_pixels | 240 | 316 | 154 / 316 (48.7%) | 154 / 240 (64.2%) |
| C_content | 166 | 203 | 87 / 203 (42.9%) | 87 / 166 (52.4%) |
| M_images | 200 | 240 | 160 / 240 (66.7%) | 160 / 200 (80.0%) |
| M_embeds | 173 | 103 | 67 / 103 (65.0%) | 67 / 173 (38.7%) |
| M_media | 212 | 120 | 100 / 120 (83.3%) | 100 / 212 (47.2%) |
| V_fonts | 38 | 43 | 28 / 43 (65.1%) | 28 / 38 (73.7%) |
| L_placeholder | 44 | 51 | 26 / 51 (51.0%) | 26 / 44 (59.1%) |
| P_perf | 227 | 307 | 171 / 307 (55.7%) | 171 / 227 (75.3%) |
| F_func | 654 | 582 | 441 / 582 (75.8%) | 441 / 654 (67.4%) |

## Block-only rules vs "site broken (any kind)"

| rule | sites flagged | precision | recall |
|---|---|---|---|
| B_nav | 19 / 3811 (0.5%) | 19 / 19 (100.0%) | 19 / 1442 (1.3%) |
| B_err_ats | 19 / 3811 (0.5%) | 11 / 19 (57.9%) | 11 / 1442 (0.8%) |
| B_err_type | 1051 / 3811 (27.6%) | 452 / 1051 (43.0%) | 452 / 1442 (31.3%) |
| B_onload_blocked | 1247 / 3811 (32.7%) | 625 / 1247 (50.1%) | 625 / 1442 (43.3%) |
| B_hidden | 2 / 3811 (0.1%) | 2 / 2 (100.0%) | 2 / 1442 (0.1%) |
| B_gate | 823 / 3811 (21.6%) | 383 / 823 (46.5%) | 383 / 1442 (26.6%) |
| B_blank | 603 / 3811 (15.8%) | 248 / 603 (41.1%) | 248 / 1442 (17.2%) |
| B_spinner | 479 / 3811 (12.6%) | 217 / 479 (45.3%) | 217 / 1442 (15.0%) |
| B_img | 85 / 3811 (2.2%) | 46 / 85 (54.1%) | 46 / 1442 (3.2%) |
| B_deadclick | 804 / 3811 (21.1%) | 311 / 804 (38.7%) | 311 / 1442 (21.6%) |
| B_deadlink | 569 / 3811 (14.9%) | 298 / 569 (52.4%) | 298 / 1442 (20.7%) |

## When the shadow diff first flags a broken site

| moment | sites |
|---|---|
| load | 535 / 1106 (48.4%) |
| settle | 229 / 1106 (20.7%) |
| scrolled | 86 / 1106 (7.8%) |
| interaction | 256 / 1106 (23.1%) |

## Current-visit restoration of labelled breakage

A signal counts as restored when the page under that mode passes the same test against the two vanilla visits.

| kind | label sites | fixed (lists) | stub (templates, 0 ms, no network) | late (re-run blocked scripts in place at load+1 s, egress faked) | shadow swap (ATS code from the start, egress faked) |
|---|---|---|---|---|---|
| N_nav | 24 | 11 / 24 (45.8%) | 13 / 24 (54.2%) | 11 / 24 (45.8%) | 13 / 24 (54.2%) |
| V_blank | 92 | 44 / 91 (48.4%) | 64 / 91 (70.3%) | 18 / 91 (19.8%) | 73 / 91 (80.2%) |
| G_gate | 106 | 53 / 105 (50.5%) | 86 / 105 (81.9%) | 16 / 105 (15.2%) | 89 / 105 (84.8%) |
| V_layout | 376 | 158 / 374 (42.2%) | 164 / 374 (43.9%) | 150 / 374 (40.1%) | 272 / 373 (72.9%) |
| V_pixels | 240 | 80 / 240 (33.3%) | 82 / 240 (34.2%) | 62 / 240 (25.8%) | 140 / 237 (59.1%) |
| C_content | 166 | 65 / 166 (39.2%) | 53 / 166 (31.9%) | 71 / 166 (42.8%) | 101 / 166 (60.8%) |
| M_images | 200 | 79 / 200 (39.5%) | 103 / 200 (51.5%) | 84 / 200 (42.0%) | 165 / 200 (82.5%) |
| M_embeds | 173 | 89 / 173 (51.4%) | 83 / 173 (48.0%) | 93 / 173 (53.8%) | 126 / 173 (72.8%) |
| M_media | 212 | 76 / 212 (35.8%) | 73 / 212 (34.4%) | 70 / 212 (33.0%) | 110 / 212 (51.9%) |
| V_fonts | 38 | 19 / 38 (50.0%) | 16 / 38 (42.1%) | 21 / 38 (55.3%) | 26 / 38 (68.4%) |
| L_placeholder | 44 | 29 / 44 (65.9%) | 27 / 44 (61.4%) | 27 / 44 (61.4%) | 35 / 44 (79.5%) |
| P_perf | 227 | 181 / 224 (80.8%) | 171 / 224 (76.3%) | 170 / 225 (75.6%) | 191 / 225 (84.9%) |
| F_func | 654 | 149 / 654 (22.8%) | 114 / 654 (17.4%) | 367 / 654 (56.1%) | 410 / 654 (62.7%) |

| site fully restored (all its kinds) | sites |
|---|---|
| fixed (lists) | 461 / 1442 (32.0%) |
| stub (templates, 0 ms, no network) | 435 / 1442 (30.2%) |
| late (re-run blocked scripts in place at load+1 s, egress faked) | 656 / 1442 (45.5%) |
| shadow swap (ATS code from the start, egress faked) | 889 / 1442 (61.7%) |
| stub, then late if still broken (no swap) | 793 / 1442 (55.0%) |
| stub, late, or shadow swap | 987 / 1442 (68.4%) |
| stub fails to load on a site that is fine under block (new breakage) | 7 / 2369 (0.3%) |
| late fails to load on a site that is fine under block (new breakage) | 14 / 2369 (0.6%) |
| shadow fails to load on a site that is fine under block (new breakage) | 10 / 2369 (0.4%) |

## First-visit mode: user sees the neutralized page; in-page monitors look for what is still broken

- sites: 3785; still broken on the neutralized page (any labelled kind not restored by shadow): 537 / 3785 (14.2%)

| monitor on the neutralized page | sites flagged | precision | recall |
|---|---|---|---|
| any monitor | 2802 / 3785 (74.0%) | 464 / 2802 (16.6%) | 464 / 537 (86.4%) |
| B_blank | 571 / 3785 (15.1%) | 79 / 571 (13.8%) | 79 / 537 (14.7%) |
| B_deadclick | 761 / 3785 (20.1%) | 106 / 761 (13.9%) | 106 / 537 (19.7%) |
| B_deadlink | 917 / 3785 (24.2%) | 208 / 917 (22.7%) | 208 / 537 (38.7%) |
| B_err_ats | 68 / 3785 (1.8%) | 28 / 68 (41.2%) | 28 / 537 (5.2%) |
| B_err_type | 1365 / 3785 (36.1%) | 257 / 1365 (18.8%) | 257 / 537 (47.9%) |
| B_gate | 822 / 3785 (21.7%) | 150 / 822 (18.2%) | 150 / 537 (27.9%) |
| B_img | 76 / 3785 (2.0%) | 16 / 76 (21.1%) | 16 / 537 (3.0%) |
| B_onload_blocked | 471 / 3785 (12.4%) | 102 / 471 (21.7%) | 102 / 537 (19.0%) |
| B_spinner | 486 / 3785 (12.8%) | 76 / 486 (15.6%) | 76 / 537 (14.2%) |
| any monitor except errors / onload | 2343 / 3785 (61.9%) | 395 / 2343 (16.9%) | 395 / 537 (73.6%) |

- shadow: ATS requests fetched (code: script/stylesheet/frame, sent without Referer/Cookie): 104306 / 274875 (37.9%); answered locally (never sent): 170569 / 274875 (62.1%)
- time between block and shadow visit of a site: median 48 s (sites crawled before shadow existed were backfilled later; their page content may have changed)

---

| kind | label sites | fixed | stub | late | shadow swap | stub→late→shadow |
|---|---|---|---|---|---|---|
| N_nav | 24 | 11 / 24 (45.8%) | 13 / 24 (54.2%) | 11 / 24 (45.8%) | 13 / 24 (54.2%) | 19 / 24 (79.2%) |
| V_blank | 92 | 44 / 91 (48.4%) | 64 / 91 (70.3%) | 18 / 91 (19.8%) | 73 / 91 (80.2%) | 76 / 92 (82.6%) |
| G_gate | 106 | 53 / 105 (50.5%) | 86 / 105 (81.9%) | 16 / 105 (15.2%) | 89 / 105 (84.8%) | 91 / 106 (85.8%) |
| V_layout | 376 | 158 / 374 (42.2%) | 164 / 374 (43.9%) | 150 / 374 (40.1%) | 272 / 373 (72.9%) | 287 / 376 (76.3%) |
| V_pixels | 240 | 80 / 240 (33.3%) | 82 / 240 (34.2%) | 62 / 240 (25.8%) | 140 / 237 (59.1%) | 156 / 240 (65.0%) |
| C_content | 166 | 65 / 166 (39.2%) | 53 / 166 (31.9%) | 71 / 166 (42.8%) | 101 / 166 (60.8%) | 108 / 166 (65.1%) |
| M_images | 200 | 79 / 200 (39.5%) | 103 / 200 (51.5%) | 84 / 200 (42.0%) | 165 / 200 (82.5%) | 170 / 200 (85.0%) |
| M_embeds | 173 | 89 / 173 (51.4%) | 83 / 173 (48.0%) | 93 / 173 (53.8%) | 126 / 173 (72.8%) | 128 / 173 (74.0%) |
| M_media | 212 | 76 / 212 (35.8%) | 73 / 212 (34.4%) | 70 / 212 (33.0%) | 110 / 212 (51.9%) | 110 / 212 (51.9%) |
| V_fonts | 38 | 19 / 38 (50.0%) | 16 / 38 (42.1%) | 21 / 38 (55.3%) | 26 / 38 (68.4%) | 30 / 38 (78.9%) |
| L_placeholder | 44 | 29 / 44 (65.9%) | 27 / 44 (61.4%) | 27 / 44 (61.4%) | 35 / 44 (79.5%) | 36 / 44 (81.8%) |
| P_perf | 227 | 181 / 224 (80.8%) | 171 / 224 (76.3%) | 170 / 225 (75.6%) | 191 / 225 (84.9%) | 208 / 227 (91.6%) |
| F_func | 654 | 149 / 654 (22.8%) | 114 / 654 (17.4%) | 367 / 654 (56.1%) | 410 / 654 (62.7%) | 468 / 654 (71.6%) |

Not restored by any in-visit tactic (examples):
- N_nav (5): cinecloud.site, classbasic.com, coupdepouce.com, qub.ca, ustream.to
- V_blank (16): acienciasgalilei.com, cricket365.com, cutnet.net, docsach24.co, dumpert.nl, fmodpro.com, hqtv.biz, ijubes.com
- G_gate (15): 4029tv.com, cricket365.com, dumpert.nl, filmizip.com, fmodpro.com, golf365.com, japannews.yomiuri.co.jp, journaldunet.com
- V_layout (89): acienciasgalilei.com, ad4msan.com, ai18.pics, ariase.com, askmen.com, autoby.jp, autoexpress.co.uk, avis.com
- V_pixels (84): acienciasgalilei.com, ad4msan.com, ai18.pics, alidns.com, arhplyrics.in, ariase.com, bitchute.com, bookoffonline.co.jp
- C_content (58): 13tv.co.il, ally.com, anacondastores.com, avis.com, baltimoresun.com, cadenaser.com, capitalgazette.com, centurylink.net
- M_images (30): blogging-techies.com, canoe.com, cricket365.com, dtf.ru, fisslermagaza.com.tr, ge-map-overlays.appspot.com, golf365.com, kpho.com
- M_embeds (45): 100percentfedup.com, ai18.pics, ariase.com, aznude.com, beeline.ru, boxofficeturkiye.com, cnpics.org, corrieredellosport.it
- M_media (102): 1minx.com, 4029tv.com, 680thefan.com, 983thesnake.com, ai18.pics, alfalfalfa.com, androidadult.com, ark-unity.com
- V_fonts (8): coventrytelegraph.net, edinburghlive.co.uk, emailnator.com, grimsbytelegraph.co.uk, guidon40hyporadius9.com, play.spotify.com, uniladtech.com, xe.com
- L_placeholder (8): dnipro-m.ua, dtf.ru, mutigers.com, ottawasun.com, r7.com, seznam.cz, techcrunch.com, wfsb.com
- P_perf (19): acienciasgalilei.com, all.accor.com, apoteket.se, canadapost-postescanada.ca, creator.fronius.com, cutnet.net, docsach24.co, hqtv.biz
- F_func (186): 13wham.com, 1prime.ru, 2-berega.ru, 4029tv.com, abc7.com, accountkiller.com, androidpolice.com, autocentrum.pl

---

# ATS case catalog (v4, interim)

- sites with usable vanilla (cdp) and block visits: 4,901
- sites where at least one ATS request is blocked: 4,581 / 4,901 (93.5%)
- sites where at least one ATS script is blocked: 4,410 / 4,901 (90.0%)
- sites where non-ATS code depends on a blocked ATS (reads an undefined ATS global, waits on load/error of a blocked script, or throws naming an ATS global): 3,336 / 4,901 (68.1%)
- labelled sites (cdp and ext agree, see all.md): 4,765; blocked but no breakage (P15 only): 2,301 / 4,765 (48.3%)

## 1. What is blocked

| request type | blocked requests |
|---|---|
| script | 39,906 / 72,099 (55.3%) |
| fetch | 11,520 / 72,099 (16.0%) |
| xhr | 7,044 / 72,099 (9.8%) |
| ping | 5,748 / 72,099 (8.0%) |
| image | 5,269 / 72,099 (7.3%) |
| document | 1,390 / 72,099 (1.9%) |
| stylesheet | 729 / 72,099 (1.0%) |
| other | 484 / 72,099 (0.7%) |
| font | 6 / 72,099 (0.0%) |
| media | 3 / 72,099 (0.0%) |

| category | blocked requests |
|---|---|
| tracking | 55,454 / 72,099 (76.9%) |
| ads | 16,645 / 72,099 (23.1%) |

| blocked domain (top 30) | sites |
|---|---|
| googletagmanager.com | 3,224 / 4,901 (65.8%) |
| doubleclick.net | 1,176 / 4,901 (24.0%) |
| cloudflareinsights.com | 993 / 4,901 (20.3%) |
| googlesyndication.com | 948 / 4,901 (19.3%) |
| google-analytics.com | 537 / 4,901 (11.0%) |
| scorecardresearch.com | 447 / 4,901 (9.1%) |
| amazon-adsystem.com | 391 / 4,901 (8.0%) |
| googleapis.com | 382 / 4,901 (7.8%) |
| chartbeat.com | 358 / 4,901 (7.3%) |
| google.com | 325 / 4,901 (6.6%) |
| facebook.net | 324 / 4,901 (6.6%) |
| permutive.app | 271 / 4,901 (5.5%) |
| blueconic.net | 252 / 4,901 (5.1%) |
| taboola.com | 250 / 4,901 (5.1%) |
| amazonaws.com | 231 / 4,901 (4.7%) |
| bqstreamer.com | 223 / 4,901 (4.6%) |
| rubiconproject.com | 222 / 4,901 (4.5%) |
| htlbid.com | 204 / 4,901 (4.2%) |
| clarity.ms | 199 / 4,901 (4.1%) |
| ketchcdn.com | 191 / 4,901 (3.9%) |
| minutemediacdn.com | 166 / 4,901 (3.4%) |
| cxense.com | 164 / 4,901 (3.3%) |
| adobedtm.com | 163 / 4,901 (3.3%) |
| yandex.ru | 160 / 4,901 (3.3%) |
| optable.co | 156 / 4,901 (3.2%) |
| liadm.com | 148 / 4,901 (3.0%) |
| typekit.net | 146 / 4,901 (3.0%) |
| truescuba.com | 135 / 4,901 (2.8%) |
| youtube.com | 134 / 4,901 (2.7%) |
| newrelic.com | 127 / 4,901 (2.6%) |

## 2. Who loads the blocked scripts (immediate loader of each blocked script request)

| loader | blocked script requests | sites |
|---|---|---|
| page/1p | 25,071 / 39,906 (62.8%) | 4,068 / 4,901 (83.0%) |
| 3p (non-ATS) | 6,946 / 39,906 (17.4%) | 2,114 / 4,901 (43.1%) |
| 1p script | 3,311 / 39,906 (8.3%) | 747 / 4,901 (15.2%) |
| other ATS | 2,040 / 39,906 (5.1%) | 614 / 4,901 (12.5%) |
| CMP | 1,205 / 39,906 (3.0%) | 175 / 4,901 (3.6%) |
| unknown | 1,176 / 39,906 (2.9%) | 129 / 4,901 (2.6%) |
| tag manager | 157 / 39,906 (0.4%) | 25 / 4,901 (0.5%) |

Same, measured in the vanilla visit (provenance of the scripts that block mode blocks):

| loader in vanilla | blocked script requests | sites |
|---|---|---|
| page/1p | 12,027 / 19,275 (62.4%) | 2,805 / 4,901 (57.2%) |
| other ATS | 2,792 / 19,275 (14.5%) | 914 / 4,901 (18.6%) |
| 1p script | 1,852 / 19,275 (9.6%) | 410 / 4,901 (8.4%) |
| CMP | 1,128 / 19,275 (5.9%) | 175 / 4,901 (3.6%) |
| 3p (non-ATS) | 1,029 / 19,275 (5.3%) | 314 / 4,901 (6.4%) |
| tag manager | 258 / 19,275 (1.3%) | 85 / 4,901 (1.7%) |
| unknown | 189 / 19,275 (1.0%) | 105 / 4,901 (2.1%) |

| ATS ancestors above a blocked script (vanilla chain) | blocked script requests |
|---|---|
| 0 | 14,601 / 19,275 (75.8%) |
| 1 | 3,395 / 19,275 (17.6%) |
| 2 | 892 / 19,275 (4.6%) |
| 3+ | 387 / 19,275 (2.0%) |

- sites where a blocked script, in the vanilla visit, loads non-ATS code (collateral: never loads under block): 1,404 / 4,901 (28.6%)

| collateral non-ATS domain (top 20) | sites |
|---|---|
| privacymanager.io | 199 / 4,901 (4.1%) |
| mrf.io | 122 / 4,901 (2.5%) |
| yastatic.net | 74 / 4,901 (1.5%) |
| cookielaw.org | 65 / 4,901 (1.3%) |
| ocmthood.com | 59 / 4,901 (1.2%) |
| 152media-ssp.com | 55 / 4,901 (1.1%) |
| google.com | 49 / 4,901 (1.0%) |
| yimg.jp | 45 / 4,901 (0.9%) |
| sbgi.net | 44 / 4,901 (0.9%) |
| rtbwise.com | 34 / 4,901 (0.7%) |
| googleapis.com | 34 / 4,901 (0.7%) |
| cookiebot.com | 34 / 4,901 (0.7%) |
| deeperdive.ai | 33 / 4,901 (0.7%) |
| cloudfront.net | 30 / 4,901 (0.6%) |
| inmobi.com | 29 / 4,901 (0.6%) |
| hs-scripts.com | 29 / 4,901 (0.6%) |
| jsdelivr.net | 27 / 4,901 (0.6%) |
| mantis-intelligence.com | 27 / 4,901 (0.6%) |
| mail.ru | 25 / 4,901 (0.5%) |
| consentmanager.net | 23 / 4,901 (0.5%) |

## 3. Non-ATS code that depends on a blocked ATS

| evidence kind | occurrences |
|---|---|
| global_read | 16,721 / 23,459 (71.3%) |
| load_handler | 6,724 / 23,459 (28.7%) |
| error | 14 / 23,459 (0.1%) |

| ATS global read undefined or named in an error (top 20) | sites |
|---|---|
| googletag | 1,425 / 4,901 (29.1%) |
| __gpp | 988 / 4,901 (20.2%) |
| __tcfapi | 773 / 4,901 (15.8%) |
| __uspapi | 604 / 4,901 (12.3%) |
| OneTrust | 581 / 4,901 (11.9%) |
| gtag | 535 / 4,901 (10.9%) |
| adsbygoogle | 516 / 4,901 (10.5%) |
| ga | 503 / 4,901 (10.3%) |
| pbjs | 430 / 4,901 (8.8%) |
| _comscore | 414 / 4,901 (8.4%) |
| fbq | 396 / 4,901 (8.1%) |
| _fbq | 348 / 4,901 (7.1%) |
| clarity | 302 / 4,901 (6.2%) |
| google_tag_manager | 255 / 4,901 (5.2%) |
| apstag | 249 / 4,901 (5.1%) |
| newrelic | 202 / 4,901 (4.1%) |
| chartbeat | 192 / 4,901 (3.9%) |
| ym | 192 / 4,901 (3.9%) |
| NREUM | 187 / 4,901 (3.8%) |
| _sf_async_config | 182 / 4,901 (3.7%) |

## 4. Breakage cases by pattern

A case is one (site, signal) from the label. Pattern is assigned from evidence in the block visit (see catalog_ats.py). Restoration columns are over the cases that are in the real-time evaluation set (eval.jsonl).

| pattern | cases | sites | first: load / settle·scrolled / interaction | restored: fixed | stub | late | shadow swap | any tactic |
|---|---|---|---|---|---|---|---|---|
| P1 페이지 가림(anti-flicker)이 풀리지 않음 | 4 / 3,589 (0.1%) | 2 / 2,204 (0.1%) | 2 / 2 / 0 | 2 / 2 (100.0%) | 2 / 2 (100.0%) | 0 / 2 (0.0%) | 2 / 2 (100.0%) | 2 / 2 (100.0%) |
| P2 동의(CMP) 신호·UI 의존 (weak 2) | 6 / 3,589 (0.2%) | 6 / 2,204 (0.3%) | 2 / 4 / 0 | 2 / 5 (40.0%) | 2 / 5 (40.0%) | 2 / 5 (40.0%) | 3 / 5 (60.0%) | 3 / 5 (60.0%) |
| P3 레이아웃·광고 자리 의존 | 867 / 3,589 (24.2%) | 546 / 2,204 (24.8%) | 311 / 556 / 0 | 281 / 707 (39.7%) | 309 / 707 (43.7%) | 230 / 707 (32.5%) | 484 / 707 (68.5%) | 518 / 707 (73.3%) |
| P4 ATS 전역 미정의로 초기화 중단 (weak 138) | 191 / 3,589 (5.3%) | 191 / 2,204 (8.7%) | 0 / 0 / 191 | 34 / 154 (22.1%) | 16 / 154 (10.4%) | 98 / 154 (63.6%) | 114 / 154 (74.0%) | 125 / 154 (81.2%) |
| P5 로드 콜백 사슬 (onload/require) (weak 126) | 136 / 3,589 (3.8%) | 136 / 2,204 (6.2%) | 0 / 0 / 136 | 17 / 108 (15.7%) | 9 / 108 (8.3%) | 52 / 108 (48.1%) | 65 / 108 (60.2%) | 67 / 108 (62.0%) |
| P6 ATS 로더(태그 매니저·광고 로더) 하위 트리 소실 | 288 / 3,589 (8.0%) | 278 / 2,204 (12.6%) | 105 / 110 / 73 | 86 / 220 (39.1%) | 68 / 220 (30.9%) | 107 / 220 (48.6%) | 140 / 220 (63.6%) | 150 / 220 (68.2%) |
| P7 추적과 기능이 한 스크립트·호스트에 섞임 | 114 / 3,589 (3.2%) | 114 / 2,204 (5.2%) | 0 / 0 / 114 | 11 / 99 (11.1%) | 6 / 99 (6.1%) | 65 / 99 (65.7%) | 73 / 99 (73.7%) | 75 / 99 (75.8%) |
| P8 ATS 응답 데이터 의존 (weak 42) | 85 / 3,589 (2.4%) | 81 / 2,204 (3.7%) | 29 / 27 / 29 | 18 / 64 (28.1%) | 18 / 64 (28.1%) | 37 / 64 (57.8%) | 45 / 64 (70.3%) | 48 / 64 (75.0%) |
| P9 앱 부팅(하이드레이션) 중단 | 1 / 3,589 (0.0%) | 1 / 2,204 (0.0%) | 0 / 0 / 1 | – | – | – | – | – |
| P10 링크 이동이 추적에 걸림 | 184 / 3,589 (5.1%) | 184 / 2,204 (8.3%) | 0 / 0 / 184 | 58 / 139 (41.7%) | 61 / 139 (43.9%) | 51 / 139 (36.7%) | 54 / 139 (38.8%) | 80 / 139 (57.6%) |
| P11 폼 제출이 추적에 걸림 | 8 / 3,589 (0.2%) | 8 / 2,204 (0.4%) | 0 / 0 / 8 | 2 / 7 (28.6%) | 1 / 7 (14.3%) | 2 / 7 (28.6%) | 4 / 7 (57.1%) | 5 / 7 (71.4%) |
| P12 클릭 핸들러 중간 throw | 35 / 3,589 (1.0%) | 35 / 2,204 (1.6%) | 0 / 0 / 35 | 4 / 32 (12.5%) | 4 / 32 (12.5%) | 23 / 32 (71.9%) | 24 / 32 (75.0%) | 28 / 32 (87.5%) |
| P13 광고 SDK에 묶인 미디어 재생 | 91 / 3,589 (2.5%) | 91 / 2,204 (4.1%) | 18 / 73 / 0 | 27 / 73 (37.0%) | 23 / 73 (31.5%) | 22 / 73 (30.1%) | 44 / 73 (60.3%) | 44 / 73 (60.3%) |
| P16 콘솔 에러만 남음 | 405 / 3,589 (11.3%) | 405 / 2,204 (18.4%) | 405 / 0 / 0 | – | – | – | – | – |
| P17 정적 자원(이미지·폰트·임베드) 누락 | 686 / 3,589 (19.1%) | 616 / 2,204 (27.9%) | 298 / 388 / 0 | 235 / 547 (43.0%) | 251 / 547 (45.9%) | 245 / 547 (44.8%) | 381 / 547 (69.7%) | 392 / 547 (71.7%) |
| P18 느려짐 (타임아웃 대기) | 284 / 3,589 (7.9%) | 284 / 2,204 (12.9%) | 187 / 97 / 0 | 181 / 227 (79.7%) | 171 / 227 (75.3%) | 170 / 227 (74.9%) | 191 / 227 (84.1%) | 208 / 227 (91.6%) |
| P19 광고 차단 감지 벽 | 129 / 3,589 (3.6%) | 129 / 2,204 (5.9%) | 84 / 45 / 0 | 51 / 103 (49.5%) | 84 / 103 (81.6%) | 15 / 103 (14.6%) | 87 / 103 (84.5%) | 89 / 103 (86.4%) |
| P20 문서·이동 자체 차단 | 29 / 3,589 (0.8%) | 29 / 2,204 (1.3%) | 29 / 0 / 0 | 11 / 24 (45.8%) | 13 / 24 (54.2%) | 11 / 24 (45.8%) | 13 / 24 (54.2%) | 19 / 24 (79.2%) |
| P? 증거 부족 (기능 깨짐, 원인 미확정) (weak 46) | 46 / 3,589 (1.3%) | 46 / 2,204 (2.1%) | 0 / 0 / 46 | 13 / 41 (31.7%) | 11 / 41 (26.8%) | 30 / 41 (73.2%) | 27 / 41 (65.9%) | 34 / 41 (82.9%) |

- cases: 3,589 on 2,204 broken sites

## 5. Signal × pattern

| signal | P1 | P2 | P3 | P4 | P5 | P6 | P7 | P8 | P9 | P10 | P11 | P12 | P13 | P16 | P17 | P18 | P19 | P20 | P? |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C_content |  |  |  |  |  | 174 |  | 45 |  |  |  |  |  |  |  |  |  |  |  |
| E_error |  |  |  |  |  |  |  |  |  |  |  |  |  | 405 |  |  |  |  |  |
| F_func |  |  |  | 191 | 136 | 73 | 114 | 29 | 1 | 184 | 8 | 35 |  |  |  |  |  |  | 46 |
| G_gate | 2 | 2 |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 129 |  |  |
| L_placeholder |  |  |  |  |  | 41 |  | 11 |  |  |  |  |  |  |  |  |  |  |  |
| M_embeds |  | 4 |  |  |  |  |  |  |  |  |  |  |  |  | 226 |  |  |  |  |
| M_images |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 242 |  |  |  |  |
| M_media |  |  |  |  |  |  |  |  |  |  |  |  | 91 |  | 170 |  |  |  |  |
| N_nav |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 29 |  |
| P_perf |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 284 |  |  |  |
| V_blank | 2 |  | 114 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| V_fonts |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 48 |  |  |  |  |
| V_layout |  |  | 463 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| V_pixels |  |  | 290 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

---

# LLM patch inputs: one per ATS breakage case

- cases: 3,589 (from catalog rows; skipped for missing block record: 0)
- `input` holds only what the browser knows during the visit. `_eval` (vanilla label) is for scoring only.

| field filled | cases |
|---|---|
| blocked code request (script/frame/stylesheet) | 3,482 / 3,589 (97.0%) |
| suspect named (culprit evidence) | 815 / 3,589 (22.7%) |
| loader chain of a blocked code request | 3,482 / 3,589 (97.0%) |
| consumer (page code that waited / read / threw) | 3,091 / 3,589 (86.1%) |
| consumer code snippet obtained | 1,886 / 3,589 (52.5%) |
| site has the real-time runs (shadow/stub/late) | 2,871 / 3,589 (80.0%) |
| of those: site flagged by a runtime detector | 2,708 / 2,871 (94.3%) |
| of those: this signal flagged by the shadow diff | 1,670 / 2,871 (58.2%) |
| of those: in-visit tactic outcomes recorded | 2,871 / 2,871 (100.0%) |

| pattern | cases | suspect | chain | consumer code |
|---|---|---|---|---|
| P3 | 867 | 0 / 867 (0.0%) | 846 / 867 (97.6%) | 432 / 867 (49.8%) |
| P17 | 686 | 0 / 686 (0.0%) | 671 / 686 (97.8%) | 363 / 686 (52.9%) |
| P16 | 405 | 0 / 405 (0.0%) | 395 / 405 (97.5%) | 222 / 405 (54.8%) |
| P6 | 288 | 288 / 288 (100.0%) | 288 / 288 (100.0%) | 153 / 288 (53.1%) |
| P18 | 284 | 0 / 284 (0.0%) | 263 / 284 (92.6%) | 112 / 284 (39.4%) |
| P4 | 191 | 181 / 191 (94.8%) | 191 / 191 (100.0%) | 120 / 191 (62.8%) |
| P10 | 184 | 0 / 184 (0.0%) | 168 / 184 (91.3%) | 101 / 184 (54.9%) |
| P5 | 136 | 133 / 136 (97.8%) | 136 / 136 (100.0%) | 104 / 136 (76.5%) |
| P19 | 129 | 0 / 129 (0.0%) | 128 / 129 (99.2%) | 63 / 129 (48.8%) |
| P7 | 114 | 114 / 114 (100.0%) | 114 / 114 (100.0%) | 61 / 114 (53.5%) |
| P13 | 91 | 91 / 91 (100.0%) | 91 / 91 (100.0%) | 66 / 91 (72.5%) |
| P8 | 85 | 0 / 85 (0.0%) | 85 / 85 (100.0%) | 53 / 85 (62.4%) |
| P? | 46 | 0 / 46 (0.0%) | 40 / 46 (87.0%) | 0 / 46 (0.0%) |
| P12 | 35 | 0 / 35 (0.0%) | 34 / 35 (97.1%) | 26 / 35 (74.3%) |
| P20 | 29 | 0 / 29 (0.0%) | 14 / 29 (48.3%) | 2 / 29 (6.9%) |
| P11 | 8 | 0 / 8 (0.0%) | 8 / 8 (100.0%) | 2 / 8 (25.0%) |
| P2 | 6 | 4 / 6 (66.7%) | 5 / 6 (83.3%) | 6 / 6 (100.0%) |
| P1 | 4 | 4 / 4 (100.0%) | 4 / 4 (100.0%) | 0 / 4 (0.0%) |
| P9 | 1 | 0 / 1 (0.0%) | 1 / 1 (100.0%) | 0 / 1 (0.0%) |

---

```
sites where shadow flags F_func: 582; label F_func: 441; false positive sites: 141

false-positive probe hits by cause (element / link):
  E1 tracker_handler: 166 / 362 (45.9%)
  E2 vanilla_dead: 126 / 362 (34.8%)
  E3 request_only: 4 / 362 (1.1%)
  E4 block_missing: 15 / 362 (4.1%)
  E5 other: 20 / 362 (5.5%)
  L1 vanilla_dead: 29 / 362 (8.0%)
  L2 slow_only: 2 / 362 (0.6%)

true-positive element hits whose shadow handler is ATS-owned (would be lost by an E1 filter): 1 / 517 (0.2%)

false-positive sites by cause set:
  E2 vanilla_dead: 73 / 141 (51.8%)
  L1 vanilla_dead: 18 / 141 (12.8%)
  E1 tracker_handler + E2 vanilla_dead: 13 / 141 (9.2%)
  E1 tracker_handler + E5 other: 13 / 141 (9.2%)
  E4 block_missing: 7 / 141 (5.0%)
  E1 tracker_handler + L1 vanilla_dead: 4 / 141 (2.8%)
  E1 tracker_handler + E5 other + L1 vanilla_dead: 3 / 141 (2.1%)
  E3 request_only: 2 / 141 (1.4%)
  L2 slow_only: 2 / 141 (1.4%)
  E1 tracker_handler + E3 request_only: 2 / 141 (1.4%)
  E4 block_missing + E5 other: 1 / 141 (0.7%)
  E5 other: 1 / 141 (0.7%)
  E1 tracker_handler + E4 block_missing: 1 / 141 (0.7%)
  E2 vanilla_dead + E4 block_missing: 1 / 141 (0.7%)
```
