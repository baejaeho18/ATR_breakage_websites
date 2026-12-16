# Functional breakage cases (v3, interim)

- sites crawled in all 4 modes: 1156; usable (HTTP 200 in all 4): 746 / 1156 (64.5%)
- probed elements (non-ATS): 2242 (ATS/CMP UI skipped: 767); working in both unblocked visits: 1965 / 2242 (87.6%)
- links working in both unblocked visits: 474 / 746 (63.5%)

| signal | sites | cases |
|---|---|---|
| element stops working under block | 111 / 746 (14.9%) | 158 |
| link stops navigating under block | 38 / 746 (5.1%) | 38 |
| new non-ATS error under block | 128 / 746 (17.2%) | 193 |
| any functional (element or link) | 145 / 746 (19.4%) | 196 |

| functional sites restored by `fixed` (all cases) | 39 / 145 (26.9%) |
|---|---|

| how an element case fails | cases |
|---|---|
| element_missing | 120 / 158 (75.9%) |
| no_handler | 26 / 158 (16.5%) |
| handler_no_effect | 12 / 158 (7.6%) |

| type (functional cases) | cases |
|---|---|
| F4 | 126 / 196 (64.3%) |
| F1 | 38 / 196 (19.4%) |
| F6 | 21 / 196 (10.7%) |
| unclassified | 10 / 196 (5.1%) |
| F2 | 4 / 196 (2.0%) |

| type (init errors) | cases |
|---|---|
| unclassified | 103 / 193 (53.4%) |
| F3 | 69 / 193 (35.8%) |
| F2 | 30 / 193 (15.5%) |

- init errors from cross-origin scripts: 115 / 193 (59.6%)

## Functional cases

- 1027kord.com [element/element_missing] F4 fixed=no :: body|||           :: dist/desktop/main.bundle.b9a8229320d49439c0174e8c8bbe85da.js 
- 12thman.com [link/] F1 fixed=no :: https://12thman.com/promotions ::  
- 13wham.com [element/element_missing] F4 fixed=no :: input||dd-widget-input-field-textarea| :: https://deeperdive.ai/askMeWidget.js 
- 13wham.com [element/element_missing] F4 fixed=no :: button||dd-widget-input-send-button| :: https://deeperdive.ai/askMeWidget.js 
- 13wham.com [element/element_missing] F4 fixed=no :: div||dd-widget-question-container| :: https://deeperdive.ai/askMeWidget.js 
- 3dzip.info [link/] F1 fixed=restores :: https://3dzip.info/scenes/ ::  
- 961thebreeze.com [element/element_missing] F4 fixed=no :: body|||           :: dist/desktop/main.bundle.b9a8229320d49439c0174e8c8bbe85da.js 
- 973thedawg.com [element/element_missing] F4 fixed=no :: body|||           :: dist/desktop/main.bundle.b9a8229320d49439c0174e8c8bbe85da.js 
- abc.go.com [element/no_handler] F6 fixed=no :: body|||   :: cd708-release-9.39.2.9.4.352/client/abc-com/7553-40627eb7.js 
- abc13.com [link/] F1 fixed=restores :: https://abc13.com/watch/live/ ::  
- absa.co.za [element/element_missing] F4 fixed=restores :: body||page-personal|                    ::  
- agrieuro.com [element/element_missing] F4 fixed=restores :: body|||                                    ::  
- alfalfalfa.com [element/element_missing] F6 fixed=no :: video|ap-player_html5_api|vjs-tech| :: n.adpushup.com/instream/videoUtils-b89718e1-1763630796102.js 
- alfalfalfa.com [element/element_missing] F6 fixed=no :: button||vjs-play-control| :: n.adpushup.com/instream/videoUtils-b89718e1-1763630796102.js 
- alfalfalfa.com [element/element_missing] F6 fixed=no :: button||vjs-mute-control| :: n.adpushup.com/instream/videoUtils-b89718e1-1763630796102.js 
- alfalfalfa.com [element/element_missing] F6 fixed=no :: div|ap-player|video-js| :: https://cdn.adpushup.com/47179/apInstreamBundle.js 
- ariase.com [element/handler_no_effect] unclassified fixed=no :: form|optin_home|w-full|  ::  
- ariase.com [element/element_missing] F4 fixed=no :: body||ddr-ferme|         :: recaptcha/releases/HzvUlBBhftrPtgXS-eyBM8Au/recaptcha__en.js 
- asana.com [element/element_missing] F4 fixed=no :: body||page--blankPageTemplate|          :: https://j.6sc.co/6si.min.js 
- asana.com [element/no_handler] F4 fixed=no :: form||| :: https://j.6sc.co/6si.min.js 
- asana.com [element/no_handler] F4 fixed=no :: fieldset||css-wml8dr| :: https://j.6sc.co/6si.min.js 
- aussiebum.com [element/element_missing] F4 fixed=restores :: body|ab_body|home|                                                     :: https://www.aussiebum.com/public/v4/js/min/global.js 
- automoto.it [link/] F1 fixed=restores :: https://www.automoto.it/tv ::  
- baeldung.com [element/element_missing] F6 fixed=no :: button||fs-close-button| :: https://a.pub.network/baeldung-com/pubfig.engine.js 
- barstoolsports.com [element/handler_no_effect] unclassified fixed=no :: button||hidden| :: oolsports.com/_next/static/immutable/chunks/348p0biklgsne.js 
- bemad.es [link/] F1 fixed=restores :: https://www.mediasetinfinity.es/ ::  
- bever.nl [element/element_missing] F4 fixed=no :: body|||        :: bs/clientlib-application.18d6db5faf6a95d96811ff040a675cad.js 
- bg-gledai.video [element/element_missing] F4 fixed=no :: body|||    ::  
- bluebirdbanter.com [element/element_missing] F4 fixed=no :: body||_6iubkp0|                :: /www.bluebirdbanter.com/_next/static/chunks/216rzqt3_cefe.js 
- bnesim.com [element/element_missing] F6 fixed=no :: body||wf-poppins|      :: https://www.bnesim.com/framework-a28ec9bdc93ce40139f5.js 
- bongino.com [element/element_missing] F4 fixed=no :: body||d-flex|                                  ::  
- bose.co.nz [element/element_missing] F6 fixed=no :: body||modal-open|                                                    :: .static/Sites-Bose_NZ-Site/-/en_NZ/v1797347153003/js/main.js 
- bozemanskissfm.com [element/element_missing] F4 fixed=no :: body|||           :: dist/desktop/main.bundle.b9a8229320d49439c0174e8c8bbe85da.js 
- bsfuji.tv [link/] F1 fixed=no :: https://www.bsfuji.tv/top/timetable/index.html ::  
- carcareplus.jp [element/element_missing] F4 fixed=restores :: input|gsc-i-id1|gsc-input| ::  
- carcareplus.jp [element/element_missing] F4 fixed=restores :: td|gs_tti50|gsib_a| ::  
- cargames.com [element/no_handler] F6 fixed=no :: html||| :: m/pagead/managed/js/adsense/m202612100101/slotcar_library.js 
- catfootwear.com [element/element_missing] F6 fixed=no :: body||isDesktopEnvironment|                                       :: footwear_us-Site/-/default/v1797339267489/js/homepage.min.js 
- cbs12.com [element/element_missing] F4 fixed=no :: input||dd-widget-input-field-textarea| :: https://deeperdive.ai/askMeWidget.js 
- cbs12.com [element/element_missing] F4 fixed=no :: button||dd-widget-input-send-button| :: https://deeperdive.ai/askMeWidget.js 
- cbs12.com [element/element_missing] F4 fixed=no :: div||dd-widget-question-container| :: https://deeperdive.ai/askMeWidget.js 
- ccifrance-international.org [link/] F1 fixed=restores :: https://www.ccifrance-international.org/identification.html ::  
- cityam.com [element/handler_no_effect] F6 fixed=no :: form|searchform|search-form|     :: https://analytics.funnelfuel.io/js/container_GUZlPyFp.js 
- cityam.com [element/element_missing] F4 fixed=no :: video|ez-video-outstream_html5_api|vjs-tech|  ::  
- cityam.com [element/element_missing] F4 fixed=no :: video|ez-video-ez-2_html5_api|vjs-tech| :: https://go.ezodn.com/beardeddragon/iguana.js 
- cityam.com [element/element_missing] F4 fixed=no :: button||vjs-mute-control| :: https://go.ezodn.com/beardeddragon/iguana.js 
- cityam.com [element/element_missing] F4 fixed=no :: div||vjs-progress-holder| :: https://go.ezodn.com/beardeddragon/wyvern.js 
- cnycentral.com [element/element_missing] F4 fixed=no :: input||dd-widget-input-field-textarea| :: https://deeperdive.ai/askMeWidget.js 
- cnycentral.com [element/element_missing] F4 fixed=no :: button||dd-widget-input-send-button| :: https://deeperdive.ai/askMeWidget.js 
- cnycentral.com [element/element_missing] F4 fixed=no :: div||dd-widget-question-container| :: https://deeperdive.ai/askMeWidget.js 
- coinsrev.com [element/element_missing] F4 fixed=no :: body||home|                              :: https://coinsrev.com/ 
- conoscereilrischioclinico.it [link/] F1 fixed=no :: https://www.conoscereilrischioclinico.it/chi-siamo/ ::  
- corriereadriatico.it [element/element_missing] F4 fixed=no :: body||home|                                                   ::  
- dafontvn.com [link/] F1 fixed=restores :: https://dafont.vn/shop/ ::  
- dailycaller.com [element/handler_no_effect] unclassified fixed=no :: div|homepageVidBarHolder|documentaries|                   :: https://dailycaller.com/dist/main.js 
- dhl.de [element/no_handler] F4 fixed=no :: body|||                   ::  
- discover-sharm.com [link/] F1 fixed=no :: https://www.discover-sharm.com/excursions/ ::  
- doci.pl [element/handler_no_effect] unclassified fixed=no :: body|view-search|| ::  
- duniailkom.com [element/element_missing] F4 fixed=restores :: body|blog|home|                                                     :: https://www.duniailkom.com/ 
- dzonline.de [link/] F1 fixed=no :: https://www.dzonline.de/dz/duelmen2 ::  
