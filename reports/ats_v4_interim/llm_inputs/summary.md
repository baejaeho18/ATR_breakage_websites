# LLM patch inputs: one per ATS breakage case

- cases: 3,799 (from catalog rows; skipped for missing block record: 0)
- `input` holds only what the browser knows during the visit. `_eval` (vanilla label) is for scoring only.

| field filled | cases |
|---|---|
| blocked code request (script/frame/stylesheet) | 3,697 / 3,799 (97.3%) |
| suspect named (culprit evidence) | 903 / 3,799 (23.8%) |
| loader chain of a blocked code request | 3,697 / 3,799 (97.3%) |
| consumer (page code that waited / read / threw) | 3,243 / 3,799 (85.4%) |
| consumer code snippet obtained | 1,943 / 3,799 (51.1%) |
| site has the real-time runs (shadow/stub/late) | 3,107 / 3,799 (81.8%) |
| of those: site flagged by a runtime detector | 2,922 / 3,107 (94.0%) |
| of those: this signal flagged by the shadow diff | 1,837 / 3,107 (59.1%) |
| of those: in-visit tactic outcomes recorded | 3,107 / 3,107 (100.0%) |

| pattern | cases | suspect | chain | consumer code |
|---|---|---|---|---|
| P3 | 961 | 0 / 961 (0.0%) | 938 / 961 (97.6%) | 471 / 961 (49.0%) |
| P17 | 753 | 0 / 753 (0.0%) | 736 / 753 (97.7%) | 385 / 753 (51.1%) |
| P16 | 458 | 0 / 458 (0.0%) | 448 / 458 (97.8%) | 246 / 458 (53.7%) |
| P6 | 319 | 319 / 319 (100.0%) | 319 / 319 (100.0%) | 164 / 319 (51.4%) |
| P18 | 316 | 0 / 316 (0.0%) | 292 / 316 (92.4%) | 124 / 316 (39.2%) |
| P4 | 216 | 204 / 216 (94.4%) | 216 / 216 (100.0%) | 130 / 216 (60.2%) |
| P5 | 155 | 152 / 155 (98.1%) | 155 / 155 (100.0%) | 117 / 155 (75.5%) |
| P19 | 144 | 0 / 144 (0.0%) | 142 / 144 (98.6%) | 68 / 144 (47.2%) |
| P7 | 122 | 122 / 122 (100.0%) | 122 / 122 (100.0%) | 61 / 122 (50.0%) |
| P13 | 98 | 98 / 98 (100.0%) | 98 / 98 (100.0%) | 72 / 98 (73.5%) |
| P8 | 92 | 0 / 92 (0.0%) | 90 / 92 (97.8%) | 56 / 92 (60.9%) |
| P? | 51 | 0 / 51 (0.0%) | 45 / 51 (88.2%) | 0 / 51 (0.0%) |
| P12 | 38 | 0 / 38 (0.0%) | 37 / 38 (97.4%) | 28 / 38 (73.7%) |
| P20 | 31 | 0 / 31 (0.0%) | 16 / 31 (51.6%) | 2 / 31 (6.5%) |
| P10 | 26 | 0 / 26 (0.0%) | 25 / 26 (96.2%) | 11 / 26 (42.3%) |
| P11 | 8 | 0 / 8 (0.0%) | 8 / 8 (100.0%) | 2 / 8 (25.0%) |
| P2 | 6 | 4 / 6 (66.7%) | 5 / 6 (83.3%) | 6 / 6 (100.0%) |
| P1 | 4 | 4 / 4 (100.0%) | 4 / 4 (100.0%) | 0 / 4 (0.0%) |
| P9 | 1 | 0 / 1 (0.0%) | 1 / 1 (100.0%) | 0 / 1 (0.0%) |
