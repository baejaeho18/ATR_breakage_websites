# 1·2단계 뒤에 실제로 깨진 49개 사이트의 원인 분류

대상: 직접 판정에서 깨졌다고 본 49개 사이트(`residual_judge.md`). 가짜 응답 방문의 기록(가짜로 준 요청 목록, 그 방문에서만 난 예외, 페이지 코드가 보낸 요청, 경고창 문구)으로 원인을 붙였다.

## 1. 요약

| 원인 | 사이트 | 고치는 방법 |
|---|---|---|
| 사이트 자신의 필수 파일이 필터 규칙에 걸림 | 8/49 (16.3%) | 그 파일은 허용한다 (규칙 표 수정). 패치 생성 불필요 |
| 페이지가 쓰는 전역 이름이 가짜 API 목록에 없음 | 7/49 (14.3%) | 1단계 목록에 이름을 더한다. 사이트별 패치 불필요 |
| 이름은 있는데 가짜 API·가짜 응답의 모양이 실제와 다름 | 4/49 (8.2%) | 서비스별 가짜 API·응답을 만든다 (3단계 패치, 서비스 단위) |
| 차단 탐지: 광고 스크립트 주소를 직접 요청해 보고 판단 | 9/49 (18.4%) | 2단계의 가짜 응답을 진짜처럼 보이게 고친다 (내용이 있는 본문, 응답 헤더). 여러 사이트에 공통. 통하는지는 미검증 |
| 차단 탐지: 같은 탐지 서비스 (secure.<사이트>/tag/v2/tag.js) | 6/49 (12.2%) | 서비스 단위 패치 하나로 6개 사이트 |
| 차단 탐지: 사이트별 코드, 탐지 방법 미확인 | 7/49 (14.3%) | 사이트별 패치 (경고창 제거). 탐지 방법은 코드를 읽어야 안다 |
| 원인 미확인 | 8/49 (16.3%) | 조사 필요 |
| 합계 | 49/49 (100.0%) | |

- **사이트별 패치 없이 고칠 수 있는 것이 24/49 (49.0%)다.** 규칙 표 수정 8개, 1단계 이름 추가 7개, 2단계 가짜 응답 개선 9개다.
- **서비스 단위 패치가 필요한 것이 10/49 (20.4%)다.**
- **사이트별 패치가 필요한 것이 7/49 (14.3%), 원인을 모르는 것이 8/49 (16.3%)다.**
- 차단 탐지는 모두 22/49 (44.9%)다. 그중 9개는 광고 스크립트 주소를 직접 요청해 보는 같은 방식이다.

## 2. 사이트별

### 사이트 자신의 필수 파일이 필터 규칙에 걸림 (8개)

| 사이트 | 증거 |
|---|---|
| ads.tekhnodom.ru | 자기 도메인의 앱 스크립트·스타일시트가 `://ads.` 규칙에 걸림 |
| ads2.bid | 자기 도메인의 스타일시트·이미지가 `://ads2.` 규칙에 걸림 |
| popads.net | static.popads.net의 스타일시트·jQuery가 `||popads.net^` 규칙에 걸림 |
| rootzaffiliates.com | 자기 도메인의 스타일시트·앱 스크립트가 `||rootzaffiliates.com^` 규칙에 걸림 |
| pixel.facebook.com | 자기 도메인의 이미지·요청이 `||pixel.facebook.com^` 규칙에 걸림 |
| tii.la | 자산 호스트 shrinkearn.com의 스타일시트 8개가 걸림 |
| taboolanews.com | www.taboola.com의 스타일시트·이미지가 걸림 |
| kledgeb.blogspot.com | 자기 스크립트(kledgeb.github.io)가 걸림 (추정) |

### 페이지가 쓰는 전역 이름이 가짜 API 목록에 없음 (7개)

| 사이트 | 증거 |
|---|---|
| my.goabode.com | `Fingerprint2 is not defined` |
| m.renrenche.com | `clickLog is not defined` |
| school.yangcongxueyuan.com | `OnionWebMonitor is not defined` |
| sharpen-free-design-generator.netlify.app | fathom의 `trackGoal`을 읽다 예외 |
| onetz.de | `Matomo is not defined` |
| retroradio.hu | `advads is not defined`, `ado.refresh is not a function` |
| foxla.com | `window.Fennec is not a constructor` |

### 이름은 있는데 가짜 API·가짜 응답의 모양이 실제와 다름 (4개)

| 사이트 | 증거 |
|---|---|
| clickorlando.com | `t.getSlotElementId is not a function` (Google 광고 태그) |
| nap-camp.com | `….then is not a function` (prebid) |
| gingerfulhair.com | `data.replace is not a function` (가짜 응답 본문을 문자열로 씀) |
| thenationaldesk.com | 영상 광고 SDK를 가짜로 주자 플레이어가 소스를 못 읽음 |

### 차단 탐지: 광고 스크립트 주소를 직접 요청해 보고 판단 (9개)

| 사이트 | 증거 |
|---|---|
| danet.vn | 광고 스크립트 5곳에 HEAD 요청 |
| dumpert.nl | gpt.js, adsbygoogle.js를 fetch |
| theappstore.org | adsbygoogle.js를 fetch |
| nypost.com | adsbygoogle.js에 HEAD 요청. 단순 차단에서는 경고창이 없었음 |
| pastedownload.com | ad-provider.js를 fetch |
| nexustc18.com | ad-provider.js 2곳을 fetch + 미끼 스크립트 |
| fmodpro.com | cloudfront의 탐지용 주소를 fetch |
| gamemod.blog.fc2.com | adsbygoogle.js를 fetch한 뒤 화면을 비움 |
| helpsupport.blog.fc2.com | adsbygoogle.js를 fetch한 뒤 화면을 비움 |

### 차단 탐지: 같은 탐지 서비스 (secure.<사이트>/tag/v2/tag.js) (6개)

| 사이트 | 증거 |
|---|---|
| cricket365.com | 같은 경고창 문구, 같은 스크립트 경로 |
| golf365.com | 같은 경고창 문구, 같은 스크립트 경로 |
| loverugbyleague.com | 같은 경고창 문구, 같은 스크립트 경로 |
| planetf1.com | 같은 경고창 문구, 같은 스크립트 경로 |
| planetfootball.com | 같은 경고창 문구, 같은 스크립트 경로 |
| tennis365.com | 같은 경고창 문구, 같은 스크립트 경로 |

### 차단 탐지: 사이트별 코드, 탐지 방법 미확인 (7개)

| 사이트 | 증거 |
|---|---|
| ge-map-overlays.appspot.com | – |
| hilites.today | – |
| lihatgambar.my.id | – |
| mixrootmod.com | – |
| motherjones.com | 하단 안내 띠 |
| teachoo.com | 자기 도메인의 prebid.js가 가짜로 바뀜 |
| waiting.info | 자기 도메인의 rad_singlepageapp.js가 가짜로 바뀜 |

### 원인 미확인 (8개)

| 사이트 | 증거 |
|---|---|
| eldo.lu | 가짜로 준 것은 스크립트 3개뿐 |
| enoteca.co.jp | 단서: enoteca.app.baqend.com 스크립트 |
| golfroyale.io | 단서: 게임 광고 SDK(api.adinplay.com)의 콜백을 기다리는 듯 |
| japannews.yomiuri.co.jp | 단순 차단에서는 정상 |
| prizehometickets.com.au | 가짜로 준 것은 태그 관리자와 통계 스크립트뿐 |
| rbbtoday.com | – |
| taughtie.campusfrance.org | 가짜로 준 것은 통계 스크립트 1개. 페이지가 차단기 오류를 띄움 |
| webcams-texel.nl | 단서: 같은 운영사 도메인(bekijknederland.nl) 스크립트 |

## 3. 한계

- 원인은 기록을 읽고 붙인 것이다. 고쳐서 다시 방문해 확인한 것은 하나도 없다.
- "광고 스크립트 주소를 직접 요청"한 사이트에서 그 요청이 탐지의 근거인지는 확인하지 못했다. 요청이 있었다는 것만 기록에 있다.
- 원인이 둘 이상일 수 있는데 하나만 붙였다.
- 분류자는 한 명(작성자)이다.
