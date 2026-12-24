# P0: 필터 리스트 8종의 규칙 종류와 MV3 지원

Lists downloaded 2026-12-24 (/home/user/atr_data/lists8).

## 리스트별 규칙 수

| 리스트 | 전체 | 요청 규칙 | 요소 숨김 (일반 CSS) | 동적 요소 숨김 | 스크립트 주입 | HTML 필터 | 응답 본문 수정 |
|---|---|---|---|---|---|---|---|
| EasyList | 84,710 | 59,734 (70.5%) | 24,674 (29.1%) | 302 (0.4%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| EasyPrivacy | 57,175 | 57,122 (99.9%) | 2 (0.0%) | 4 (0.0%) | 46 (0.1%) | 1 (0.0%) | 0 (0.0%) |
| Peter Lowe's | 3,580 | 3,580 (100.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| Fanboy's Social | 13,958 | 666 (4.8%) | 13,241 (94.9%) | 51 (0.4%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| Anti-Adblock Warning Removal | 2,976 | 2,530 (85.0%) | 443 (14.9%) | 3 (0.1%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| uBO Privacy | 1,890 | 1,502 (79.5%) | 17 (0.9%) | 3 (0.2%) | 343 (18.1%) | 14 (0.7%) | 11 (0.6%) |
| AdGuard Tracking | 547,599 | 546,801 (99.9%) | 289 (0.1%) | 42 (0.0%) | 467 (0.1%) | 0 (0.0%) | 0 (0.0%) |
| Fanboy's Annoyance | 49,713 | 4,220 (8.5%) | 45,089 (90.7%) | 403 (0.8%) | 1 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| 합계 (중복 포함) | 761,601 | 676,155 (88.8%) | 83,755 (11.0%) | 808 (0.1%) | 857 (0.1%) | 15 (0.0%) | 11 (0.0%) |

- 중복을 뺀 규칙 수: 715,500.

## 규칙 종류별 적용 시점과 Chrome MV3 지원

| 종류 | 8종 합계 | 적용 시점 | MV3 |
|---|---|---|---|
| net_block | 668,194 (87.7%) | 요청 전 | dnr |
| net_allow | 4,572 (0.6%) | 요청 전 | dnr |
| net_redirect | 318 (0.0%) | 요청 전 (가짜 자원으로 대체) | dnr* |
| net_modify | 325 (0.0%) | 요청 전송·응답 수신 | dnr* |
| net_body | 11 (0.0%) | 응답 본문 수신 중 | no |
| net_popup | 2,746 (0.4%) | 새 탭이 열릴 때 | cs* |
| hide | 83,755 (11.0%) | 문서 시작 (CSS), 이후 DOM 생성마다 | cs |
| hide_proc | 808 (0.1%) | DOM 변화마다 (JS) | cs |
| scriptlet | 857 (0.1%) | 문서 시작, 페이지 스크립트 전 | cs |
| js_inject | 0 (0.0%) | 문서 시작, 페이지 스크립트 전 | cs* |
| css_inject | 0 (0.0%) | 문서 시작 (CSS) | cs |
| html_filter | 15 (0.0%) | 응답 HTML 파싱 전 | no |

- dnr: declarativeNetRequest 정적 규칙. dnr*: DNR로 되지만 제한이 있다(redirect는 extension에 든 고정 자원만, removeparam의 정규식 값·$cookie의 세부 조건은 근사).
- cs: content script 또는 scripting API(MAIN world). cs*: raw JS 주입은 원격 코드 금지 정책 때문에 extension에 미리 포함된 코드만 된다. popup은 tabs API로 흉내 낸다.
- no: Chrome MV3에서 표현 불가(응답 본문을 바꿀 수 없다).

## 요청 규칙의 옵션 (리스트별 상위)

- EasyList: popup 2,743, third-party 2,105, document 562, domain 522, script 433, image 220, generichide 167, subdocument 131, xmlhttprequest 131, stylesheet 29, media 18, rewrite 8 / 정규식 패턴 규칙 23
- EasyPrivacy: third-party 4,312, domain 666, script 481, image 294, xmlhttprequest 155, ping 59, redirect 29, subdocument 26, important 10, stylesheet 6, websocket 4, other 3 / 정규식 패턴 규칙 7
- Peter Lowe's:  / 정규식 패턴 규칙 0
- Fanboy's Social: third-party 181, script 23, image 17, domain 16, generichide 11, stylesheet 8, xmlhttprequest 6, subdocument 3 / 정규식 패턴 규칙 0
- Anti-Adblock Warning Removal: script 34, domain 27, generichide 16, third-party 15, xmlhttprequest 12, stylesheet 3 / 정규식 패턴 규칙 1
- uBO Privacy: image 303, doc 213, urlskip 208, script 105, removeparam 83, domain 75, 1p 48, redirect 43, 3p 41, match-case 35, to 30, important 29 / 정규식 패턴 규칙 46
- AdGuard Tracking: image 405,962, 3p 2,913, domain 2,186, script 404, redirect 231, xhr 162, important 101, subdocument 44, stylesheet 38, other 34, ping 31, all 30 / 정규식 패턴 규칙 25
- Fanboy's Annoyance: third-party 1,117, domain 259, script 256, media 69, xmlhttprequest 55, subdocument 35, stylesheet 31, image 23, generichide 13, popup 1 / 정규식 패턴 규칙 1

## DNR 규칙 수 한도

- 중복을 뺀 요청 규칙(본문 수정·popup 제외) 중 호스트 이름만 있는 규칙: 614,415. 옵션이 같은 것끼리 한 DNR 규칙의 requestDomains 목록으로 합치면 78개가 된다.
- 경로·와일드카드가 있거나 domain= 조건이 달린 규칙(하나씩 DNR 규칙이 됨): 26,203. 리스트별: EasyPrivacy 9,371, AdGuard Tracking 8,392, EasyList 3,815, Fanboy's Annoyance 2,547, uBO Privacy 1,324, Fanboy's Social 585, Anti-Adblock Warning Removal 169
- 정규식 규칙: 96 (한도 1,000. RE2 문법으로 안 되는 것은 버려진다. 미확인).
- 합친 뒤 필요한 정적 규칙: 약 26,377. Chrome 한도는 extension당 보장 30,000 + 공용 풀(전 extension 합계 최대 330,000).
- 합치지 않으면 요청 규칙만 67만 개로 한도를 넘는다. AdGuard Tracking의 40만 개는 이메일 추적 호스트($image)라 합쳐진다.
- domain= 조건이 같은 패턴 규칙을 더 합치는 최적화는 세지 않았다(상한 추정).

## 크롤러 엔진(@ghostery/adblocker 2.18.2)이 읽는 규칙
(`ats_trace/lists8_engine.mjs`)

| 리스트 | 요청 규칙 | 요소 숨김·주입 | 그중 스크립트 주입 | 못 읽는 규칙 |
|---|---|---|---|---|
| EasyList | 56,959 | 24,674 | 0 | 3,077 (대부분 $popup 2,743과 ABP 동적 숨김) |
| EasyPrivacy | 57,119 | 53 | 46 | 3 |
| Peter Lowe's | 3,580 | 0 | 0 | 0 |
| Fanboy's Social | 666 | 13,241 | 0 | 51 |
| Anti-Adblock Warning Removal | 2,530 | 443 | 0 | 3 |
| uBO Privacy | 1,241 | 371 | 343 | 278 (urlskip 등) |
| AdGuard Tracking | 546,790 | 782 | 462 | 27 |
| Fanboy's Annoyance | 4,219 | 45,089 | 0 | 405 (ABP 동적 숨김) |

- 못 읽는 규칙은 3,844 / 761,601 (0.5%). 크롤러 block 모드에 8종을 요소 숨김·스크립트 주입까지 켜서 넣을 수 있다.

## 식별 범위 변화: 2종 대 8종 (요청 규칙만)
기존 vanilla 방문(runs_v4/cdp) 260개 사이트, 요청 94,684건 (`ats_trace/lists8_coverage.mjs`).

| | ATS로 판정된 요청 |
|---|---|
| EasyList + EasyPrivacy (지금까지) | 53,260 (56.3%) |
| 8종 | 56,620 (59.8%) |
| 새로 잡힌 요청 | 3,360 (전체의 3.5%, 기존 ATS 대비 +6.3%) |

- 새로 잡힌 요청을 잡은 리스트 (중복 가능): Fanboy's Annoyance 2,564, AdGuard Tracking 1,493, Peter Lowe's 1,333, Anti-Adblock 562, Fanboy's Social 224, uBO Privacy 95.
- 새로 잡힌 호스트 상위: sync.inmobi.com 857, fundingchoicesmessages.google.com 557, cdn-ukwest.onetrust.com 261, b.hatena.ne.jp 120, cms.quantserve.com 109, cdn.consentmanager.net 91, platform.twitter.com 84, cmp.inmobi.com 59, buy-eu.piano.io 58.
- 내용: 새로 잡히는 것의 중심은 동의 관리(CMP: OneTrust, consentmanager, InMobi CMP, Google Funding Choices, iubenda, Osano), 소셜 위젯(Twitter, Hatena), 결제·로그인(Piano)이다. 추적 요청 자체의 증가는 작다.
- 의미: 8종으로 가면 차단 요청 수는 6% 늘 뿐이지만, 늘어나는 대상이 사이트 코드가 직접 부르는 CMP(`__tcfapi`)와 화면에 보이는 위젯이다. L1 의존과 X2 사례가 늘어날 것으로 예상한다(미측정).
