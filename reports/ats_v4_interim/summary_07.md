# v4 interim report 07 (2026-12-18 14:45 UTC)

Crawl: 8,048 sites in all 4 base modes at analysis time (13:00); at 14:41, 8,224 / 9,366 (87.8%) in 4 modes and 6,810 / 9,366 (72.7%) in all 7 modes. Real-time set: 4,332 sites with all six modes, up from 3,811. Main crawl ETA about 15 h (around 12/19 05:30 UTC), then the 1,412-site recrawl and the headful recrawl.

## Health
- No new DEAD lines (2 in total, both container/worker restarts on 12/18 00:05). Disk 29%. Supervisor running.

## Link rule change (this report)
Link breakage is now commit-based: a link counts as working if the URL changed within 5 s, even if the new page had not finished loading (`ats_trace/linknav.py`). The old rule waited for the new page's `load` and also failed navigations slower than 3x vanilla. Blocked and neutralized pages load slowly, so the old rule overcounted dead links. Recomputed from the stored records (no recrawl):

| | old (load-based) | new (commit-based) |
|---|---|---|
| link works in both vanilla modes | 3,080 | 4,039 |
| dead under block | 205 / 3,080 (6.7%) | 32 / 4,039 (0.8%) |
| of block-dead, still dead under shadow | 93 / 159 (58.5%) | 4 / 27 (14.8%) |

Effect on this report: F_func 817 / 4,789 (17.1%) in report 06 → 729 / 5,312 (13.7%); the B_deadlink monitor flags 4.1% of neutralized pages (report 06: 24.2%).

## Results (4,332 real-time sites; 1,525 labelled broken)

| measure | report 06 (3,811) | report 07 (4,332, new link rule) |
|---|---|---|
| broken (any kind except error-only) | 1442 / 3811 (37.8%) | 1525 / 4332 (35.2%) |
| neutralize by default (shadow), fully restored | 889 / 1442 (61.7%) | 990 / 1525 (64.9%) |
| stub, late or shadow swap | 987 / 1442 (68.4%) | 1077 / 1525 (70.6%) |
| still broken on the neutralized page | 537 / 3785 (14.2%) | 518 / 4305 (12.0%) |
| monitors on the neutralized page: precision | 464 / 2802 (16.6%) | 420 / 3022 (13.9%) |
| monitors on the neutralized page: recall | 464 / 537 (86.4%) | 420 / 518 (81.1%) |
| new load failure under shadow | 10 / 2369 (0.4%) | 10 / 2807 (0.4%) |
| ATS cases (LLM inputs generated) | 3,589 on 2,204 sites | 3,799 on 2,315 sites |
| LLM inputs with consumer code snippet | 1,886 / 3,589 (52.5%) | 1,943 / 3,799 (51.1%) |
| shadow F_func false-positive sites | 141 | 153 |

## Pilots since report 06 (details: `reports/pilot_1218/`, advisor report 2)
- Facade (100 sites, 151 elements): looks intact at load + 1 s with same-visit snapshots 55 / 151 (36.4%); with offline vanilla snapshots 109 / 151 (72.2%); offline facade at the vanilla position 47 / 56 (83.9%).
- Hold / swap / replay: held 31 / 55 (56.4%); end to end 38 / 151 (25.2%); document-start reload (shadow) makes 90 / 151 (59.6%) of the same elements work.
- LLM patch (written by this session, no API): 12 / 25 cases valid after re-measurement; fixed 8 / 12 (66.7%) with re-patch; 1 rejected for leakage (egress diff). Generic no-input kit: 9 / 12 but new third-party hosts on 9 / 25 sites.
- Exception rules as a breakage hint: precision 640 / 1,290 (49.6%), recall 640 / 1,525 (42.0%).
- Shadow leak found: sub-requests inside ATS iframes escape ($third-party rules do not fire with the tracker frame as source). Frame-lineage containment (`FRAME_LINEAGE=1`, opt-in): leaking sites 31 / 97 (32.0%) → 14 / 97 (14.4%), leaking requests 300 → 15, element restoration 80 / 158 (50.6%) → 76 / 158 (48.1%).

## Open items
- Monitor precision 13.9%: count only ATS-linked signals.
- Exclude long vanilla redirect chains (14+ hops, Quebecor) from N_nav.
- Shadow F_func false positives 153; F_func targets that are tracker handlers or ad UI should be split out.
- Ad skins (fox56.com); operating point.
- Turn frame lineage on by default and re-evaluate shadow.

---
# All-kind breakage signals (v4, interim)

- sites crawled in all 4 modes: 8048; both unblocked visits loaded: 5312 / 8048 (66.0%)
- with page-state captures in all modes: 5280 / 5312 (99.4%); with screenshots: 5266 / 5312 (99.1%) (pixel test skipped where ads fill >= 10% of the unblocked viewport: 1939)
- **any breakage (excluding error-only)**: 1857 / 5312 (35.0%); with a visible (non-interaction, non-timing) symptom: 1298 / 5312 (24.4%)

| signal | meaning | sites | restored by `fixed` | first seen at load / settle / scrolled / interaction |
|---|---|---|---|---|
| N_nav | page does not load / error page / different final page | 31 / 5312 (0.6%) | 19 / 31 (61.3%) | 31 / 0 / 0 / 0 |
| V_blank | page (mostly) blank or covered by one element | 131 / 5312 (2.5%) | 63 / 131 (48.1%) | 80 / 39 / 12 / 0 |
| G_gate | page hidden, scroll locked or covered by a new overlay | 148 / 5312 (2.8%) | 75 / 148 (50.7%) | 98 / 43 / 7 / 0 |
| V_layout | layout differs (element grid / page height) | 514 / 5312 (9.7%) | 211 / 514 (41.1%) | 270 / 173 / 71 / 0 |
| V_pixels | screenshot differs beyond the unblocked-vs-unblocked noise | 318 / 5312 (6.0%) | 101 / 318 (31.8%) | 0 / 318 / 0 / 0 |
| C_content | text content or headings missing | 242 / 5312 (4.6%) | 99 / 242 (40.9%) | 131 / 61 / 50 / 0 |
| M_images | images broken or not loaded | 273 / 5312 (5.1%) | 104 / 273 (38.1%) | 160 / 65 / 48 / 0 |
| M_embeds | non-ATS embedded frame missing (video, map, widget) | 251 / 5312 (4.7%) | 139 / 251 (55.4%) | 91 / 52 / 108 / 0 |
| M_media | audio/video player missing or not playable | 281 / 5312 (5.3%) | 95 / 281 (33.8%) | 70 / 131 / 80 / 0 |
| V_fonts | web fonts / icon fonts fail | 50 / 5312 (0.9%) | 28 / 50 (56.0%) | 34 / 12 / 4 / 0 |
| L_placeholder | loading spinners/skeletons stay | 57 / 5312 (1.1%) | 35 / 57 (61.4%) | 19 / 19 / 19 / 0 |
| P_perf | first paint / largest paint much later, or big layout shift | 316 / 5312 (5.9%) | 254 / 316 (80.4%) | 211 / 50 / 55 / 0 |
| F_func | interaction or link breaks (extract_cases.py) | 729 / 5312 (13.7%) | 147 / 729 (20.2%) | 0 / 0 / 0 / 729 |
| E_error | new non-ATS JS error only (no other symptom) | 458 / 5312 (8.6%) | 0 / 458 (0.0%) | 458 / 0 / 0 / 0 |

| transient only at load (gone by settle; not counted above) | sites |
|---|---|
| M_images | 384 / 5312 (7.2%) |
| V_layout | 203 / 5312 (3.8%) |
| C_content | 149 / 5312 (2.8%) |
| L_placeholder | 78 / 5312 (1.5%) |
| V_blank | 61 / 5312 (1.1%) |
| G_gate | 54 / 5312 (1.0%) |
| M_embeds | 29 / 5312 (0.5%) |
| M_media | 27 / 5312 (0.5%) |
| V_fonts | 16 / 5312 (0.3%) |

| number of breakage kinds per broken site | sites |
|---|---|
| 1 | 1054 / 1857 (56.8%) |
| 2 | 406 / 1857 (21.9%) |
| 3 | 205 / 1857 (11.0%) |
| 4 | 129 / 1857 (6.9%) |
| 5 | 37 / 1857 (2.0%) |
| 6 | 23 / 1857 (1.2%) |
| 7 | 3 / 1857 (0.2%) |

---

# Real-time detection (shadow / block-only) and current-visit restoration

- sites with labels and all six modes: 4332; labelled broken (any kind except error-only): 1525 / 4332 (35.2%)
- shadow visit failed to load: 27 / 4332 (0.6%)
- skipped: block and shadow visits more than 600 s apart (backfilled; page content drifts): 77

## Site level: does the detector flag the site (any kind)?

| detector | sites flagged | precision | recall |
|---|---|---|---|
| A. shadow diff (any signal) | 1651 / 4332 (38.1%) | 1210 / 1651 (73.3%) | 1210 / 1525 (79.3%) |
| A. shadow diff, excluding V_pixels / P_perf | 1378 / 4332 (31.8%) | 1074 / 1378 (77.9%) | 1074 / 1525 (70.4%) |
| B. block-only (any rule) | 3205 / 4332 (74.0%) | 1250 / 3205 (39.0%) | 1250 / 1525 (82.0%) |
| A and B | 1340 / 4332 (30.9%) | 998 / 1340 (74.5%) | 998 / 1525 (65.4%) |
| A or B | 3516 / 4332 (81.2%) | 1462 / 3516 (41.6%) | 1462 / 1525 (95.9%) |

## Per kind: shadow diff signal vs the same label

| kind | label sites | shadow flagged | precision | recall |
|---|---|---|---|---|
| N_nav | 26 | 19 | 15 / 19 (78.9%) | 15 / 26 (57.7%) |
| V_blank | 107 | 100 | 88 / 100 (88.0%) | 88 / 107 (82.2%) |
| G_gate | 121 | 121 | 106 / 121 (87.6%) | 106 / 121 (87.6%) |
| V_layout | 425 | 458 | 290 / 458 (63.3%) | 290 / 425 (68.2%) |
| V_pixels | 268 | 357 | 172 / 357 (48.2%) | 172 / 268 (64.2%) |
| C_content | 189 | 231 | 99 / 231 (42.9%) | 99 / 189 (52.4%) |
| M_images | 229 | 274 | 185 / 274 (67.5%) | 185 / 229 (80.8%) |
| M_embeds | 194 | 112 | 71 / 112 (63.4%) | 71 / 194 (36.6%) |
| M_media | 232 | 134 | 109 / 134 (81.3%) | 109 / 232 (47.0%) |
| V_fonts | 40 | 46 | 29 / 46 (63.0%) | 29 / 40 (72.5%) |
| L_placeholder | 49 | 56 | 28 / 56 (50.0%) | 28 / 49 (57.1%) |
| P_perf | 257 | 351 | 192 / 351 (54.7%) | 192 / 257 (74.7%) |
| F_func | 601 | 606 | 453 / 606 (74.8%) | 453 / 601 (75.4%) |

## Block-only rules vs "site broken (any kind)"

| rule | sites flagged | precision | recall |
|---|---|---|---|
| B_nav | 21 / 4332 (0.5%) | 21 / 21 (100.0%) | 21 / 1525 (1.4%) |
| B_err_ats | 24 / 4332 (0.6%) | 11 / 24 (45.8%) | 11 / 1525 (0.7%) |
| B_err_type | 1192 / 4332 (27.5%) | 472 / 1192 (39.6%) | 472 / 1525 (31.0%) |
| B_onload_blocked | 1389 / 4332 (32.1%) | 669 / 1389 (48.2%) | 669 / 1525 (43.9%) |
| B_hidden | 2 / 4332 (0.0%) | 2 / 2 (100.0%) | 2 / 1525 (0.1%) |
| B_gate | 929 / 4332 (21.4%) | 399 / 929 (42.9%) | 399 / 1525 (26.2%) |
| B_blank | 694 / 4332 (16.0%) | 262 / 694 (37.8%) | 262 / 1525 (17.2%) |
| B_spinner | 537 / 4332 (12.4%) | 225 / 537 (41.9%) | 225 / 1525 (14.8%) |
| B_img | 98 / 4332 (2.3%) | 52 / 98 (53.1%) | 52 / 1525 (3.4%) |
| B_deadclick | 896 / 4332 (20.7%) | 308 / 896 (34.4%) | 308 / 1525 (20.2%) |
| B_deadlink | 198 / 4332 (4.6%) | 104 / 198 (52.5%) | 104 / 1525 (6.8%) |

## When the shadow diff first flags a broken site

| moment | sites |
|---|---|
| load | 616 / 1210 (50.9%) |
| settle | 252 / 1210 (20.8%) |
| scrolled | 91 / 1210 (7.5%) |
| interaction | 251 / 1210 (20.7%) |

## Current-visit restoration of labelled breakage

A signal counts as restored when the page under that mode passes the same test against the two vanilla visits.

| kind | label sites | fixed (lists) | stub (templates, 0 ms, no network) | late (re-run blocked scripts in place at load+1 s, egress faked) | shadow swap (ATS code from the start, egress faked) |
|---|---|---|---|---|---|
| N_nav | 26 | 13 / 26 (50.0%) | 15 / 26 (57.7%) | 13 / 26 (50.0%) | 15 / 26 (57.7%) |
| V_blank | 107 | 51 / 106 (48.1%) | 76 / 106 (71.7%) | 20 / 106 (18.9%) | 86 / 106 (81.1%) |
| G_gate | 121 | 62 / 120 (51.7%) | 98 / 120 (81.7%) | 20 / 120 (16.7%) | 103 / 120 (85.8%) |
| V_layout | 425 | 179 / 423 (42.3%) | 184 / 423 (43.5%) | 168 / 423 (39.7%) | 308 / 422 (73.0%) |
| V_pixels | 268 | 90 / 268 (33.6%) | 93 / 268 (34.7%) | 67 / 268 (25.0%) | 156 / 265 (58.9%) |
| C_content | 189 | 75 / 189 (39.7%) | 60 / 189 (31.7%) | 82 / 189 (43.4%) | 114 / 189 (60.3%) |
| M_images | 229 | 90 / 229 (39.3%) | 123 / 229 (53.7%) | 99 / 229 (43.2%) | 191 / 229 (83.4%) |
| M_embeds | 194 | 99 / 194 (51.0%) | 92 / 194 (47.4%) | 104 / 194 (53.6%) | 139 / 194 (71.6%) |
| M_media | 232 | 83 / 232 (35.8%) | 78 / 232 (33.6%) | 76 / 232 (32.8%) | 120 / 232 (51.7%) |
| V_fonts | 40 | 21 / 40 (52.5%) | 16 / 40 (40.0%) | 22 / 40 (55.0%) | 27 / 40 (67.5%) |
| L_placeholder | 49 | 31 / 49 (63.3%) | 29 / 49 (59.2%) | 31 / 49 (63.3%) | 38 / 49 (77.6%) |
| P_perf | 257 | 205 / 253 (81.0%) | 195 / 253 (77.1%) | 194 / 254 (76.4%) | 214 / 254 (84.3%) |
| F_func | 601 | 121 / 601 (20.1%) | 72 / 601 (12.0%) | 370 / 601 (61.6%) | 421 / 601 (70.0%) |

| site fully restored (all its kinds) | sites |
|---|---|
| fixed (lists) | 496 / 1525 (32.5%) |
| stub (templates, 0 ms, no network) | 462 / 1525 (30.3%) |
| late (re-run blocked scripts in place at load+1 s, egress faked) | 718 / 1525 (47.1%) |
| shadow swap (ATS code from the start, egress faked) | 990 / 1525 (64.9%) |
| stub, then late if still broken (no swap) | 865 / 1525 (56.7%) |
| stub, late, or shadow swap | 1077 / 1525 (70.6%) |
| stub fails to load on a site that is fine under block (new breakage) | 9 / 2807 (0.3%) |
| late fails to load on a site that is fine under block (new breakage) | 15 / 2807 (0.5%) |
| shadow fails to load on a site that is fine under block (new breakage) | 10 / 2807 (0.4%) |

## First-visit mode: user sees the neutralized page; in-page monitors look for what is still broken

- sites: 4305; still broken on the neutralized page (any labelled kind not restored by shadow): 518 / 4305 (12.0%)

| monitor on the neutralized page | sites flagged | precision | recall |
|---|---|---|---|
| any monitor | 3022 / 4305 (70.2%) | 420 / 3022 (13.9%) | 420 / 518 (81.1%) |
| B_blank | 653 / 4305 (15.2%) | 71 / 653 (10.9%) | 71 / 518 (13.7%) |
| B_deadclick | 848 / 4305 (19.7%) | 94 / 848 (11.1%) | 94 / 518 (18.1%) |
| B_deadlink | 177 / 4305 (4.1%) | 24 / 177 (13.6%) | 24 / 518 (4.6%) |
| B_err_ats | 80 / 4305 (1.9%) | 36 / 80 (45.0%) | 36 / 518 (6.9%) |
| B_err_type | 1546 / 4305 (35.9%) | 260 / 1546 (16.8%) | 260 / 518 (50.2%) |
| B_gate | 928 / 4305 (21.6%) | 138 / 928 (14.9%) | 138 / 518 (26.6%) |
| B_img | 86 / 4305 (2.0%) | 16 / 86 (18.6%) | 16 / 518 (3.1%) |
| B_onload_blocked | 520 / 4305 (12.1%) | 103 / 520 (19.8%) | 103 / 518 (19.9%) |
| B_spinner | 544 / 4305 (12.6%) | 75 / 544 (13.8%) | 75 / 518 (14.5%) |
| any monitor except errors / onload | 2328 / 4305 (54.1%) | 307 / 2328 (13.2%) | 307 / 518 (59.3%) |

- shadow: ATS requests fetched (code: script/stylesheet/frame, sent without Referer/Cookie): 118221 / 309971 (38.1%); answered locally (never sent): 191750 / 309971 (61.9%)
- time between block and shadow visit of a site: median 49 s (sites crawled before shadow existed were backfilled later; their page content may have changed)

---

| kind | label sites | fixed | stub | late | shadow swap | stub→late→shadow |
|---|---|---|---|---|---|---|
| N_nav | 26 | 13 / 26 (50.0%) | 15 / 26 (57.7%) | 13 / 26 (50.0%) | 15 / 26 (57.7%) | 21 / 26 (80.8%) |
| V_blank | 107 | 51 / 106 (48.1%) | 76 / 106 (71.7%) | 20 / 106 (18.9%) | 86 / 106 (81.1%) | 89 / 107 (83.2%) |
| G_gate | 121 | 62 / 120 (51.7%) | 98 / 120 (81.7%) | 20 / 120 (16.7%) | 103 / 120 (85.8%) | 105 / 121 (86.8%) |
| V_layout | 425 | 179 / 423 (42.3%) | 184 / 423 (43.5%) | 168 / 423 (39.7%) | 308 / 422 (73.0%) | 323 / 425 (76.0%) |
| V_pixels | 268 | 90 / 268 (33.6%) | 93 / 268 (34.7%) | 67 / 268 (25.0%) | 156 / 265 (58.9%) | 173 / 268 (64.6%) |
| C_content | 189 | 75 / 189 (39.7%) | 60 / 189 (31.7%) | 82 / 189 (43.4%) | 114 / 189 (60.3%) | 122 / 189 (64.6%) |
| M_images | 229 | 90 / 229 (39.3%) | 123 / 229 (53.7%) | 99 / 229 (43.2%) | 191 / 229 (83.4%) | 197 / 229 (86.0%) |
| M_embeds | 194 | 99 / 194 (51.0%) | 92 / 194 (47.4%) | 104 / 194 (53.6%) | 139 / 194 (71.6%) | 141 / 194 (72.7%) |
| M_media | 232 | 83 / 232 (35.8%) | 78 / 232 (33.6%) | 76 / 232 (32.8%) | 120 / 232 (51.7%) | 120 / 232 (51.7%) |
| V_fonts | 40 | 21 / 40 (52.5%) | 16 / 40 (40.0%) | 22 / 40 (55.0%) | 27 / 40 (67.5%) | 32 / 40 (80.0%) |
| L_placeholder | 49 | 31 / 49 (63.3%) | 29 / 49 (59.2%) | 31 / 49 (63.3%) | 38 / 49 (77.6%) | 41 / 49 (83.7%) |
| P_perf | 257 | 205 / 253 (81.0%) | 195 / 253 (77.1%) | 194 / 254 (76.4%) | 214 / 254 (84.3%) | 235 / 257 (91.4%) |
| F_func | 601 | 121 / 601 (20.1%) | 72 / 601 (12.0%) | 370 / 601 (61.6%) | 421 / 601 (70.0%) | 458 / 601 (76.2%) |

Not restored by any in-visit tactic (examples):
- N_nav (5): cinecloud.site, classbasic.com, coupdepouce.com, qub.ca, ustream.to
- V_blank (18): acienciasgalilei.com, cricket365.com, cutnet.net, docsach24.co, dumpert.nl, fmodpro.com, hqtv.biz, ijubes.com
- G_gate (16): 4029tv.com, cricket365.com, dumpert.nl, filmizip.com, fmodpro.com, golf365.com, japannews.yomiuri.co.jp, journaldunet.com
- V_layout (102): acienciasgalilei.com, ad4msan.com, ai18.pics, anime-jav.com, ariase.com, askmen.com, autoby.jp, autoexpress.co.uk
- V_pixels (95): acienciasgalilei.com, ad4msan.com, ai18.pics, alidns.com, anime-jav.com, arhplyrics.in, ariase.com, bitchute.com
- C_content (67): 13tv.co.il, ally.com, anacondastores.com, avis.com, baltimoresun.com, cadenaser.com, capitalgazette.com, centurylink.net
- M_images (32): blogging-techies.com, canoe.com, cricket365.com, dtf.ru, fisslermagaza.com.tr, ge-map-overlays.appspot.com, golf365.com, kpho.com
- M_embeds (53): 100percentfedup.com, ai18.pics, anime-jav.com, ariase.com, aznude.com, beeline.ru, boxofficeturkiye.com, cnpics.org
- M_media (112): 1minx.com, 4029tv.com, 680thefan.com, 983thesnake.com, ai18.pics, alfalfalfa.com, androidadult.com, anime-jav.com
- V_fonts (8): coventrytelegraph.net, edinburghlive.co.uk, emailnator.com, grimsbytelegraph.co.uk, guidon40hyporadius9.com, play.spotify.com, uniladtech.com, xe.com
- L_placeholder (8): dnipro-m.ua, dtf.ru, mutigers.com, ottawasun.com, r7.com, seznam.cz, techcrunch.com, wfsb.com
- P_perf (22): acienciasgalilei.com, all.accor.com, apoteket.se, canadapost-postescanada.ca, creator.fronius.com, cutnet.net, docsach24.co, hqtv.biz
- F_func (143): 13wham.com, 2-berega.ru, 4029tv.com, abc7.com, accountkiller.com, androidpolice.com, apkdelisi.net, autocentrum.pl

---

# LLM patch inputs: one per ATS breakage case (see llm_inputs/summary.md)

- cases: 3,799 (from catalog rows; skipped for missing block record: 0)
- `input` holds only what the browser knows during the visit. `_eval` (vanilla label) is for scoring only.

| field filled | cases |
|---|---|
| blocked code request (script/frame/stylesheet) | 3,697 / 3,799 (97.3%) |
| suspect named (culprit evidence) | 903 / 3,799 (23.8%) |
| loader chain of a blocked code request | 3,697 / 3,799 (97.3%) |
| consumer (page code that waited / read / threw) | 3,243 / 3,799 (85.4%) |
| consumer code snippet obtained | 1,943 / 3,799 (51.1%) |
| site has the real-time runs (shadow/stub/late) | 3,107 / 3,799 (81.8%) |
| of those: site flagged by a runtime detector | 2,922 / 3,107 (94.0%) |
| of those: this signal flagged by the shadow diff | 1,837 / 3,107 (59.1%) |
| of those: in-visit tactic outcomes recorded | 3,107 / 3,107 (100.0%) |

| pattern | cases | suspect | chain | consumer code |
|---|---|---|---|---|
| P3 | 961 | 0 / 961 (0.0%) | 938 / 961 (97.6%) | 471 / 961 (49.0%) |
| P17 | 753 | 0 / 753 (0.0%) | 736 / 753 (97.7%) | 385 / 753 (51.1%) |
| P16 | 458 | 0 / 458 (0.0%) | 448 / 458 (97.8%) | 246 / 458 (53.7%) |
| P6 | 319 | 319 / 319 (100.0%) | 319 / 319 (100.0%) | 164 / 319 (51.4%) |
| P18 | 316 | 0 / 316 (0.0%) | 292 / 316 (92.4%) | 124 / 316 (39.2%) |
| P4 | 216 | 204 / 216 (94.4%) | 216 / 216 (100.0%) | 130 / 216 (60.2%) |
| P5 | 155 | 152 / 155 (98.1%) | 155 / 155 (100.0%) | 117 / 155 (75.5%) |
| P19 | 144 | 0 / 144 (0.0%) | 142 / 144 (98.6%) | 68 / 144 (47.2%) |
| P7 | 122 | 122 / 122 (100.0%) | 122 / 122 (100.0%) | 61 / 122 (50.0%) |
| P13 | 98 | 98 / 98 (100.0%) | 98 / 98 (100.0%) | 72 / 98 (73.5%) |
| P8 | 92 | 0 / 92 (0.0%) | 90 / 92 (97.8%) | 56 / 92 (60.9%) |
| P? | 51 | 0 / 51 (0.0%) | 45 / 51 (88.2%) | 0 / 51 (0.0%) |
| P12 | 38 | 0 / 38 (0.0%) | 37 / 38 (97.4%) | 28 / 38 (73.7%) |
| P20 | 31 | 0 / 31 (0.0%) | 16 / 31 (51.6%) | 2 / 31 (6.5%) |
| P10 | 26 | 0 / 26 (0.0%) | 25 / 26 (96.2%) | 11 / 26 (42.3%) |
| P11 | 8 | 0 / 8 (0.0%) | 8 / 8 (100.0%) | 2 / 8 (25.0%) |
| P2 | 6 | 4 / 6 (66.7%) | 5 / 6 (83.3%) | 6 / 6 (100.0%) |
| P1 | 4 | 4 / 4 (100.0%) | 4 / 4 (100.0%) | 0 / 4 (0.0%) |
| P9 | 1 | 0 / 1 (0.0%) | 1 / 1 (100.0%) | 0 / 1 (0.0%) |

---

```
sites where shadow flags F_func: 606; label F_func: 453; false positive sites: 153

false-positive probe hits by cause (element / link):
  E1 tracker_handler: 178 / 383 (46.5%)
  E2 vanilla_dead: 148 / 383 (38.6%)
  E3 request_only: 6 / 383 (1.6%)
  E4 block_missing: 12 / 383 (3.1%)
  E5 other: 24 / 383 (6.3%)
  L1 vanilla_dead: 14 / 383 (3.7%)
  L3 other: 1 / 383 (0.3%)

true-positive element hits whose shadow handler is ATS-owned (would be lost by an E1 filter): 1 / 581 (0.2%)

false-positive sites by cause set:
  E2 vanilla_dead: 90 / 153 (58.8%)
  E1 tracker_handler + E5 other: 18 / 153 (11.8%)
  E1 tracker_handler + E2 vanilla_dead: 14 / 153 (9.2%)
  L1 vanilla_dead: 11 / 153 (7.2%)
  E4 block_missing: 6 / 153 (3.9%)
  E3 request_only: 3 / 153 (2.0%)
  E1 tracker_handler + E3 request_only: 3 / 153 (2.0%)
  E1 tracker_handler + L1 vanilla_dead: 2 / 153 (1.3%)
  E5 other: 2 / 153 (1.3%)
  E4 block_missing + E5 other: 1 / 153 (0.7%)
  E1 tracker_handler + E4 block_missing: 1 / 153 (0.7%)
  L3 other: 1 / 153 (0.7%)
  E2 vanilla_dead + E4 block_missing: 1 / 153 (0.7%)
```
