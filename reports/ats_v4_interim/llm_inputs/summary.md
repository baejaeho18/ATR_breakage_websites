# LLM patch inputs: one per ATS breakage case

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
