# Real-time facade (no earlier visit): case-level results (runs_v2/rtfs)

Sites: broken sample 150, control 50; all four visits loaded: broken 126, control 49.

Cases (vanilla 1 and 2 agree, fresh block differs): 148 on 87 sites.

| signal | cases | restored by rtf | passes on the earlier block visit (noise) |
|---|---|---|---|
| V_blank | 17 | 1 / 17 (5.9%) | 1 / 17 (5.9%) |
| V_layout | 46 | 5 / 46 (10.9%) | 13 / 46 (28.3%) |
| C_content | 14 | 2 / 14 (14.3%) | 1 / 14 (7.1%) |
| M_images | 27 | 5 / 27 (18.5%) | 0 / 27 (0.0%) |
| M_media | 15 | 0 / 15 (0.0%) | 0 / 15 (0.0%) |
| V_fonts | 3 | 0 / 3 (0.0%) | 0 / 3 (0.0%) |
| V_pixels | 26 | 3 / 26 (11.5%) | 0 / 26 (0.0%) |
| **all** | 148 | 16 / 148 (10.8%) | 15 / 148 (10.1%) |

| group (catalog) | cases | restored by rtf |
|---|---|---|
| A1 | 76 | 6 / 76 (7.9%) |
| A2 | 43 | 5 / 43 (11.6%) |
| B | 1 | 0 / 1 (0.0%) |
| new | 28 | 5 / 28 (17.9%) |

broken: rtf found a hole 118 / 126 (93.7%); acted (box or lazy content) 80 / 126 (63.5%)
control: rtf found a hole 38 / 49 (77.6%); acted (box or lazy content) 22 / 49 (44.9%)

Cases on sites where rtf acted: 11 / 89 (12.4%) restored; where it did nothing: 5 / 59 (8.5%) restored (noise floor).

New breakage (fires on rtf, not on block), broken: 25 / 126 (19.8%) sites; on sites where rtf acted 23 / 80 (28.8%); by signal C_content 5, M_images 2, V_blank 2, V_layout 14, V_pixels 12
New breakage (fires on rtf, not on block), control: 7 / 49 (14.3%) sites; on sites where rtf acted 5 / 22 (22.7%); by signal C_content 1, V_blank 1, V_layout 6, V_pixels 1

Stand-ins inserted: boxes 90 (gpt_slot 55, hide_img 32, blocked_img 19, adsense_ins 12, blocked_img_css 4); lazy content revealed 1269 elements.
Time to build all stand-ins in the page: median 3.1 ms (p90 38.3, max 166.8); round trip from the crawler median 32 ms; inserted at load + 1261 ms (median).
Queued ATS calls replayed against the recorder (googletag.cmd) on 37 / 175 sites.
Shadow page: loaded within the cap on 151 / 175 sites (median 5316 ms from visit start); elements missing in the user's page (top-level) median 1; image stand-ins inserted 332 on 92 sites; time from shadow ready to all images in place median 1069 ms (p90 8450); images in place at user load + 4640 ms (median).

## Visual check, first screen (runs_v2/rtfs)

all broken sites with a case: 85 sites; first screen like vanilla (within noise): block 30 / 85 (35.3%), with stand-ins 26 / 85 (30.6%); closer to vanilla 10 / 85 (11.8%), farther 26 / 85 (30.6%); median distance block 35.4 -> 37.9 (vanilla vs vanilla 0.1)
sites where the stand-in acted: 54 sites; first screen like vanilla (within noise): block 21 / 54 (38.9%), with stand-ins 16 / 54 (29.6%); closer to vanilla 8 / 54 (14.8%), farther 26 / 54 (48.1%); median distance block 22.7 -> 34.5 (vanilla vs vanilla 0.4)
