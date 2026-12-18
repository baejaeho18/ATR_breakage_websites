# Patch input ablation (incremental disclosure)

Valid cases: 17 (vanilla passes, neutralized fails). Patches written level by level; level k+1 input read only after all level-k patches were written.

| input | fixed | new unlisted hosts | new JS exceptions | patch errors | input chars (median) | authoring min (total) | verify visit s (median) |
|---|---|---|---|---|---|---|---|
| I0 | 7 / 17 (41.2%) | 4 / 17 (23.5%) | 1 / 17 (5.9%) | 0 / 17 (0.0%) | 0 | 0 | 11.1 |
| I1 | 6 / 17 (35.3%) | 3 / 17 (17.6%) | 3 / 17 (17.6%) | 1 / 17 (5.9%) | 229 | 1.9 | 10.9 |
| I2 | 7 / 17 (41.2%) | 5 / 17 (29.4%) | 3 / 17 (17.6%) | 1 / 17 (5.9%) | 1037 | 0.6 | 11.9 |
| I3 | 6 / 17 (35.3%) | 4 / 17 (23.5%) | 2 / 17 (11.8%) | 1 / 17 (5.9%) | 2027 | 0.3 | 11.5 |
| I4 | 7 / 17 (41.2%) | 3 / 17 (17.6%) | 2 / 17 (11.8%) | 1 / 17 (5.9%) | 2912 | 0.4 | 10.8 |
| R | 7 / 17 (41.2%) | 4 / 17 (23.5%) | 1 / 17 (5.9%) | 0 / 17 (0.0%) | - | - | 11.9 |
| N | 1 / 17 (5.9%) | 2 / 17 (11.8%) | 1 / 17 (5.9%) | 0 / 17 (0.0%) | - | - | 11.0 |

| input | fixed at this level or any lower level |
|---|---|
| ≤I0 | 7 / 17 (41.2%) |
| ≤I1 | 7 / 17 (41.2%) |
| ≤I2 | 7 / 17 (41.2%) |
| ≤I3 | 7 / 17 (41.2%) |
| ≤I4 | 7 / 17 (41.2%) |
| ≤R | 7 / 17 (41.2%) |
| ≤N | 7 / 17 (41.2%) |

| case | kind | I0 | I1 | I2 | I3 | I4 | R | N |
|---|---|---|---|---|---|---|---|---|
| tennis365.com#F_func | click | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ +host | ✗ |
| cricket365.com#G_gate | gate | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ |
| fmodpro.com#G_gate | gate | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ |
| trigonevo.com#G_gate | gate | ✓ +host | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ |
| golf365.com#G_gate | gate | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ |
| loverugbyleague.com#G_gate | gate | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ |
| mixrootmod.com#G_gate | gate | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ |
| haberler.com#F_func | click | ✗ | ✗ | ✗ +host | ✗ +host | ✗ | ✗ | ✗ +host |
| ign.com#F_func | click | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| i.ua#F_func | click | ✗ +host | ✗ +host | ✗ +host | ✗ +host | ✗ +host | ✗ +host | ✗ |
| daily.co.jp#F_func | click | ✗ +host | ✗ +host | ✗ +host | ✗ +host | ✗ +host | ✗ +host | ✗ |
| findmystreet.co.uk#F_func | click | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| stopcor.org#F_func | click | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| ktab3ndna.com#F_func | click | ✗ | ✗ | ✗ +host | ✗ | ✗ | ✗ | ✗ |
| kompasiana.com#F_func | click | ✓ | ✗ +host | ✓ +host | ✗ +host | ✓ +host | ✓ +host | ✓ +host |
| gogriffs.com#F_func | click | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| sketchup.cgtips.org#F_func | click | ✗ +host | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
