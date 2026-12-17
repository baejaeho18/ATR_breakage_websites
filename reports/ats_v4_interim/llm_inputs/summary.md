# LLM patch inputs: one per ATS breakage case

- cases: 1,924 (from catalog rows; skipped for missing block record: 0)
- `input` holds only what the browser knows during the visit. `_eval` (vanilla label) is for scoring only.

| field filled | cases |
|---|---|
| blocked code request (script/frame/stylesheet) | 1,874 / 1,924 (97.4%) |
| suspect named (culprit evidence) | 438 / 1,924 (22.8%) |
| loader chain of a blocked code request | 1,874 / 1,924 (97.4%) |
| consumer (page code that waited / read / threw) | 1,678 / 1,924 (87.2%) |
| consumer code snippet obtained | 1,018 / 1,924 (52.9%) |
| site has the real-time runs (shadow/stub/late) | 1,207 / 1,924 (62.7%) |
| of those: site flagged by a runtime detector | 1,126 / 1,207 (93.3%) |
| of those: this signal flagged by the shadow diff | 694 / 1,207 (57.5%) |
| of those: in-visit tactic outcomes recorded | 1,207 / 1,207 (100.0%) |

| pattern | cases | suspect | chain | consumer code |
|---|---|---|---|---|
| P3 | 477 | 0 / 477 (0.0%) | 466 / 477 (97.7%) | 240 / 477 (50.3%) |
| P17 | 355 | 0 / 355 (0.0%) | 348 / 355 (98.0%) | 187 / 355 (52.7%) |
| P16 | 232 | 0 / 232 (0.0%) | 227 / 232 (97.8%) | 135 / 232 (58.2%) |
| P18 | 156 | 0 / 156 (0.0%) | 142 / 156 (91.0%) | 60 / 156 (38.5%) |
| P6 | 155 | 155 / 155 (100.0%) | 155 / 155 (100.0%) | 82 / 155 (52.9%) |
| P4 | 108 | 103 / 108 (95.4%) | 108 / 108 (100.0%) | 66 / 108 (61.1%) |
| P10 | 98 | 0 / 98 (0.0%) | 92 / 98 (93.9%) | 49 / 98 (50.0%) |
| P19 | 68 | 0 / 68 (0.0%) | 68 / 68 (100.0%) | 35 / 68 (51.5%) |
| P5 | 67 | 66 / 67 (98.5%) | 67 / 67 (100.0%) | 49 / 67 (73.1%) |
| P7 | 61 | 61 / 61 (100.0%) | 61 / 61 (100.0%) | 33 / 61 (54.1%) |
| P8 | 50 | 0 / 50 (0.0%) | 50 / 50 (100.0%) | 33 / 50 (66.0%) |
| P13 | 48 | 48 / 48 (100.0%) | 48 / 48 (100.0%) | 36 / 48 (75.0%) |
| P? | 18 | 0 / 18 (0.0%) | 17 / 18 (94.4%) | 0 / 18 (0.0%) |
| P12 | 13 | 0 / 13 (0.0%) | 13 / 13 (100.0%) | 10 / 13 (76.9%) |
| P20 | 10 | 0 / 10 (0.0%) | 4 / 10 (40.0%) | 0 / 10 (0.0%) |
| P1 | 4 | 4 / 4 (100.0%) | 4 / 4 (100.0%) | 0 / 4 (0.0%) |
| P2 | 2 | 1 / 2 (50.0%) | 2 / 2 (100.0%) | 2 / 2 (100.0%) |
| P9 | 1 | 0 / 1 (0.0%) | 1 / 1 (100.0%) | 0 / 1 (0.0%) |
| P11 | 1 | 0 / 1 (0.0%) | 1 / 1 (100.0%) | 1 / 1 (100.0%) |
