# Real-time facade (no earlier visit): case-level results (runs_v3/rtfs)

Sites: broken sample 150, control 50; all four visits loaded: broken 128, control 0.

Cases (vanilla 1 and 2 agree, fresh block differs): 149 on 87 sites.

| signal | cases | restored by rtf | passes on the earlier block visit (noise) |
|---|---|---|---|
| V_blank | 17 | 1 / 17 (5.9%) | 1 / 17 (5.9%) |
| V_layout | 47 | 7 / 47 (14.9%) | 13 / 47 (27.7%) |
| C_content | 14 | 2 / 14 (14.3%) | 1 / 14 (7.1%) |
| M_images | 26 | 5 / 26 (19.2%) | 0 / 26 (0.0%) |
| M_media | 15 | 0 / 15 (0.0%) | 0 / 15 (0.0%) |
| V_fonts | 3 | 0 / 3 (0.0%) | 0 / 3 (0.0%) |
| V_pixels | 27 | 3 / 27 (11.1%) | 0 / 27 (0.0%) |
| **all** | 149 | 18 / 149 (12.1%) | 15 / 149 (10.1%) |

| group (catalog) | cases | restored by rtf |
|---|---|---|
| A1 | 78 | 8 / 78 (10.3%) |
| A2 | 44 | 5 / 44 (11.4%) |
| B | 1 | 0 / 1 (0.0%) |
| new | 26 | 5 / 26 (19.2%) |

broken: rtf found a hole 120 / 128 (93.8%); acted (box or lazy content) 61 / 128 (47.7%)
control: rtf found a hole 0 / 0; acted (box or lazy content) 0 / 0

Cases on sites where rtf acted: 12 / 71 (16.9%) restored; where it did nothing: 6 / 78 (7.7%) restored (noise floor).

New breakage (fires on rtf, not on block), broken: 18 / 128 (14.1%) sites; on sites where rtf acted 13 / 61 (21.3%); by signal C_content 5, M_images 2, V_layout 8, V_pixels 6
New breakage (fires on rtf, not on block), control: 0 / 0 sites; on sites where rtf acted 0 / 0; by signal 

Stand-ins inserted: boxes 81 (gpt_slot 46, hide_img 29, blocked_img 20, adsense_ins 12, blocked_img_css 3); lazy content revealed 839 elements.
Time to build all stand-ins in the page: median 3.9 ms (p90 28.2, max 182.0); round trip from the crawler median 25 ms; inserted at load + 1259 ms (median).
Queued ATS calls replayed against the recorder (googletag.cmd) on 31 / 128 sites.
Shadow page: loaded within the cap on 118 / 128 sites (median 7110 ms from visit start); elements missing in the user's page (top-level) median 0; image stand-ins inserted 129 on 42 sites; time from shadow ready to all images in place median 776 ms (p90 4317); images in place at user load + 4786 ms (median).

## Visual check, first screen (runs_v3/rtfs)

all broken sites with a case: 87 sites; first screen like vanilla (within noise): block 31 / 87 (35.6%), with stand-ins 31 / 87 (35.6%); closer to vanilla 13 / 87 (14.9%), farther 21 / 87 (24.1%); median distance block 29.1 -> 35.4 (vanilla vs vanilla 0.1)
sites where the stand-in acted: 43 sites; first screen like vanilla (within noise): block 14 / 43 (32.6%), with stand-ins 14 / 43 (32.6%); closer to vanilla 9 / 43 (20.9%), farther 18 / 43 (41.9%); median distance block 25.8 -> 37.9 (vanilla vs vanilla 0.5)
