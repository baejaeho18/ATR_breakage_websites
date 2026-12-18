# ATS case catalog (v4, interim)

- sites with usable vanilla (cdp) and block visits: 4,156
- sites where at least one ATS request is blocked: 3,875 / 4,156 (93.2%)
- sites where at least one ATS script is blocked: 3,728 / 4,156 (89.7%)
- sites where non-ATS code depends on a blocked ATS (reads an undefined ATS global, waits on load/error of a blocked script, or throws naming an ATS global): 2,811 / 4,156 (67.6%)
- labelled sites (cdp and ext agree, see all.md): 4,037; blocked but no breakage (P15 only): 1,948 / 4,037 (48.3%)

## 1. What is blocked

| request type | blocked requests |
|---|---|
| script | 33,763 / 61,270 (55.1%) |
| fetch | 9,951 / 61,270 (16.2%) |
| xhr | 5,781 / 61,270 (9.4%) |
| ping | 4,947 / 61,270 (8.1%) |
| image | 4,516 / 61,270 (7.4%) |
| document | 1,201 / 61,270 (2.0%) |
| stylesheet | 624 / 61,270 (1.0%) |
| other | 478 / 61,270 (0.8%) |
| font | 6 / 61,270 (0.0%) |
| media | 3 / 61,270 (0.0%) |

| category | blocked requests |
|---|---|
| tracking | 47,168 / 61,270 (77.0%) |
| ads | 14,102 / 61,270 (23.0%) |

| blocked domain (top 30) | sites |
|---|---|
| googletagmanager.com | 2,731 / 4,156 (65.7%) |
| doubleclick.net | 989 / 4,156 (23.8%) |
| cloudflareinsights.com | 837 / 4,156 (20.1%) |
| googlesyndication.com | 798 / 4,156 (19.2%) |
| google-analytics.com | 450 / 4,156 (10.8%) |
| scorecardresearch.com | 371 / 4,156 (8.9%) |
| googleapis.com | 328 / 4,156 (7.9%) |
| amazon-adsystem.com | 324 / 4,156 (7.8%) |
| chartbeat.com | 302 / 4,156 (7.3%) |
| google.com | 279 / 4,156 (6.7%) |
| facebook.net | 273 / 4,156 (6.6%) |
| permutive.app | 234 / 4,156 (5.6%) |
| taboola.com | 214 / 4,156 (5.1%) |
| blueconic.net | 214 / 4,156 (5.1%) |
| amazonaws.com | 194 / 4,156 (4.7%) |
| bqstreamer.com | 190 / 4,156 (4.6%) |
| rubiconproject.com | 185 / 4,156 (4.5%) |
| htlbid.com | 169 / 4,156 (4.1%) |
| clarity.ms | 166 / 4,156 (4.0%) |
| ketchcdn.com | 163 / 4,156 (3.9%) |
| cxense.com | 150 / 4,156 (3.6%) |
| yandex.ru | 142 / 4,156 (3.4%) |
| minutemediacdn.com | 139 / 4,156 (3.3%) |
| adobedtm.com | 137 / 4,156 (3.3%) |
| typekit.net | 130 / 4,156 (3.1%) |
| optable.co | 128 / 4,156 (3.1%) |
| liadm.com | 125 / 4,156 (3.0%) |
| youtube.com | 117 / 4,156 (2.8%) |
| truescuba.com | 115 / 4,156 (2.8%) |
| sentry.io | 113 / 4,156 (2.7%) |

## 2. Who loads the blocked scripts (immediate loader of each blocked script request)

| loader | blocked script requests | sites |
|---|---|---|
| page/1p | 21,240 / 33,763 (62.9%) | 3,451 / 4,156 (83.0%) |
| 3p (non-ATS) | 5,897 / 33,763 (17.5%) | 1,784 / 4,156 (42.9%) |
| 1p script | 2,744 / 33,763 (8.1%) | 626 / 4,156 (15.1%) |
| other ATS | 1,652 / 33,763 (4.9%) | 516 / 4,156 (12.4%) |
| CMP | 1,107 / 33,763 (3.3%) | 158 / 4,156 (3.8%) |
| unknown | 988 / 33,763 (2.9%) | 110 / 4,156 (2.6%) |
| tag manager | 135 / 33,763 (0.4%) | 23 / 4,156 (0.6%) |

Same, measured in the vanilla visit (provenance of the scripts that block mode blocks):

| loader in vanilla | blocked script requests | sites |
|---|---|---|
| page/1p | 10,216 / 16,270 (62.8%) | 2,383 / 4,156 (57.3%) |
| other ATS | 2,300 / 16,270 (14.1%) | 772 / 4,156 (18.6%) |
| 1p script | 1,511 / 16,270 (9.3%) | 342 / 4,156 (8.2%) |
| CMP | 1,031 / 16,270 (6.3%) | 157 / 4,156 (3.8%) |
| 3p (non-ATS) | 851 / 16,270 (5.2%) | 265 / 4,156 (6.4%) |
| tag manager | 225 / 16,270 (1.4%) | 73 / 4,156 (1.8%) |
| unknown | 136 / 16,270 (0.8%) | 83 / 4,156 (2.0%) |

| ATS ancestors above a blocked script (vanilla chain) | blocked script requests |
|---|---|
| 0 | 12,342 / 16,270 (75.9%) |
| 1 | 2,872 / 16,270 (17.7%) |
| 2 | 677 / 16,270 (4.2%) |
| 3+ | 379 / 16,270 (2.3%) |

- sites where a blocked script, in the vanilla visit, loads non-ATS code (collateral: never loads under block): 1,165 / 4,156 (28.0%)

| collateral non-ATS domain (top 20) | sites |
|---|---|
| privacymanager.io | 166 / 4,156 (4.0%) |
| mrf.io | 103 / 4,156 (2.5%) |
| yastatic.net | 62 / 4,156 (1.5%) |
| cookielaw.org | 56 / 4,156 (1.3%) |
| ocmthood.com | 52 / 4,156 (1.3%) |
| 152media-ssp.com | 47 / 4,156 (1.1%) |
| google.com | 43 / 4,156 (1.0%) |
| yimg.jp | 40 / 4,156 (1.0%) |
| sbgi.net | 34 / 4,156 (0.8%) |
| googleapis.com | 31 / 4,156 (0.7%) |
| rtbwise.com | 30 / 4,156 (0.7%) |
| deeperdive.ai | 29 / 4,156 (0.7%) |
| cookiebot.com | 27 / 4,156 (0.6%) |
| cloudfront.net | 24 / 4,156 (0.6%) |
| inmobi.com | 24 / 4,156 (0.6%) |
| jsdelivr.net | 24 / 4,156 (0.6%) |
| mantis-intelligence.com | 23 / 4,156 (0.6%) |
| mail.ru | 21 / 4,156 (0.5%) |
| hs-scripts.com | 19 / 4,156 (0.5%) |
| consentmanager.net | 19 / 4,156 (0.5%) |

## 3. Non-ATS code that depends on a blocked ATS

| evidence kind | occurrences |
|---|---|
| global_read | 13,689 / 19,402 (70.6%) |
| load_handler | 5,702 / 19,402 (29.4%) |
| error | 11 / 19,402 (0.1%) |

| ATS global read undefined or named in an error (top 20) | sites |
|---|---|
| googletag | 1,198 / 4,156 (28.8%) |
| __gpp | 825 / 4,156 (19.9%) |
| __tcfapi | 652 / 4,156 (15.7%) |
| __uspapi | 508 / 4,156 (12.2%) |
| OneTrust | 486 / 4,156 (11.7%) |
| gtag | 445 / 4,156 (10.7%) |
| adsbygoogle | 430 / 4,156 (10.3%) |
| ga | 424 / 4,156 (10.2%) |
| pbjs | 350 / 4,156 (8.4%) |
| _comscore | 341 / 4,156 (8.2%) |
| fbq | 332 / 4,156 (8.0%) |
| _fbq | 291 / 4,156 (7.0%) |
| clarity | 251 / 4,156 (6.0%) |
| google_tag_manager | 216 / 4,156 (5.2%) |
| apstag | 192 / 4,156 (4.6%) |
| newrelic | 170 / 4,156 (4.1%) |
| ym | 162 / 4,156 (3.9%) |
| chartbeat | 159 / 4,156 (3.8%) |
| NREUM | 158 / 4,156 (3.8%) |
| _sf_async_config | 150 / 4,156 (3.6%) |

## 4. Breakage cases by pattern

A case is one (site, signal) from the label. Pattern is assigned from evidence in the block visit (see catalog_ats.py). Restoration columns are over the cases that are in the real-time evaluation set (eval.jsonl).

| pattern | cases | sites | first: load / settle·scrolled / interaction | restored: fixed | stub | late | shadow swap | any tactic |
|---|---|---|---|---|---|---|---|---|
| P1 페이지 가림(anti-flicker)이 풀리지 않음 | 4 / 3,026 (0.1%) | 2 / 1,862 (0.1%) | 2 / 2 / 0 | 2 / 2 (100.0%) | 2 / 2 (100.0%) | 0 / 2 (0.0%) | 2 / 2 (100.0%) | 2 / 2 (100.0%) |
| P2 동의(CMP) 신호·UI 의존 (weak 2) | 6 / 3,026 (0.2%) | 6 / 1,862 (0.3%) | 2 / 4 / 0 | 2 / 5 (40.0%) | 2 / 5 (40.0%) | 2 / 5 (40.0%) | 3 / 5 (60.0%) | 3 / 5 (60.0%) |
| P3 레이아웃·광고 자리 의존 | 742 / 3,026 (24.5%) | 469 / 1,862 (25.2%) | 262 / 480 / 0 | 229 / 582 (39.3%) | 251 / 582 (43.1%) | 202 / 582 (34.7%) | 400 / 582 (68.7%) | 431 / 582 (74.1%) |
| P4 ATS 전역 미정의로 초기화 중단 (weak 115) | 161 / 3,026 (5.3%) | 161 / 1,862 (8.6%) | 0 / 0 / 161 | 23 / 124 (18.5%) | 11 / 124 (8.9%) | 76 / 124 (61.3%) | 91 / 124 (73.4%) | 99 / 124 (79.8%) |
| P5 로드 콜백 사슬 (onload/require) (weak 103) | 109 / 3,026 (3.6%) | 109 / 1,862 (5.9%) | 0 / 0 / 109 | 15 / 81 (18.5%) | 7 / 81 (8.6%) | 39 / 81 (48.1%) | 48 / 81 (59.3%) | 50 / 81 (61.7%) |
| P6 ATS 로더(태그 매니저·광고 로더) 하위 트리 소실 | 250 / 3,026 (8.3%) | 241 / 1,862 (12.9%) | 94 / 93 / 63 | 70 / 182 (38.5%) | 54 / 182 (29.7%) | 86 / 182 (47.3%) | 115 / 182 (63.2%) | 124 / 182 (68.1%) |
| P7 추적과 기능이 한 스크립트·호스트에 섞임 | 99 / 3,026 (3.3%) | 99 / 1,862 (5.3%) | 0 / 0 / 99 | 9 / 84 (10.7%) | 4 / 84 (4.8%) | 54 / 84 (64.3%) | 61 / 84 (72.6%) | 62 / 84 (73.8%) |
| P8 ATS 응답 데이터 의존 (weak 38) | 75 / 3,026 (2.5%) | 72 / 1,862 (3.9%) | 27 / 22 / 26 | 13 / 54 (24.1%) | 14 / 54 (25.9%) | 32 / 54 (59.3%) | 36 / 54 (66.7%) | 38 / 54 (70.4%) |
| P9 앱 부팅(하이드레이션) 중단 | 1 / 3,026 (0.0%) | 1 / 1,862 (0.1%) | 0 / 0 / 1 | – | – | – | – | – |
| P10 링크 이동이 추적에 걸림 | 157 / 3,026 (5.2%) | 157 / 1,862 (8.4%) | 0 / 0 / 157 | 45 / 112 (40.2%) | 49 / 112 (43.8%) | 44 / 112 (39.3%) | 42 / 112 (37.5%) | 63 / 112 (56.2%) |
| P11 폼 제출이 추적에 걸림 | 4 / 3,026 (0.1%) | 4 / 1,862 (0.2%) | 0 / 0 / 4 | 2 / 3 (66.7%) | 1 / 3 (33.3%) | 1 / 3 (33.3%) | 2 / 3 (66.7%) | 2 / 3 (66.7%) |
| P12 클릭 핸들러 중간 throw | 20 / 3,026 (0.7%) | 20 / 1,862 (1.1%) | 0 / 0 / 20 | 3 / 17 (17.6%) | 1 / 17 (5.9%) | 13 / 17 (76.5%) | 12 / 17 (70.6%) | 14 / 17 (82.4%) |
| P13 광고 SDK에 묶인 미디어 재생 | 76 / 3,026 (2.5%) | 76 / 1,862 (4.1%) | 16 / 60 / 0 | 23 / 58 (39.7%) | 18 / 58 (31.0%) | 18 / 58 (31.0%) | 35 / 58 (60.3%) | 35 / 58 (60.3%) |
| P16 콘솔 에러만 남음 | 337 / 3,026 (11.1%) | 337 / 1,862 (18.1%) | 337 / 0 / 0 | – | – | – | – | – |
| P17 정적 자원(이미지·폰트·임베드) 누락 | 574 / 3,026 (19.0%) | 521 / 1,862 (28.0%) | 257 / 317 / 0 | 181 / 435 (41.6%) | 196 / 435 (45.1%) | 193 / 435 (44.4%) | 298 / 435 (68.5%) | 308 / 435 (70.8%) |
| P18 느려짐 (타임아웃 대기) | 239 / 3,026 (7.9%) | 239 / 1,862 (12.8%) | 161 / 78 / 0 | 148 / 182 (81.3%) | 138 / 182 (75.8%) | 136 / 182 (74.7%) | 156 / 182 (85.7%) | 168 / 182 (92.3%) |
| P19 광고 차단 감지 벽 | 106 / 3,026 (3.5%) | 106 / 1,862 (5.7%) | 70 / 36 / 0 | 37 / 80 (46.2%) | 63 / 80 (78.8%) | 13 / 80 (16.2%) | 66 / 80 (82.5%) | 68 / 80 (85.0%) |
| P20 문서·이동 자체 차단 | 24 / 3,026 (0.8%) | 24 / 1,862 (1.3%) | 24 / 0 / 0 | 10 / 19 (52.6%) | 13 / 19 (68.4%) | 9 / 19 (47.4%) | 13 / 19 (68.4%) | 17 / 19 (89.5%) |
| P? 증거 부족 (기능 깨짐, 원인 미확정) (weak 42) | 42 / 3,026 (1.4%) | 42 / 1,862 (2.3%) | 0 / 0 / 42 | 11 / 37 (29.7%) | 9 / 37 (24.3%) | 26 / 37 (70.3%) | 23 / 37 (62.2%) | 30 / 37 (81.1%) |

- cases: 3,026 on 1,862 broken sites

## 5. Signal × pattern

| signal | P1 | P2 | P3 | P4 | P5 | P6 | P7 | P8 | P9 | P10 | P11 | P12 | P13 | P16 | P17 | P18 | P19 | P20 | P? |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C_content |  |  |  |  |  | 152 |  | 40 |  |  |  |  |  |  |  |  |  |  |  |
| E_error |  |  |  |  |  |  |  |  |  |  |  |  |  | 337 |  |  |  |  |  |
| F_func |  |  |  | 161 | 109 | 63 | 99 | 26 | 1 | 157 | 4 | 20 |  |  |  |  |  |  | 42 |
| G_gate | 2 | 2 |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 106 |  |  |
| L_placeholder |  |  |  |  |  | 35 |  | 9 |  |  |  |  |  |  |  |  |  |  |  |
| M_embeds |  | 4 |  |  |  |  |  |  |  |  |  |  |  |  | 193 |  |  |  |  |
| M_images |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 200 |  |  |  |  |
| M_media |  |  |  |  |  |  |  |  |  |  |  |  | 76 |  | 138 |  |  |  |  |
| N_nav |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 24 |  |
| P_perf |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 239 |  |  |  |
| V_blank | 2 |  | 93 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| V_fonts |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 43 |  |  |  |  |
| V_layout |  |  | 394 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| V_pixels |  |  | 255 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
