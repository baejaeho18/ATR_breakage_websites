# v4 interim report 03 (2026-12-17 14:20 UTC)

Crawl: 4,015 sites in all 4 base modes. 1,685 real-time sites have all six modes run back to back, up from 911.
- Crawl progress: late mode 2,588 / 9,366 sites (27.6%) at 14:05 UTC.
- The crawl runs at about 18.8 s per site.
- Disk: 23% used. No incidents since report 02.

## Changes since report 02
- New: ATS case catalog (`docs/ats_case_catalog.md`, `reports/ats_v4_interim/catalog_03.md`, commit 51bc015).
  - 1,810 cases on 1,110 sites, classified into patterns P1–P20.
  - Each pattern has a code example, its source, a response window and a patch method.
- No detector or label rule changed. The numbers below are the same pipeline on more sites.
  - They agree with report 02 to within 1–2 points.

## Results at a glance (1,685 sites; 599 labelled broken)

| measure | report 02 (911 sites) | report 03 (1,685 sites) |
|---|---|---|
| broken (any kind except error-only) | 332 / 911 (36.4%) | 599 / 1685 (35.5%) |
| shadow-diff precision | 260 / 350 (74.3%) | 466 / 632 (73.7%) |
| shadow-diff recall | 260 / 332 (78.3%) | 466 / 599 (77.8%) |
| A or B recall | 319 / 332 (96.1%) | 571 / 599 (95.3%) |
| fully restored by shadow swap | 204 / 332 (61.4%) | 365 / 599 (60.9%) |
| fully restored by stub → late → shadow swap | 225 / 332 (67.8%) | 402 / 599 (67.1%) |
| new load failure under shadow | 0 / 579 (0.0%) | 0 / 1086 (0.0%) |

## Open items (not applied in this report)
1. **Ad skins / takeovers in labels** (fox56.com).
   - The crawl state does not record the body or html background-image, so the ad mask cannot see a skin.
   - Fixing this needs a crawler field. Adding one now would leave about 4,000 already-crawled sites without it.
   - Plan: add the field in the recrawl pass.
2. **Shadow F_func false positives remain vanilla instability.** False-positive sites: 60.
   - E2 or L1 only (an element or link that also fails in a vanilla visit): 37 / 60 (61.7%).
   - With E1 combined as well: 45 / 60 (75.0%).
   - Candidate fix: a double probe in shadow (not applied).
3. **C_content precision is still low.** 32 / 86 (37.2%).
   - C_content, V_pixels and P_perf would count only together with another signal. This operating point is still a choice to be made.
4. The class-insensitive body key and the generic copies for site-specific ATS URLs are unchanged.

---
# All-kind breakage signals (v4, interim)

- sites crawled in all 4 modes: 4015; both unblocked visits loaded: 2660 / 4015 (66.3%)
- with page-state captures in all modes: 2650 / 2660 (99.6%); with screenshots: 2644 / 2660 (99.4%) (pixel test skipped where ads fill >= 10% of the unblocked viewport: 949)
- **any breakage (excluding error-only)**: 955 / 2660 (35.9%); with a visible (non-interaction, non-timing) symptom: 620 / 2660 (23.3%)

| signal | meaning | sites | restored by `fixed` | first seen at load / settle / scrolled / interaction |
|---|---|---|---|---|
| N_nav | page does not load / error page / different final page | 10 / 2660 (0.4%) | 8 / 10 (80.0%) | 10 / 0 / 0 / 0 |
| V_blank | page (mostly) blank or covered by one element | 60 / 2660 (2.3%) | 29 / 60 (48.3%) | 35 / 18 / 7 / 0 |
| G_gate | page hidden, scroll locked or covered by a new overlay | 71 / 2660 (2.7%) | 34 / 71 (47.9%) | 45 / 22 / 4 / 0 |
| V_layout | layout differs (element grid / page height) | 256 / 2660 (9.6%) | 102 / 256 (39.8%) | 133 / 88 / 35 / 0 |
| V_pixels | screenshot differs beyond the unblocked-vs-unblocked noise | 163 / 2660 (6.1%) | 49 / 163 (30.1%) | 0 / 163 / 0 / 0 |
| C_content | text content or headings missing | 118 / 2660 (4.4%) | 43 / 118 (36.4%) | 63 / 34 / 21 / 0 |
| M_images | images broken or not loaded | 120 / 2660 (4.5%) | 39 / 120 (32.5%) | 66 / 37 / 17 / 0 |
| M_embeds | non-ATS embedded frame missing (video, map, widget) | 128 / 2660 (4.8%) | 70 / 128 (54.7%) | 49 / 26 / 53 / 0 |
| M_media | audio/video player missing or not playable | 132 / 2660 (5.0%) | 46 / 132 (34.8%) | 37 / 57 / 38 / 0 |
| V_fonts | web fonts / icon fonts fail | 24 / 2660 (0.9%) | 14 / 24 (58.3%) | 15 / 7 / 2 / 0 |
| L_placeholder | loading spinners/skeletons stay | 25 / 2660 (0.9%) | 16 / 25 (64.0%) | 9 / 8 / 8 / 0 |
| P_perf | first paint / largest paint much later, or big layout shift | 156 / 2660 (5.9%) | 129 / 156 (82.7%) | 108 / 17 / 31 / 0 |
| F_func | interaction or link breaks (extract_cases.py) | 429 / 2660 (16.1%) | 99 / 429 (23.1%) | 0 / 0 / 0 / 429 |
| E_error | new non-ATS JS error only (no other symptom) | 232 / 2660 (8.7%) | 0 / 232 (0.0%) | 232 / 0 / 0 / 0 |

| transient only at load (gone by settle; not counted above) | sites |
|---|---|
| M_images | 196 / 2660 (7.4%) |
| V_layout | 107 / 2660 (4.0%) |
| C_content | 73 / 2660 (2.7%) |
| L_placeholder | 34 / 2660 (1.3%) |
| G_gate | 29 / 2660 (1.1%) |
| V_blank | 29 / 2660 (1.1%) |
| M_media | 12 / 2660 (0.5%) |
| M_embeds | 11 / 2660 (0.4%) |
| V_fonts | 8 / 2660 (0.3%) |

| number of breakage kinds per broken site | sites |
|---|---|
| 1 | 557 / 955 (58.3%) |
| 2 | 199 / 955 (20.8%) |
| 3 | 105 / 955 (11.0%) |
| 4 | 59 / 955 (6.2%) |
| 5 | 24 / 955 (2.5%) |
| 6 | 11 / 955 (1.2%) |

---

# Real-time detection (shadow / block-only) and current-visit restoration

- sites with labels and all six modes: 1685; labelled broken (any kind except error-only): 599 / 1685 (35.5%)
- shadow visit failed to load: 5 / 1685 (0.3%)
- skipped: block and shadow visits more than 600 s apart (backfilled; page content drifts): 72

## Site level: does the detector flag the site (any kind)?

| detector | sites flagged | precision | recall |
|---|---|---|---|
| A. shadow diff (any signal) | 632 / 1685 (37.5%) | 466 / 632 (73.7%) | 466 / 599 (77.8%) |
| A. shadow diff, excluding V_pixels / P_perf | 533 / 1685 (31.6%) | 413 / 533 (77.5%) | 413 / 599 (68.9%) |
| B. block-only (any rule) | 1254 / 1685 (74.4%) | 494 / 1254 (39.4%) | 494 / 599 (82.5%) |
| A and B | 515 / 1685 (30.6%) | 389 / 515 (75.5%) | 389 / 599 (64.9%) |
| A or B | 1371 / 1685 (81.4%) | 571 / 1371 (41.6%) | 571 / 599 (95.3%) |

## Per kind: shadow diff signal vs the same label

| kind | label sites | shadow flagged | precision | recall |
|---|---|---|---|---|
| N_nav | 5 | 4 | 3 / 4 (75.0%) | 3 / 5 (60.0%) |
| V_blank | 36 | 32 | 29 / 32 (90.6%) | 29 / 36 (80.6%) |
| G_gate | 44 | 42 | 36 / 42 (85.7%) | 36 / 44 (81.8%) |
| V_layout | 169 | 171 | 113 / 171 (66.1%) | 113 / 169 (66.9%) |
| V_pixels | 113 | 134 | 73 / 134 (54.5%) | 73 / 113 (64.6%) |
| C_content | 65 | 86 | 32 / 86 (37.2%) | 32 / 65 (49.2%) |
| M_images | 78 | 89 | 61 / 89 (68.5%) | 61 / 78 (78.2%) |
| M_embeds | 71 | 43 | 26 / 43 (60.5%) | 26 / 71 (36.6%) |
| M_media | 83 | 48 | 37 / 48 (77.1%) | 37 / 83 (44.6%) |
| V_fonts | 14 | 18 | 10 / 18 (55.6%) | 10 / 14 (71.4%) |
| L_placeholder | 17 | 23 | 13 / 23 (56.5%) | 13 / 17 (76.5%) |
| P_perf | 99 | 147 | 80 / 147 (54.4%) | 80 / 99 (80.8%) |
| F_func | 267 | 241 | 181 / 241 (75.1%) | 181 / 267 (67.8%) |

## Block-only rules vs "site broken (any kind)"

| rule | sites flagged | precision | recall |
|---|---|---|---|
| B_nav | 3 / 1685 (0.2%) | 3 / 3 (100.0%) | 3 / 599 (0.5%) |
| B_err_ats | 9 / 1685 (0.5%) | 7 / 9 (77.8%) | 7 / 599 (1.2%) |
| B_err_type | 463 / 1685 (27.5%) | 189 / 463 (40.8%) | 189 / 599 (31.6%) |
| B_onload_blocked | 533 / 1685 (31.6%) | 258 / 533 (48.4%) | 258 / 599 (43.1%) |
| B_hidden | 2 / 1685 (0.1%) | 2 / 2 (100.0%) | 2 / 599 (0.3%) |
| B_gate | 341 / 1685 (20.2%) | 149 / 341 (43.7%) | 149 / 599 (24.9%) |
| B_blank | 259 / 1685 (15.4%) | 96 / 259 (37.1%) | 96 / 599 (16.0%) |
| B_spinner | 214 / 1685 (12.7%) | 99 / 214 (46.3%) | 99 / 599 (16.5%) |
| B_img | 35 / 1685 (2.1%) | 17 / 35 (48.6%) | 17 / 599 (2.8%) |
| B_deadclick | 357 / 1685 (21.2%) | 114 / 357 (31.9%) | 114 / 599 (19.0%) |
| B_deadlink | 236 / 1685 (14.0%) | 108 / 236 (45.8%) | 108 / 599 (18.0%) |

## When the shadow diff first flags a broken site

| moment | sites |
|---|---|
| load | 229 / 466 (49.1%) |
| settle | 89 / 466 (19.1%) |
| scrolled | 40 / 466 (8.6%) |
| interaction | 108 / 466 (23.2%) |

## Current-visit restoration of labelled breakage

A signal counts as restored when the page under that mode passes the same test against the two vanilla visits.

| kind | label sites | fixed (lists) | stub (templates, 0 ms, no network) | late (re-run blocked scripts in place at load+1 s, egress faked) | shadow swap (ATS code from the start, egress faked) |
|---|---|---|---|---|---|
| N_nav | 5 | 3 / 5 (60.0%) | 3 / 5 (60.0%) | 2 / 5 (40.0%) | 3 / 5 (60.0%) |
| V_blank | 36 | 17 / 35 (48.6%) | 25 / 35 (71.4%) | 7 / 35 (20.0%) | 28 / 35 (80.0%) |
| G_gate | 44 | 21 / 43 (48.8%) | 34 / 43 (79.1%) | 7 / 43 (16.3%) | 34 / 43 (79.1%) |
| V_layout | 169 | 70 / 167 (41.9%) | 72 / 167 (43.1%) | 74 / 167 (44.3%) | 120 / 166 (72.3%) |
| V_pixels | 113 | 38 / 113 (33.6%) | 39 / 113 (34.5%) | 33 / 113 (29.2%) | 65 / 112 (58.0%) |
| C_content | 65 | 19 / 65 (29.2%) | 18 / 65 (27.7%) | 25 / 65 (38.5%) | 34 / 65 (52.3%) |
| M_images | 78 | 25 / 78 (32.1%) | 37 / 78 (47.4%) | 35 / 78 (44.9%) | 62 / 78 (79.5%) |
| M_embeds | 71 | 30 / 71 (42.3%) | 28 / 71 (39.4%) | 34 / 71 (47.9%) | 44 / 71 (62.0%) |
| M_media | 83 | 34 / 83 (41.0%) | 31 / 83 (37.3%) | 29 / 83 (34.9%) | 39 / 83 (47.0%) |
| V_fonts | 14 | 7 / 14 (50.0%) | 6 / 14 (42.9%) | 6 / 14 (42.9%) | 8 / 14 (57.1%) |
| L_placeholder | 17 | 12 / 17 (70.6%) | 12 / 17 (70.6%) | 11 / 17 (64.7%) | 16 / 17 (94.1%) |
| P_perf | 99 | 83 / 98 (84.7%) | 77 / 97 (79.4%) | 78 / 98 (79.6%) | 88 / 98 (89.8%) |
| F_func | 267 | 58 / 267 (21.7%) | 42 / 267 (15.7%) | 154 / 267 (57.7%) | 171 / 267 (64.0%) |

| site fully restored (all its kinds) | sites |
|---|---|
| fixed (lists) | 191 / 599 (31.9%) |
| stub (templates, 0 ms, no network) | 182 / 599 (30.4%) |
| late (re-run blocked scripts in place at load+1 s, egress faked) | 279 / 599 (46.6%) |
| shadow swap (ATS code from the start, egress faked) | 365 / 599 (60.9%) |
| stub, then late if still broken (no swap) | 332 / 599 (55.4%) |
| stub, late, or shadow swap | 402 / 599 (67.1%) |
| stub fails to load on a site that is fine under block (new breakage) | 3 / 1086 (0.3%) |
| late fails to load on a site that is fine under block (new breakage) | 3 / 1086 (0.3%) |
| shadow fails to load on a site that is fine under block (new breakage) | 0 / 1086 (0.0%) |

- shadow: ATS requests fetched (code: script/stylesheet/frame, sent without Referer/Cookie): 45186 / 119609 (37.8%); answered locally (never sent): 74423 / 119609 (62.2%)
- time between block and shadow visit of a site: median 48 s (sites crawled before shadow existed were backfilled later; their page content may have changed)

## Restoration incl. combined tactic and unrestored examples

| kind | label sites | fixed | stub | late | shadow swap | stub→late→shadow |
|---|---|---|---|---|---|---|
| N_nav | 5 | 3 / 5 (60.0%) | 3 / 5 (60.0%) | 2 / 5 (40.0%) | 3 / 5 (60.0%) | 3 / 5 (60.0%) |
| V_blank | 36 | 17 / 35 (48.6%) | 25 / 35 (71.4%) | 7 / 35 (20.0%) | 28 / 35 (80.0%) | 29 / 36 (80.6%) |
| G_gate | 44 | 21 / 43 (48.8%) | 34 / 43 (79.1%) | 7 / 43 (16.3%) | 34 / 43 (79.1%) | 36 / 44 (81.8%) |
| V_layout | 169 | 70 / 167 (41.9%) | 72 / 167 (43.1%) | 74 / 167 (44.3%) | 120 / 166 (72.3%) | 127 / 169 (75.1%) |
| V_pixels | 113 | 38 / 113 (33.6%) | 39 / 113 (34.5%) | 33 / 113 (29.2%) | 65 / 112 (58.0%) | 74 / 113 (65.5%) |
| C_content | 65 | 19 / 65 (29.2%) | 18 / 65 (27.7%) | 25 / 65 (38.5%) | 34 / 65 (52.3%) | 37 / 65 (56.9%) |
| M_images | 78 | 25 / 78 (32.1%) | 37 / 78 (47.4%) | 35 / 78 (44.9%) | 62 / 78 (79.5%) | 64 / 78 (82.1%) |
| M_embeds | 71 | 30 / 71 (42.3%) | 28 / 71 (39.4%) | 34 / 71 (47.9%) | 44 / 71 (62.0%) | 46 / 71 (64.8%) |
| M_media | 83 | 34 / 83 (41.0%) | 31 / 83 (37.3%) | 29 / 83 (34.9%) | 39 / 83 (47.0%) | 39 / 83 (47.0%) |
| V_fonts | 14 | 7 / 14 (50.0%) | 6 / 14 (42.9%) | 6 / 14 (42.9%) | 8 / 14 (57.1%) | 9 / 14 (64.3%) |
| L_placeholder | 17 | 12 / 17 (70.6%) | 12 / 17 (70.6%) | 11 / 17 (64.7%) | 16 / 17 (94.1%) | 16 / 17 (94.1%) |
| P_perf | 99 | 83 / 98 (84.7%) | 77 / 97 (79.4%) | 78 / 98 (79.6%) | 88 / 98 (89.8%) | 93 / 99 (93.9%) |
| F_func | 267 | 58 / 267 (21.7%) | 42 / 267 (15.7%) | 154 / 267 (57.7%) | 171 / 267 (64.0%) | 191 / 267 (71.5%) |

Not restored by any in-visit tactic (examples):
- N_nav (2): qub.ca, ustream.to
- V_blank (7): cricket365.com, dumpert.nl, hqtv.biz, planetf1.com, redbolivision.tv.bo, tennis365.com, twe.no
- G_gate (8): cricket365.com, dumpert.nl, filmizip.com, japannews.yomiuri.co.jp, journaldunet.com, planetf1.com, redbolivision.tv.bo, tennis365.com
- V_layout (42): ad4msan.com, autoexpress.co.uk, avis.com, bostonglobe.com, boxofficeturkiye.com, bradleybraves.com, butcherbox.com, corepoweryoga.com
- V_pixels (39): ad4msan.com, bitchute.com, bostonglobe.com, butcherbox.com, corepoweryoga.com, cw18milwaukee.com, dumpert.nl, fox28savannah.com
- C_content (28): 13tv.co.il, anacondastores.com, avis.com, capitalgazette.com, centurylink.net, cnpics.org, cricket365.com, cwalbany.com
- M_images (14): canoe.com, cricket365.com, ge-map-overlays.appspot.com, kpho.com, lifehacker.com, mathplayzone.com, netronline.com, newscon.org
- M_embeds (25): aznude.com, beeline.ru, boxofficeturkiye.com, cnpics.org, corrieredellosport.it, fox28savannah.com, fox56.com, foxrochester.com
- M_media (44): 983thesnake.com, ark-unity.com, bigescapegames.com, birminghammail.co.uk, chapintv.com, coventrytelegraph.net, creaders.net, edinburghlive.co.uk
- V_fonts (5): coventrytelegraph.net, edinburghlive.co.uk, emailnator.com, guidon40hyporadius9.com, uniladtech.com
- L_placeholder (1): ottawasun.com
- P_perf (6): apoteket.se, hqtv.biz, kopetnews.id, mapquest.com, shop-apotheke.com, twe.no
- F_func (76): 2-berega.ru, abc7.com, accountkiller.com, benjaminellisbernard.fr, bigescapegames.com, cle0desktop.blogspot.com, cornwalllive.com, costco.co.uk

## Shadow F_func false positives

```
sites where shadow flags F_func: 241; label F_func: 181; false positive sites: 60

false-positive probe hits by cause (element / link):
  E1 tracker_handler: 54 / 137 (39.4%)
  E2 vanilla_dead: 53 / 137 (38.7%)
  E3 request_only: 3 / 137 (2.2%)
  E4 block_missing: 7 / 137 (5.1%)
  E5 other: 7 / 137 (5.1%)
  L1 vanilla_dead: 12 / 137 (8.8%)
  L2 slow_only: 1 / 137 (0.7%)

true-positive element hits whose shadow handler is ATS-owned (would be lost by an E1 filter): 0 / 201 (0.0%)

false-positive sites by cause set:
  E2 vanilla_dead: 29 / 60 (48.3%)
  L1 vanilla_dead: 8 / 60 (13.3%)
  E1 tracker_handler + E2 vanilla_dead: 7 / 60 (11.7%)
  E1 tracker_handler + E5 other: 5 / 60 (8.3%)
  E4 block_missing: 4 / 60 (6.7%)
  E1 tracker_handler + E3 request_only: 2 / 60 (3.3%)
  E3 request_only: 1 / 60 (1.7%)
  E4 block_missing + E5 other: 1 / 60 (1.7%)
  E1 tracker_handler + L1 vanilla_dead: 1 / 60 (1.7%)
  L2 slow_only: 1 / 60 (1.7%)
  E1 tracker_handler + E4 block_missing: 1 / 60 (1.7%)
```
