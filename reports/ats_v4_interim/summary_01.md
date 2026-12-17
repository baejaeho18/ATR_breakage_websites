# v4 interim 01 (2026-12-17T01:48Z)

## Corrections applied in this round

1. Ads / consent UI removed under blocking are not breakage: grid cells, iframes and hosts of ads/CMP are masked out of the layout, pixel and embed tests (signals.py AD_CELL/AD_HOST). Effect: sites with any breakage 429 -> 367 of 974 at the time; embeds 165 -> 57 sites.
2. Big ads push content down, so every other cell moves (lapresse.ca). When ads fill >= 10% of the unblocked viewport, layout uses containment of the non-ad elements instead of positions, page height is not used, and the pixel test is skipped (409 sites).
3. Shadow/stub visits backfilled hours after block drift (news content changes). Detection is scored only where block and shadow visits are <= 600 s apart; the first 1,412 sites will be recrawled in all 7 modes.
4. stub hung vevo.com (90 s timeout): the generic proxy for `Sentry` sent its loader into an endless wait (found by bisecting the 80 stub names). Sentry/Raven are now plain no-op objects; proxies are depth-limited to 3.
5. Ad-video requests now get an empty VAST document in shadow/stub/late (players waited on a `{}` ad response; healthline.com, jptt.tv media not restored even by shadow).
6. Remaining known false positives: single-reference shadow probe (F_func 18 of 31 shadow flags on sites labelled unbroken or other kinds), some ad-shift layout (elnuevodia.com), sites whose vanilla itself is a full-screen wall (twe.no).

# All-kind breakage signals (v4, interim)

- sites crawled in all 4 modes: 1631; both unblocked visits loaded: 1107 / 1631 (67.9%)
- with page-state captures in all modes: 1102 / 1107 (99.5%); with screenshots: 1100 / 1107 (99.4%) (pixel test skipped where ads fill >= 10% of the unblocked viewport: 409)
- **any breakage (excluding error-only)**: 398 / 1107 (36.0%); with a visible (non-interaction, non-timing) symptom: 263 / 1107 (23.8%)

| signal | meaning | sites | restored by `fixed` | first seen at load / settle / scrolled / interaction |
|---|---|---|---|---|
| N_nav | page does not load / error page / different final page | 5 / 1107 (0.5%) | 5 / 5 (100.0%) | 5 / 0 / 0 / 0 |
| V_blank | page (mostly) blank or covered by one element | 26 / 1107 (2.3%) | 13 / 26 (50.0%) | 16 / 7 / 3 / 0 |
| G_gate | page hidden, scroll locked or covered by a new overlay | 30 / 1107 (2.7%) | 15 / 30 (50.0%) | 23 / 7 / 0 / 0 |
| V_layout | layout differs (element grid / page height) | 97 / 1107 (8.8%) | 33 / 97 (34.0%) | 54 / 34 / 9 / 0 |
| V_pixels | screenshot differs beyond the unblocked-vs-unblocked noise | 61 / 1107 (5.5%) | 14 / 61 (23.0%) | 0 / 61 / 0 / 0 |
| C_content | text content or headings missing | 55 / 1107 (5.0%) | 23 / 55 (41.8%) | 28 / 16 / 11 / 0 |
| M_images | images broken or not loaded | 48 / 1107 (4.3%) | 15 / 48 (31.2%) | 24 / 20 / 4 / 0 |
| M_embeds | non-ATS embedded frame missing (video, map, widget) | 61 / 1107 (5.5%) | 42 / 61 (68.9%) | 21 / 10 / 30 / 0 |
| M_media | audio/video player missing or not playable | 56 / 1107 (5.1%) | 14 / 56 (25.0%) | 16 / 28 / 12 / 0 |
| V_fonts | web fonts / icon fonts fail | 12 / 1107 (1.1%) | 9 / 12 (75.0%) | 8 / 3 / 1 / 0 |
| L_placeholder | loading spinners/skeletons stay | 12 / 1107 (1.1%) | 6 / 12 (50.0%) | 5 / 4 / 3 / 0 |
| P_perf | first paint / largest paint much later, or big layout shift | 63 / 1107 (5.7%) | 51 / 63 (81.0%) | 45 / 7 / 11 / 0 |
| F_func | interaction or link breaks (extract_cases.py) | 179 / 1107 (16.2%) | 45 / 179 (25.1%) | 0 / 0 / 0 / 179 |
| E_error | new non-ATS JS error only (no other symptom) | 97 / 1107 (8.8%) | 0 / 97 (0.0%) | 97 / 0 / 0 / 0 |

| transient only at load (gone by settle; not counted above) | sites |
|---|---|
| M_images | 80 / 1107 (7.2%) |
| V_layout | 32 / 1107 (2.9%) |
| C_content | 25 / 1107 (2.3%) |
| V_blank | 10 / 1107 (0.9%) |
| L_placeholder | 10 / 1107 (0.9%) |
| G_gate | 10 / 1107 (0.9%) |
| M_embeds | 8 / 1107 (0.7%) |
| V_fonts | 5 / 1107 (0.5%) |
| M_media | 5 / 1107 (0.5%) |

| number of breakage kinds per broken site | sites |
|---|---|
| 1 | 236 / 398 (59.3%) |
| 2 | 80 / 398 (20.1%) |
| 3 | 44 / 398 (11.1%) |
| 4 | 19 / 398 (4.8%) |
| 5 | 13 / 398 (3.3%) |
| 6 | 6 / 398 (1.5%) |

# Real-time detection (shadow / block-only) and current-visit restoration

- sites with labels and all six modes: 132; labelled broken (any kind except error-only): 42 / 132 (31.8%)
- shadow visit failed to load: 0 / 132 (0.0%)
- skipped: block and shadow visits more than 600 s apart (backfilled; page content drifts): 72

## Site level: does the detector flag the site (any kind)?

| detector | sites flagged | precision | recall |
|---|---|---|---|
| A. shadow diff (any signal) | 62 / 132 (47.0%) | 35 / 62 (56.5%) | 35 / 42 (83.3%) |
| A. shadow diff, excluding V_pixels / P_perf | 55 / 132 (41.7%) | 33 / 55 (60.0%) | 33 / 42 (78.6%) |
| B. block-only (any rule) | 99 / 132 (75.0%) | 36 / 99 (36.4%) | 36 / 42 (85.7%) |
| A and B | 52 / 132 (39.4%) | 32 / 52 (61.5%) | 32 / 42 (76.2%) |
| A or B | 109 / 132 (82.6%) | 39 / 109 (35.8%) | 39 / 42 (92.9%) |

## Per kind: shadow diff signal vs the same label

| kind | label sites | shadow flagged | precision | recall |
|---|---|---|---|---|
| N_nav | 0 | 0 | - | - |
| V_blank | 2 | 2 | 2 / 2 (100.0%) | 2 / 2 (100.0%) |
| G_gate | 3 | 3 | 3 / 3 (100.0%) | 3 / 3 (100.0%) |
| V_layout | 10 | 11 | 7 / 11 (63.6%) | 7 / 10 (70.0%) |
| V_pixels | 11 | 9 | 7 / 9 (77.8%) | 7 / 11 (63.6%) |
| C_content | 2 | 7 | 1 / 7 (14.3%) | 1 / 2 (50.0%) |
| M_images | 6 | 8 | 4 / 8 (50.0%) | 4 / 6 (66.7%) |
| M_embeds | 4 | 3 | 0 / 3 (0.0%) | 0 / 4 (0.0%) |
| M_media | 7 | 5 | 4 / 5 (80.0%) | 4 / 7 (57.1%) |
| V_fonts | 2 | 1 | 1 / 1 (100.0%) | 1 / 2 (50.0%) |
| L_placeholder | 4 | 4 | 4 / 4 (100.0%) | 4 / 4 (100.0%) |
| P_perf | 6 | 11 | 4 / 11 (36.4%) | 4 / 6 (66.7%) |
| F_func | 17 | 31 | 13 / 31 (41.9%) | 13 / 17 (76.5%) |

## Block-only rules vs "site broken (any kind)"

| rule | sites flagged | precision | recall |
|---|---|---|---|
| B_nav | 0 / 132 (0.0%) | - | 0 / 42 (0.0%) |
| B_err_ats | 0 / 132 (0.0%) | - | 0 / 42 (0.0%) |
| B_err_type | 34 / 132 (25.8%) | 12 / 34 (35.3%) | 12 / 42 (28.6%) |
| B_onload_blocked | 49 / 132 (37.1%) | 21 / 49 (42.9%) | 21 / 42 (50.0%) |
| B_hidden | 0 / 132 (0.0%) | - | 0 / 42 (0.0%) |
| B_gate | 30 / 132 (22.7%) | 17 / 30 (56.7%) | 17 / 42 (40.5%) |
| B_blank | 17 / 132 (12.9%) | 8 / 17 (47.1%) | 8 / 42 (19.0%) |
| B_spinner | 19 / 132 (14.4%) | 10 / 19 (52.6%) | 10 / 42 (23.8%) |
| B_img | 4 / 132 (3.0%) | 3 / 4 (75.0%) | 3 / 42 (7.1%) |
| B_deadclick | 23 / 132 (17.4%) | 10 / 23 (43.5%) | 10 / 42 (23.8%) |
| B_deadlink | 22 / 132 (16.7%) | 7 / 22 (31.8%) | 7 / 42 (16.7%) |

## When the shadow diff first flags a broken site

| moment | sites |
|---|---|
| load | 18 / 35 (51.4%) |
| settle | 7 / 35 (20.0%) |
| scrolled | 3 / 35 (8.6%) |
| interaction | 7 / 35 (20.0%) |

## Current-visit restoration of labelled breakage

A signal counts as restored when the page under that mode passes the same test against the two vanilla visits.

| kind | label sites | fixed (lists) | stub (templates, 0 ms, no network) | late (re-run blocked scripts in place at load+1 s, egress faked) | shadow swap (ATS code from the start, egress faked) |
|---|---|---|---|---|---|
| N_nav | 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| V_blank | 2 | 1 / 1 (100.0%) | 1 / 1 (100.0%) | 0 / 1 (0.0%) | 1 / 1 (100.0%) |
| G_gate | 3 | 3 / 3 (100.0%) | 2 / 3 (66.7%) | 0 / 3 (0.0%) | 3 / 3 (100.0%) |
| V_layout | 10 | 2 / 9 (22.2%) | 4 / 9 (44.4%) | 2 / 9 (22.2%) | 6 / 9 (66.7%) |
| V_pixels | 11 | 3 / 11 (27.3%) | 2 / 11 (18.2%) | 2 / 11 (18.2%) | 5 / 11 (45.5%) |
| C_content | 2 | 0 / 2 (0.0%) | 0 / 2 (0.0%) | 0 / 2 (0.0%) | 0 / 2 (0.0%) |
| M_images | 6 | 1 / 6 (16.7%) | 0 / 6 (0.0%) | 4 / 6 (66.7%) | 3 / 6 (50.0%) |
| M_embeds | 4 | 2 / 4 (50.0%) | 2 / 4 (50.0%) | 2 / 4 (50.0%) | 2 / 4 (50.0%) |
| M_media | 7 | 2 / 7 (28.6%) | 2 / 7 (28.6%) | 2 / 7 (28.6%) | 3 / 7 (42.9%) |
| V_fonts | 2 | 2 / 2 (100.0%) | 2 / 2 (100.0%) | 2 / 2 (100.0%) | 1 / 2 (50.0%) |
| L_placeholder | 4 | 2 / 4 (50.0%) | 3 / 4 (75.0%) | 2 / 4 (50.0%) | 4 / 4 (100.0%) |
| P_perf | 6 | 5 / 5 (100.0%) | 4 / 5 (80.0%) | 4 / 5 (80.0%) | 5 / 5 (100.0%) |
| F_func | 17 | 4 / 17 (23.5%) | 2 / 17 (11.8%) | 10 / 17 (58.8%) | 11 / 17 (64.7%) |

| site fully restored (all its kinds) | sites |
|---|---|
| fixed (lists) | 11 / 42 (26.2%) |
| stub (templates, 0 ms, no network) | 8 / 42 (19.0%) |
| late (re-run blocked scripts in place at load+1 s, egress faked) | 17 / 42 (40.5%) |
| shadow swap (ATS code from the start, egress faked) | 19 / 42 (45.2%) |
| stub, then late if still broken (no swap) | 18 / 42 (42.9%) |
| stub, late, or shadow swap | 23 / 42 (54.8%) |
| stub fails to load on a site that is fine under block (new breakage) | 2 / 90 (2.2%) |
| late fails to load on a site that is fine under block (new breakage) | 0 / 90 (0.0%) |
| shadow fails to load on a site that is fine under block (new breakage) | 0 / 90 (0.0%) |

- shadow: ATS requests fetched (code: script/stylesheet/frame, sent without Referer/Cookie): 3990 / 11098 (36.0%); answered locally (never sent): 7108 / 11098 (64.0%)
- time between block and shadow visit of a site: median 45 s (sites crawled before shadow existed were backfilled later; their page content may have changed)
