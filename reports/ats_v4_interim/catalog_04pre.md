# ATS case catalog (v4, interim)

- sites with usable vanilla (cdp) and block visits: 3,232
- sites where at least one ATS request is blocked: 3,016 / 3,232 (93.3%)
- sites where at least one ATS script is blocked: 2,887 / 3,232 (89.3%)
- sites where non-ATS code depends on a blocked ATS (reads an undefined ATS global, waits on load/error of a blocked script, or throws naming an ATS global): 2,209 / 3,232 (68.3%)
- labelled sites (cdp and ext agree, see all.md): 2,652; blocked but no breakage (P15 only): 1,314 / 2,652 (49.5%)

## 1. What is blocked

| request type | blocked requests |
|---|---|
| script | 26,111 / 48,088 (54.3%) |
| fetch | 7,707 / 48,088 (16.0%) |
| xhr | 4,683 / 48,088 (9.7%) |
| ping | 3,986 / 48,088 (8.3%) |
| image | 3,659 / 48,088 (7.6%) |
| document | 972 / 48,088 (2.0%) |
| stylesheet | 488 / 48,088 (1.0%) |
| other | 475 / 48,088 (1.0%) |
| font | 6 / 48,088 (0.0%) |
| media | 1 / 48,088 (0.0%) |

| category | blocked requests |
|---|---|
| tracking | 37,176 / 48,088 (77.3%) |
| ads | 10,912 / 48,088 (22.7%) |

| blocked domain (top 30) | sites |
|---|---|
| googletagmanager.com | 2,112 / 3,232 (65.3%) |
| doubleclick.net | 772 / 3,232 (23.9%) |
| cloudflareinsights.com | 634 / 3,232 (19.6%) |
| googlesyndication.com | 623 / 3,232 (19.3%) |
| google-analytics.com | 349 / 3,232 (10.8%) |
| scorecardresearch.com | 298 / 3,232 (9.2%) |
| googleapis.com | 253 / 3,232 (7.8%) |
| amazon-adsystem.com | 252 / 3,232 (7.8%) |
| chartbeat.com | 238 / 3,232 (7.4%) |
| google.com | 223 / 3,232 (6.9%) |
| facebook.net | 207 / 3,232 (6.4%) |
| permutive.app | 186 / 3,232 (5.8%) |
| taboola.com | 169 / 3,232 (5.2%) |
| blueconic.net | 167 / 3,232 (5.2%) |
| amazonaws.com | 153 / 3,232 (4.7%) |
| bqstreamer.com | 151 / 3,232 (4.7%) |
| rubiconproject.com | 149 / 3,232 (4.6%) |
| htlbid.com | 131 / 3,232 (4.1%) |
| ketchcdn.com | 128 / 3,232 (4.0%) |
| clarity.ms | 127 / 3,232 (3.9%) |
| yandex.ru | 113 / 3,232 (3.5%) |
| adobedtm.com | 109 / 3,232 (3.4%) |
| minutemediacdn.com | 109 / 3,232 (3.4%) |
| cxense.com | 109 / 3,232 (3.4%) |
| optable.co | 102 / 3,232 (3.2%) |
| typekit.net | 98 / 3,232 (3.0%) |
| truescuba.com | 95 / 3,232 (2.9%) |
| liadm.com | 95 / 3,232 (2.9%) |
| youtube.com | 92 / 3,232 (2.8%) |
| newrelic.com | 82 / 3,232 (2.5%) |

## 2. Who loads the blocked scripts (immediate loader of each blocked script request)

| loader | blocked script requests | sites |
|---|---|---|
| page/1p | 16,365 / 26,111 (62.7%) | 2,677 / 3,232 (82.8%) |
| 3p (non-ATS) | 4,631 / 26,111 (17.7%) | 1,382 / 3,232 (42.8%) |
| 1p script | 2,108 / 26,111 (8.1%) | 485 / 3,232 (15.0%) |
| other ATS | 1,289 / 26,111 (4.9%) | 401 / 3,232 (12.4%) |
| CMP | 861 / 26,111 (3.3%) | 122 / 3,232 (3.8%) |
| unknown | 744 / 26,111 (2.8%) | 84 / 3,232 (2.6%) |
| tag manager | 113 / 26,111 (0.4%) | 19 / 3,232 (0.6%) |

Same, measured in the vanilla visit (provenance of the scripts that block mode blocks):

| loader in vanilla | blocked script requests | sites |
|---|---|---|
| page/1p | 7,878 / 12,603 (62.5%) | 1,848 / 3,232 (57.2%) |
| other ATS | 1,782 / 12,603 (14.1%) | 583 / 3,232 (18.0%) |
| 1p script | 1,147 / 12,603 (9.1%) | 263 / 3,232 (8.1%) |
| CMP | 809 / 12,603 (6.4%) | 122 / 3,232 (3.8%) |
| 3p (non-ATS) | 699 / 12,603 (5.5%) | 215 / 3,232 (6.7%) |
| tag manager | 183 / 12,603 (1.5%) | 56 / 3,232 (1.7%) |
| unknown | 105 / 12,603 (0.8%) | 64 / 3,232 (2.0%) |

| ATS ancestors above a blocked script (vanilla chain) | blocked script requests |
|---|---|
| 0 | 9,574 / 12,603 (76.0%) |
| 1 | 2,202 / 12,603 (17.5%) |
| 2 | 506 / 12,603 (4.0%) |
| 3+ | 321 / 12,603 (2.5%) |

- sites where a blocked script, in the vanilla visit, loads non-ATS code (collateral: never loads under block): 899 / 3,232 (27.8%)

| collateral non-ATS domain (top 20) | sites |
|---|---|
| privacymanager.io | 127 / 3,232 (3.9%) |
| mrf.io | 79 / 3,232 (2.4%) |
| yastatic.net | 45 / 3,232 (1.4%) |
| cookielaw.org | 44 / 3,232 (1.4%) |
| ocmthood.com | 40 / 3,232 (1.2%) |
| 152media-ssp.com | 39 / 3,232 (1.2%) |
| google.com | 31 / 3,232 (1.0%) |
| yimg.jp | 30 / 3,232 (0.9%) |
| googleapis.com | 26 / 3,232 (0.8%) |
| sbgi.net | 26 / 3,232 (0.8%) |
| deeperdive.ai | 25 / 3,232 (0.8%) |
| rtbwise.com | 21 / 3,232 (0.6%) |
| inmobi.com | 19 / 3,232 (0.6%) |
| cookiebot.com | 19 / 3,232 (0.6%) |
| mail.ru | 18 / 3,232 (0.6%) |
| jsdelivr.net | 18 / 3,232 (0.6%) |
| cloudfront.net | 16 / 3,232 (0.5%) |
| hs-scripts.com | 16 / 3,232 (0.5%) |
| mantis-intelligence.com | 16 / 3,232 (0.5%) |
| consentmanager.net | 15 / 3,232 (0.5%) |

## 3. Non-ATS code that depends on a blocked ATS

| evidence kind | occurrences |
|---|---|
| global_read | 10,482 / 14,922 (70.2%) |
| load_handler | 4,429 / 14,922 (29.7%) |
| error | 11 / 14,922 (0.1%) |

| ATS global read undefined or named in an error (top 20) | sites |
|---|---|
| googletag | 953 / 3,232 (29.5%) |
| __gpp | 637 / 3,232 (19.7%) |
| __tcfapi | 491 / 3,232 (15.2%) |
| __uspapi | 386 / 3,232 (11.9%) |
| OneTrust | 382 / 3,232 (11.8%) |
| gtag | 342 / 3,232 (10.6%) |
| adsbygoogle | 336 / 3,232 (10.4%) |
| ga | 329 / 3,232 (10.2%) |
| _comscore | 273 / 3,232 (8.4%) |
| pbjs | 272 / 3,232 (8.4%) |
| fbq | 251 / 3,232 (7.8%) |
| _fbq | 218 / 3,232 (6.7%) |
| clarity | 194 / 3,232 (6.0%) |
| google_tag_manager | 170 / 3,232 (5.3%) |
| apstag | 150 / 3,232 (4.6%) |
| newrelic | 126 / 3,232 (3.9%) |
| ym | 124 / 3,232 (3.8%) |
| chartbeat | 122 / 3,232 (3.8%) |
| NREUM | 119 / 3,232 (3.7%) |
| _sf_async_config | 113 / 3,232 (3.5%) |

## 4. Breakage cases by pattern

A case is one (site, signal) from the label. Pattern is assigned from evidence in the block visit (see catalog_ats.py). Restoration columns are over the cases that are in the real-time evaluation set (eval.jsonl).

| pattern | cases | sites | first: load / settle·scrolled / interaction | restored: fixed | stub | late | shadow swap | any tactic |
|---|---|---|---|---|---|---|---|---|
| P1 페이지 가림(anti-flicker)이 풀리지 않음 | 4 / 1,924 (0.2%) | 2 / 1,187 (0.2%) | 2 / 2 / 0 | 2 / 2 (100.0%) | 2 / 2 (100.0%) | 0 / 2 (0.0%) | 2 / 2 (100.0%) | 2 / 2 (100.0%) |
| P2 동의(CMP) 신호·UI 의존 (weak 1) | 2 / 1,924 (0.1%) | 2 / 1,187 (0.2%) | 1 / 1 / 0 | 0 / 1 (0.0%) | 0 / 1 (0.0%) | 0 / 1 (0.0%) | 0 / 1 (0.0%) | 0 / 1 (0.0%) |
| P3 레이아웃·광고 자리 의존 | 477 / 1,924 (24.8%) | 301 / 1,187 (25.4%) | 167 / 310 / 0 | 124 / 317 (39.1%) | 135 / 317 (42.6%) | 114 / 317 (36.0%) | 212 / 317 (66.9%) | 229 / 317 (72.2%) |
| P4 ATS 전역 미정의로 초기화 중단 (weak 76) | 108 / 1,924 (5.6%) | 108 / 1,187 (9.1%) | 0 / 0 / 108 | 12 / 71 (16.9%) | 6 / 71 (8.5%) | 46 / 71 (64.8%) | 55 / 71 (77.5%) | 59 / 71 (83.1%) |
| P5 로드 콜백 사슬 (onload/require) (weak 63) | 67 / 1,924 (3.5%) | 67 / 1,187 (5.6%) | 0 / 0 / 67 | 6 / 39 (15.4%) | 3 / 39 (7.7%) | 17 / 39 (43.6%) | 23 / 39 (59.0%) | 24 / 39 (61.5%) |
| P6 ATS 로더(태그 매니저·광고 로더) 하위 트리 소실 | 155 / 1,924 (8.1%) | 150 / 1,187 (12.6%) | 56 / 57 / 42 | 29 / 87 (33.3%) | 25 / 87 (28.7%) | 40 / 87 (46.0%) | 53 / 87 (60.9%) | 56 / 87 (64.4%) |
| P7 추적과 기능이 한 스크립트·호스트에 섞임 | 61 / 1,924 (3.2%) | 61 / 1,187 (5.1%) | 0 / 0 / 61 | 4 / 46 (8.7%) | 2 / 46 (4.3%) | 26 / 46 (56.5%) | 31 / 46 (67.4%) | 31 / 46 (67.4%) |
| P8 ATS 응답 데이터 의존 (weak 25) | 50 / 1,924 (2.6%) | 48 / 1,187 (4.0%) | 16 / 14 / 20 | 6 / 29 (20.7%) | 6 / 29 (20.7%) | 19 / 29 (65.5%) | 21 / 29 (72.4%) | 22 / 29 (75.9%) |
| P9 앱 부팅(하이드레이션) 중단 | 1 / 1,924 (0.1%) | 1 / 1,187 (0.1%) | 0 / 0 / 1 | – | – | – | – | – |
| P10 링크 이동이 추적에 걸림 | 98 / 1,924 (5.1%) | 98 / 1,187 (8.3%) | 0 / 0 / 98 | 24 / 54 (44.4%) | 25 / 54 (46.3%) | 24 / 54 (44.4%) | 21 / 54 (38.9%) | 34 / 54 (63.0%) |
| P11 폼 제출이 추적에 걸림 | 1 / 1,924 (0.1%) | 1 / 1,187 (0.1%) | 0 / 0 / 1 | – | – | – | – | – |
| P12 클릭 핸들러 중간 throw | 13 / 1,924 (0.7%) | 13 / 1,187 (1.1%) | 0 / 0 / 13 | 2 / 10 (20.0%) | 1 / 10 (10.0%) | 7 / 10 (70.0%) | 6 / 10 (60.0%) | 7 / 10 (70.0%) |
| P13 광고 SDK에 묶인 미디어 재생 | 48 / 1,924 (2.5%) | 48 / 1,187 (4.0%) | 13 / 35 / 0 | 13 / 30 (43.3%) | 11 / 30 (36.7%) | 10 / 30 (33.3%) | 17 / 30 (56.7%) | 17 / 30 (56.7%) |
| P16 콘솔 에러만 남음 | 232 / 1,924 (12.1%) | 232 / 1,187 (19.5%) | 232 / 0 / 0 | – | – | – | – | – |
| P17 정적 자원(이미지·폰트·임베드) 누락 | 355 / 1,924 (18.5%) | 319 / 1,187 (26.9%) | 153 / 202 / 0 | 83 / 216 (38.4%) | 91 / 216 (42.1%) | 94 / 216 (43.5%) | 136 / 216 (63.0%) | 141 / 216 (65.3%) |
| P18 느려짐 (타임아웃 대기) | 156 / 1,924 (8.1%) | 156 / 1,187 (13.1%) | 108 / 48 / 0 | 83 / 99 (83.8%) | 77 / 99 (77.8%) | 78 / 99 (78.8%) | 88 / 99 (88.9%) | 93 / 99 (93.9%) |
| P19 광고 차단 감지 벽 | 68 / 1,924 (3.5%) | 68 / 1,187 (5.7%) | 44 / 24 / 0 | 20 / 42 (47.6%) | 33 / 42 (78.6%) | 7 / 42 (16.7%) | 33 / 42 (78.6%) | 35 / 42 (83.3%) |
| P20 문서·이동 자체 차단 | 10 / 1,924 (0.5%) | 10 / 1,187 (0.8%) | 10 / 0 / 0 | 3 / 5 (60.0%) | 3 / 5 (60.0%) | 2 / 5 (40.0%) | 3 / 5 (60.0%) | 3 / 5 (60.0%) |
| P? 증거 부족 (기능 깨짐, 원인 미확정) (weak 18) | 18 / 1,924 (0.9%) | 18 / 1,187 (1.5%) | 0 / 0 / 18 | 6 / 13 (46.2%) | 4 / 13 (30.8%) | 11 / 13 (84.6%) | 11 / 13 (84.6%) | 11 / 13 (84.6%) |

- cases: 1,924 on 1,187 broken sites

## 5. Signal × pattern

| signal | P1 | P2 | P3 | P4 | P5 | P6 | P7 | P8 | P9 | P10 | P11 | P12 | P13 | P16 | P17 | P18 | P19 | P20 | P? |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C_content |  |  |  |  |  | 93 |  | 25 |  |  |  |  |  |  |  |  |  |  |  |
| E_error |  |  |  |  |  |  |  |  |  |  |  |  |  | 232 |  |  |  |  |  |
| F_func |  |  |  | 108 | 67 | 42 | 61 | 20 | 1 | 98 | 1 | 13 |  |  |  |  |  |  | 18 |
| G_gate | 2 | 1 |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 68 |  |  |
| L_placeholder |  |  |  |  |  | 20 |  | 5 |  |  |  |  |  |  |  |  |  |  |  |
| M_embeds |  | 1 |  |  |  |  |  |  |  |  |  |  |  |  | 127 |  |  |  |  |
| M_images |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 120 |  |  |  |  |
| M_media |  |  |  |  |  |  |  |  |  |  |  |  | 48 |  | 84 |  |  |  |  |
| N_nav |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 10 |  |
| P_perf |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 156 |  |  |  |
| V_blank | 2 |  | 58 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| V_fonts |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 24 |  |  |  |  |
| V_layout |  |  | 256 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| V_pixels |  |  | 163 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
