# ATS case catalog (v4, interim)

- sites with usable vanilla (cdp) and block visits: 5,447
- sites where at least one ATS request is blocked: 5,093 / 5,447 (93.5%)
- sites where at least one ATS script is blocked: 4,911 / 5,447 (90.2%)
- sites where non-ATS code depends on a blocked ATS (reads an undefined ATS global, waits on load/error of a blocked script, or throws naming an ATS global): 3,693 / 5,447 (67.8%)
- labelled sites (cdp and ext agree, see all.md): 5,286; blocked but no breakage (P15 only): 2,671 / 5,286 (50.5%)

## 1. What is blocked

| request type | blocked requests |
|---|---|
| script | 44,075 / 79,444 (55.5%) |
| fetch | 12,619 / 79,444 (15.9%) |
| xhr | 7,636 / 79,444 (9.6%) |
| ping | 6,403 / 79,444 (8.1%) |
| image | 5,756 / 79,444 (7.2%) |
| document | 1,646 / 79,444 (2.1%) |
| stylesheet | 815 / 79,444 (1.0%) |
| other | 485 / 79,444 (0.6%) |
| font | 6 / 79,444 (0.0%) |
| media | 3 / 79,444 (0.0%) |

| category | blocked requests |
|---|---|
| tracking | 60,900 / 79,444 (76.7%) |
| ads | 18,544 / 79,444 (23.3%) |

| blocked domain (top 30) | sites |
|---|---|
| googletagmanager.com | 3,584 / 5,447 (65.8%) |
| doubleclick.net | 1,289 / 5,447 (23.7%) |
| cloudflareinsights.com | 1,121 / 5,447 (20.6%) |
| googlesyndication.com | 1,058 / 5,447 (19.4%) |
| google-analytics.com | 604 / 5,447 (11.1%) |
| scorecardresearch.com | 497 / 5,447 (9.1%) |
| amazon-adsystem.com | 430 / 5,447 (7.9%) |
| googleapis.com | 415 / 5,447 (7.6%) |
| chartbeat.com | 398 / 5,447 (7.3%) |
| google.com | 363 / 5,447 (6.7%) |
| facebook.net | 355 / 5,447 (6.5%) |
| permutive.app | 293 / 5,447 (5.4%) |
| blueconic.net | 278 / 5,447 (5.1%) |
| taboola.com | 277 / 5,447 (5.1%) |
| amazonaws.com | 256 / 5,447 (4.7%) |
| bqstreamer.com | 249 / 5,447 (4.6%) |
| rubiconproject.com | 247 / 5,447 (4.5%) |
| htlbid.com | 231 / 5,447 (4.2%) |
| clarity.ms | 220 / 5,447 (4.0%) |
| ketchcdn.com | 214 / 5,447 (3.9%) |
| adobedtm.com | 186 / 5,447 (3.4%) |
| minutemediacdn.com | 184 / 5,447 (3.4%) |
| yandex.ru | 174 / 5,447 (3.2%) |
| cxense.com | 173 / 5,447 (3.2%) |
| optable.co | 171 / 5,447 (3.1%) |
| liadm.com | 168 / 5,447 (3.1%) |
| typekit.net | 168 / 5,447 (3.1%) |
| youtube.com | 150 / 5,447 (2.8%) |
| truescuba.com | 149 / 5,447 (2.7%) |
| newrelic.com | 141 / 5,447 (2.6%) |

## 2. Who loads the blocked scripts (immediate loader of each blocked script request)

| loader | blocked script requests | sites |
|---|---|---|
| page/1p | 27,652 / 44,075 (62.7%) | 4,519 / 5,447 (83.0%) |
| 3p (non-ATS) | 7,675 / 44,075 (17.4%) | 2,366 / 5,447 (43.4%) |
| 1p script | 3,710 / 44,075 (8.4%) | 843 / 5,447 (15.5%) |
| other ATS | 2,318 / 44,075 (5.3%) | 682 / 5,447 (12.5%) |
| unknown | 1,290 / 44,075 (2.9%) | 148 / 5,447 (2.7%) |
| CMP | 1,271 / 44,075 (2.9%) | 186 / 5,447 (3.4%) |
| tag manager | 159 / 44,075 (0.4%) | 26 / 5,447 (0.5%) |

Same, measured in the vanilla visit (provenance of the scripts that block mode blocks):

| loader in vanilla | blocked script requests | sites |
|---|---|---|
| page/1p | 13,183 / 21,231 (62.1%) | 3,092 / 5,447 (56.8%) |
| other ATS | 3,135 / 21,231 (14.8%) | 1,015 / 5,447 (18.6%) |
| 1p script | 2,117 / 21,231 (10.0%) | 471 / 5,447 (8.6%) |
| CMP | 1,192 / 21,231 (5.6%) | 186 / 5,447 (3.4%) |
| 3p (non-ATS) | 1,107 / 21,231 (5.2%) | 337 / 5,447 (6.2%) |
| tag manager | 266 / 21,231 (1.3%) | 90 / 5,447 (1.7%) |
| unknown | 231 / 21,231 (1.1%) | 124 / 5,447 (2.3%) |

| ATS ancestors above a blocked script (vanilla chain) | blocked script requests |
|---|---|
| 0 | 16,037 / 21,231 (75.5%) |
| 1 | 3,730 / 21,231 (17.6%) |
| 2 | 1,068 / 21,231 (5.0%) |
| 3+ | 396 / 21,231 (1.9%) |

- sites where a blocked script, in the vanilla visit, loads non-ATS code (collateral: never loads under block): 1,531 / 5,447 (28.1%)

| collateral non-ATS domain (top 20) | sites |
|---|---|
| privacymanager.io | 215 / 5,447 (3.9%) |
| mrf.io | 136 / 5,447 (2.5%) |
| yastatic.net | 79 / 5,447 (1.5%) |
| cookielaw.org | 70 / 5,447 (1.3%) |
| 152media-ssp.com | 63 / 5,447 (1.2%) |
| ocmthood.com | 63 / 5,447 (1.2%) |
| google.com | 51 / 5,447 (0.9%) |
| sbgi.net | 49 / 5,447 (0.9%) |
| yimg.jp | 48 / 5,447 (0.9%) |
| googleapis.com | 37 / 5,447 (0.7%) |
| deeperdive.ai | 36 / 5,447 (0.7%) |
| cookiebot.com | 36 / 5,447 (0.7%) |
| rtbwise.com | 35 / 5,447 (0.6%) |
| cloudfront.net | 32 / 5,447 (0.6%) |
| hs-scripts.com | 32 / 5,447 (0.6%) |
| inmobi.com | 31 / 5,447 (0.6%) |
| mail.ru | 30 / 5,447 (0.6%) |
| jsdelivr.net | 29 / 5,447 (0.5%) |
| mantis-intelligence.com | 29 / 5,447 (0.5%) |
| consentmanager.net | 24 / 5,447 (0.4%) |

## 3. Non-ATS code that depends on a blocked ATS

| evidence kind | occurrences |
|---|---|
| global_read | 18,559 / 25,946 (71.5%) |
| load_handler | 7,367 / 25,946 (28.4%) |
| error | 20 / 25,946 (0.1%) |

| ATS global read undefined or named in an error (top 20) | sites |
|---|---|
| googletag | 1,574 / 5,447 (28.9%) |
| __gpp | 1,109 / 5,447 (20.4%) |
| __tcfapi | 853 / 5,447 (15.7%) |
| __uspapi | 683 / 5,447 (12.5%) |
| OneTrust | 639 / 5,447 (11.7%) |
| gtag | 586 / 5,447 (10.8%) |
| adsbygoogle | 585 / 5,447 (10.7%) |
| ga | 557 / 5,447 (10.2%) |
| _comscore | 463 / 5,447 (8.5%) |
| pbjs | 458 / 5,447 (8.4%) |
| fbq | 439 / 5,447 (8.1%) |
| _fbq | 385 / 5,447 (7.1%) |
| clarity | 335 / 5,447 (6.2%) |
| google_tag_manager | 281 / 5,447 (5.2%) |
| apstag | 273 / 5,447 (5.0%) |
| newrelic | 224 / 5,447 (4.1%) |
| ym | 214 / 5,447 (3.9%) |
| chartbeat | 210 / 5,447 (3.9%) |
| NREUM | 208 / 5,447 (3.8%) |
| _sf_async_config | 205 / 5,447 (3.8%) |

## 4. Breakage cases by pattern

A case is one (site, signal) from the label. Pattern is assigned from evidence in the block visit (see catalog_ats.py). Restoration columns are over the cases that are in the real-time evaluation set (eval.jsonl).

| pattern | cases | sites | first: load / settle·scrolled / interaction | restored: fixed | stub | late | shadow swap | any tactic |
|---|---|---|---|---|---|---|---|---|
| P1 페이지 가림(anti-flicker)이 풀리지 않음 | 4 / 3,799 (0.1%) | 2 / 2,315 (0.1%) | 2 / 2 / 0 | 2 / 2 (100.0%) | 2 / 2 (100.0%) | 0 / 2 (0.0%) | 2 / 2 (100.0%) | 2 / 2 (100.0%) |
| P2 동의(CMP) 신호·UI 의존 (weak 2) | 6 / 3,799 (0.2%) | 6 / 2,315 (0.3%) | 2 / 4 / 0 | 2 / 5 (40.0%) | 2 / 5 (40.0%) | 2 / 5 (40.0%) | 3 / 5 (60.0%) | 3 / 5 (60.0%) |
| P3 레이아웃·광고 자리 의존 | 961 / 3,799 (25.3%) | 606 / 2,315 (26.2%) | 349 / 612 / 0 | 319 / 799 (39.9%) | 352 / 799 (44.1%) | 255 / 799 (31.9%) | 549 / 799 (68.7%) | 584 / 799 (73.1%) |
| P4 ATS 전역 미정의로 초기화 중단 (weak 159) | 216 / 3,799 (5.7%) | 216 / 2,315 (9.3%) | 0 / 0 / 216 | 45 / 177 (25.4%) | 19 / 177 (10.7%) | 114 / 177 (64.4%) | 133 / 177 (75.1%) | 146 / 177 (82.5%) |
| P5 로드 콜백 사슬 (onload/require) (weak 144) | 155 / 3,799 (4.1%) | 155 / 2,315 (6.7%) | 0 / 0 / 155 | 22 / 125 (17.6%) | 11 / 125 (8.8%) | 62 / 125 (49.6%) | 77 / 125 (61.6%) | 79 / 125 (63.2%) |
| P6 ATS 로더(태그 매니저·광고 로더) 하위 트리 소실 | 319 / 3,799 (8.4%) | 308 / 2,315 (13.3%) | 119 / 119 / 81 | 97 / 251 (38.6%) | 76 / 251 (30.3%) | 124 / 251 (49.4%) | 159 / 251 (63.3%) | 172 / 251 (68.5%) |
| P7 추적과 기능이 한 스크립트·호스트에 섞임 | 122 / 3,799 (3.2%) | 122 / 2,315 (5.3%) | 0 / 0 / 122 | 11 / 107 (10.3%) | 6 / 107 (5.6%) | 68 / 107 (63.6%) | 78 / 107 (72.9%) | 81 / 107 (75.7%) |
| P8 ATS 응답 데이터 의존 (weak 45) | 92 / 3,799 (2.4%) | 88 / 2,315 (3.8%) | 31 / 30 / 31 | 20 / 71 (28.2%) | 20 / 71 (28.2%) | 40 / 71 (56.3%) | 48 / 71 (67.6%) | 52 / 71 (73.2%) |
| P9 앱 부팅(하이드레이션) 중단 | 1 / 3,799 (0.0%) | 1 / 2,315 (0.0%) | 0 / 0 / 1 | – | – | – | – | – |
| P10 링크 이동이 추적에 걸림 | 26 / 3,799 (0.7%) | 26 / 2,315 (1.1%) | 0 / 0 / 26 | 13 / 20 (65.0%) | 12 / 20 (60.0%) | 14 / 20 (70.0%) | 17 / 20 (85.0%) | 17 / 20 (85.0%) |
| P11 폼 제출이 추적에 걸림 | 8 / 3,799 (0.2%) | 8 / 2,315 (0.3%) | 0 / 0 / 8 | 2 / 7 (28.6%) | 1 / 7 (14.3%) | 2 / 7 (28.6%) | 4 / 7 (57.1%) | 5 / 7 (71.4%) |
| P12 클릭 핸들러 중간 throw | 38 / 3,799 (1.0%) | 38 / 2,315 (1.6%) | 0 / 0 / 38 | 4 / 35 (11.4%) | 4 / 35 (11.4%) | 26 / 35 (74.3%) | 27 / 35 (77.1%) | 31 / 35 (88.6%) |
| P13 광고 SDK에 묶인 미디어 재생 | 98 / 3,799 (2.6%) | 98 / 2,315 (4.2%) | 21 / 77 / 0 | 29 / 80 (36.2%) | 24 / 80 (30.0%) | 23 / 80 (28.8%) | 48 / 80 (60.0%) | 48 / 80 (60.0%) |
| P16 콘솔 에러만 남음 | 458 / 3,799 (12.1%) | 458 / 2,315 (19.8%) | 458 / 0 / 0 | – | – | – | – | – |
| P17 정적 자원(이미지·폰트·임베드) 누락 | 753 / 3,799 (19.8%) | 677 / 2,315 (29.2%) | 333 / 420 / 0 | 263 / 612 (43.0%) | 284 / 612 (46.4%) | 277 / 612 (45.3%) | 427 / 612 (69.8%) | 440 / 612 (71.9%) |
| P18 느려짐 (타임아웃 대기) | 316 / 3,799 (8.3%) | 316 / 2,315 (13.7%) | 211 / 105 / 0 | 205 / 257 (79.8%) | 195 / 257 (75.9%) | 194 / 257 (75.5%) | 214 / 257 (83.3%) | 235 / 257 (91.4%) |
| P19 광고 차단 감지 벽 | 144 / 3,799 (3.8%) | 144 / 2,315 (6.2%) | 96 / 48 / 0 | 60 / 118 (50.8%) | 96 / 118 (81.4%) | 19 / 118 (16.1%) | 101 / 118 (85.6%) | 103 / 118 (87.3%) |
| P20 문서·이동 자체 차단 | 31 / 3,799 (0.8%) | 31 / 2,315 (1.3%) | 31 / 0 / 0 | 13 / 26 (50.0%) | 15 / 26 (57.7%) | 13 / 26 (50.0%) | 15 / 26 (57.7%) | 21 / 26 (80.8%) |
| P? 증거 부족 (기능 깨짐, 원인 미확정) (weak 51) | 51 / 3,799 (1.3%) | 51 / 2,315 (2.2%) | 0 / 0 / 51 | 13 / 46 (28.3%) | 12 / 46 (26.1%) | 33 / 46 (71.7%) | 30 / 46 (65.2%) | 38 / 46 (82.6%) |

- cases: 3,799 on 2,315 broken sites

## 5. Signal × pattern

| signal | P1 | P2 | P3 | P4 | P5 | P6 | P7 | P8 | P9 | P10 | P11 | P12 | P13 | P16 | P17 | P18 | P19 | P20 | P? |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C_content |  |  |  |  |  | 194 |  | 48 |  |  |  |  |  |  |  |  |  |  |  |
| E_error |  |  |  |  |  |  |  |  |  |  |  |  |  | 458 |  |  |  |  |  |
| F_func |  |  |  | 216 | 155 | 81 | 122 | 31 | 1 | 26 | 8 | 38 |  |  |  |  |  |  | 51 |
| G_gate | 2 | 2 |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 144 |  |  |
| L_placeholder |  |  |  |  |  | 44 |  | 13 |  |  |  |  |  |  |  |  |  |  |  |
| M_embeds |  | 4 |  |  |  |  |  |  |  |  |  |  |  |  | 247 |  |  |  |  |
| M_images |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 273 |  |  |  |  |
| M_media |  |  |  |  |  |  |  |  |  |  |  |  | 98 |  | 183 |  |  |  |  |
| N_nav |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 31 |  |
| P_perf |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 316 |  |  |  |
| V_blank | 2 |  | 129 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| V_fonts |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 50 |  |  |  |  |
| V_layout |  |  | 514 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| V_pixels |  |  | 318 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
