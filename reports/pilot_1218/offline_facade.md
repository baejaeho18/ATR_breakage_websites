# Offline facade (vanilla snapshot from an earlier visit) vs same-visit facade

- cases with a run: 151; vanilla snapshot available (element visible in the earlier vanilla visit): 108 / 151 (71.5%)

| outcome at load + 1 s | cases |
|---|---|
| present | 51 / 151 (33.8%) |
| offline_overlay | 48 / 151 (31.8%) |
| never_seen | 39 / 151 (25.8%) |
| offline_in_place | 8 / 151 (5.3%) |
| snapshot_overlay | 2 / 151 (1.3%) |
| offline_in_place_invisible | 2 / 151 (1.3%) |
| None | 1 / 151 (0.7%) |

- offline facade inserted: 58 / 151 (38.4%); visible: 56 / 151 (37.1%); at the vanilla position (±40 px x, ±80 px y, size ±30%): 47 / 56 (83.9%)
- looks intact at load + 1 s: same-visit only (first pilot) 55 / 151 (36.4%) → with offline snapshots 109 / 151 (72.2%)

| how it failed | cases | looks intact (offline) | looks intact (same-visit, first pilot) |
|---|---|---|---|
| element_missing | 117 | 77 / 117 (65.8%) | 21 / 117 (17.9%) |
| no_handler | 13 | 11 / 13 (84.6%) | 13 / 13 (100.0%) |
| handler_no_effect | 21 | 21 / 21 (100.0%) | 21 / 21 (100.0%) |
