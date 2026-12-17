# ATS case catalog (v4, interim)

- sites with usable vanilla (cdp) and block visits: 3,347
- sites where at least one ATS request is blocked: 3,123 / 3,347 (93.3%)
- sites where at least one ATS script is blocked: 2,993 / 3,347 (89.4%)
- sites where non-ATS code depends on a blocked ATS (reads an undefined ATS global, waits on load/error of a blocked script, or throws naming an ATS global): 2,280 / 3,347 (68.1%)
- labelled sites (cdp and ext agree, see all.md): 3,260; blocked but no breakage (P15 only): 1,598 / 3,260 (49.0%)

## 1. What is blocked

| request type | blocked requests |
|---|---|
| script | 27,001 / 49,593 (54.4%) |
| fetch | 8,060 / 49,593 (16.3%) |
| xhr | 4,779 / 49,593 (9.6%) |
| ping | 4,032 / 49,593 (8.1%) |
| image | 3,754 / 49,593 (7.6%) |
| document | 985 / 49,593 (2.0%) |
| stylesheet | 500 / 49,593 (1.0%) |
| other | 475 / 49,593 (1.0%) |
| font | 6 / 49,593 (0.0%) |
| media | 1 / 49,593 (0.0%) |

| category | blocked requests |
|---|---|
| tracking | 38,195 / 49,593 (77.0%) |
| ads | 11,398 / 49,593 (23.0%) |

| blocked domain (top 30) | sites |
|---|---|
| googletagmanager.com | 2,191 / 3,347 (65.5%) |
| doubleclick.net | 800 / 3,347 (23.9%) |
| cloudflareinsights.com | 665 / 3,347 (19.9%) |
| googlesyndication.com | 660 / 3,347 (19.7%) |
| google-analytics.com | 357 / 3,347 (10.7%) |
| scorecardresearch.com | 306 / 3,347 (9.1%) |
| amazon-adsystem.com | 264 / 3,347 (7.9%) |
| googleapis.com | 261 / 3,347 (7.8%) |
| chartbeat.com | 246 / 3,347 (7.3%) |
| google.com | 228 / 3,347 (6.8%) |
| facebook.net | 212 / 3,347 (6.3%) |
| permutive.app | 192 / 3,347 (5.7%) |
| taboola.com | 174 / 3,347 (5.2%) |
| blueconic.net | 171 / 3,347 (5.1%) |
| amazonaws.com | 157 / 3,347 (4.7%) |
| bqstreamer.com | 155 / 3,347 (4.6%) |
| rubiconproject.com | 154 / 3,347 (4.6%) |
| htlbid.com | 134 / 3,347 (4.0%) |
| ketchcdn.com | 132 / 3,347 (3.9%) |
| clarity.ms | 130 / 3,347 (3.9%) |
| yandex.ru | 117 / 3,347 (3.5%) |
| cxense.com | 117 / 3,347 (3.5%) |
| minutemediacdn.com | 111 / 3,347 (3.3%) |
| adobedtm.com | 110 / 3,347 (3.3%) |
| optable.co | 106 / 3,347 (3.2%) |
| truescuba.com | 99 / 3,347 (3.0%) |
| typekit.net | 99 / 3,347 (3.0%) |
| liadm.com | 99 / 3,347 (3.0%) |
| youtube.com | 95 / 3,347 (2.8%) |
| sentry.io | 84 / 3,347 (2.5%) |

## 2. Who loads the blocked scripts (immediate loader of each blocked script request)

| loader | blocked script requests | sites |
|---|---|---|
| page/1p | 16,921 / 27,001 (62.7%) | 2,775 / 3,347 (82.9%) |
| 3p (non-ATS) | 4,774 / 27,001 (17.7%) | 1,423 / 3,347 (42.5%) |
| 1p script | 2,189 / 27,001 (8.1%) | 506 / 3,347 (15.1%) |
| other ATS | 1,339 / 27,001 (5.0%) | 413 / 3,347 (12.3%) |
| CMP | 917 / 27,001 (3.4%) | 127 / 3,347 (3.8%) |
| unknown | 748 / 27,001 (2.8%) | 87 / 3,347 (2.6%) |
| tag manager | 113 / 27,001 (0.4%) | 19 / 3,347 (0.6%) |

Same, measured in the vanilla visit (provenance of the scripts that block mode blocks):

| loader in vanilla | blocked script requests | sites |
|---|---|---|
| page/1p | 8,167 / 13,102 (62.3%) | 1,921 / 3,347 (57.4%) |
| other ATS | 1,848 / 13,102 (14.1%) | 602 / 3,347 (18.0%) |
| 1p script | 1,188 / 13,102 (9.1%) | 271 / 3,347 (8.1%) |
| CMP | 861 / 13,102 (6.6%) | 127 / 3,347 (3.8%) |
| 3p (non-ATS) | 744 / 13,102 (5.7%) | 225 / 3,347 (6.7%) |
| tag manager | 187 / 13,102 (1.4%) | 58 / 3,347 (1.7%) |
| unknown | 107 / 13,102 (0.8%) | 65 / 3,347 (1.9%) |

| ATS ancestors above a blocked script (vanilla chain) | blocked script requests |
|---|---|
| 0 | 9,949 / 13,102 (75.9%) |
| 1 | 2,291 / 13,102 (17.5%) |
| 2 | 516 / 13,102 (3.9%) |
| 3+ | 346 / 13,102 (2.6%) |

- sites where a blocked script, in the vanilla visit, loads non-ATS code (collateral: never loads under block): 933 / 3,347 (27.9%)

| collateral non-ATS domain (top 20) | sites |
|---|---|
| privacymanager.io | 133 / 3,347 (4.0%) |
| mrf.io | 82 / 3,347 (2.4%) |
| yastatic.net | 46 / 3,347 (1.4%) |
| cookielaw.org | 45 / 3,347 (1.3%) |
| 152media-ssp.com | 40 / 3,347 (1.2%) |
| ocmthood.com | 40 / 3,347 (1.2%) |
| google.com | 32 / 3,347 (1.0%) |
| yimg.jp | 32 / 3,347 (1.0%) |
| sbgi.net | 28 / 3,347 (0.8%) |
| googleapis.com | 27 / 3,347 (0.8%) |
| deeperdive.ai | 26 / 3,347 (0.8%) |
| rtbwise.com | 25 / 3,347 (0.7%) |
| inmobi.com | 20 / 3,347 (0.6%) |
| cookiebot.com | 20 / 3,347 (0.6%) |
| mail.ru | 18 / 3,347 (0.5%) |
| jsdelivr.net | 18 / 3,347 (0.5%) |
| mantis-intelligence.com | 17 / 3,347 (0.5%) |
| cloudfront.net | 16 / 3,347 (0.5%) |
| hs-scripts.com | 16 / 3,347 (0.5%) |
| sail-horizon.com | 15 / 3,347 (0.4%) |

## 3. Non-ATS code that depends on a blocked ATS

| evidence kind | occurrences |
|---|---|
| global_read | 10,792 / 15,379 (70.2%) |
| load_handler | 4,576 / 15,379 (29.8%) |
| error | 11 / 15,379 (0.1%) |

| ATS global read undefined or named in an error (top 20) | sites |
|---|---|
| googletag | 981 / 3,347 (29.3%) |
| __gpp | 657 / 3,347 (19.6%) |
| __tcfapi | 506 / 3,347 (15.1%) |
| __uspapi | 400 / 3,347 (12.0%) |
| OneTrust | 390 / 3,347 (11.7%) |
| gtag | 355 / 3,347 (10.6%) |
| adsbygoogle | 351 / 3,347 (10.5%) |
| ga | 340 / 3,347 (10.2%) |
| pbjs | 283 / 3,347 (8.5%) |
| _comscore | 281 / 3,347 (8.4%) |
| fbq | 259 / 3,347 (7.7%) |
| _fbq | 224 / 3,347 (6.7%) |
| clarity | 199 / 3,347 (5.9%) |
| google_tag_manager | 173 / 3,347 (5.2%) |
| apstag | 156 / 3,347 (4.7%) |
| ym | 128 / 3,347 (3.8%) |
| newrelic | 128 / 3,347 (3.8%) |
| chartbeat | 125 / 3,347 (3.7%) |
| NREUM | 121 / 3,347 (3.6%) |
| _sf_async_config | 119 / 3,347 (3.6%) |

## 4. Breakage cases by pattern

A case is one (site, signal) from the label. Pattern is assigned from evidence in the block visit (see catalog_ats.py). Restoration columns are over the cases that are in the real-time evaluation set (eval.jsonl).

| pattern | cases | sites | first: load / settle·scrolled / interaction | restored: fixed | stub | late | shadow swap | any tactic |
|---|---|---|---|---|---|---|---|---|
| P1 페이지 가림(anti-flicker)이 풀리지 않음 | 4 / 2,410 (0.2%) | 2 / 1,485 (0.1%) | 2 / 2 / 0 | 2 / 2 (100.0%) | 2 / 2 (100.0%) | 0 / 2 (0.0%) | 2 / 2 (100.0%) | 2 / 2 (100.0%) |
| P2 동의(CMP) 신호·UI 의존 (weak 2) | 4 / 2,410 (0.2%) | 4 / 1,485 (0.3%) | 2 / 2 / 0 | 1 / 3 (33.3%) | 1 / 3 (33.3%) | 1 / 3 (33.3%) | 1 / 3 (33.3%) | 1 / 3 (33.3%) |
| P3 레이아웃·광고 자리 의존 | 593 / 2,410 (24.6%) | 371 / 1,485 (25.0%) | 214 / 379 / 0 | 167 / 433 (38.6%) | 189 / 433 (43.6%) | 143 / 433 (33.0%) | 294 / 433 (67.9%) | 316 / 433 (73.0%) |
| P4 ATS 전역 미정의로 초기화 중단 (weak 92) | 133 / 2,410 (5.5%) | 133 / 1,485 (9.0%) | 0 / 0 / 133 | 21 / 96 (21.9%) | 9 / 96 (9.4%) | 59 / 96 (61.5%) | 73 / 96 (76.0%) | 78 / 96 (81.2%) |
| P5 로드 콜백 사슬 (onload/require) (weak 79) | 84 / 2,410 (3.5%) | 84 / 1,485 (5.7%) | 0 / 0 / 84 | 7 / 56 (12.5%) | 4 / 56 (7.1%) | 24 / 56 (42.9%) | 32 / 56 (57.1%) | 33 / 56 (58.9%) |
| P6 ATS 로더(태그 매니저·광고 로더) 하위 트리 소실 | 198 / 2,410 (8.2%) | 191 / 1,485 (12.9%) | 77 / 72 / 49 | 52 / 130 (40.0%) | 39 / 130 (30.0%) | 62 / 130 (47.7%) | 85 / 130 (65.4%) | 89 / 130 (68.5%) |
| P7 추적과 기능이 한 스크립트·호스트에 섞임 | 76 / 2,410 (3.2%) | 76 / 1,485 (5.1%) | 0 / 0 / 76 | 6 / 61 (9.8%) | 3 / 61 (4.9%) | 38 / 61 (62.3%) | 43 / 61 (70.5%) | 44 / 61 (72.1%) |
| P8 ATS 응답 데이터 의존 (weak 29) | 59 / 2,410 (2.4%) | 57 / 1,485 (3.8%) | 19 / 17 / 23 | 7 / 38 (18.4%) | 8 / 38 (21.1%) | 23 / 38 (60.5%) | 26 / 38 (68.4%) | 27 / 38 (71.1%) |
| P9 앱 부팅(하이드레이션) 중단 | 1 / 2,410 (0.0%) | 1 / 1,485 (0.1%) | 0 / 0 / 1 | – | – | – | – | – |
| P10 링크 이동이 추적에 걸림 | 131 / 2,410 (5.4%) | 131 / 1,485 (8.8%) | 0 / 0 / 131 | 39 / 86 (45.3%) | 41 / 86 (47.7%) | 39 / 86 (45.3%) | 34 / 86 (39.5%) | 53 / 86 (61.6%) |
| P11 폼 제출이 추적에 걸림 | 3 / 2,410 (0.1%) | 3 / 1,485 (0.2%) | 0 / 0 / 3 | 1 / 2 (50.0%) | 1 / 2 (50.0%) | 1 / 2 (50.0%) | 1 / 2 (50.0%) | 1 / 2 (50.0%) |
| P12 클릭 핸들러 중간 throw | 17 / 2,410 (0.7%) | 17 / 1,485 (1.1%) | 0 / 0 / 17 | 2 / 14 (14.3%) | 1 / 14 (7.1%) | 11 / 14 (78.6%) | 9 / 14 (64.3%) | 11 / 14 (78.6%) |
| P13 광고 SDK에 묶인 미디어 재생 | 60 / 2,410 (2.5%) | 60 / 1,485 (4.0%) | 15 / 45 / 0 | 16 / 42 (38.1%) | 14 / 42 (33.3%) | 13 / 42 (31.0%) | 24 / 42 (57.1%) | 24 / 42 (57.1%) |
| P16 콘솔 에러만 남음 | 271 / 2,410 (11.2%) | 271 / 1,485 (18.2%) | 271 / 0 / 0 | – | – | – | – | – |
| P17 정적 자원(이미지·폰트·임베드) 누락 | 448 / 2,410 (18.6%) | 406 / 1,485 (27.3%) | 199 / 249 / 0 | 130 / 309 (42.1%) | 140 / 309 (45.3%) | 138 / 309 (44.7%) | 204 / 309 (66.0%) | 212 / 309 (68.6%) |
| P18 느려짐 (타임아웃 대기) | 196 / 2,410 (8.1%) | 196 / 1,485 (13.2%) | 134 / 62 / 0 | 113 / 139 (81.3%) | 108 / 139 (77.7%) | 104 / 139 (74.8%) | 121 / 139 (87.1%) | 128 / 139 (92.1%) |
| P19 광고 차단 감지 벽 | 86 / 2,410 (3.6%) | 86 / 1,485 (5.8%) | 58 / 28 / 0 | 28 / 60 (46.7%) | 48 / 60 (80.0%) | 8 / 60 (13.3%) | 48 / 60 (80.0%) | 50 / 60 (83.3%) |
| P20 문서·이동 자체 차단 | 20 / 2,410 (0.8%) | 20 / 1,485 (1.3%) | 20 / 0 / 0 | 8 / 15 (53.3%) | 12 / 15 (80.0%) | 7 / 15 (46.7%) | 10 / 15 (66.7%) | 13 / 15 (86.7%) |
| P? 증거 부족 (기능 깨짐, 원인 미확정) (weak 26) | 26 / 2,410 (1.1%) | 26 / 1,485 (1.8%) | 0 / 0 / 26 | 10 / 21 (47.6%) | 7 / 21 (33.3%) | 18 / 21 (85.7%) | 16 / 21 (76.2%) | 19 / 21 (90.5%) |

- cases: 2,410 on 1,485 broken sites

## 5. Signal × pattern

| signal | P1 | P2 | P3 | P4 | P5 | P6 | P7 | P8 | P9 | P10 | P11 | P12 | P13 | P16 | P17 | P18 | P19 | P20 | P? |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C_content |  |  |  |  |  | 122 |  | 31 |  |  |  |  |  |  |  |  |  |  |  |
| E_error |  |  |  |  |  |  |  |  |  |  |  |  |  | 271 |  |  |  |  |  |
| F_func |  |  |  | 133 | 84 | 49 | 76 | 23 | 1 | 131 | 3 | 17 |  |  |  |  |  |  | 26 |
| G_gate | 2 | 2 |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 86 |  |  |
| L_placeholder |  |  |  |  |  | 27 |  | 5 |  |  |  |  |  |  |  |  |  |  |  |
| M_embeds |  | 2 |  |  |  |  |  |  |  |  |  |  |  |  | 158 |  |  |  |  |
| M_images |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 151 |  |  |  |  |
| M_media |  |  |  |  |  |  |  |  |  |  |  |  | 60 |  | 106 |  |  |  |  |
| N_nav |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 20 |  |
| P_perf |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 196 |  |  |  |
| V_blank | 2 |  | 77 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| V_fonts |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 33 |  |  |  |  |
| V_layout |  |  | 316 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| V_pixels |  |  | 200 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
