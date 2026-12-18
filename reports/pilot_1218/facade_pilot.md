# Facade pilot (100 sites, functional element cases)

- sites: 100; all three visits loaded: 95 / 100 (95.0%); a visit failed to load: 5; missing run: 0
- element cases on those sites: 151

## 1. Where is the broken element when the facade decision is made (blocked page, load + 1 s)?

| state | cases | of which: missing in main crawl (element_missing) |
|---|---|---|
| never in DOM | 91 / 151 (60.3%) | 91 |
| present (visible) | 53 / 151 (35.1%) | 20 |
| in DOM, never visible | 4 / 151 (2.6%) | 4 |
| was visible, then removed or hidden | 2 / 151 (1.3%) | 1 |
| other (None) | 1 / 151 (0.7%) | 1 |

| facade outcome | cases |
|---|---|
| never_seen | 91 / 151 (60.3%) |
| present | 53 / 151 (35.1%) |
| seen_never_visible | 4 / 151 (2.6%) |
| snapshot_overlay | 2 / 151 (1.3%) |
| None | 1 / 151 (0.7%) |

Elements never in the blocked DOM: how they appear in vanilla

| vanilla | cases |
|---|---|
| inserted by the HTML parser (in the server HTML) | 3 / 91 (3.3%) |
| inserted later by script | 61 / 91 (67.0%) |
| not seen in this vanilla visit either | 27 / 91 (29.7%) |

- vanilla: time the element first enters the DOM (ms from navigation start): median 5072, quartiles 881 / 11119 (n=124)

## 2. Hold: does a click made before the patch reach our hold layer?

- cases with something to click at +2 s (facade or real element): 55 / 151 (36.4%)
- of those, click held: 31 / 55 (56.4%); target covered by another element: 12 / 55 (21.8%)
- sites where a click navigated away despite the hold: 0

## 3. Swap: after the in-place patch (blocked scripts re-run with egress faked), is the real element there, and does the held click work when replayed?

| state at signal | cases | real element after patch | held click replayed and worked |
|---|---|---|---|
| never in DOM | 91 | 7 / 91 (7.7%) | 0 / 0 |
| present (visible) | 53 | 52 / 53 (98.1%) | 17 / 31 (54.8%) |
| in DOM, never visible | 4 | 0 / 4 (0.0%) | 0 / 0 |
| was visible, then removed or hidden | 2 | 0 / 2 (0.0%) | 0 / 0 |
| other (None) | 1 | 0 / 1 (0.0%) | 0 / 0 |
| all | 151 | 59 / 151 (39.1%) | 17 / 31 (54.8%) |

## 4. End to end (looks intact at +1 s, and works after the swap)

- looks intact at +1 s (present, or a visible facade put back): 55 / 151 (36.4%)
- real element there after the patch: 59 / 151 (39.1%)
- both, and the held click (if any) worked on replay: 38 / 151 (25.2%)
- no intact look available at +1 s: 96 / 151 (63.6%); of those, the patch brings the real element: 7 / 96 (7.3%)

| how it failed in the main crawl | cases | looks intact at +1 s | real after patch | end to end |
|---|---|---|---|---|
| element_missing | 117 | 21 / 117 (17.9%) | 26 / 117 (22.2%) | 11 / 117 (9.4%) |
| handler_no_effect | 21 | 21 / 21 (100.0%) | 20 / 21 (95.2%) | 16 / 21 (76.2%) |
| no_handler | 13 | 13 / 13 (100.0%) | 13 / 13 (100.0%) | 11 / 13 (84.6%) |
