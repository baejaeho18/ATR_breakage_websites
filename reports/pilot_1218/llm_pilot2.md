# LLM patch pilot (patches written by hand in this session; no API)

| step | count |
|---|---|
| cases | 25 |
| valid (vanilla works or cosmetic target, and neutralized fails) | 12 / 25 (48.0%) |
| patched and fixed (valid) | 7 / 12 (58.3%) |
| patched and fixed (all, any baseline) | 17 / 25 (68.0%) |
| patch threw an error | 0 / 25 (0.0%) |
| patch added new unlisted third-party hosts | 4 / 25 (16.0%) |
| patch added new JS exceptions | 5 / 25 (20.0%) |

| kind | valid | fixed |
|---|---|---|
| click_guard | 1 | 0 / 1 (0.0%) |
| click_guard+cmp_stub | 0 | 0 / 0 |
| click_guard+stub | 0 | 0 / 0 |
| consent_stub+queue_stub | 1 | 0 / 1 (0.0%) |
| cosmetic | 0 | 0 / 0 |
| cosmetic+click_guard | 1 | 1 / 1 (100.0%) |
| cosmetic+ungate | 3 | 3 / 3 (100.0%) |
| dom_fix | 2 | 1 / 2 (50.0%) |
| error_suppress | 0 | 0 / 0 |
| error_suppress+cosmetic | 1 | 1 / 1 (100.0%) |
| error_suppress+ungate | 0 | 0 / 0 |
| functional_fallback | 0 | 0 / 0 |
| load_dependency | 1 | 0 / 1 (0.0%) |
| queue_exec_stub | 1 | 0 / 1 (0.0%) |
| universal_stub | 1 | 1 / 1 (100.0%) |

| site | kind | round | vanilla | neutralized | patched | new hosts | new exc | ms (v/b/p) |
|---|---|---|---|---|---|---|---|---|
| stylenews.ru | click_guard+stub | 1 | True | True | True |  | 0 | (21294, 18570, 18536) |
| katoikos.world | click_guard | 1 | True | True | True |  | 0 | (16873, 20215, 21743) |
| metal-hammer.de | click_guard+cmp_stub | 1 | True | True | True |  | 0 | (17628, 20727, 20914) |
| target.com.au | click_guard | 1 | True | True | True | image.targetnewsletter.com.au | 0 | (20922, 22789, 31722) |
| retrohahn.com | click_guard | 1 | True | False | False |  | 2 | (15745, 17099, 16449) |
| centrumriviera.pl | click_guard | 1 | True | True | True |  | 0 | (17223, 18889, 18969) |
| wdsu.com | cosmetic+ungate | 2 | None | False | True |  | 0 | (62218, 22580, 16201) |
| livenewsnow.com | consent_stub+queue_stub | 2 | True | False | False |  | 0 | (18167, 14013, 14710) |
| foxnebraska.com | load_dependency | 2 | False | False | False |  | 2 | (68796, 29066, 27847) |
| kcci.com | cosmetic+ungate | 2 | None | False | True |  | 0 | (76831, 14033, 14698) |
| inquirer.com | error_suppress+ungate | 2 | False | True | True |  | 5 | (27742, 23725, 33884) |
| kmbc.com | cosmetic+ungate | 2 | None | False | True |  | 0 | (66318, 15809, 14123) |
| pocketnow.com | cosmetic | 2 | None | True | True |  | 0 | (13819, 13161, 10841) |
| hotcars.com | cosmetic | 2 | None | True | True |  | 0 | (13367, 14042, 12132) |
| marcaclaro.com | universal_stub | 1 | True | False | True |  | 0 | (45101, 37354, 39481) |
| rbbtoday.com | functional_fallback | 2 | True | True | True |  | 0 | (17977, 15804, 15358) |
| eitb.eus | queue_exec_stub | 1 | True | False | False | broadcaster.walls.io,hauteskundeak.europe-west1.firebasedata | 0 | (33117, 24041, 37173) |
| sante.journaldesfemmes.fr | error_suppress | 2 | False | False | False |  | 0 | (50175, 14175, 13551) |
| katu.com | load_dependency | 2 | False | False | False | deeperdive.ai | 1 | (47960, 30013, 29886) |
| 13wham.com | load_dependency | 2 | True | False | False | a.sportradarserving.com,cms.quantserve.com,csync-us.smartads | 3 | (73578, 24383, 37306) |
| titantv.com | error_suppress+cosmetic | 2 | None | False | True |  | 0 | (50240, 49351, 21920) |
| meteoblue.com | queue_exec_stub | 1 | False | False | True |  | 0 | (54117, 52659, 55409) |
| supersoluce.com | cosmetic+click_guard | 2 | None | False | True |  | 0 | (16215, 13441, 15754) |
| planetf1.com | dom_fix | 1 | True | False | True |  | 0 | (18385, 10902, 11905) |
| dumpert.nl | dom_fix | 1 | True | False | False |  | 0 | (17273, 14645, 13063) |
