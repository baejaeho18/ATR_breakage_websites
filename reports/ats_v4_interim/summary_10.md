# v4 interim report 10 (2026-12-19 22:10 UTC)

Crawl: main crawl done (all 9,366 sites, 7 modes). The 1,412 sites first visited before shadow/stub existed were revisited in all seven modes together (08:30-18:38 UTC). Real-time set (all six modes, labels usable): **6,159 sites**, up from 5,186; only 6 sites still skipped for a block-shadow gap over 600 s (was 980).

Headful recrawl of the 2,021 sites whose unblocked visit failed: 611 / 2,021 (30.2%) now load (`headful_recrawl.md`). They have a cdp visit only, so they are not in the tables below.

## Results (6,159 real-time sites; 2,127 labelled broken)

| measure | report 08 (5,186) | report 10 (6,159) |
|---|---|---|
| broken (any kind except error-only) | 1794 / 5186 (34.6%) | 2127 / 6159 (34.5%) |
| neutralize by default (shadow), fully restored | 1183 / 1794 (65.9%) | 1394 / 2127 (65.5%) |
| stub, late or shadow swap | 1278 / 1794 (71.2%) | 1504 / 2127 (70.7%) |
| new load failure on sites fine under block (shadow) | 13 (0.4%) | 13 / 4032 (0.3%) |
| still broken on the neutralized page | 592 / 5154 (11.5%) | 711 / 6124 (11.6%) |
| monitors on the neutralized page: precision | 484 / 3615 (13.4%) | 585 / 4320 (13.5%) |
| monitors on the neutralized page: recall | 484 / 592 (81.8%) | 585 / 711 (82.3%) |
| detector A or B: recall | 1724 / 1794 (96.1%) | 2048 / 2127 (96.3%) |
| ATS cases (LLM inputs generated) | 4,385 | 4,464 |
| LLM inputs with consumer code snippet | 2,265 / 4,385 (51.7%) | 2,343 / 4,464 (52.5%) |
| shadow F_func false-positive sites | 173 | 212 |

All rates moved by at most 0.5 point with 973 more sites (the recrawled 1,412 sites behave like the rest).
ATS-case and LLM-input counts grew little: they are counted on the 4-mode set, which the recrawl did not enlarge.

## Health
- Recrawl and headful recrawl both finished without a restart (supervise_re.sh). Disk 33%.

## Open items
- Case recount (2,738 cases on 4,332 sites) not yet redone on 6,159 sites; manual check found only 15 / 46 decidable cases to be real breakage, so the recount should use the redesigned rules (next step S1).
- 611 headful-loaded sites need the other six modes before they can be used.
- Monitor precision 13.5%: count only ATS-linked signals.
- Shadow F_func false positives 212: split tracker handlers / ad UI out of F_func.

---
# All-kind breakage signals (v4, interim)

- sites crawled in all 4 modes: 9366; both unblocked visits loaded: 6165 / 9366 (65.8%)
- with page-state captures in all modes: 6131 / 6165 (99.4%); with screenshots: 6115 / 6165 (99.2%) (pixel test skipped where ads fill >= 10% of the unblocked viewport: 2262)
- **any breakage (excluding error-only)**: 2130 / 6165 (34.5%); with a visible (non-interaction, non-timing) symptom: 1500 / 6165 (24.3%)

| signal | meaning | sites | restored by `fixed` | first seen at load / settle / scrolled / interaction |
|---|---|---|---|---|
| N_nav | page does not load / error page / different final page | 33 / 6165 (0.5%) | 20 / 33 (60.6%) | 33 / 0 / 0 / 0 |
| V_blank | page (mostly) blank or covered by one element | 160 / 6165 (2.6%) | 80 / 160 (50.0%) | 94 / 53 / 13 / 0 |
| G_gate | page hidden, scroll locked or covered by a new overlay | 229 / 6165 (3.7%) | 101 / 229 (44.1%) | 117 / 98 / 14 / 0 |
| V_layout | layout differs (element grid / page height) | 643 / 6165 (10.4%) | 258 / 643 (40.1%) | 324 / 236 / 83 / 0 |
| V_pixels | screenshot differs beyond the unblocked-vs-unblocked noise | 384 / 6165 (6.2%) | 125 / 384 (32.6%) | 0 / 384 / 0 / 0 |
| C_content | text content or headings missing | 268 / 6165 (4.3%) | 105 / 268 (39.2%) | 146 / 71 / 51 / 0 |
| M_images | images broken or not loaded | 321 / 6165 (5.2%) | 117 / 321 (36.4%) | 184 / 81 / 56 / 0 |
| M_embeds | non-ATS embedded frame missing (video, map, widget) | 279 / 6165 (4.5%) | 147 / 279 (52.7%) | 99 / 66 / 114 / 0 |
| M_media | audio/video player missing or not playable | 317 / 6165 (5.1%) | 122 / 317 (38.5%) | 75 / 139 / 103 / 0 |
| V_fonts | web fonts / icon fonts fail | 55 / 6165 (0.9%) | 28 / 55 (50.9%) | 39 / 12 / 4 / 0 |
| L_placeholder | loading spinners/skeletons stay | 65 / 6165 (1.1%) | 40 / 65 (61.5%) | 20 / 22 / 23 / 0 |
| P_perf | first paint / largest paint much later, or big layout shift | 362 / 6165 (5.9%) | 293 / 362 (80.9%) | 237 / 61 / 64 / 0 |
| F_func | interaction or link breaks (extract_cases.py) | 827 / 6165 (13.4%) | 169 / 827 (20.4%) | 0 / 0 / 0 / 827 |
| E_error | new non-ATS JS error only (no other symptom) | 521 / 6165 (8.5%) | 0 / 521 (0.0%) | 521 / 0 / 0 / 0 |

| transient only at load (gone by settle; not counted above) | sites |
|---|---|
| M_images | 424 / 6165 (6.9%) |
| V_layout | 220 / 6165 (3.6%) |
| C_content | 168 / 6165 (2.7%) |
| L_placeholder | 86 / 6165 (1.4%) |
| V_blank | 66 / 6165 (1.1%) |
| G_gate | 58 / 6165 (0.9%) |
| M_media | 39 / 6165 (0.6%) |
| M_embeds | 37 / 6165 (0.6%) |
| V_fonts | 23 / 6165 (0.4%) |

| number of breakage kinds per broken site | sites |
|---|---|
| 1 | 1183 / 2130 (55.5%) |
| 2 | 458 / 2130 (21.5%) |
| 3 | 235 / 2130 (11.0%) |
| 4 | 169 / 2130 (7.9%) |
| 5 | 54 / 2130 (2.5%) |
| 6 | 25 / 2130 (1.2%) |
| 7 | 5 / 2130 (0.2%) |
| 8 | 1 / 2130 (0.0%) |

# Real-time detection (shadow / block-only) and current-visit restoration

- sites with labels and all six modes: 6159; labelled broken (any kind except error-only): 2127 / 6159 (34.5%)
- shadow visit failed to load: 35 / 6159 (0.6%)
- skipped: block and shadow visits more than 600 s apart (backfilled; page content drifts): 6

## Site level: does the detector flag the site (any kind)?

| detector | sites flagged | precision | recall |
|---|---|---|---|
| A. shadow diff (any signal) | 2321 / 6159 (37.7%) | 1712 / 2321 (73.8%) | 1712 / 2127 (80.5%) |
| A. shadow diff, excluding V_pixels / P_perf | 1942 / 6159 (31.5%) | 1521 / 1942 (78.3%) | 1521 / 2127 (71.5%) |
| B. block-only (any rule) | 4585 / 6159 (74.4%) | 1756 / 4585 (38.3%) | 1756 / 2127 (82.6%) |
| A and B | 1892 / 6159 (30.7%) | 1420 / 1892 (75.1%) | 1420 / 2127 (66.8%) |
| A or B | 5014 / 6159 (81.4%) | 2048 / 5014 (40.8%) | 2048 / 2127 (96.3%) |

## Per kind: shadow diff signal vs the same label

| kind | label sites | shadow flagged | precision | recall |
|---|---|---|---|---|
| N_nav | 33 | 24 | 20 / 24 (83.3%) | 20 / 33 (60.6%) |
| V_blank | 160 | 151 | 134 / 151 (88.7%) | 134 / 160 (83.8%) |
| G_gate | 229 | 227 | 208 / 227 (91.6%) | 208 / 229 (90.8%) |
| V_layout | 641 | 686 | 452 / 686 (65.9%) | 452 / 641 (70.5%) |
| V_pixels | 384 | 535 | 253 / 535 (47.3%) | 253 / 384 (65.9%) |
| C_content | 268 | 322 | 140 / 322 (43.5%) | 140 / 268 (52.2%) |
| M_images | 319 | 386 | 258 / 386 (66.8%) | 258 / 319 (80.9%) |
| M_embeds | 279 | 149 | 99 / 149 (66.4%) | 99 / 279 (35.5%) |
| M_media | 317 | 174 | 139 / 174 (79.9%) | 139 / 317 (43.8%) |
| V_fonts | 55 | 64 | 42 / 64 (65.6%) | 42 / 55 (76.4%) |
| L_placeholder | 65 | 73 | 37 / 73 (50.7%) | 37 / 65 (56.9%) |
| P_perf | 360 | 494 | 269 / 494 (54.5%) | 269 / 360 (74.7%) |
| F_func | 826 | 835 | 623 / 835 (74.6%) | 623 / 826 (75.4%) |

## Block-only rules vs "site broken (any kind)"

| rule | sites flagged | precision | recall |
|---|---|---|---|
| B_nav | 27 / 6159 (0.4%) | 27 / 27 (100.0%) | 27 / 2127 (1.3%) |
| B_err_ats | 35 / 6159 (0.6%) | 15 / 35 (42.9%) | 15 / 2127 (0.7%) |
| B_err_type | 1728 / 6159 (28.1%) | 666 / 1728 (38.5%) | 666 / 2127 (31.3%) |
| B_onload_blocked | 1982 / 6159 (32.2%) | 959 / 1982 (48.4%) | 959 / 2127 (45.1%) |
| B_hidden | 3 / 6159 (0.0%) | 3 / 3 (100.0%) | 3 / 2127 (0.1%) |
| B_gate | 1379 / 6159 (22.4%) | 617 / 1379 (44.7%) | 617 / 2127 (29.0%) |
| B_blank | 982 / 6159 (15.9%) | 373 / 982 (38.0%) | 373 / 2127 (17.5%) |
| B_spinner | 747 / 6159 (12.1%) | 318 / 747 (42.6%) | 318 / 2127 (15.0%) |
| B_img | 127 / 6159 (2.1%) | 68 / 127 (53.5%) | 68 / 2127 (3.2%) |
| B_deadclick | 1288 / 6159 (20.9%) | 418 / 1288 (32.5%) | 418 / 2127 (19.7%) |
| B_deadlink | 292 / 6159 (4.7%) | 146 / 292 (50.0%) | 146 / 2127 (6.9%) |

## When the shadow diff first flags a broken site

| moment | sites |
|---|---|
| load | 869 / 1712 (50.8%) |
| settle | 375 / 1712 (21.9%) |
| scrolled | 128 / 1712 (7.5%) |
| interaction | 340 / 1712 (19.9%) |

## Current-visit restoration of labelled breakage

A signal counts as restored when the page under that mode passes the same test against the two vanilla visits.

| kind | label sites | fixed (lists) | stub (templates, 0 ms, no network) | late (re-run blocked scripts in place at load+1 s, egress faked) | shadow swap (ATS code from the start, egress faked) |
|---|---|---|---|---|---|
| N_nav | 33 | 19 / 33 (57.6%) | 21 / 33 (63.6%) | 18 / 33 (54.5%) | 20 / 33 (60.6%) |
| V_blank | 160 | 78 / 157 (49.7%) | 118 / 157 (75.2%) | 26 / 157 (16.6%) | 131 / 157 (83.4%) |
| G_gate | 229 | 100 / 228 (43.9%) | 196 / 228 (86.0%) | 49 / 228 (21.5%) | 205 / 228 (89.9%) |
| V_layout | 641 | 254 / 637 (39.9%) | 307 / 637 (48.2%) | 239 / 637 (37.5%) | 480 / 636 (75.5%) |
| V_pixels | 384 | 125 / 384 (32.6%) | 145 / 384 (37.8%) | 86 / 383 (22.5%) | 235 / 379 (62.0%) |
| C_content | 268 | 104 / 268 (38.8%) | 82 / 268 (30.6%) | 118 / 267 (44.2%) | 158 / 268 (59.0%) |
| M_images | 319 | 113 / 315 (35.9%) | 158 / 316 (50.0%) | 145 / 316 (45.9%) | 267 / 316 (84.5%) |
| M_embeds | 279 | 147 / 279 (52.7%) | 135 / 279 (48.4%) | 150 / 279 (53.8%) | 201 / 279 (72.0%) |
| M_media | 317 | 122 / 317 (38.5%) | 114 / 317 (36.0%) | 112 / 317 (35.3%) | 161 / 317 (50.8%) |
| V_fonts | 55 | 28 / 55 (50.9%) | 24 / 55 (43.6%) | 30 / 55 (54.5%) | 40 / 55 (72.7%) |
| L_placeholder | 65 | 40 / 64 (62.5%) | 39 / 65 (60.0%) | 41 / 65 (63.1%) | 48 / 65 (73.8%) |
| P_perf | 360 | 288 / 354 (81.4%) | 276 / 354 (78.0%) | 270 / 355 (76.1%) | 298 / 355 (83.9%) |
| F_func | 826 | 169 / 826 (20.5%) | 102 / 826 (12.3%) | 507 / 826 (61.4%) | 583 / 826 (70.6%) |

| site fully restored (all its kinds) | sites |
|---|---|
| fixed (lists) | 683 / 2127 (32.1%) |
| stub (templates, 0 ms, no network) | 656 / 2127 (30.8%) |
| late (re-run blocked scripts in place at load+1 s, egress faked) | 979 / 2127 (46.0%) |
| shadow swap (ATS code from the start, egress faked) | 1394 / 2127 (65.5%) |
| stub, then late if still broken (no swap) | 1209 / 2127 (56.8%) |
| stub, late, or shadow swap | 1504 / 2127 (70.7%) |
| stub fails to load on a site that is fine under block (new breakage) | 11 / 4032 (0.3%) |
| late fails to load on a site that is fine under block (new breakage) | 17 / 4032 (0.4%) |
| shadow fails to load on a site that is fine under block (new breakage) | 13 / 4032 (0.3%) |

## First-visit mode: user sees the neutralized page; in-page monitors look for what is still broken

- sites: 6124; still broken on the neutralized page (any labelled kind not restored by shadow): 711 / 6124 (11.6%)

| monitor on the neutralized page | sites flagged | precision | recall |
|---|---|---|---|
| any monitor | 4320 / 6124 (70.5%) | 585 / 4320 (13.5%) | 585 / 711 (82.3%) |
| B_blank | 913 / 6124 (14.9%) | 91 / 913 (10.0%) | 91 / 711 (12.8%) |
| B_deadclick | 1230 / 6124 (20.1%) | 128 / 1230 (10.4%) | 128 / 711 (18.0%) |
| B_deadlink | 271 / 6124 (4.4%) | 38 / 271 (14.0%) | 38 / 711 (5.3%) |
| B_err_ats | 120 / 6124 (2.0%) | 58 / 120 (48.3%) | 58 / 711 (8.2%) |
| B_err_type | 2216 / 6124 (36.2%) | 373 / 2216 (16.8%) | 373 / 711 (52.5%) |
| B_gate | 1324 / 6124 (21.6%) | 183 / 1324 (13.8%) | 183 / 711 (25.7%) |
| B_img | 110 / 6124 (1.8%) | 23 / 110 (20.9%) | 23 / 711 (3.2%) |
| B_onload_blocked | 728 / 6124 (11.9%) | 135 / 728 (18.5%) | 135 / 711 (19.0%) |
| B_spinner | 758 / 6124 (12.4%) | 102 / 758 (13.5%) | 102 / 711 (14.3%) |
| any monitor except errors / onload | 3328 / 6124 (54.3%) | 427 / 3328 (12.8%) | 427 / 711 (60.1%) |

- shadow: ATS requests fetched (code: script/stylesheet/frame, sent without Referer/Cookie): 158635 / 421904 (37.6%); answered locally (never sent): 263269 / 421904 (62.4%)
- time between block and shadow visit of a site: median 47 s (sites crawled before shadow existed were backfilled later; their page content may have changed)

# LLM patch inputs: one per ATS breakage case (see llm_inputs/summary.md)

- cases: 4,464 (from catalog rows; skipped for missing block record: 0)
- `input` holds only what the browser knows during the visit. `_eval` (vanilla label) is for scoring only.

| field filled | cases |
|---|---|
| blocked code request (script/frame/stylesheet) | 4,344 / 4,464 (97.3%) |
| suspect named (culprit evidence) | 1,011 / 4,464 (22.6%) |
| loader chain of a blocked code request | 4,344 / 4,464 (97.3%) |
| consumer (page code that waited / read / threw) | 3,836 / 4,464 (85.9%) |
| consumer code snippet obtained | 2,343 / 4,464 (52.5%) |
| site has the real-time runs (shadow/stub/late) | 4,457 / 4,464 (99.8%) |
| of those: site flagged by a runtime detector | 4,206 / 4,457 (94.4%) |
| of those: this signal flagged by the shadow diff | 2,674 / 4,457 (60.0%) |
| of those: in-visit tactic outcomes recorded | 4,457 / 4,457 (100.0%) |

| pattern | cases | suspect | chain | consumer code |
|---|---|---|---|---|
| P3 | 1,185 | 0 / 1,185 (0.0%) | 1,157 / 1,185 (97.6%) | 600 / 1,185 (50.6%) |
| P17 | 868 | 0 / 868 (0.0%) | 845 / 868 (97.4%) | 478 / 868 (55.1%) |
| P16 | 521 | 0 / 521 (0.0%) | 509 / 521 (97.7%) | 252 / 521 (48.4%) |
| P18 | 362 | 0 / 362 (0.0%) | 338 / 362 (93.4%) | 150 / 362 (41.4%) |
| P6 | 361 | 361 / 361 (100.0%) | 361 / 361 (100.0%) | 196 / 361 (54.3%) |
| P4 | 239 | 226 / 239 (94.6%) | 239 / 239 (100.0%) | 147 / 239 (61.5%) |
| P19 | 224 | 0 / 224 (0.0%) | 222 / 224 (99.1%) | 133 / 224 (59.4%) |
| P5 | 174 | 170 / 174 (97.7%) | 174 / 174 (100.0%) | 130 / 174 (74.7%) |
| P7 | 146 | 146 / 146 (100.0%) | 145 / 146 (99.3%) | 74 / 146 (50.7%) |
| P8 | 102 | 0 / 102 (0.0%) | 96 / 102 (94.1%) | 60 / 102 (58.8%) |
| P13 | 100 | 100 / 100 (100.0%) | 100 / 100 (100.0%) | 74 / 100 (74.0%) |
| P? | 58 | 0 / 58 (0.0%) | 52 / 58 (89.7%) | 0 / 58 (0.0%) |
| P12 | 39 | 0 / 39 (0.0%) | 38 / 39 (97.4%) | 29 / 39 (74.4%) |
| P20 | 33 | 0 / 33 (0.0%) | 17 / 33 (51.5%) | 2 / 33 (6.1%) |
| P10 | 31 | 0 / 31 (0.0%) | 31 / 31 (100.0%) | 10 / 31 (32.3%) |
| P11 | 8 | 0 / 8 (0.0%) | 8 / 8 (100.0%) | 2 / 8 (25.0%) |
| P2 | 7 | 4 / 7 (57.1%) | 6 / 7 (85.7%) | 6 / 7 (85.7%) |
| P1 | 4 | 4 / 4 (100.0%) | 4 / 4 (100.0%) | 0 / 4 (0.0%) |
| P9 | 2 | 0 / 2 (0.0%) | 2 / 2 (100.0%) | 0 / 2 (0.0%) |
