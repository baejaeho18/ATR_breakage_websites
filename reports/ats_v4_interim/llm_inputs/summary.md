# LLM patch inputs: one per ATS breakage case

- cases: 3,589 (from catalog rows; skipped for missing block record: 0)
- `input` holds only what the browser knows during the visit. `_eval` (vanilla label) is for scoring only.

| field filled | cases |
|---|---|
| blocked code request (script/frame/stylesheet) | 3,482 / 3,589 (97.0%) |
| suspect named (culprit evidence) | 815 / 3,589 (22.7%) |
| loader chain of a blocked code request | 3,482 / 3,589 (97.0%) |
| consumer (page code that waited / read / threw) | 3,091 / 3,589 (86.1%) |
| consumer code snippet obtained | 1,886 / 3,589 (52.5%) |
| site has the real-time runs (shadow/stub/late) | 2,871 / 3,589 (80.0%) |
| of those: site flagged by a runtime detector | 2,708 / 2,871 (94.3%) |
| of those: this signal flagged by the shadow diff | 1,670 / 2,871 (58.2%) |
| of those: in-visit tactic outcomes recorded | 2,871 / 2,871 (100.0%) |

| pattern | cases | suspect | chain | consumer code |
|---|---|---|---|---|
| P3 | 867 | 0 / 867 (0.0%) | 846 / 867 (97.6%) | 432 / 867 (49.8%) |
| P17 | 686 | 0 / 686 (0.0%) | 671 / 686 (97.8%) | 363 / 686 (52.9%) |
| P16 | 405 | 0 / 405 (0.0%) | 395 / 405 (97.5%) | 222 / 405 (54.8%) |
| P6 | 288 | 288 / 288 (100.0%) | 288 / 288 (100.0%) | 153 / 288 (53.1%) |
| P18 | 284 | 0 / 284 (0.0%) | 263 / 284 (92.6%) | 112 / 284 (39.4%) |
| P4 | 191 | 181 / 191 (94.8%) | 191 / 191 (100.0%) | 120 / 191 (62.8%) |
| P10 | 184 | 0 / 184 (0.0%) | 168 / 184 (91.3%) | 101 / 184 (54.9%) |
| P5 | 136 | 133 / 136 (97.8%) | 136 / 136 (100.0%) | 104 / 136 (76.5%) |
| P19 | 129 | 0 / 129 (0.0%) | 128 / 129 (99.2%) | 63 / 129 (48.8%) |
| P7 | 114 | 114 / 114 (100.0%) | 114 / 114 (100.0%) | 61 / 114 (53.5%) |
| P13 | 91 | 91 / 91 (100.0%) | 91 / 91 (100.0%) | 66 / 91 (72.5%) |
| P8 | 85 | 0 / 85 (0.0%) | 85 / 85 (100.0%) | 53 / 85 (62.4%) |
| P? | 46 | 0 / 46 (0.0%) | 40 / 46 (87.0%) | 0 / 46 (0.0%) |
| P12 | 35 | 0 / 35 (0.0%) | 34 / 35 (97.1%) | 26 / 35 (74.3%) |
| P20 | 29 | 0 / 29 (0.0%) | 14 / 29 (48.3%) | 2 / 29 (6.9%) |
| P11 | 8 | 0 / 8 (0.0%) | 8 / 8 (100.0%) | 2 / 8 (25.0%) |
| P2 | 6 | 4 / 6 (66.7%) | 5 / 6 (83.3%) | 6 / 6 (100.0%) |
| P1 | 4 | 4 / 4 (100.0%) | 4 / 4 (100.0%) | 0 / 4 (0.0%) |
| P9 | 1 | 0 / 1 (0.0%) | 1 / 1 (100.0%) | 0 / 1 (0.0%) |
