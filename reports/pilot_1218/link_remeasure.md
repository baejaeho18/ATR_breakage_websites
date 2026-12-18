# Link labels: load-based (old) vs commit-based (new)

- sites with a cdp record: 7953

| | old | new |
|---|---|---|
| link works in both vanilla modes (cdp, ext) | 3080 | 4039 |
| of those, dead under block (link case) | 205 / 3080 (6.7%) | 32 / 4039 (0.8%) |
| of block-dead with a shadow record, still dead under shadow | 93 / 159 (58.5%) | 4 / 27 (14.8%) |

- block visits where the link was not counted as navigated: 856; of those the URL had already changed (navigation committed, load slow): 597 / 856 (69.7%)
- block visits that navigated but were counted broken by the slow rule (> 2 s and > 3x vanilla): 37
