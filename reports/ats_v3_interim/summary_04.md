# Functional breakage cases (v3, interim)

- sites crawled in all 4 modes: 2601; usable (HTTP 200 in all 4): 1702 / 2601 (65.4%)
- probed elements (non-ATS): 5155 (ATS/CMP UI skipped: 1682); working in both unblocked visits: 4554 / 5155 (88.3%)
- links working in both unblocked visits: 1062 / 1702 (62.4%)

| signal | sites | cases |
|---|---|---|
| element stops working under block | 235 / 1702 (13.8%) | 351 |
| link stops navigating under block | 67 / 1702 (3.9%) | 67 |
| new non-ATS error under block | 282 / 1702 (16.6%) | 424 |
| any functional (element or link) | 291 / 1702 (17.1%) | 418 |

| functional sites restored by `fixed` (all cases) | 71 / 291 (24.4%) |
|---|---|

| how an element case fails | cases |
|---|---|
| element_missing | 282 / 351 (80.3%) |
| no_handler | 48 / 351 (13.7%) |
| handler_no_effect | 21 / 351 (6.0%) |

| type (functional cases) | cases |
|---|---|
| F4 | 276 / 418 (66.0%) |
| F1 | 67 / 418 (16.0%) |
| F6 | 58 / 418 (13.9%) |
| unclassified | 16 / 418 (3.8%) |
| F2 | 9 / 418 (2.2%) |

| type (init errors) | cases |
|---|---|
| unclassified | 244 / 424 (57.5%) |
| F3 | 142 / 424 (33.5%) |
| F2 | 56 / 424 (13.2%) |

- init errors from cross-origin scripts: 272 / 424 (64.2%)

## Functional cases

- 1027kord.com [element/element_missing] F4 fixed=no :: body|||           :: dist/desktop/main.bundle.b9a8229320d49439c0174e8c8bbe85da.js 
- 12thman.com [link/] F1 fixed=no :: https://12thman.com/promotions ::  
- 13wham.com [element/element_missing] F4 fixed=no :: input||dd-widget-input-field-textarea| :: https://deeperdive.ai/askMeWidget.js 
- 13wham.com [element/element_missing] F4 fixed=no :: button||dd-widget-input-send-button| :: https://deeperdive.ai/askMeWidget.js 
- 13wham.com [element/element_missing] F4 fixed=no :: div||dd-widget-question-container| :: https://deeperdive.ai/askMeWidget.js 
- 3dzip.info [link/] F1 fixed=restores :: https://3dzip.info/scenes/ ::  
- 961thebreeze.com [element/element_missing] F4 fixed=no :: body|||           :: dist/desktop/main.bundle.b9a8229320d49439c0174e8c8bbe85da.js 
- 96xrocks.com [element/element_missing] F4 fixed=no :: body|||           :: dist/desktop/main.bundle.b9a8229320d49439c0174e8c8bbe85da.js 
- 973thedawg.com [element/element_missing] F4 fixed=no :: body|||           :: dist/desktop/main.bundle.b9a8229320d49439c0174e8c8bbe85da.js 
- 979kickfm.com [element/element_missing] F4 fixed=no :: body|||           :: dist/desktop/main.bundle.b9a8229320d49439c0174e8c8bbe85da.js 
- abc.go.com [element/no_handler] F6 fixed=no :: body|||   :: cd708-release-9.39.2.9.4.352/client/abc-com/7553-40627eb7.js 
- abc13.com [link/] F1 fixed=restores :: https://abc13.com/watch/live/ ::  
- abc6onyourside.com [element/element_missing] F4 fixed=no :: input||dd-widget-input-field-textarea| :: https://deeperdive.ai/askMeWidget.js 
- absa.co.za [element/element_missing] F4 fixed=restores :: body||page-personal|                    ::  
- agrieuro.com [element/element_missing] F4 fixed=restores :: body|||                                    ::  
- aiarticlespinner.co [element/no_handler] F4 fixed=no :: input|gnb-search-keyword|srd19-gnb-search__input| :: https://www.artfut.com/static/crossdevice.min.js 
- aiarticlespinner.co [element/element_missing] F4 fixed=no :: div||css-fc9dy6| :: js/modern/default~live-chat-app~stream-app-index.9d5aa880.js 
- aircanada.com [element/element_missing] F4 fixed=no :: body||ac-compass-enabled|                :: https://www.aircanada.com/home/vendor.a2876816ef068e6a.js 
- alfalfalfa.com [element/element_missing] F6 fixed=no :: video|ap-player_html5_api|vjs-tech| :: n.adpushup.com/instream/videoUtils-b89718e1-1763630796102.js 
- alfalfalfa.com [element/element_missing] F6 fixed=no :: button||vjs-play-control| :: n.adpushup.com/instream/videoUtils-b89718e1-1763630796102.js 
- alfalfalfa.com [element/element_missing] F6 fixed=no :: button||vjs-mute-control| :: n.adpushup.com/instream/videoUtils-b89718e1-1763630796102.js 
- alfalfalfa.com [element/element_missing] F6 fixed=no :: div|ap-player|video-js| :: https://cdn.adpushup.com/47179/apInstreamBundle.js 
- allb.game-db.tw [element/no_handler] F6 fixed=no :: html||| :: m/pagead/managed/js/adsense/m202612100101/slotcar_library.js 
- amazon.jobs [element/no_handler] F4 fixed=no :: body||| ::  
- ariase.com [element/handler_no_effect] unclassified fixed=no :: form|optin_home|w-full|  ::  
- ariase.com [element/element_missing] F4 fixed=no :: body||ddr-ferme|         :: recaptcha/releases/HzvUlBBhftrPtgXS-eyBM8Au/recaptcha__en.js 
- asana.com [element/element_missing] F4 fixed=no :: body||page--blankPageTemplate|          :: https://j.6sc.co/6si.min.js 
- asana.com [element/no_handler] F4 fixed=no :: form||| :: https://j.6sc.co/6si.min.js 
- asana.com [element/no_handler] F4 fixed=no :: fieldset||css-wml8dr| :: https://j.6sc.co/6si.min.js 
- atresmedia.com [element/element_missing] F4 fixed=restores :: body||corporativo|    ::  
- aussiebum.com [element/element_missing] F4 fixed=restores :: body|ab_body|home|                                                     :: https://www.aussiebum.com/public/v4/js/min/global.js 
- automoto.it [link/] F1 fixed=restores :: https://www.automoto.it/tv ::  
- baeldung.com [element/element_missing] F6 fixed=no :: button||fs-close-button| :: https://a.pub.network/baeldung-com/pubfig.engine.js 
- barstoolsports.com [element/handler_no_effect] unclassified fixed=no :: button||hidden| :: oolsports.com/_next/static/immutable/chunks/348p0biklgsne.js 
- bemad.es [link/] F1 fixed=restores :: https://www.mediasetinfinity.es/ ::  
- bergbauernmilch.de [link/] F1 fixed=restores :: https://bergbauernmilch.de/en ::  
- bever.nl [element/element_missing] F4 fixed=no :: body|||        :: bs/clientlib-application.18d6db5faf6a95d96811ff040a675cad.js 
- bg-gledai.video [element/element_missing] F4 fixed=no :: body|||    ::  
- bigsouthsports.com [element/no_handler] F4 fixed=restores :: a|cpra_button|c-common-footer__list-link|Do Not Sell or Share My Perso :: nalytics.tiktok.com/i18n/pixel/static/main.MWNmOTJiZGY5OQ.js 
- bluebirdbanter.com [element/element_missing] F4 fixed=no :: body||_6iubkp0|                :: /www.bluebirdbanter.com/_next/static/chunks/216rzqt3_cefe.js 
- bmw.com.au [link/] F1 fixed=no :: https://www.bmw.com.au/en/home.html ::  
- bnesim.com [element/element_missing] F6 fixed=no :: body||wf-poppins|      :: https://www.bnesim.com/framework-a28ec9bdc93ce40139f5.js 
- bolt.new [element/element_missing] F4 fixed=no :: div|hs-interactives-modal-overlay|go1632949049| ::  
- bongino.com [element/element_missing] F4 fixed=no :: body||d-flex|                                  ::  
- bose.co.nz [element/element_missing] F6 fixed=no :: body||modal-open|                                                    :: .static/Sites-Bose_NZ-Site/-/en_NZ/v1797347153003/js/main.js 
- bose.de [element/element_missing] F6 fixed=no :: body||modal-open|                                               :: .static/Sites-Bose_DE-Site/-/de_DE/v1797404476578/js/main.js 
- bosoxinjection.com [link/] F1 fixed=restores :: https://bosoxinjection.com/boston-red-sox-news/ ::  
- bozemanskissfm.com [element/element_missing] F4 fixed=no :: body|||           :: dist/desktop/main.bundle.b9a8229320d49439c0174e8c8bbe85da.js 
- braun-hamburg.com [element/element_missing] F4 fixed=no :: body|html-body|cms-home|              :: https://www.braun-hamburg.com/de/ 
- braun-hamburg.com [link/] F1 fixed=restores :: https://www.braun-hamburg.com/de/neuheiten.html ::  
- broncos.com.au [element/element_missing] F4 fixed=no :: div|hs-interactives-modal-overlay|go1632949049| ::  
- broncos.com.au [element/no_handler] F4 fixed=no :: a||keyboard-navigation|Skip to main content :: js-ap1.hs-analytics.net/analytics/1797417900000/442017110.js 
- bsfuji.tv [link/] F1 fixed=no :: https://www.bsfuji.tv/top/timetable/index.html ::  
- burnbutt.com [element/element_missing] F4 fixed=no :: body||home|                  :: https://earmuffpostnasalrisotto.com/bn.js 
- calculatored.com [element/element_missing] F4 fixed=no :: div|adngin-adhesive-0-adhesive-close|close-adhesive| :: snigelweb.com/calculatored.com/21357-1797246900985/adngin.js 
- carcareplus.jp [element/element_missing] F4 fixed=restores :: input|gsc-i-id1|gsc-input| ::  
- carcareplus.jp [element/element_missing] F4 fixed=restores :: td|gs_tti50|gsib_a| ::  
- cargames.com [element/no_handler] F6 fixed=no :: html||| :: m/pagead/managed/js/adsense/m202612100101/slotcar_library.js 
- casper.com [element/element_missing] F6 fixed=no :: body||kaxsdc|                            :: https://casper.com/cdn/shop/t/2099/assets/theme.js 
- casper.com [element/element_missing] F4 fixed=no :: button|fides-modal-link|fides-modal-link-shown|  ::  
