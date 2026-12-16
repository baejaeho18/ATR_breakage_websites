# Functional breakage cases (v3, interim)

- sites crawled in all 4 modes: 558; usable (HTTP 200 in all 4): 368 / 558 (65.9%)
- probed elements (non-ATS): 1118 (ATS/CMP UI skipped: 353); working in both unblocked visits: 976 / 1118 (87.3%)
- links working in both unblocked visits: 237 / 368 (64.4%)

| signal | sites | cases |
|---|---|---|
| element stops working under block | 52 / 368 (14.1%) | 67 |
| link stops navigating under block | 24 / 368 (6.5%) | 24 |
| new non-ATS error under block | 63 / 368 (17.1%) | 97 |
| any functional (element or link) | 74 / 368 (20.1%) | 91 |

| functional sites restored by `fixed` (all cases) | 24 / 74 (32.4%) |
|---|---|

| how an element case fails | cases |
|---|---|
| element_missing | 49 / 67 (73.1%) |
| no_handler | 13 / 67 (19.4%) |
| handler_no_effect | 5 / 67 (7.5%) |

| type (functional cases) | cases |
|---|---|
| F4 | 53 / 91 (58.2%) |
| F1 | 24 / 91 (26.4%) |
| F6 | 9 / 91 (9.9%) |
| unclassified | 5 / 91 (5.5%) |
| F2 | 2 / 91 (2.2%) |

| type (init errors) | cases |
|---|---|
| unclassified | 54 / 97 (55.7%) |
| F3 | 32 / 97 (33.0%) |
| F2 | 15 / 97 (15.5%) |

- init errors from cross-origin scripts: 63 / 97 (64.9%)

## Functional cases

- 12thman.com [link/] F1 fixed=no :: https://12thman.com/promotions ::  
- 961thebreeze.com [element/element_missing] F4 fixed=no :: body|||           :: dist/desktop/main.bundle.b9a8229320d49439c0174e8c8bbe85da.js 
- 973thedawg.com [element/element_missing] F4 fixed=no :: body|||           :: dist/desktop/main.bundle.b9a8229320d49439c0174e8c8bbe85da.js 
- abc.go.com [element/no_handler] F6 fixed=no :: body|||   :: cd708-release-9.39.2.9.4.352/client/abc-com/7553-40627eb7.js 
- abc13.com [link/] F1 fixed=restores :: https://abc13.com/watch/live/ ::  
- absa.co.za [element/element_missing] F4 fixed=restores :: body||page-personal|                    ::  
- agrieuro.com [element/element_missing] F4 fixed=restores :: body|||                                    ::  
- ariase.com [element/handler_no_effect] unclassified fixed=no :: form|optin_home|w-full|  ::  
- ariase.com [element/element_missing] F4 fixed=no :: body||ddr-ferme|         :: recaptcha/releases/HzvUlBBhftrPtgXS-eyBM8Au/recaptcha__en.js 
- automoto.it [link/] F1 fixed=restores :: https://www.automoto.it/tv ::  
- bemad.es [link/] F1 fixed=restores :: https://www.mediasetinfinity.es/ ::  
- bg-gledai.video [element/element_missing] F4 fixed=no :: body|||    ::  
- bongino.com [element/element_missing] F4 fixed=no :: body||d-flex|                                  ::  
- bsfuji.tv [link/] F1 fixed=no :: https://www.bsfuji.tv/top/timetable/index.html ::  
- carcareplus.jp [element/element_missing] F4 fixed=restores :: input|gsc-i-id1|gsc-input| ::  
- carcareplus.jp [element/element_missing] F4 fixed=restores :: td|gs_tti50|gsib_a| ::  
- cargames.com [element/no_handler] F6 fixed=no :: html||| :: m/pagead/managed/js/adsense/m202612100101/slotcar_library.js 
- catfootwear.com [element/element_missing] F6 fixed=no :: body||isDesktopEnvironment|                                       :: footwear_us-Site/-/default/v1797339267489/js/homepage.min.js 
- cnycentral.com [element/element_missing] F4 fixed=no :: input||dd-widget-input-field-textarea| :: https://deeperdive.ai/askMeWidget.js 
- cnycentral.com [element/element_missing] F4 fixed=no :: button||dd-widget-input-send-button| :: https://deeperdive.ai/askMeWidget.js 
- cnycentral.com [element/element_missing] F4 fixed=no :: div||dd-widget-question-container| :: https://deeperdive.ai/askMeWidget.js 
- coinsrev.com [element/element_missing] F4 fixed=no :: body||home|                              :: https://coinsrev.com/ 
- conoscereilrischioclinico.it [link/] F1 fixed=no :: https://www.conoscereilrischioclinico.it/chi-siamo/ ::  
- corriereadriatico.it [element/element_missing] F4 fixed=no :: body||home|                                                   ::  
- discover-sharm.com [link/] F1 fixed=no :: https://www.discover-sharm.com/excursions/ ::  
- doci.pl [element/handler_no_effect] unclassified fixed=no :: body|view-search|| ::  
- dzonline.de [link/] F1 fixed=no :: https://www.dzonline.de/dz/duelmen2 ::  
- ec.f-gear.co.jp [element/no_handler] F6 fixed=no :: body||page-top|                                                        :: https://f-gear.ec-optimizer.com/pastesuggestdesign.js 
- ec.f-gear.co.jp [element/no_handler] F6 fixed=no :: input|form|form| :: https://f-gear.ec-optimizer.com/pastesuggestdesign.js 
- ehow.com [element/handler_no_effect] unclassified fixed=no :: form||form| :: https://www.ehow.com/_nuxt/be89520.js 
- factory.pixiv.net [link/] F1 fixed=no :: https://factory.pixiv.net/notifications ::  
- footballleagueworld.co.uk [element/element_missing] F4 fixed=restores :: body||w-website|                             :: recaptcha/releases/HzvUlBBhftrPtgXS-eyBM8Au/recaptcha__en.js 
- france24.com [element/no_handler] F4 fixed=no :: body||u-header-sticky|               :: https://static.chartbeat.com/js/chartbeat_video.js 
- gsmxt.com [element/element_missing] F6 fixed=restores :: input|prodQuantity|quantity__input| :: https://www.istudiosg.com/cdn/shop/t/14/assets/global.js 
- hyponamiru.cz [link/] F1 fixed=restores :: https://www.hyponamiru.cz/hypoteky/hypotecni-kalkulacka ::  
- ici.tou.tv [element/element_missing] F4 fixed=no :: body||ott|         ::  
- iexprofs.nl [link/] F1 fixed=restores :: https://www.ieximpact.nl/Artikelen/27/Nieuws.aspx ::  
- ign.com [element/element_missing] F4 fixed=no :: div|__next|pogoPgWrap| :: gnimgs.com/_next/static/chunks/framework-5129ab7854131bb2.js 
- indratranslations.com [element/element_missing] F4 fixed=no :: body||home|                                                      ::  
- itscybertech.com [element/element_missing] F4 fixed=restores :: body||tw-flex|                           :: tps://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.0/gsap.min.js 
- javboys.com [element/handler_no_effect] unclassified fixed=no :: html||js| ::  
- kinopolis.de [link/] F1 fixed=no :: https://www.kinopolis.de/impressum ::  
- kqbr.com [element/element_missing] F4 fixed=no :: body|||           :: dist/desktop/main.bundle.b9a8229320d49439c0174e8c8bbe85da.js 
- ksbw.com [element/element_missing] F4 fixed=no :: body||ab-pause-scrolling| :: 2jf7jlzjs58.cloudfront.net/keys/hearst-10046.hearst.com/p.js 
- ksbw.com [element/no_handler] F4 fixed=restores :: html||loaded| ::  
- lifehacker.jp [element/element_missing] F4 fixed=no :: body|||               :: https://static.chartbeat.com/js/chartbeat_mab.js 
- lifehacker.jp [element/element_missing] F4 fixed=no :: button|uniweb--widget-icon|go703668779| ::  
- lifehacker.jp [element/element_missing] F4 fixed=no :: button||go802946070|Skip to main content ::  
- linetv.tw [element/element_missing] F2, F4 fixed=no :: body||is-desktop|                          :: .linetv.tw/release-fargate/public/dist/main-d8eed18e-prod.js 
- lineup11.net [element/element_missing] F4 fixed=restores :: select||c-select|  ::  
- lottiefiles.com [element/element_missing] F4 fixed=no :: body||antialiased|     :: https://lottiefiles.com/assets/entry.client-BnZG9DVb.js 
- meet.google.com [link/] F1 fixed=restores :: https://workspace.google.com/ ::  
- metacritic.com [element/handler_no_effect] unclassified fixed=restores :: button||font-medium| ::  
- midwestconference.org [element/no_handler] F4 fixed=no :: select||c-standings__filter-select| :: sets.sidearmsports.com/responsive/js/bundle.1791396267174.js 
- mirrored.to [link/] F1 fixed=restores :: https://www.mirrored.to/p/sign-in ::  
- mmafighting.com [element/element_missing] F4 fixed=no :: body||_6iubkp0|                :: s://www.mmafighting.com/_next/static/chunks/216rzqt3_cefe.js 
- northsidebaseball.com [link/] F1 fixed=restores :: https://northsidebaseball.com/subscriptions/ ::  
- novy.tv [element/element_missing] F4 fixed=no :: body||home|                               ::  
- nwusports.com [link/] F1 fixed=restores :: https://nwusports.com/index.aspx ::  
- oberhessische-zeitung.de [link/] F1 fixed=no :: https://www.oberhessische-zeitung.de/vogelsbergkreis/ ::  
