# LLM patch inputs: one per ATS breakage case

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
