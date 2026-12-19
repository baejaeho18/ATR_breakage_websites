# ATS case catalog (v4, interim)

- sites with usable vanilla (cdp) and block visits: 6,226
- sites where at least one ATS request is blocked: 5,823 / 6,226 (93.5%)
- sites where at least one ATS script is blocked: 5,599 / 6,226 (89.9%)
- sites where non-ATS code depends on a blocked ATS (reads an undefined ATS global, waits on load/error of a blocked script, or throws naming an ATS global): 4,202 / 6,226 (67.5%)
- labelled sites (cdp and ext agree, see all.md): 6,138; blocked but no breakage (P15 only): 3,131 / 6,138 (51.0%)

## 1. What is blocked

| request type | blocked requests |
|---|---|
| script | 48,318 / 88,259 (54.7%) |
| fetch | 14,797 / 88,259 (16.8%) |
| xhr | 8,377 / 88,259 (9.5%) |
| ping | 7,328 / 88,259 (8.3%) |
| image | 6,209 / 88,259 (7.0%) |
| document | 1,820 / 88,259 (2.1%) |
| stylesheet | 913 / 88,259 (1.0%) |
| other | 488 / 88,259 (0.6%) |
| font | 6 / 88,259 (0.0%) |
| media | 3 / 88,259 (0.0%) |

| category | blocked requests |
|---|---|
| tracking | 67,809 / 88,259 (76.8%) |
| ads | 20,450 / 88,259 (23.2%) |

| blocked domain (top 30) | sites |
|---|---|
| googletagmanager.com | 4,076 / 6,226 (65.5%) |
| doubleclick.net | 1,458 / 6,226 (23.4%) |
| cloudflareinsights.com | 1,289 / 6,226 (20.7%) |
| googlesyndication.com | 1,229 / 6,226 (19.7%) |
| google-analytics.com | 679 / 6,226 (10.9%) |
| scorecardresearch.com | 559 / 6,226 (9.0%) |
| amazon-adsystem.com | 478 / 6,226 (7.7%) |
| googleapis.com | 467 / 6,226 (7.5%) |
| chartbeat.com | 451 / 6,226 (7.2%) |
| google.com | 418 / 6,226 (6.7%) |
| facebook.net | 392 / 6,226 (6.3%) |
| blueconic.net | 325 / 6,226 (5.2%) |
| permutive.app | 318 / 6,226 (5.1%) |
| taboola.com | 305 / 6,226 (4.9%) |
| bqstreamer.com | 287 / 6,226 (4.6%) |
| rubiconproject.com | 281 / 6,226 (4.5%) |
| amazonaws.com | 277 / 6,226 (4.4%) |
| htlbid.com | 264 / 6,226 (4.2%) |
| clarity.ms | 248 / 6,226 (4.0%) |
| ketchcdn.com | 242 / 6,226 (3.9%) |
| adobedtm.com | 207 / 6,226 (3.3%) |
| minutemediacdn.com | 200 / 6,226 (3.2%) |
| typekit.net | 198 / 6,226 (3.2%) |
| optable.co | 197 / 6,226 (3.2%) |
| yandex.ru | 196 / 6,226 (3.1%) |
| liadm.com | 193 / 6,226 (3.1%) |
| cxense.com | 188 / 6,226 (3.0%) |
| youtube.com | 163 / 6,226 (2.6%) |
| newrelic.com | 161 / 6,226 (2.6%) |
| sentry.io | 159 / 6,226 (2.6%) |

## 2. Who loads the blocked scripts (immediate loader of each blocked script request)

| loader | blocked script requests | sites |
|---|---|---|
| page/1p | 30,075 / 48,318 (62.2%) | 5,151 / 6,226 (82.7%) |
| 3p (non-ATS) | 8,442 / 48,318 (17.5%) | 2,657 / 6,226 (42.7%) |
| 1p script | 4,135 / 48,318 (8.6%) | 967 / 6,226 (15.5%) |
| other ATS | 2,598 / 48,318 (5.4%) | 776 / 6,226 (12.5%) |
| unknown | 1,544 / 48,318 (3.2%) | 176 / 6,226 (2.8%) |
| CMP | 1,362 / 48,318 (2.8%) | 204 / 6,226 (3.3%) |
| tag manager | 162 / 48,318 (0.3%) | 28 / 6,226 (0.4%) |

Same, measured in the vanilla visit (provenance of the scripts that block mode blocks):

| loader in vanilla | blocked script requests | sites |
|---|---|---|
| page/1p | 14,368 / 23,334 (61.6%) | 3,514 / 6,226 (56.4%) |
| other ATS | 3,514 / 23,334 (15.1%) | 1,165 / 6,226 (18.7%) |
| 1p script | 2,397 / 23,334 (10.3%) | 542 / 6,226 (8.7%) |
| CMP | 1,279 / 23,334 (5.5%) | 204 / 6,226 (3.3%) |
| 3p (non-ATS) | 1,246 / 23,334 (5.3%) | 385 / 6,226 (6.2%) |
| tag manager | 281 / 23,334 (1.2%) | 103 / 6,226 (1.7%) |
| unknown | 249 / 23,334 (1.1%) | 139 / 6,226 (2.2%) |

| ATS ancestors above a blocked script (vanilla chain) | blocked script requests |
|---|---|
| 0 | 17,568 / 23,334 (75.3%) |
| 1 | 4,145 / 23,334 (17.8%) |
| 2 | 1,211 / 23,334 (5.2%) |
| 3+ | 410 / 23,334 (1.8%) |

- sites where a blocked script, in the vanilla visit, loads non-ATS code (collateral: never loads under block): 1,719 / 6,226 (27.6%)

| collateral non-ATS domain (top 20) | sites |
|---|---|
| privacymanager.io | 242 / 6,226 (3.9%) |
| mrf.io | 159 / 6,226 (2.6%) |
| yastatic.net | 90 / 6,226 (1.4%) |
| cookielaw.org | 79 / 6,226 (1.3%) |
| 152media-ssp.com | 73 / 6,226 (1.2%) |
| ocmthood.com | 67 / 6,226 (1.1%) |
| sbgi.net | 57 / 6,226 (0.9%) |
| google.com | 53 / 6,226 (0.9%) |
| yimg.jp | 53 / 6,226 (0.9%) |
| cookiebot.com | 43 / 6,226 (0.7%) |
| deeperdive.ai | 42 / 6,226 (0.7%) |
| cloudfront.net | 40 / 6,226 (0.6%) |
| hs-scripts.com | 40 / 6,226 (0.6%) |
| rtbwise.com | 39 / 6,226 (0.6%) |
| googleapis.com | 38 / 6,226 (0.6%) |
| inmobi.com | 34 / 6,226 (0.5%) |
| mail.ru | 32 / 6,226 (0.5%) |
| jsdelivr.net | 32 / 6,226 (0.5%) |
| mantis-intelligence.com | 30 / 6,226 (0.5%) |
| consentmanager.net | 28 / 6,226 (0.4%) |

## 3. Non-ATS code that depends on a blocked ATS

| evidence kind | occurrences |
|---|---|
| global_read | 20,864 / 29,195 (71.5%) |
| load_handler | 8,305 / 29,195 (28.4%) |
| error | 26 / 29,195 (0.1%) |

| ATS global read undefined or named in an error (top 20) | sites |
|---|---|
| googletag | 1,788 / 6,226 (28.7%) |
| __gpp | 1,267 / 6,226 (20.4%) |
| __tcfapi | 967 / 6,226 (15.5%) |
| __uspapi | 766 / 6,226 (12.3%) |
| OneTrust | 717 / 6,226 (11.5%) |
| adsbygoogle | 684 / 6,226 (11.0%) |
| gtag | 652 / 6,226 (10.5%) |
| ga | 632 / 6,226 (10.2%) |
| _comscore | 523 / 6,226 (8.4%) |
| pbjs | 505 / 6,226 (8.1%) |
| fbq | 485 / 6,226 (7.8%) |
| _fbq | 422 / 6,226 (6.8%) |
| clarity | 377 / 6,226 (6.1%) |
| google_tag_manager | 327 / 6,226 (5.3%) |
| apstag | 302 / 6,226 (4.9%) |
| newrelic | 247 / 6,226 (4.0%) |
| ym | 237 / 6,226 (3.8%) |
| chartbeat | 233 / 6,226 (3.7%) |
| NREUM | 231 / 6,226 (3.7%) |
| _sf_async_config | 222 / 6,226 (3.6%) |

## 4. Breakage cases by pattern

A case is one (site, signal) from the label. Pattern is assigned from evidence in the block visit (see catalog_ats.py). Restoration columns are over the cases that are in the real-time evaluation set (eval.jsonl).

| pattern | cases | sites | first: load / settle·scrolled / interaction | restored: fixed | stub | late | shadow swap | any tactic |
|---|---|---|---|---|---|---|---|---|
| P1 페이지 가림(anti-flicker)이 풀리지 않음 | 4 / 4,385 (0.1%) | 2 / 2,658 (0.1%) | 2 / 2 / 0 | 2 / 2 (100.0%) | 2 / 2 (100.0%) | 0 / 2 (0.0%) | 2 / 2 (100.0%) | 2 / 2 (100.0%) |
| P2 동의(CMP) 신호·UI 의존 (weak 3) | 8 / 4,385 (0.2%) | 8 / 2,658 (0.3%) | 2 / 6 / 0 | 2 / 7 (28.6%) | 2 / 7 (28.6%) | 2 / 7 (28.6%) | 5 / 7 (71.4%) | 5 / 7 (71.4%) |
| P3 레이아웃·광고 자리 의존 | 1,129 / 4,385 (25.7%) | 715 / 2,658 (26.9%) | 409 / 720 / 0 | 391 / 967 (40.4%) | 448 / 967 (46.3%) | 300 / 967 (31.0%) | 686 / 967 (70.9%) | 724 / 967 (74.9%) |
| P4 ATS 전역 미정의로 초기화 중단 (weak 174) | 238 / 4,385 (5.4%) | 238 / 2,658 (9.0%) | 0 / 0 / 238 | 50 / 199 (25.1%) | 20 / 199 (10.1%) | 131 / 199 (65.8%) | 152 / 199 (76.4%) | 166 / 199 (83.4%) |
| P5 로드 콜백 사슬 (onload/require) (weak 162) | 173 / 4,385 (3.9%) | 173 / 2,658 (6.5%) | 0 / 0 / 173 | 23 / 143 (16.1%) | 15 / 143 (10.5%) | 71 / 143 (49.7%) | 88 / 143 (61.5%) | 91 / 143 (63.6%) |
| P6 ATS 로더(태그 매니저·광고 로더) 하위 트리 소실 | 369 / 4,385 (8.4%) | 356 / 2,658 (13.4%) | 135 / 131 / 103 | 110 / 301 (36.5%) | 87 / 301 (28.9%) | 146 / 301 (48.5%) | 188 / 301 (62.5%) | 201 / 301 (66.8%) |
| P7 추적과 기능이 한 스크립트·호스트에 섞임 | 142 / 4,385 (3.2%) | 142 / 2,658 (5.3%) | 0 / 0 / 142 | 17 / 127 (13.4%) | 7 / 127 (5.5%) | 81 / 127 (63.8%) | 95 / 127 (74.8%) | 98 / 127 (77.2%) |
| P8 ATS 응답 데이터 의존 (weak 51) | 102 / 4,385 (2.3%) | 98 / 2,658 (3.7%) | 34 / 35 / 33 | 24 / 81 (29.6%) | 23 / 81 (28.4%) | 46 / 81 (56.8%) | 54 / 81 (66.7%) | 59 / 81 (72.8%) |
| P9 앱 부팅(하이드레이션) 중단 | 2 / 4,385 (0.0%) | 2 / 2,658 (0.1%) | 0 / 0 / 2 | 0 / 1 (0.0%) | 0 / 1 (0.0%) | 1 / 1 (100.0%) | 1 / 1 (100.0%) | 1 / 1 (100.0%) |
| P10 링크 이동이 추적에 걸림 | 31 / 4,385 (0.7%) | 31 / 2,658 (1.2%) | 0 / 0 / 31 | 15 / 25 (60.0%) | 15 / 25 (60.0%) | 17 / 25 (68.0%) | 21 / 25 (84.0%) | 21 / 25 (84.0%) |
| P11 폼 제출이 추적에 걸림 | 9 / 4,385 (0.2%) | 9 / 2,658 (0.3%) | 0 / 0 / 9 | 2 / 8 (25.0%) | 1 / 8 (12.5%) | 3 / 8 (37.5%) | 5 / 8 (62.5%) | 6 / 8 (75.0%) |
| P12 클릭 핸들러 중간 throw | 41 / 4,385 (0.9%) | 41 / 2,658 (1.5%) | 0 / 0 / 41 | 4 / 38 (10.5%) | 4 / 38 (10.5%) | 27 / 38 (71.1%) | 30 / 38 (78.9%) | 34 / 38 (89.5%) |
| P13 광고 SDK에 묶인 미디어 재생 | 105 / 4,385 (2.4%) | 105 / 2,658 (4.0%) | 21 / 84 / 0 | 35 / 87 (40.2%) | 30 / 87 (34.5%) | 29 / 87 (33.3%) | 55 / 87 (63.2%) | 55 / 87 (63.2%) |
| P16 콘솔 에러만 남음 | 532 / 4,385 (12.1%) | 532 / 2,658 (20.0%) | 532 / 0 / 0 | – | – | – | – | – |
| P17 정적 자원(이미지·폰트·임베드) 누락 | 859 / 4,385 (19.6%) | 767 / 2,658 (28.9%) | 381 / 478 / 0 | 303 / 718 (42.2%) | 330 / 718 (46.0%) | 328 / 718 (45.7%) | 503 / 718 (70.1%) | 517 / 718 (72.0%) |
| P18 느려짐 (타임아웃 대기) | 359 / 4,385 (8.2%) | 359 / 2,658 (13.5%) | 235 / 124 / 0 | 237 / 300 (79.0%) | 232 / 300 (77.3%) | 224 / 300 (74.7%) | 251 / 300 (83.7%) | 275 / 300 (91.7%) |
| P19 광고 차단 감지 벽 | 191 / 4,385 (4.4%) | 191 / 2,658 (7.2%) | 113 / 78 / 0 | 81 / 165 (49.1%) | 140 / 165 (84.8%) | 32 / 165 (19.4%) | 147 / 165 (89.1%) | 149 / 165 (90.3%) |
| P20 문서·이동 자체 차단 | 34 / 4,385 (0.8%) | 34 / 2,658 (1.3%) | 34 / 0 / 0 | 16 / 29 (55.2%) | 18 / 29 (62.1%) | 15 / 29 (51.7%) | 17 / 29 (58.6%) | 24 / 29 (82.8%) |
| P? 증거 부족 (기능 깨짐, 원인 미확정) (weak 57) | 57 / 4,385 (1.3%) | 57 / 2,658 (2.1%) | 0 / 0 / 57 | 14 / 52 (26.9%) | 14 / 52 (26.9%) | 36 / 52 (69.2%) | 36 / 52 (69.2%) | 44 / 52 (84.6%) |

- cases: 4,385 on 2,658 broken sites

## 5. Signal × pattern

| signal | P1 | P2 | P3 | P4 | P5 | P6 | P7 | P8 | P9 | P10 | P11 | P12 | P13 | P16 | P17 | P18 | P19 | P20 | P? |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C_content |  |  |  |  |  | 219 |  | 54 |  |  |  |  |  |  |  |  |  |  |  |
| E_error |  |  |  |  |  |  |  |  |  |  |  |  |  | 532 |  |  |  |  |  |
| F_func |  |  |  | 238 | 173 | 103 | 142 | 33 | 2 | 31 | 9 | 41 |  |  |  |  |  |  | 57 |
| G_gate | 2 | 3 |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 191 |  |  |
| L_placeholder |  |  |  |  |  | 47 |  | 15 |  |  |  |  |  |  |  |  |  |  |  |
| M_embeds |  | 5 |  |  |  |  |  |  |  |  |  |  |  |  | 278 |  |  |  |  |
| M_images |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 319 |  |  |  |  |
| M_media |  |  |  |  |  |  |  |  |  |  |  |  | 105 |  | 207 |  |  |  |  |
| N_nav |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 34 |  |
| P_perf |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 359 |  |  |  |
| V_blank | 2 |  | 154 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| V_fonts |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 55 |  |  |  |  |
| V_layout |  |  | 610 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| V_pixels |  |  | 365 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
