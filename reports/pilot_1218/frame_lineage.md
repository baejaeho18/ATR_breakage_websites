# Shadow: frame-lineage containment on vs off (same time, same 100 pilot sites)

- sites with both runs: 76

| | lineage off | lineage on |
|---|---|---|
| sites with requests leaving from ATS iframes (unclassified) | 22 / 76 (28.9%) | 8 / 76 (10.5%) |
| such requests | 201 | 8 |
| requests caught by lineage | 0 | 203 |
| pilot elements that work | 61 / 126 (48.4%) | 59 / 126 (46.8%) |
| JS exceptions (all sites) | 142 | 130 |
| mean load ms | 11795 | 11826 |

| how | lineage off | lineage on |
|---|---|---|
| element_missing | 40 / 98 (40.8%) | 40 / 98 (40.8%) |
| no_handler | 9 / 12 (75.0%) | 8 / 12 (66.7%) |
| handler_no_effect | 12 / 16 (75.0%) | 11 / 16 (68.8%) |
