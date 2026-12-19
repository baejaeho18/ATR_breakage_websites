# v4 interim report 08 (2026-12-19 00:50 UTC)

Crawl: all 9,366 sites done in the 4 base modes (cdp, block, fixed, ext); 8,679 / 9,366 (92.7%) in shadow and stub, 8,675 in late. Real-time set (all six modes, labels usable): 5,186 sites, up from 4,332. Main crawl ETA about 2-3 h, then the 1,412-site recrawl and the headful recrawl.

## Health
- Four DEAD -> restart lines since report 07 (15:02, 17:41, 22:12, 23:29 UTC), each a stalled worker restarted by the supervisor. The crawl was also paused about 21:00-22:13 for the real-time facade experiment and resumed after a container restart at about 23:00. Disk 32%.
- The report-08 pipeline was cut by the container restart and re-run in full (PIPE_DONE 00:44).

## Results (5,186 real-time sites; 1,794 labelled broken)

| measure | report 07 (4,332) | report 08 (5,186) |
|---|---|---|
| broken (any kind except error-only) | 1525 / 4332 (35.2%) | 1794 / 5186 (34.6%) |
| neutralize by default (shadow), fully restored | 990 / 1525 (64.9%) | 1183 / 1794 (65.9%) |
| stub, late or shadow swap | 1077 / 1525 (70.6%) | 1278 / 1794 (71.2%) |
| still broken on the neutralized page | 518 / 4305 (12.0%) | 592 / 5154 (11.5%) |
| monitors on the neutralized page: precision | 420 / 3022 (13.9%) | 484 / 3615 (13.4%) |
| monitors on the neutralized page: recall | 420 / 518 (81.1%) | 484 / 592 (81.8%) |
| ATS cases (LLM inputs generated) | 3,799 on 2,315 sites | 4,385 |
| LLM inputs with consumer code snippet | 1,943 / 3,799 (51.1%) | 2,265 / 4,385 (51.7%) |
| shadow F_func false-positive sites | 153 | 173 |

All rates moved by at most 1 point with 854 more sites.

## Experiments since report 07 (details: `reports/draft_1218/night/`)
- Real-time facade from this visit only (150 broken + 50 control sites): case restoration v1 7.9%, v2 10.7%, v3 with a shadow page 12.1%, against a chance baseline of about 10%. v4 (ATS holes tidied, benign holes restored) 9.9% against a same-sweep baseline of 4.2%; its "benign" holes were mostly tracking pixels (about 3 / 20 real content).
- Manual adjudication of 52 cases: real breakage 15 / 46 decidable (32.6%). Redesigned wall / hidden / content-loss rules: precision 92.3%, recall 85.7% on the same sample (optimistic).
- 34 page-wide failures: 15 bait-checking ad-block walls (bait rule clears 11), 8 parked domains, 10 label noise, 1 app. Page-wide restoration 205 / 228 (89.9%).
- Layout cases (1,742) re-split by the script that made the missing element: ATS ad 28.0%, ATS non-ad UI 22.9%, static HTML 24.0%, no element found 14.1%, site UI not built 7.9%, carried by an ATS loader 3.2%; the owner rule is right on 20 / 30 hand-checked sites.

## Open items
- Monitor precision 13.4%: count only ATS-linked signals.
- Shadow F_func false positives 173: split tracker handlers / ad UI out of F_func.
- ATS vs site content: owner-script rule 20 / 30; needs a better classifier (LLM for the ambiguous part).
- Turn frame lineage on by default and re-evaluate shadow.

---
# All-kind breakage signals (v4, interim)

- sites crawled in all 4 modes: 9366; both unblocked visits loaded: 6166 / 9366 (65.8%)
- with page-state captures in all modes: 6131 / 6166 (99.4%); with screenshots: 6113 / 6166 (99.1%) (pixel test skipped where ads fill >= 10% of the unblocked viewport: 2262)
- **any breakage (excluding error-only)**: 2126 / 6166 (34.5%); with a visible (non-interaction, non-timing) symptom: 1490 / 6166 (24.2%)

| signal | meaning | sites | restored by `fixed` | first seen at load / settle / scrolled / interaction |
|---|---|---|---|---|
| N_nav | page does not load / error page / different final page | 34 / 6166 (0.6%) | 22 / 34 (64.7%) | 34 / 0 / 0 / 0 |
| V_blank | page (mostly) blank or covered by one element | 156 / 6166 (2.5%) | 78 / 156 (50.0%) | 93 / 51 / 12 / 0 |
| G_gate | page hidden, scroll locked or covered by a new overlay | 196 / 6166 (3.2%) | 96 / 196 (49.0%) | 115 / 71 / 10 / 0 |
| V_layout | layout differs (element grid / page height) | 610 / 6166 (9.9%) | 250 / 610 (41.0%) | 317 / 214 / 79 / 0 |
| V_pixels | screenshot differs beyond the unblocked-vs-unblocked noise | 365 / 6166 (5.9%) | 120 / 365 (32.9%) | 0 / 365 / 0 / 0 |
| C_content | text content or headings missing | 273 / 6166 (4.4%) | 108 / 273 (39.6%) | 150 / 69 / 54 / 0 |
| M_images | images broken or not loaded | 319 / 6166 (5.2%) | 115 / 319 (36.1%) | 184 / 81 / 54 / 0 |
| M_embeds | non-ATS embedded frame missing (video, map, widget) | 283 / 6166 (4.6%) | 155 / 283 (54.8%) | 103 / 60 / 120 / 0 |
| M_media | audio/video player missing or not playable | 312 / 6166 (5.1%) | 113 / 312 (36.2%) | 77 / 141 / 94 / 0 |
| V_fonts | web fonts / icon fonts fail | 55 / 6166 (0.9%) | 31 / 55 (56.4%) | 39 / 12 / 4 / 0 |
| L_placeholder | loading spinners/skeletons stay | 62 / 6166 (1.0%) | 38 / 62 (61.3%) | 19 / 22 / 21 / 0 |
| P_perf | first paint / largest paint much later, or big layout shift | 359 / 6166 (5.8%) | 286 / 359 (79.7%) | 235 / 61 / 63 / 0 |
| F_func | interaction or link breaks (extract_cases.py) | 829 / 6166 (13.4%) | 167 / 829 (20.1%) | 0 / 0 / 0 / 829 |
| E_error | new non-ATS JS error only (no other symptom) | 532 / 6166 (8.6%) | 0 / 532 (0.0%) | 532 / 0 / 0 / 0 |

| transient only at load (gone by settle; not counted above) | sites |
|---|---|
| M_images | 427 / 6166 (6.9%) |
| V_layout | 224 / 6166 (3.6%) |
| C_content | 169 / 6166 (2.7%) |
| L_placeholder | 86 / 6166 (1.4%) |
| V_blank | 67 / 6166 (1.1%) |
| G_gate | 59 / 6166 (1.0%) |
| M_media | 37 / 6166 (0.6%) |
| M_embeds | 33 / 6166 (0.5%) |
| V_fonts | 18 / 6166 (0.3%) |

| number of breakage kinds per broken site | sites |
|---|---|
| 1 | 1205 / 2126 (56.7%) |
| 2 | 456 / 2126 (21.4%) |
| 3 | 237 / 2126 (11.1%) |
| 4 | 150 / 2126 (7.1%) |
| 5 | 47 / 2126 (2.2%) |
| 6 | 27 / 2126 (1.3%) |
| 7 | 4 / 2126 (0.2%) |

# Real-time detection (shadow / block-only) and current-visit restoration

- sites with labels and all six modes: 5186; labelled broken (any kind except error-only): 1794 / 5186 (34.6%)
- shadow visit failed to load: 32 / 5186 (0.6%)
- skipped: block and shadow visits more than 600 s apart (backfilled; page content drifts): 320

## Site level: does the detector flag the site (any kind)?

| detector | sites flagged | precision | recall |
|---|---|---|---|
| A. shadow diff (any signal) | 1961 / 5186 (37.8%) | 1439 / 1961 (73.4%) | 1439 / 1794 (80.2%) |
| A. shadow diff, excluding V_pixels / P_perf | 1637 / 5186 (31.6%) | 1277 / 1637 (78.0%) | 1277 / 1794 (71.2%) |
| B. block-only (any rule) | 3842 / 5186 (74.1%) | 1469 / 3842 (38.2%) | 1469 / 1794 (81.9%) |
| A and B | 1586 / 5186 (30.6%) | 1184 / 1586 (74.7%) | 1184 / 1794 (66.0%) |
| A or B | 4217 / 5186 (81.3%) | 1724 / 4217 (40.9%) | 1724 / 1794 (96.1%) |

## Per kind: shadow diff signal vs the same label

| kind | label sites | shadow flagged | precision | recall |
|---|---|---|---|---|
| N_nav | 29 | 21 | 17 / 21 (81.0%) | 17 / 29 (58.6%) |
| V_blank | 132 | 125 | 111 / 125 (88.8%) | 111 / 132 (84.1%) |
| G_gate | 169 | 171 | 153 / 171 (89.5%) | 153 / 169 (90.5%) |
| V_layout | 521 | 564 | 362 / 564 (64.2%) | 362 / 521 (69.5%) |
| V_pixels | 315 | 441 | 208 / 441 (47.2%) | 208 / 315 (66.0%) |
| C_content | 220 | 269 | 111 / 269 (41.3%) | 111 / 220 (50.5%) |
| M_images | 275 | 337 | 225 / 337 (66.8%) | 225 / 275 (81.8%) |
| M_embeds | 226 | 128 | 81 / 128 (63.3%) | 81 / 226 (35.8%) |
| M_media | 263 | 152 | 121 / 152 (79.6%) | 121 / 263 (46.0%) |
| V_fonts | 45 | 52 | 33 / 52 (63.5%) | 33 / 45 (73.3%) |
| L_placeholder | 54 | 64 | 32 / 64 (50.0%) | 32 / 54 (59.3%) |
| P_perf | 300 | 411 | 225 / 411 (54.7%) | 225 / 300 (75.0%) |
| F_func | 701 | 705 | 532 / 705 (75.5%) | 532 / 701 (75.9%) |

## Block-only rules vs "site broken (any kind)"

| rule | sites flagged | precision | recall |
|---|---|---|---|
| B_nav | 23 / 5186 (0.4%) | 23 / 23 (100.0%) | 23 / 1794 (1.3%) |
| B_err_ats | 30 / 5186 (0.6%) | 13 / 30 (43.3%) | 13 / 1794 (0.7%) |
| B_err_type | 1442 / 5186 (27.8%) | 559 / 1442 (38.8%) | 559 / 1794 (31.2%) |
| B_onload_blocked | 1667 / 5186 (32.1%) | 797 / 1667 (47.8%) | 797 / 1794 (44.4%) |
| B_hidden | 2 / 5186 (0.0%) | 2 / 2 (100.0%) | 2 / 1794 (0.1%) |
| B_gate | 1139 / 5186 (22.0%) | 493 / 1139 (43.3%) | 493 / 1794 (27.5%) |
| B_blank | 830 / 5186 (16.0%) | 316 / 830 (38.1%) | 316 / 1794 (17.6%) |
| B_spinner | 625 / 5186 (12.1%) | 264 / 625 (42.2%) | 264 / 1794 (14.7%) |
| B_img | 112 / 5186 (2.2%) | 58 / 112 (51.8%) | 58 / 1794 (3.2%) |
| B_deadclick | 1089 / 5186 (21.0%) | 365 / 1089 (33.5%) | 365 / 1794 (20.3%) |
| B_deadlink | 245 / 5186 (4.7%) | 129 / 245 (52.7%) | 129 / 1794 (7.2%) |

## When the shadow diff first flags a broken site

| moment | sites |
|---|---|
| load | 718 / 1439 (49.9%) |
| settle | 317 / 1439 (22.0%) |
| scrolled | 111 / 1439 (7.7%) |
| interaction | 293 / 1439 (20.4%) |

## Current-visit restoration of labelled breakage

A signal counts as restored when the page under that mode passes the same test against the two vanilla visits.

| kind | label sites | fixed (lists) | stub (templates, 0 ms, no network) | late (re-run blocked scripts in place at load+1 s, egress faked) | shadow swap (ATS code from the start, egress faked) |
|---|---|---|---|---|---|
| N_nav | 29 | 16 / 29 (55.2%) | 18 / 29 (62.1%) | 15 / 29 (51.7%) | 17 / 29 (58.6%) |
| V_blank | 132 | 66 / 131 (50.4%) | 96 / 131 (73.3%) | 23 / 131 (17.6%) | 109 / 131 (83.2%) |
| G_gate | 169 | 83 / 168 (49.4%) | 142 / 168 (84.5%) | 33 / 168 (19.6%) | 150 / 168 (89.3%) |
| V_layout | 521 | 217 / 518 (41.9%) | 236 / 518 (45.6%) | 199 / 518 (38.4%) | 386 / 517 (74.7%) |
| V_pixels | 315 | 109 / 315 (34.6%) | 117 / 315 (37.1%) | 78 / 314 (24.8%) | 192 / 312 (61.5%) |
| C_content | 220 | 84 / 220 (38.2%) | 66 / 220 (30.0%) | 93 / 219 (42.5%) | 128 / 220 (58.2%) |
| M_images | 275 | 99 / 274 (36.1%) | 142 / 274 (51.8%) | 124 / 274 (45.3%) | 234 / 274 (85.4%) |
| M_embeds | 226 | 115 / 226 (50.9%) | 106 / 226 (46.9%) | 118 / 226 (52.2%) | 160 / 226 (70.8%) |
| M_media | 263 | 101 / 263 (38.4%) | 93 / 263 (35.4%) | 91 / 263 (34.6%) | 136 / 263 (51.7%) |
| V_fonts | 45 | 24 / 45 (53.3%) | 20 / 45 (44.4%) | 25 / 45 (55.6%) | 31 / 45 (68.9%) |
| L_placeholder | 54 | 34 / 54 (63.0%) | 32 / 54 (59.3%) | 34 / 54 (63.0%) | 42 / 54 (77.8%) |
| P_perf | 300 | 237 / 296 (80.1%) | 232 / 296 (78.4%) | 224 / 297 (75.4%) | 251 / 297 (84.5%) |
| F_func | 701 | 141 / 701 (20.1%) | 88 / 701 (12.6%) | 432 / 701 (61.6%) | 500 / 701 (71.3%) |

| site fully restored (all its kinds) | sites |
|---|---|
| fixed (lists) | 580 / 1794 (32.3%) |
| stub (templates, 0 ms, no network) | 557 / 1794 (31.0%) |
| late (re-run blocked scripts in place at load+1 s, egress faked) | 838 / 1794 (46.7%) |
| shadow swap (ATS code from the start, egress faked) | 1183 / 1794 (65.9%) |
| stub, then late if still broken (no swap) | 1027 / 1794 (57.2%) |
| stub, late, or shadow swap | 1278 / 1794 (71.2%) |
| stub fails to load on a site that is fine under block (new breakage) | 10 / 3392 (0.3%) |
| late fails to load on a site that is fine under block (new breakage) | 15 / 3392 (0.4%) |
| shadow fails to load on a site that is fine under block (new breakage) | 13 / 3392 (0.4%) |

## First-visit mode: user sees the neutralized page; in-page monitors look for what is still broken

- sites: 5154; still broken on the neutralized page (any labelled kind not restored by shadow): 592 / 5154 (11.5%)

| monitor on the neutralized page | sites flagged | precision | recall |
|---|---|---|---|
| any monitor | 3615 / 5154 (70.1%) | 484 / 3615 (13.4%) | 484 / 592 (81.8%) |
| B_blank | 767 / 5154 (14.9%) | 77 / 767 (10.0%) | 77 / 592 (13.0%) |
| B_deadclick | 1033 / 5154 (20.0%) | 109 / 1033 (10.6%) | 109 / 592 (18.4%) |
| B_deadlink | 223 / 5154 (4.3%) | 31 / 223 (13.9%) | 31 / 592 (5.2%) |
| B_err_ats | 91 / 5154 (1.8%) | 43 / 91 (47.3%) | 43 / 592 (7.3%) |
| B_err_type | 1850 / 5154 (35.9%) | 305 / 1850 (16.5%) | 305 / 592 (51.5%) |
| B_gate | 1108 / 5154 (21.5%) | 152 / 1108 (13.7%) | 152 / 592 (25.7%) |
| B_img | 94 / 5154 (1.8%) | 17 / 94 (18.1%) | 17 / 592 (2.9%) |
| B_onload_blocked | 621 / 5154 (12.0%) | 116 / 621 (18.7%) | 116 / 592 (19.6%) |
| B_spinner | 632 / 5154 (12.3%) | 86 / 632 (13.6%) | 86 / 592 (14.5%) |
| any monitor except errors / onload | 2782 / 5154 (54.0%) | 349 / 2782 (12.5%) | 349 / 592 (59.0%) |

- shadow: ATS requests fetched (code: script/stylesheet/frame, sent without Referer/Cookie): 136444 / 358084 (38.1%); answered locally (never sent): 221640 / 358084 (61.9%)
- time between block and shadow visit of a site: median 49 s (sites crawled before shadow existed were backfilled later; their page content may have changed)

# LLM patch inputs: one per ATS breakage case (see llm_inputs/summary.md)

- cases: 4,385 (from catalog rows; skipped for missing block record: 0)
- `input` holds only what the browser knows during the visit. `_eval` (vanilla label) is for scoring only.

| field filled | cases |
|---|---|
| blocked code request (script/frame/stylesheet) | 4,267 / 4,385 (97.3%) |
| suspect named (culprit evidence) | 1,020 / 4,385 (23.3%) |
| loader chain of a blocked code request | 4,267 / 4,385 (97.3%) |
| consumer (page code that waited / read / threw) | 3,750 / 4,385 (85.5%) |
| consumer code snippet obtained | 2,265 / 4,385 (51.7%) |
| site has the real-time runs (shadow/stub/late) | 3,693 / 4,385 (84.2%) |
| of those: site flagged by a runtime detector | 3,479 / 3,693 (94.2%) |
| of those: this signal flagged by the shadow diff | 2,211 / 3,693 (59.9%) |
| of those: in-visit tactic outcomes recorded | 3,693 / 3,693 (100.0%) |

| pattern | cases | suspect | chain | consumer code |
|---|---|---|---|---|
| P3 | 1,129 | 0 / 1,129 (0.0%) | 1,102 / 1,129 (97.6%) | 562 / 1,129 (49.8%) |
| P17 | 859 | 0 / 859 (0.0%) | 838 / 859 (97.6%) | 451 / 859 (52.5%) |
| P16 | 532 | 0 / 532 (0.0%) | 521 / 532 (97.9%) | 274 / 532 (51.5%) |
| P6 | 369 | 369 / 369 (100.0%) | 369 / 369 (100.0%) | 189 / 369 (51.2%) |
| P18 | 359 | 0 / 359 (0.0%) | 331 / 359 (92.2%) | 147 / 359 (40.9%) |
| P4 | 238 | 225 / 238 (94.5%) | 238 / 238 (100.0%) | 145 / 238 (60.9%) |
| P19 | 191 | 0 / 191 (0.0%) | 189 / 191 (99.0%) | 102 / 191 (53.4%) |
| P5 | 173 | 170 / 173 (98.3%) | 173 / 173 (100.0%) | 129 / 173 (74.6%) |
| P7 | 142 | 142 / 142 (100.0%) | 142 / 142 (100.0%) | 73 / 142 (51.4%) |
| P13 | 105 | 105 / 105 (100.0%) | 105 / 105 (100.0%) | 78 / 105 (74.3%) |
| P8 | 102 | 0 / 102 (0.0%) | 99 / 102 (97.1%) | 61 / 102 (59.8%) |
| P? | 57 | 0 / 57 (0.0%) | 51 / 57 (89.5%) | 0 / 57 (0.0%) |
| P12 | 41 | 0 / 41 (0.0%) | 40 / 41 (97.6%) | 31 / 41 (75.6%) |
| P20 | 34 | 0 / 34 (0.0%) | 17 / 34 (50.0%) | 2 / 34 (5.9%) |
| P10 | 31 | 0 / 31 (0.0%) | 30 / 31 (96.8%) | 11 / 31 (35.5%) |
| P11 | 9 | 0 / 9 (0.0%) | 9 / 9 (100.0%) | 3 / 9 (33.3%) |
| P2 | 8 | 5 / 8 (62.5%) | 7 / 8 (87.5%) | 7 / 8 (87.5%) |
| P1 | 4 | 4 / 4 (100.0%) | 4 / 4 (100.0%) | 0 / 4 (0.0%) |
| P9 | 2 | 0 / 2 (0.0%) | 2 / 2 (100.0%) | 0 / 2 (0.0%) |
