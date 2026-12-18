# LLM patch inputs: one per ATS breakage case

- cases: 3,026 (from catalog rows; skipped for missing block record: 0)
- `input` holds only what the browser knows during the visit. `_eval` (vanilla label) is for scoring only.

| field filled | cases |
|---|---|
| blocked code request (script/frame/stylesheet) | 2,933 / 3,026 (96.9%) |
| suspect named (culprit evidence) | 693 / 3,026 (22.9%) |
| loader chain of a blocked code request | 2,933 / 3,026 (96.9%) |
| consumer (page code that waited / read / threw) | 2,608 / 3,026 (86.2%) |
| consumer code snippet obtained | 1,603 / 3,026 (53.0%) |
| site has the real-time runs (shadow/stub/late) | 2,308 / 3,026 (76.3%) |
| of those: site flagged by a runtime detector | 2,179 / 2,308 (94.4%) |
| of those: this signal flagged by the shadow diff | 1,350 / 2,308 (58.5%) |
| of those: in-visit tactic outcomes recorded | 2,308 / 2,308 (100.0%) |

| pattern | cases | suspect | chain | consumer code |
|---|---|---|---|---|
| P3 | 742 | 0 / 742 (0.0%) | 722 / 742 (97.3%) | 377 / 742 (50.8%) |
| P17 | 574 | 0 / 574 (0.0%) | 562 / 574 (97.9%) | 303 / 574 (52.8%) |
| P16 | 337 | 0 / 337 (0.0%) | 327 / 337 (97.0%) | 192 / 337 (57.0%) |
| P6 | 250 | 250 / 250 (100.0%) | 250 / 250 (100.0%) | 132 / 250 (52.8%) |
| P18 | 239 | 0 / 239 (0.0%) | 219 / 239 (91.6%) | 95 / 239 (39.7%) |
| P4 | 161 | 153 / 161 (95.0%) | 161 / 161 (100.0%) | 104 / 161 (64.6%) |
| P10 | 157 | 0 / 157 (0.0%) | 143 / 157 (91.1%) | 82 / 157 (52.2%) |
| P5 | 109 | 107 / 109 (98.2%) | 109 / 109 (100.0%) | 82 / 109 (75.2%) |
| P19 | 106 | 0 / 106 (0.0%) | 105 / 106 (99.1%) | 54 / 106 (50.9%) |
| P7 | 99 | 99 / 99 (100.0%) | 99 / 99 (100.0%) | 51 / 99 (51.5%) |
| P13 | 76 | 76 / 76 (100.0%) | 76 / 76 (100.0%) | 58 / 76 (76.3%) |
| P8 | 75 | 0 / 75 (0.0%) | 75 / 75 (100.0%) | 47 / 75 (62.7%) |
| P? | 42 | 0 / 42 (0.0%) | 38 / 42 (90.5%) | 0 / 42 (0.0%) |
| P20 | 24 | 0 / 24 (0.0%) | 13 / 24 (54.2%) | 2 / 24 (8.3%) |
| P12 | 20 | 0 / 20 (0.0%) | 20 / 20 (100.0%) | 17 / 20 (85.0%) |
| P2 | 6 | 4 / 6 (66.7%) | 5 / 6 (83.3%) | 6 / 6 (100.0%) |
| P1 | 4 | 4 / 4 (100.0%) | 4 / 4 (100.0%) | 0 / 4 (0.0%) |
| P11 | 4 | 0 / 4 (0.0%) | 4 / 4 (100.0%) | 1 / 4 (25.0%) |
| P9 | 1 | 0 / 1 (0.0%) | 1 / 1 (100.0%) | 0 / 1 (0.0%) |
