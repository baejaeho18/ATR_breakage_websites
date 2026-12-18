# ATS case catalog (v4, interim)

- sites with usable vanilla (cdp) and block visits: 4,901
- sites where at least one ATS request is blocked: 4,581 / 4,901 (93.5%)
- sites where at least one ATS script is blocked: 4,410 / 4,901 (90.0%)
- sites where non-ATS code depends on a blocked ATS (reads an undefined ATS global, waits on load/error of a blocked script, or throws naming an ATS global): 3,336 / 4,901 (68.1%)
- labelled sites (cdp and ext agree, see all.md): 4,765; blocked but no breakage (P15 only): 2,301 / 4,765 (48.3%)

## 1. What is blocked

| request type | blocked requests |
|---|---|
| script | 39,906 / 72,099 (55.3%) |
| fetch | 11,520 / 72,099 (16.0%) |
| xhr | 7,044 / 72,099 (9.8%) |
| ping | 5,748 / 72,099 (8.0%) |
| image | 5,269 / 72,099 (7.3%) |
| document | 1,390 / 72,099 (1.9%) |
| stylesheet | 729 / 72,099 (1.0%) |
| other | 484 / 72,099 (0.7%) |
| font | 6 / 72,099 (0.0%) |
| media | 3 / 72,099 (0.0%) |

| category | blocked requests |
|---|---|
| tracking | 55,454 / 72,099 (76.9%) |
| ads | 16,645 / 72,099 (23.1%) |

| blocked domain (top 30) | sites |
|---|---|
| googletagmanager.com | 3,224 / 4,901 (65.8%) |
| doubleclick.net | 1,176 / 4,901 (24.0%) |
| cloudflareinsights.com | 993 / 4,901 (20.3%) |
| googlesyndication.com | 948 / 4,901 (19.3%) |
| google-analytics.com | 537 / 4,901 (11.0%) |
| scorecardresearch.com | 447 / 4,901 (9.1%) |
| amazon-adsystem.com | 391 / 4,901 (8.0%) |
| googleapis.com | 382 / 4,901 (7.8%) |
| chartbeat.com | 358 / 4,901 (7.3%) |
| google.com | 325 / 4,901 (6.6%) |
| facebook.net | 324 / 4,901 (6.6%) |
| permutive.app | 271 / 4,901 (5.5%) |
| blueconic.net | 252 / 4,901 (5.1%) |
| taboola.com | 250 / 4,901 (5.1%) |
| amazonaws.com | 231 / 4,901 (4.7%) |
| bqstreamer.com | 223 / 4,901 (4.6%) |
| rubiconproject.com | 222 / 4,901 (4.5%) |
| htlbid.com | 204 / 4,901 (4.2%) |
| clarity.ms | 199 / 4,901 (4.1%) |
| ketchcdn.com | 191 / 4,901 (3.9%) |
| minutemediacdn.com | 166 / 4,901 (3.4%) |
| cxense.com | 164 / 4,901 (3.3%) |
| adobedtm.com | 163 / 4,901 (3.3%) |
| yandex.ru | 160 / 4,901 (3.3%) |
| optable.co | 156 / 4,901 (3.2%) |
| liadm.com | 148 / 4,901 (3.0%) |
| typekit.net | 146 / 4,901 (3.0%) |
| truescuba.com | 135 / 4,901 (2.8%) |
| youtube.com | 134 / 4,901 (2.7%) |
| newrelic.com | 127 / 4,901 (2.6%) |

## 2. Who loads the blocked scripts (immediate loader of each blocked script request)

| loader | blocked script requests | sites |
|---|---|---|
| page/1p | 25,071 / 39,906 (62.8%) | 4,068 / 4,901 (83.0%) |
| 3p (non-ATS) | 6,946 / 39,906 (17.4%) | 2,114 / 4,901 (43.1%) |
| 1p script | 3,311 / 39,906 (8.3%) | 747 / 4,901 (15.2%) |
| other ATS | 2,040 / 39,906 (5.1%) | 614 / 4,901 (12.5%) |
| CMP | 1,205 / 39,906 (3.0%) | 175 / 4,901 (3.6%) |
| unknown | 1,176 / 39,906 (2.9%) | 129 / 4,901 (2.6%) |
| tag manager | 157 / 39,906 (0.4%) | 25 / 4,901 (0.5%) |

Same, measured in the vanilla visit (provenance of the scripts that block mode blocks):

| loader in vanilla | blocked script requests | sites |
|---|---|---|
| page/1p | 12,027 / 19,275 (62.4%) | 2,805 / 4,901 (57.2%) |
| other ATS | 2,792 / 19,275 (14.5%) | 914 / 4,901 (18.6%) |
| 1p script | 1,852 / 19,275 (9.6%) | 410 / 4,901 (8.4%) |
| CMP | 1,128 / 19,275 (5.9%) | 175 / 4,901 (3.6%) |
| 3p (non-ATS) | 1,029 / 19,275 (5.3%) | 314 / 4,901 (6.4%) |
| tag manager | 258 / 19,275 (1.3%) | 85 / 4,901 (1.7%) |
| unknown | 189 / 19,275 (1.0%) | 105 / 4,901 (2.1%) |

| ATS ancestors above a blocked script (vanilla chain) | blocked script requests |
|---|---|
| 0 | 14,601 / 19,275 (75.8%) |
| 1 | 3,395 / 19,275 (17.6%) |
| 2 | 892 / 19,275 (4.6%) |
| 3+ | 387 / 19,275 (2.0%) |

- sites where a blocked script, in the vanilla visit, loads non-ATS code (collateral: never loads under block): 1,404 / 4,901 (28.6%)

| collateral non-ATS domain (top 20) | sites |
|---|---|
| privacymanager.io | 199 / 4,901 (4.1%) |
| mrf.io | 122 / 4,901 (2.5%) |
| yastatic.net | 74 / 4,901 (1.5%) |
| cookielaw.org | 65 / 4,901 (1.3%) |
| ocmthood.com | 59 / 4,901 (1.2%) |
| 152media-ssp.com | 55 / 4,901 (1.1%) |
| google.com | 49 / 4,901 (1.0%) |
| yimg.jp | 45 / 4,901 (0.9%) |
| sbgi.net | 44 / 4,901 (0.9%) |
| rtbwise.com | 34 / 4,901 (0.7%) |
| googleapis.com | 34 / 4,901 (0.7%) |
| cookiebot.com | 34 / 4,901 (0.7%) |
| deeperdive.ai | 33 / 4,901 (0.7%) |
| cloudfront.net | 30 / 4,901 (0.6%) |
| inmobi.com | 29 / 4,901 (0.6%) |
| hs-scripts.com | 29 / 4,901 (0.6%) |
| jsdelivr.net | 27 / 4,901 (0.6%) |
| mantis-intelligence.com | 27 / 4,901 (0.6%) |
| mail.ru | 25 / 4,901 (0.5%) |
| consentmanager.net | 23 / 4,901 (0.5%) |

## 3. Non-ATS code that depends on a blocked ATS

| evidence kind | occurrences |
|---|---|
| global_read | 16,721 / 23,459 (71.3%) |
| load_handler | 6,724 / 23,459 (28.7%) |
| error | 14 / 23,459 (0.1%) |

| ATS global read undefined or named in an error (top 20) | sites |
|---|---|
| googletag | 1,425 / 4,901 (29.1%) |
| __gpp | 988 / 4,901 (20.2%) |
| __tcfapi | 773 / 4,901 (15.8%) |
| __uspapi | 604 / 4,901 (12.3%) |
| OneTrust | 581 / 4,901 (11.9%) |
| gtag | 535 / 4,901 (10.9%) |
| adsbygoogle | 516 / 4,901 (10.5%) |
| ga | 503 / 4,901 (10.3%) |
| pbjs | 430 / 4,901 (8.8%) |
| _comscore | 414 / 4,901 (8.4%) |
| fbq | 396 / 4,901 (8.1%) |
| _fbq | 348 / 4,901 (7.1%) |
| clarity | 302 / 4,901 (6.2%) |
| google_tag_manager | 255 / 4,901 (5.2%) |
| apstag | 249 / 4,901 (5.1%) |
| newrelic | 202 / 4,901 (4.1%) |
| chartbeat | 192 / 4,901 (3.9%) |
| ym | 192 / 4,901 (3.9%) |
| NREUM | 187 / 4,901 (3.8%) |
| _sf_async_config | 182 / 4,901 (3.7%) |

## 4. Breakage cases by pattern

A case is one (site, signal) from the label. Pattern is assigned from evidence in the block visit (see catalog_ats.py). Restoration columns are over the cases that are in the real-time evaluation set (eval.jsonl).

| pattern | cases | sites | first: load / settle·scrolled / interaction | restored: fixed | stub | late | shadow swap | any tactic |
|---|---|---|---|---|---|---|---|---|
| P1 페이지 가림(anti-flicker)이 풀리지 않음 | 4 / 3,589 (0.1%) | 2 / 2,204 (0.1%) | 2 / 2 / 0 | 2 / 2 (100.0%) | 2 / 2 (100.0%) | 0 / 2 (0.0%) | 2 / 2 (100.0%) | 2 / 2 (100.0%) |
| P2 동의(CMP) 신호·UI 의존 (weak 2) | 6 / 3,589 (0.2%) | 6 / 2,204 (0.3%) | 2 / 4 / 0 | 2 / 5 (40.0%) | 2 / 5 (40.0%) | 2 / 5 (40.0%) | 3 / 5 (60.0%) | 3 / 5 (60.0%) |
| P3 레이아웃·광고 자리 의존 | 867 / 3,589 (24.2%) | 546 / 2,204 (24.8%) | 311 / 556 / 0 | 281 / 707 (39.7%) | 309 / 707 (43.7%) | 230 / 707 (32.5%) | 484 / 707 (68.5%) | 518 / 707 (73.3%) |
| P4 ATS 전역 미정의로 초기화 중단 (weak 138) | 191 / 3,589 (5.3%) | 191 / 2,204 (8.7%) | 0 / 0 / 191 | 34 / 154 (22.1%) | 16 / 154 (10.4%) | 98 / 154 (63.6%) | 114 / 154 (74.0%) | 125 / 154 (81.2%) |
| P5 로드 콜백 사슬 (onload/require) (weak 126) | 136 / 3,589 (3.8%) | 136 / 2,204 (6.2%) | 0 / 0 / 136 | 17 / 108 (15.7%) | 9 / 108 (8.3%) | 52 / 108 (48.1%) | 65 / 108 (60.2%) | 67 / 108 (62.0%) |
| P6 ATS 로더(태그 매니저·광고 로더) 하위 트리 소실 | 288 / 3,589 (8.0%) | 278 / 2,204 (12.6%) | 105 / 110 / 73 | 86 / 220 (39.1%) | 68 / 220 (30.9%) | 107 / 220 (48.6%) | 140 / 220 (63.6%) | 150 / 220 (68.2%) |
| P7 추적과 기능이 한 스크립트·호스트에 섞임 | 114 / 3,589 (3.2%) | 114 / 2,204 (5.2%) | 0 / 0 / 114 | 11 / 99 (11.1%) | 6 / 99 (6.1%) | 65 / 99 (65.7%) | 73 / 99 (73.7%) | 75 / 99 (75.8%) |
| P8 ATS 응답 데이터 의존 (weak 42) | 85 / 3,589 (2.4%) | 81 / 2,204 (3.7%) | 29 / 27 / 29 | 18 / 64 (28.1%) | 18 / 64 (28.1%) | 37 / 64 (57.8%) | 45 / 64 (70.3%) | 48 / 64 (75.0%) |
| P9 앱 부팅(하이드레이션) 중단 | 1 / 3,589 (0.0%) | 1 / 2,204 (0.0%) | 0 / 0 / 1 | – | – | – | – | – |
| P10 링크 이동이 추적에 걸림 | 184 / 3,589 (5.1%) | 184 / 2,204 (8.3%) | 0 / 0 / 184 | 58 / 139 (41.7%) | 61 / 139 (43.9%) | 51 / 139 (36.7%) | 54 / 139 (38.8%) | 80 / 139 (57.6%) |
| P11 폼 제출이 추적에 걸림 | 8 / 3,589 (0.2%) | 8 / 2,204 (0.4%) | 0 / 0 / 8 | 2 / 7 (28.6%) | 1 / 7 (14.3%) | 2 / 7 (28.6%) | 4 / 7 (57.1%) | 5 / 7 (71.4%) |
| P12 클릭 핸들러 중간 throw | 35 / 3,589 (1.0%) | 35 / 2,204 (1.6%) | 0 / 0 / 35 | 4 / 32 (12.5%) | 4 / 32 (12.5%) | 23 / 32 (71.9%) | 24 / 32 (75.0%) | 28 / 32 (87.5%) |
| P13 광고 SDK에 묶인 미디어 재생 | 91 / 3,589 (2.5%) | 91 / 2,204 (4.1%) | 18 / 73 / 0 | 27 / 73 (37.0%) | 23 / 73 (31.5%) | 22 / 73 (30.1%) | 44 / 73 (60.3%) | 44 / 73 (60.3%) |
| P16 콘솔 에러만 남음 | 405 / 3,589 (11.3%) | 405 / 2,204 (18.4%) | 405 / 0 / 0 | – | – | – | – | – |
| P17 정적 자원(이미지·폰트·임베드) 누락 | 686 / 3,589 (19.1%) | 616 / 2,204 (27.9%) | 298 / 388 / 0 | 235 / 547 (43.0%) | 251 / 547 (45.9%) | 245 / 547 (44.8%) | 381 / 547 (69.7%) | 392 / 547 (71.7%) |
| P18 느려짐 (타임아웃 대기) | 284 / 3,589 (7.9%) | 284 / 2,204 (12.9%) | 187 / 97 / 0 | 181 / 227 (79.7%) | 171 / 227 (75.3%) | 170 / 227 (74.9%) | 191 / 227 (84.1%) | 208 / 227 (91.6%) |
| P19 광고 차단 감지 벽 | 129 / 3,589 (3.6%) | 129 / 2,204 (5.9%) | 84 / 45 / 0 | 51 / 103 (49.5%) | 84 / 103 (81.6%) | 15 / 103 (14.6%) | 87 / 103 (84.5%) | 89 / 103 (86.4%) |
| P20 문서·이동 자체 차단 | 29 / 3,589 (0.8%) | 29 / 2,204 (1.3%) | 29 / 0 / 0 | 11 / 24 (45.8%) | 13 / 24 (54.2%) | 11 / 24 (45.8%) | 13 / 24 (54.2%) | 19 / 24 (79.2%) |
| P? 증거 부족 (기능 깨짐, 원인 미확정) (weak 46) | 46 / 3,589 (1.3%) | 46 / 2,204 (2.1%) | 0 / 0 / 46 | 13 / 41 (31.7%) | 11 / 41 (26.8%) | 30 / 41 (73.2%) | 27 / 41 (65.9%) | 34 / 41 (82.9%) |

- cases: 3,589 on 2,204 broken sites

## 5. Signal × pattern

| signal | P1 | P2 | P3 | P4 | P5 | P6 | P7 | P8 | P9 | P10 | P11 | P12 | P13 | P16 | P17 | P18 | P19 | P20 | P? |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C_content |  |  |  |  |  | 174 |  | 45 |  |  |  |  |  |  |  |  |  |  |  |
| E_error |  |  |  |  |  |  |  |  |  |  |  |  |  | 405 |  |  |  |  |  |
| F_func |  |  |  | 191 | 136 | 73 | 114 | 29 | 1 | 184 | 8 | 35 |  |  |  |  |  |  | 46 |
| G_gate | 2 | 2 |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 129 |  |  |
| L_placeholder |  |  |  |  |  | 41 |  | 11 |  |  |  |  |  |  |  |  |  |  |  |
| M_embeds |  | 4 |  |  |  |  |  |  |  |  |  |  |  |  | 226 |  |  |  |  |
| M_images |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 242 |  |  |  |  |
| M_media |  |  |  |  |  |  |  |  |  |  |  |  | 91 |  | 170 |  |  |  |  |
| N_nav |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 29 |  |
| P_perf |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 284 |  |  |  |
| V_blank | 2 |  | 114 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| V_fonts |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 48 |  |  |  |  |
| V_layout |  |  | 463 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| V_pixels |  |  | 290 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
