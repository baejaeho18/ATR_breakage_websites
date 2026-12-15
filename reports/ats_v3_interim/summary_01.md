# Functional breakage cases (v3, interim)

- sites crawled in all 4 modes: 77; usable (HTTP 200 in all 4): 49 / 77 (63.6%)
- probed elements (non-ATS): 163 (ATS/CMP UI skipped: 52); working in both unblocked visits: 136 / 163 (83.4%)
- links working in both unblocked visits: 31 / 49 (63.3%)

| signal | sites | cases |
|---|---|---|
| element stops working under block | 10 / 49 (20.4%) | 11 |
| link stops navigating under block | 3 / 49 (6.1%) | 3 |
| new non-ATS error under block | 13 / 49 (26.5%) | 22 |
| any functional (element or link) | 13 / 49 (26.5%) | 14 |

| functional sites restored by `fixed` (all cases) | 3 / 13 (23.1%) |
|---|---|

| how an element case fails | cases |
|---|---|
| element_missing | 10 / 11 (90.9%) |
| no_handler | 1 / 11 (9.1%) |

| type (functional cases) | cases |
|---|---|
| F4 | 8 / 14 (57.1%) |
| F6 | 3 / 14 (21.4%) |
| F1 | 3 / 14 (21.4%) |

| type (init errors) | cases |
|---|---|
| F3 | 12 / 22 (54.5%) |
| unclassified | 9 / 22 (40.9%) |
| F2 | 3 / 22 (13.6%) |

- init errors from cross-origin scripts: 17 / 22 (77.3%)

## Functional cases

- 973thedawg.com [element/element_missing] F4 fixed=no :: body|||           :: dist/desktop/main.bundle.b9a8229320d49439c0174e8c8bbe85da.js 
- 973thedawg.com [element/element_missing] F4 fixed=no :: div||sbn-branding-wrapper| ::  
- abc.go.com [element/no_handler] F6 fixed=no :: body|||   :: cd708-release-9.39.2.9.4.352/client/abc-com/7553-40627eb7.js 
- agrieuro.com [element/element_missing] F4 fixed=restores :: body|||                                    ::  
- coinsrev.com [element/element_missing] F4 fixed=no :: body||home|                              :: https://coinsrev.com/ 
- gsmxt.com [element/element_missing] F6 fixed=restores :: input|prodQuantity|quantity__input| :: https://www.istudiosg.com/cdn/shop/t/14/assets/global.js 
- ign.com [element/element_missing] F4 fixed=no :: div|__next|pogoPgWrap| :: gnimgs.com/_next/static/chunks/framework-5129ab7854131bb2.js 
- kinopolis.de [link/] F1 fixed=no :: https://www.kinopolis.de/impressum ::  
- oberhessische-zeitung.de [link/] F1 fixed=no :: https://www.oberhessische-zeitung.de/vogelsbergkreis/ ::  
- registercitizen.com [element/element_missing] F4 fixed=no :: div||exp-ui__sticky__close-btn| ::  
- skylar.com [element/element_missing] F6 fixed=no :: body|||    :: xygen-v2/41637/38816/81649/5417798/assets/Drawer-C2LS0iwl.js 
- stylenews.ru [link/] F1 fixed=no :: https://www.stylenews.ru/krasota/ ::  
- techably.com [element/element_missing] F4 fixed=restores :: input|searchInput|| ::  
- utv44.com [element/element_missing] F4 fixed=no :: span||video-label|0% Intro APR Until 2028. Big Perks. $0 Annual Fee. :: org/remediation/2026-11-24-13-11-54/paid/remediation-tool.js 
