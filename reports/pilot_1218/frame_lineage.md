# Shadow: frame-lineage containment on vs off (same time, same 100 pilot sites)

- sites with both runs: 97

| | lineage off | lineage on |
|---|---|---|
| sites with requests leaving from ATS iframes (unclassified) | 31 / 97 (32.0%) | 14 / 97 (14.4%) |
| such requests | 300 | 15 |
| requests caught by lineage | 0 | 255 |
| pilot elements that work | 80 / 158 (50.6%) | 76 / 158 (48.1%) |
| JS exceptions (all sites) | 195 | 179 |
| mean load ms | 11698 | 11890 |

| how | lineage off | lineage on |
|---|---|---|
| element_missing | 52 / 123 (42.3%) | 52 / 123 (42.3%) |
| no_handler | 10 / 13 (76.9%) | 8 / 13 (61.5%) |
| handler_no_effect | 18 / 22 (81.8%) | 16 / 22 (72.7%) |
