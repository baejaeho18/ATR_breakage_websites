# ATS case catalog (v4, interim)

- sites with usable vanilla (cdp) and block visits: 2,532
- sites where at least one ATS request is blocked: 2,365 / 2,532 (93.4%)
- sites where at least one ATS script is blocked: 2,267 / 2,532 (89.5%)
- sites where non-ATS code depends on a blocked ATS (reads an undefined ATS global, waits on load/error of a blocked script, or throws naming an ATS global): 1,730 / 2,532 (68.3%)
- labelled sites (cdp and ext agree, see all.md): 2,470; blocked but no breakage (P15 only): 1,222 / 2,470 (49.5%)

## 1. What is blocked

| request type | blocked requests |
|---|---|
| script | 20,424 / 37,120 (55.0%) |
| fetch | 5,899 / 37,120 (15.9%) |
| xhr | 3,686 / 37,120 (9.9%) |
| ping | 3,141 / 37,120 (8.5%) |
| image | 2,835 / 37,120 (7.6%) |
| document | 762 / 37,120 (2.1%) |
| stylesheet | 352 / 37,120 (0.9%) |
| other | 14 / 37,120 (0.0%) |
| font | 6 / 37,120 (0.0%) |
| media | 1 / 37,120 (0.0%) |

| category | blocked requests |
|---|---|
| tracking | 28,946 / 37,120 (78.0%) |
| ads | 8,174 / 37,120 (22.0%) |

| blocked domain (top 30) | sites |
|---|---|
| googletagmanager.com | 1,668 / 2,532 (65.9%) |
| doubleclick.net | 582 / 2,532 (23.0%) |
| googlesyndication.com | 504 / 2,532 (19.9%) |
| cloudflareinsights.com | 496 / 2,532 (19.6%) |
| google-analytics.com | 273 / 2,532 (10.8%) |
| scorecardresearch.com | 226 / 2,532 (8.9%) |
| googleapis.com | 200 / 2,532 (7.9%) |
| amazon-adsystem.com | 198 / 2,532 (7.8%) |
| chartbeat.com | 183 / 2,532 (7.2%) |
| google.com | 177 / 2,532 (7.0%) |
| facebook.net | 156 / 2,532 (6.2%) |
| permutive.app | 148 / 2,532 (5.8%) |
| blueconic.net | 137 / 2,532 (5.4%) |
| taboola.com | 126 / 2,532 (5.0%) |
| amazonaws.com | 126 / 2,532 (5.0%) |
| bqstreamer.com | 124 / 2,532 (4.9%) |
| rubiconproject.com | 117 / 2,532 (4.6%) |
| htlbid.com | 104 / 2,532 (4.1%) |
| clarity.ms | 100 / 2,532 (3.9%) |
| ketchcdn.com | 100 / 2,532 (3.9%) |
| minutemediacdn.com | 89 / 2,532 (3.5%) |
| yandex.ru | 84 / 2,532 (3.3%) |
| adobedtm.com | 82 / 2,532 (3.2%) |
| optable.co | 81 / 2,532 (3.2%) |
| cxense.com | 79 / 2,532 (3.1%) |
| liadm.com | 79 / 2,532 (3.1%) |
| truescuba.com | 76 / 2,532 (3.0%) |
| typekit.net | 73 / 2,532 (2.9%) |
| youtube.com | 70 / 2,532 (2.8%) |
| sentry.io | 64 / 2,532 (2.5%) |

## 2. Who loads the blocked scripts (immediate loader of each blocked script request)

| loader | blocked script requests | sites |
|---|---|---|
| page/1p | 12,948 / 20,424 (63.4%) | 2,105 / 2,532 (83.1%) |
| 3p (non-ATS) | 3,557 / 20,424 (17.4%) | 1,080 / 2,532 (42.7%) |
| 1p script | 1,635 / 20,424 (8.0%) | 385 / 2,532 (15.2%) |
| other ATS | 1,005 / 20,424 (4.9%) | 310 / 2,532 (12.2%) |
| CMP | 734 / 20,424 (3.6%) | 99 / 2,532 (3.9%) |
| unknown | 453 / 20,424 (2.2%) | 62 / 2,532 (2.4%) |
| tag manager | 92 / 20,424 (0.5%) | 15 / 2,532 (0.6%) |

Same, measured in the vanilla visit (provenance of the scripts that block mode blocks):

| loader in vanilla | blocked script requests | sites |
|---|---|---|
| page/1p | 6,097 / 9,804 (62.2%) | 1,451 / 2,532 (57.3%) |
| other ATS | 1,380 / 9,804 (14.1%) | 457 / 2,532 (18.0%) |
| 1p script | 911 / 9,804 (9.3%) | 212 / 2,532 (8.4%) |
| CMP | 689 / 9,804 (7.0%) | 99 / 2,532 (3.9%) |
| 3p (non-ATS) | 500 / 9,804 (5.1%) | 155 / 2,532 (6.1%) |
| tag manager | 139 / 9,804 (1.4%) | 37 / 2,532 (1.5%) |
| unknown | 88 / 9,804 (0.9%) | 53 / 2,532 (2.1%) |

| ATS ancestors above a blocked script (vanilla chain) | blocked script requests |
|---|---|
| 0 | 7,378 / 9,804 (75.3%) |
| 1 | 1,735 / 9,804 (17.7%) |
| 2 | 435 / 9,804 (4.4%) |
| 3+ | 256 / 9,804 (2.6%) |

- sites where a blocked script, in the vanilla visit, loads non-ATS code (collateral: never loads under block): 683 / 2,532 (27.0%)

| collateral non-ATS domain (top 20) | sites |
|---|---|
| privacymanager.io | 107 / 2,532 (4.2%) |
| mrf.io | 60 / 2,532 (2.4%) |
| cookielaw.org | 35 / 2,532 (1.4%) |
| yastatic.net | 32 / 2,532 (1.3%) |
| 152media-ssp.com | 31 / 2,532 (1.2%) |
| ocmthood.com | 28 / 2,532 (1.1%) |
| google.com | 24 / 2,532 (0.9%) |
| yimg.jp | 24 / 2,532 (0.9%) |
| deeperdive.ai | 22 / 2,532 (0.9%) |
| rtbwise.com | 19 / 2,532 (0.8%) |
| googleapis.com | 19 / 2,532 (0.8%) |
| sbgi.net | 18 / 2,532 (0.7%) |
| inmobi.com | 16 / 2,532 (0.6%) |
| cookiebot.com | 16 / 2,532 (0.6%) |
| mail.ru | 14 / 2,532 (0.6%) |
| consentmanager.net | 14 / 2,532 (0.6%) |
| cloudfront.net | 13 / 2,532 (0.5%) |
| hs-scripts.com | 13 / 2,532 (0.5%) |
| youtube.com | 12 / 2,532 (0.5%) |
| cloudflare.com | 11 / 2,532 (0.4%) |

## 3. Non-ATS code that depends on a blocked ATS

| evidence kind | occurrences |
|---|---|
| global_read | 7,880 / 11,183 (70.5%) |
| load_handler | 3,292 / 11,183 (29.4%) |
| error | 11 / 11,183 (0.1%) |

| ATS global read undefined or named in an error (top 20) | sites |
|---|---|
| googletag | 743 / 2,532 (29.3%) |
| __gpp | 492 / 2,532 (19.4%) |
| __tcfapi | 386 / 2,532 (15.2%) |
| OneTrust | 303 / 2,532 (12.0%) |
| __uspapi | 297 / 2,532 (11.7%) |
| gtag | 271 / 2,532 (10.7%) |
| adsbygoogle | 266 / 2,532 (10.5%) |
| ga | 257 / 2,532 (10.2%) |
| pbjs | 206 / 2,532 (8.1%) |
| _comscore | 206 / 2,532 (8.1%) |
| fbq | 185 / 2,532 (7.3%) |
| _fbq | 159 / 2,532 (6.3%) |
| clarity | 152 / 2,532 (6.0%) |
| google_tag_manager | 133 / 2,532 (5.3%) |
| apstag | 112 / 2,532 (4.4%) |
| newrelic | 97 / 2,532 (3.8%) |
| ym | 91 / 2,532 (3.6%) |
| chartbeat | 91 / 2,532 (3.6%) |
| NREUM | 90 / 2,532 (3.6%) |
| google_tag_data | 82 / 2,532 (3.2%) |

## 4. Breakage cases by pattern

A case is one (site, signal) from the label. Pattern is assigned from evidence in the block visit (see catalog_ats.py). Restoration columns are over the cases that are in the real-time evaluation set (eval.jsonl).

| pattern | cases | sites | first: load / settle·scrolled / interaction | restored: fixed | stub | late | shadow swap | any tactic |
|---|---|---|---|---|---|---|---|---|
| P1 페이지 가림(anti-flicker)이 풀리지 않음 | 4 / 1,810 (0.2%) | 2 / 1,110 (0.2%) | 2 / 2 / 0 | 2 / 2 (100.0%) | 2 / 2 (100.0%) | 0 / 2 (0.0%) | 2 / 2 (100.0%) | 2 / 2 (100.0%) |
| P2 동의(CMP) 신호·UI 의존 (weak 1) | 2 / 1,810 (0.1%) | 2 / 1,110 (0.2%) | 1 / 1 / 0 | 0 / 1 (0.0%) | 0 / 1 (0.0%) | 0 / 1 (0.0%) | 0 / 1 (0.0%) | 0 / 1 (0.0%) |
| P3 레이아웃·광고 자리 의존 | 449 / 1,810 (24.8%) | 281 / 1,110 (25.3%) | 163 / 286 / 0 | 109 / 289 (37.7%) | 124 / 289 (42.9%) | 96 / 289 (33.2%) | 194 / 289 (67.1%) | 208 / 289 (72.0%) |
| P4 ATS 전역 미정의로 초기화 중단 (weak 70) | 99 / 1,810 (5.5%) | 99 / 1,110 (8.9%) | 0 / 0 / 99 | 10 / 62 (16.1%) | 6 / 62 (9.7%) | 40 / 62 (64.5%) | 48 / 62 (77.4%) | 51 / 62 (82.3%) |
| P5 로드 콜백 사슬 (onload/require) (weak 57) | 61 / 1,810 (3.4%) | 61 / 1,110 (5.5%) | 0 / 0 / 61 | 5 / 33 (15.2%) | 3 / 33 (9.1%) | 14 / 33 (42.4%) | 20 / 33 (60.6%) | 21 / 33 (63.6%) |
| P6 ATS 로더(태그 매니저·광고 로더) 하위 트리 소실 | 148 / 1,810 (8.2%) | 143 / 1,110 (12.9%) | 53 / 54 / 41 | 25 / 80 (31.2%) | 22 / 80 (27.5%) | 37 / 80 (46.2%) | 48 / 80 (60.0%) | 50 / 80 (62.5%) |
| P7 추적과 기능이 한 스크립트·호스트에 섞임 | 57 / 1,810 (3.1%) | 57 / 1,110 (5.1%) | 0 / 0 / 57 | 3 / 42 (7.1%) | 1 / 42 (2.4%) | 24 / 42 (57.1%) | 28 / 42 (66.7%) | 28 / 42 (66.7%) |
| P8 ATS 응답 데이터 의존 (weak 24) | 48 / 1,810 (2.7%) | 46 / 1,110 (4.1%) | 16 / 13 / 19 | 6 / 27 (22.2%) | 5 / 27 (18.5%) | 18 / 27 (66.7%) | 19 / 27 (70.4%) | 20 / 27 (74.1%) |
| P9 앱 부팅(하이드레이션) 중단 | 1 / 1,810 (0.1%) | 1 / 1,110 (0.1%) | 0 / 0 / 1 | – | – | – | – | – |
| P10 링크 이동이 추적에 걸림 | 94 / 1,810 (5.2%) | 94 / 1,110 (8.5%) | 0 / 0 / 94 | 21 / 50 (42.0%) | 22 / 50 (44.0%) | 21 / 50 (42.0%) | 19 / 50 (38.0%) | 31 / 50 (62.0%) |
| P11 폼 제출이 추적에 걸림 | 1 / 1,810 (0.1%) | 1 / 1,110 (0.1%) | 0 / 0 / 1 | – | – | – | – | – |
| P12 클릭 핸들러 중간 throw | 11 / 1,810 (0.6%) | 11 / 1,110 (1.0%) | 0 / 0 / 11 | 2 / 8 (25.0%) | 1 / 8 (12.5%) | 5 / 8 (62.5%) | 4 / 8 (50.0%) | 5 / 8 (62.5%) |
| P13 광고 SDK에 묶인 미디어 재생 | 45 / 1,810 (2.5%) | 45 / 1,110 (4.1%) | 12 / 33 / 0 | 11 / 27 (40.7%) | 10 / 27 (37.0%) | 9 / 27 (33.3%) | 15 / 27 (55.6%) | 15 / 27 (55.6%) |
| P16 콘솔 에러만 남음 | 216 / 1,810 (11.9%) | 216 / 1,110 (19.5%) | 216 / 0 / 0 | – | – | – | – | – |
| P17 정적 자원(이미지·폰트·임베드) 누락 | 336 / 1,810 (18.6%) | 301 / 1,110 (27.1%) | 143 / 193 / 0 | 77 / 197 (39.1%) | 84 / 197 (42.6%) | 87 / 197 (44.2%) | 125 / 197 (63.5%) | 129 / 197 (65.5%) |
| P18 느려짐 (타임아웃 대기) | 148 / 1,810 (8.2%) | 148 / 1,110 (13.3%) | 103 / 45 / 0 | 77 / 91 (84.6%) | 70 / 91 (76.9%) | 71 / 91 (78.0%) | 81 / 91 (89.0%) | 85 / 91 (93.4%) |
| P19 광고 차단 감지 벽 | 66 / 1,810 (3.6%) | 66 / 1,110 (5.9%) | 44 / 22 / 0 | 20 / 40 (50.0%) | 32 / 40 (80.0%) | 6 / 40 (15.0%) | 32 / 40 (80.0%) | 34 / 40 (85.0%) |
| P20 문서·이동 자체 차단 | 8 / 1,810 (0.4%) | 8 / 1,110 (0.7%) | 8 / 0 / 0 | 3 / 3 (100.0%) | 2 / 3 (66.7%) | 1 / 3 (33.3%) | 2 / 3 (66.7%) | 2 / 3 (66.7%) |
| P? 증거 부족 (기능 깨짐, 원인 미확정) (weak 16) | 16 / 1,810 (0.9%) | 16 / 1,110 (1.4%) | 0 / 0 / 16 | 5 / 11 (45.5%) | 3 / 11 (27.3%) | 9 / 11 (81.8%) | 9 / 11 (81.8%) | 9 / 11 (81.8%) |

- cases: 1,810 on 1,110 broken sites

## 5. Signal × pattern

| signal | P1 | P2 | P3 | P4 | P5 | P6 | P7 | P8 | P9 | P10 | P11 | P12 | P13 | P16 | P17 | P18 | P19 | P20 | P? |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C_content |  |  |  |  |  | 87 |  | 24 |  |  |  |  |  |  |  |  |  |  |  |
| E_error |  |  |  |  |  |  |  |  |  |  |  |  |  | 216 |  |  |  |  |  |
| F_func |  |  |  | 99 | 61 | 41 | 57 | 19 | 1 | 94 | 1 | 11 |  |  |  |  |  |  | 16 |
| G_gate | 2 | 1 |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 66 |  |  |
| L_placeholder |  |  |  |  |  | 20 |  | 5 |  |  |  |  |  |  |  |  |  |  |  |
| M_embeds |  | 1 |  |  |  |  |  |  |  |  |  |  |  |  | 117 |  |  |  |  |
| M_images |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 115 |  |  |  |  |
| M_media |  |  |  |  |  |  |  |  |  |  |  |  | 45 |  | 81 |  |  |  |  |
| N_nav |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 8 |  |
| P_perf |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 148 |  |  |  |
| V_blank | 2 |  | 56 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| V_fonts |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 23 |  |  |  |  |
| V_layout |  |  | 241 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| V_pixels |  |  | 152 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
