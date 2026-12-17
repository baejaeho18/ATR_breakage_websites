# LLM patch inputs: one per ATS breakage case

- cases: 2,410 (from catalog rows; skipped for missing block record: 0)
- `input` holds only what the browser knows during the visit. `_eval` (vanilla label) is for scoring only.

| field filled | cases |
|---|---|
| blocked code request (script/frame/stylesheet) | 2,329 / 2,410 (96.6%) |
| suspect named (culprit evidence) | 549 / 2,410 (22.8%) |
| loader chain of a blocked code request | 2,329 / 2,410 (96.6%) |
| consumer (page code that waited / read / threw) | 2,087 / 2,410 (86.6%) |
| consumer code snippet obtained | 1,271 / 2,410 (52.7%) |
| site has the real-time runs (shadow/stub/late) | 1,692 / 2,410 (70.2%) |
| of those: site flagged by a runtime detector | 1,591 / 1,692 (94.0%) |
| of those: this signal flagged by the shadow diff | 978 / 1,692 (57.8%) |
| of those: in-visit tactic outcomes recorded | 1,692 / 1,692 (100.0%) |

| pattern | cases | suspect | chain | consumer code |
|---|---|---|---|---|
| P3 | 593 | 0 / 593 (0.0%) | 575 / 593 (97.0%) | 300 / 593 (50.6%) |
| P17 | 448 | 0 / 448 (0.0%) | 437 / 448 (97.5%) | 236 / 448 (52.7%) |
| P16 | 271 | 0 / 271 (0.0%) | 264 / 271 (97.4%) | 156 / 271 (57.6%) |
| P6 | 198 | 198 / 198 (100.0%) | 198 / 198 (100.0%) | 103 / 198 (52.0%) |
| P18 | 196 | 0 / 196 (0.0%) | 177 / 196 (90.3%) | 78 / 196 (39.8%) |
| P4 | 133 | 126 / 133 (94.7%) | 133 / 133 (100.0%) | 82 / 133 (61.7%) |
| P10 | 131 | 0 / 131 (0.0%) | 119 / 131 (90.8%) | 67 / 131 (51.1%) |
| P19 | 86 | 0 / 86 (0.0%) | 85 / 86 (98.8%) | 46 / 86 (53.5%) |
| P5 | 84 | 83 / 84 (98.8%) | 84 / 84 (100.0%) | 61 / 84 (72.6%) |
| P7 | 76 | 76 / 76 (100.0%) | 76 / 76 (100.0%) | 41 / 76 (53.9%) |
| P13 | 60 | 60 / 60 (100.0%) | 60 / 60 (100.0%) | 45 / 60 (75.0%) |
| P8 | 59 | 0 / 59 (0.0%) | 59 / 59 (100.0%) | 37 / 59 (62.7%) |
| P? | 26 | 0 / 26 (0.0%) | 23 / 26 (88.5%) | 0 / 26 (0.0%) |
| P20 | 20 | 0 / 20 (0.0%) | 11 / 20 (55.0%) | 0 / 20 (0.0%) |
| P12 | 17 | 0 / 17 (0.0%) | 17 / 17 (100.0%) | 14 / 17 (82.4%) |
| P1 | 4 | 4 / 4 (100.0%) | 4 / 4 (100.0%) | 0 / 4 (0.0%) |
| P2 | 4 | 2 / 4 (50.0%) | 3 / 4 (75.0%) | 4 / 4 (100.0%) |
| P11 | 3 | 0 / 3 (0.0%) | 3 / 3 (100.0%) | 1 / 3 (33.3%) |
| P9 | 1 | 0 / 1 (0.0%) | 1 / 1 (100.0%) | 0 / 1 (0.0%) |
