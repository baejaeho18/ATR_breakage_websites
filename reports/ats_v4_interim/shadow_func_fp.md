# Why the shadow diff flags interaction (F_func) breakage that is not there

Data: 426 real-time sites (block and shadow visits ≤600 s apart), crawl state at 04:00 UTC.
Script: `ats_trace/analyze_shadow_func_fp.py`.

## Before the fix
- **Sites flagged**: the shadow diff fired F_func on 114 sites. The label agrees on 45 / 114 (39.5%), so 69 sites are false positives.
- **What the diff tests**: a probed element "works" in shadow but not in block. Every such probe hit that matches no label case was assigned the first cause that fits.

| cause | probe hits | false-positive sites |
|---|---|---|
| E1 the handler that ran belongs to an ATS script (the tracker's own click/body listener) | 76 / 89 (85.4%) | 59 / 69 (85.5%), +1 site mixed with E2 |
| E2 the element also fails in one of the two vanilla visits (flaky, state-dependent) | 8 / 89 (9.0%) | 6 / 69 (8.7%) |
| L1 the link fails in both vanilla visits, so it says nothing | 2 / 89 (2.2%) | 1 / 69 (1.4%) |
| E4/E5 element key differs under block (fptplay, realestate.co.nz) | 3 / 89 (3.4%) | 2 / 69 (2.9%) |

**E1 scripts** (probe hits):

| script | probe hits |
|---|---|
| chartbeat | 25 |
| AdSense show_ads_impl (google-anno links) | 19 |
| taboola | 5 |
| p.ad.gt | 3 |
| ex.co | 3 |
| stats.wp.com, parsely, permutive, geniee, acsbapp | 2 each |

In shadow the ATS script runs and registers its listener, so clicking runs it. In block the listener never exists. The label already excludes elements whose handler belongs to an ATS script (`extract_cases.is_ats_who`). The shadow detector did not apply that exclusion.

## Fix
`eval_shadow.shadow_detect` now ignores a probe hit when the handler's script is blocked or has an ATS-UI URL. The real-time detector knows both from the block visit.

- **True positives lost**: 0 of the 49 labelled elements the detector found.
- **Sites lost**: 2 labelled sites, persoenlich.com and webdesignledger.com. On both, the shadow diff had fired on a tracker-owned element, not on the element the label marks broken. They were coincidental hits.

| | before | after |
|---|---|---|
| F_func flagged sites | 114 | 53 |
| F_func precision | 45 / 114 (39.5%) | 43 / 53 (81.1%) |
| F_func recall | 45 / 64 (70.3%) | 43 / 64 (67.2%) |
| site-level shadow diff, sites flagged | 193 / 426 (45.3%) | 151 / 426 (35.4%) |
| site-level shadow diff, precision | 111 / 193 (57.5%) | 109 / 151 (72.2%) |
| site-level shadow diff, recall | 111 / 136 (81.6%) | 109 / 136 (80.1%) |
| site-level, excluding pixels/perf, sites flagged | 172 / 426 (40.4%) | 127 / 426 (29.8%) |
| site-level, excluding pixels/perf, precision | 103 / 172 (59.9%) | 100 / 127 (78.7%) |
| site-level, excluding pixels/perf, recall | 103 / 136 (75.7%) | 100 / 136 (73.5%) |

## What is left
- **E2 / L1 (vanilla instability)**: the real-time detector cannot see vanilla, so it cannot rule these out. One option is a second probe of the same element in shadow before trusting it.
- **"body" keys**: 20 of 49 true-positive elements are `body` elements that are missing under block, and so are several false positives. Body element keys include the class list, which ATS scripts change. These cannot be filtered without losing true positives. A class-insensitive key for body/html is the next step.
- **google-analytics linkid.js** (realestate.co.nz) is a tracker script that was neither in the blocked set nor matched by ATS_UI. A host list for ATS owners would catch it.
