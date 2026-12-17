# ATS 사례 카탈로그: 패턴별 실제 코드·출처·체인, 대처 시간대, patch 방법, 통계

작성: 2026-12-17 (v4 크롤 중간 데이터). 생성 스크립트: `ats_trace/catalog_ats.py`, `ats_trace/classify_urls.mjs`. 자동 생성 표: `reports/ats_v4_interim/catalog_03.md`.

---

## 0. 데이터 범위: 아직 전부가 아니다

| 항목 | 값 |
|---|---|
| 대상 | 9,366개 사이트 |
| 4개 기본 모드(cdp, ext, block, fixed) 방문을 마친 사이트 | 3,708 / 9,366 (39.6%) |
| 그중 두 vanilla 방문(cdp, ext)이 정상 로드된 사이트 (라벨 대상) | 2,477 / 3,708 (66.8%) |
| 7개 모드(+shadow, stub, late) 전부와 라벨이 있는 사이트 (실시간 평가 대상) | 1,502 |
| 남은 시간 | 첫 순회 약 37시간, 이후 late 모드가 없던 1,412개 사이트 재방문 |

모든 표는 크롤이 끝나면 같은 명령으로 다시 계산한다(§7). 아래 수치는 **2,532개 사이트(cdp·block 둘 다 정상)** 와 **1,110개 breakage 사이트의 사례 1,810건** 기준이다.

용어:
- **사례(case)**: (사이트, 증상) 한 쌍이다. 한 사이트에 레이아웃 붕괴와 기능 고장이 같이 있으면 사례가 2건이다.
- **소비자(consumer)**: ATS가 만들던 것(전역 함수, 콜백, DOM, 데이터)을 쓰는 사이트 코드.
- **체인(chain)**: 차단된 스크립트를 누가 삽입했는지의 경로다(vanilla 방문의 hook 기록). 예: `page → gtm.js → hotjar.js`.
- **무력화(neutralize)**: 차단 대신 ATS 코드를 실행시키되, 쿠키·Referer 없이 받아 오고, 데이터 전송은 브라우저 안에서 가짜 응답으로 끝내는 것이다(v4의 `shadow` 모드).

---

## 1. 질문에 대한 답: "차단 전에 미리 알아서, 겉으로는 차단 안 한 것처럼 보이되 ATS 쪽만 patch할 수 없나?"

**할 수 있다. 그리고 그게 기본값이어야 한다.** 근거는 세 가지다.

**(1) "차단하고 깨지면 고친다"는 사용자에게 breakage를 보여 준다.** 에러만 남는 P16을 뺀 breakage 1,594건 중 545건(34.2%)이 첫 화면(load 시점)에 이미 보인다(§5 표의 load 열). 사후 수리는 이 사례들을 구하지 못한다.

**(2) "미리 예측해서 위험한 ATS만 허용한다"도 정확하지 않다.** 사이트 코드가 차단된 ATS에 의존하는 흔적이 있는지만 보고 breakage를 예측해 보았다. 의존 흔적은 정의되지 않은 ATS 전역 읽기, 차단된 스크립트에 붙은 load/error 핸들러다.

| 의존 흔적 (block 방문 기록) | 사이트 | 그중 breakage (에러만 남은 것 제외) |
|---|---|---|
| 없음 | 635 | 181 (28.5%) |
| 전역 읽기만 | 935 | 325 (34.8%) |
| load/error 핸들러만 | 93 | 45 (48.4%) |
| 둘 다 | 646 | 320 (49.5%) |

- 흔적이 있어도 절반은 멀쩡하다. `typeof` 검사, try/catch, 큐 패턴 같은 방어 코드가 있기 때문이다.
- 흔적이 없어도 28.5%는 깨진다. 레이아웃 붕괴, 정적 자원 누락, 로더 하위 트리 소실은 의존 흔적을 남기지 않는다.
- 결론: 정적인 의존 분석만으로는 "차단해도 되는가"를 결정할 수 없다.

**(3) 그래서 "판단"이 아니라 "무력화"를 기본으로 한다.**
- **원칙**: 응답을 아무도 쓰지 않는 요청(픽셀, beacon, 전송용 fetch)만 진짜로 차단한다. 코드(script/stylesheet/frame)는 실행시키되 식별 정보를 떼고, 그 코드가 보내는 데이터는 브라우저 안에서 가짜로 응답한다.
- **사용자 시점**: 페이지는 차단하지 않은 것처럼 동작한다.
- **추적자 시점**: 쿠키도 Referer도 없는 코드 요청만 받는다. 실제 행동 데이터는 받지 못한다.

| v4 측정 (실시간 평가 1,502개 사이트 중 깨진 538개) | 결과 |
|---|---|
| 처음부터 무력화한 페이지(shadow)가 깨진 사이트를 완전히 복구 | 328 / 538 (61.0%) |
| 무력화가 원래 멀쩡하던 사이트를 새로 깨뜨림 | 0 / 964 (0.0%) |
| 무력화 중 ATS 요청이 실제로 나간 비율 (코드 요청만, 쿠키·Referer 없음) | 40,888 / 108,139 (37.8%) |
| 브라우저 안에서 가짜 응답으로 끝난 비율 (밖으로 나가지 않음) | 67,251 / 108,139 (62.2%) |
| stub(0 ms 템플릿, 네트워크 없음)만으로 복구 | 163 / 538 (30.3%) |
| stub → late → shadow 중 하나로 복구 | 358 / 538 (66.5%) |

남은 34%가 실제로 사용자 대처(§3)와 LLM patch(§4)가 필요한 몫이다. 이 몫은 다음 셋으로 나뉜다.
- 무력화로도 안 되는 것: 진짜 데이터가 필요한 기능(P7, P8), 추적 전송 자체를 검사하는 광고 차단 감지 벽(P19 일부).
- 링크 이동(P10): 무력화 복구율이 38.0%로 가장 낮다.
- 측정 잡음.

무력화의 비용은 두 가지다.
1. ATS CDN이 사용자의 IP와 방문 시각을 본다. 어느 페이지인지는 Referer가 없으므로 직접 알 수 없다. 다만 사이트별로 다른 스크립트 URL(예: `gtm.js?id=GTM-XXXX`)은 사이트를 드러낸다. 이런 URL은 캐시된 일반 사본으로 바꾸는 것이 다음 단계다.
2. ATS 코드가 브라우저 안에서 실행된다. 지문 수집 API 호출은 hook으로 기록되므로, 필요하면 그 값만 가짜로 바꿀 수 있다.

---

## 2. 사용자에게 보이는 대처: 시간대 여섯 개

제안된 분류(미리 처리 / 짧은 로딩 효과 / 즉시 처리 / 짧은 새로고침 / 허용 묻기 / 경고 알림)를 그대로 쓰고, 각 시간대에 브라우저가 무엇을 해야 하는지를 정했다.

| 시간대 | 사용자가 보는 것 | 그 시간 동안 브라우저가 하는 일 | 해당 패턴 | 이번 데이터로 본 한계 |
|---|---|---|---|---|
| **T0 미리 처리** (0 ms) | 아무것도 (정상 페이지) | document_start 전에 ATS 요청마다 결정한다: 전송 전용이면 차단, 코드이고 알려진 벤더면 **stub**, 그 외 코드는 **무력화 로드**. 근거는 벤더 템플릿, 사이트별 이전 기록, HTML 정적 검사(anti-flicker, `MTIConfig`, `await init`) | P1, P4, P5, P9, P10, P11, P12, P13, P15, P18, P19 | stub만 쓰면 30.3%, 무력화까지 쓰면 61.0% |
| **T1 짧은 로딩 효과** (0.3–1.5 s) | 짧은 로딩 표시 (진행 막대, 흐린 화면) | 첫 페인트를 잠시 붙잡고, 숨은 무력화 페이지를 같이 띄워 두 버전의 첫 화면을 비교한다. 다르면 무력화 버전을 보여 준다 | P1, P3, P17, P19, P20 (load 시점에 드러나는 것) | 이 지연은 사이트당 1회만 쓴다. 다음 방문부터는 T0로 승격 |
| **T2 즉시 처리** (< 100 ms, 제자리) | 잠깐 깜빡임, 또는 없음 | DOM만 고친다: `html{visibility}` 해제, 스크롤 잠금 해제, 감지 벽 오버레이 제거. 클릭 가드(클릭 후 N ms 안에 이동이 없으면 href로 직접 이동), 제출 가드(`form.submit()`) | P1, P2(UI 잔여), P10, P11, P19 | 클릭 가드는 href가 있는 링크(P10)만 고친다. 버튼(P12)은 이동할 곳이 없어 고치지 못한다 |
| **T3 짧은 새로고침/교체** (1–3 s) | 화면이 한 번 바뀜 (새로고침처럼 보이지만 네트워크 재요청 없음) | 이미 뒤에서 돌던 무력화 페이지로 탭 내용을 바꾼다(prerender 활성화와 같은 방식). 스크롤 위치를 옮긴다 | P3, P4, P5, P6, P8, P9, P13, P17 | 입력한 내용이 있으면 쓸 수 없다. load 직후에만 |
| **T4 허용 묻기** (사용자 응답 대기) | "이 기능(채팅·리뷰·로그인·영상 광고)은 추적 스크립트가 제공합니다. 이번만 허용할까요?" | 묻는 동안 해당 ATS 하나만 진짜로(쿠키 포함) 허용한 버전을 **준비만** 한다. 요청은 아직 보내지 않는다. 승인 즉시 그 스크립트를 제자리에 다시 삽입한다(late 방식). 거절이면 그 기능 자리에 "꺼져 있음" 안내를 남긴다 | P7, P8, P14 | 무력화로는 진짜 데이터가 오지 않는 경우만. P7의 66.7%는 무력화로 해결되므로 묻지 않는다 |
| **T5 경고 알림** (비차단 토스트 2–4 s) | "이 페이지 일부가 차단 때문에 동작하지 않을 수 있습니다 [허용] [닫기]" | 사용자를 막지 않는다. 뒤에서 그 사례 기록(§4.2)을 LLM patch 생성 대기열에 넣는다. 다음 방문부터는 T0 | 무력화·stub·교체로 안 된 나머지 (실시간 평가 538개 중 180개, 33.5%) | 사용자에게 선택 부담이 생긴다. 사이트당 1회만 |

정리하면 다음과 같다.
- **"미리 처리"의 실체는 "차단 대신 무력화"다.** 차단 먼저 하고 고치는 것이 아니라, 처음부터 깨지지 않는 방식으로 막는다.
- 무력화가 모자라는 경우만 T1~T5로 내려간다. 각 시간대의 처리 결과(어떤 템플릿·patch가 통했는가)는 사이트별로 저장된다. 다음 방문에는 T0에서 쓴다.

---

## 3. 패턴 카드: 실제 코드(간소화), 출처, 체인, 통계, 대처

표기:
- 코드는 실제 파일에서 가져와 이름과 구조만 줄였다. `// ← 끊기는 곳`은 block 방문에서 에러나 대기가 생긴 위치다.
- "출처"의 URL과 줄:열은 크롤 기록(stack, hook `loc`)에서 가져왔다. 코드 본문은 2026-12-17에 같은 URL에서 다시 받았다.
- 통계는 §5 표와 같다(사례 / 1,810, 사이트 / 1,110). 복구율은 실시간 평가 대상 사례 기준이다.

### P1. 페이지 가림이 풀리지 않음 (anti-flicker / FOUT 숨김)

```js
// fast.fonts.net/jsapi/<project>.js  (Monotype 웹폰트 프로젝트 로더, 허용됨)
function mti_loadScript(cb) {
  if (MTIConfig.EnableCustomFOUTHandler == 1)
    document.documentElement.style.visibility = "hidden";   // 페이지 전체 숨김
  load("https://fast.fonts.net/jsapi/core/mt.js", cb);      // ← EasyPrivacy가 차단
}
mti_loadScript(function () {        // mt.js가 로드되어야 실행
  MonoTypeWebFonts.loadFonts();     //   폰트 적용 후 visibility 해제
  setTimeout(MonoTypeWebFonts.cleanup, 40000);  // 40초 폴백도 이 콜백 안에 있음 → 영영 실행 안 됨
});
```
- 출처:
  - kinsfarmmarket.com, abeautifuldominion.com (block 방문 `html_vis: hidden`, `body_vis: hidden`)
  - 차단된 것: `https://fast.fonts.net/jsapi/core/mt.js`
  - 체인: `page → fast.fonts.net/jsapi/504a6227-….js (허용) → mt.js (차단)`
- 핵심: A/B 테스트 도구만이 아니라 **폰트 추적 로더**도 같은 구조다. 해제 코드와 폴백 타이머가 차단된 스크립트의 콜백 안에 있어서, 폴백이 있어도 동작하지 않는다.
- 통계: 사례 4 / 1,810 (0.2%), 사이트 2. 복구: stub 2/2, shadow 2/2, late 0/2.
  - late가 실패하는 이유: 숨김은 이미 load 전에 걸렸고, late 삽입은 해제 콜백을 다시 연결하지 못한다.
- 대처:
  - T0: `MTIConfig.EnableCustomFOUTHandler`나 `async-hide` 스니펫을 HTML에서 보면, 해당 로더를 무력화로 로드한다.
  - T2: `html/body`의 `visibility:hidden`, `opacity:0`, `.async-hide`를 제거한다. 일반 템플릿이라 LLM이 필요 없다.

### P2. 동의(CMP) 신호·UI 의존

- 증거: tarnkappe.info. 차단된 것은 `cdn.privacy-mgmt.com/wrapper/v2/pv-data`(Sourcepoint CMP 데이터)이고, 동의 결과를 기다리던 임베드가 사라졌다(M_embeds).
- 실제 코드: 아직 확보하지 못했다. 이 사이트의 CMP 래퍼 코드가 크롤 이후 바뀌었다.
- 통계: 사례 2 / 1,810 (0.1%).
  - 예상보다 적은 이유: EasyList와 EasyPrivacy는 CMP 자체를 거의 막지 않는다.
  - 반대 방향의 문제는 크다. **차단된 ATS가 CMP를 로드하던 사이트가 많다**(§6.3). privacymanager.io 107개(4.2%), cookielaw.org 35개(1.4%), inmobi.com 16개, cookiebot.com 16개, consentmanager.net 14개 사이트에서 CMP가 GTM이나 광고 스크립트 아래에 있었다. 차단하면 동의 창 자체가 뜨지 않는다. 사용자 경험보다는 법적 고지 문제다.
- 대처: T0 조건부 `__tcfapi` stub. "로드 후 비어 있을 때만" 넣는다. 무조건 넣으면 OneTrust를 덮어쓴다(v3 실험: 13/64 깨짐 → 0/64).

### P3. 레이아웃·광고 자리 의존

- 실제 코드: 대부분 CSS와 광고 스크립트의 크기 조정이다. 사례마다 하나의 줄로 짚기 어렵다.
- 증거:
  - 광고 셀 마스킹 후에도 남은 격자와 높이 차이.
  - 예: rp5.kz(v3). 광고 스크립트 하나를 막자 래퍼가 화면 전체를 덮었다. 높이 2,556→29,048px, CLS 0.035→0.985.
- 통계: 사례 449 / 1,810 (24.8%), 사이트 281 / 1,110 (25.3%). 가장 많은 사례다.
  - 처음 드러나는 시점: load 163건, 이후(settle·scroll) 286건.
  - 복구: fixed 37.7%, stub 42.9%, late 33.2%, shadow 67.1%. 하나라도 통하면 72.0%.
- 대처: T1(첫 화면 비교) → T3(무력화 페이지로 교체). 다음 방문부터 T0.
- 주의: 광고 칸이 비는 것 자체는 사용자가 원하는 결과일 수 있다. 레이블은 광고 셀을 마스킹한 뒤 남는 차이만 센다.

### P4. ATS 전역 미정의로 초기화 중단

```js
// it.ign.com/s/js/zad.js?708  32:15   (광고 슬롯 관리자, 1p)
window.googletag = window.googletag || { cmd: [] };   // 큐 객체는 페이지가 만듦 → 에러 없음
...
f = e.googletag.defineSlot(f, k, h);   // ← gpt.js가 차단되어 defineSlot 없음: TypeError
f.addService(e.googletag.pubads());    //   이 아래 슬롯 배치·레이아웃 코드 전부 미실행
```
```js
// www.digitaltrends.com/.../build/front/364.min.js  1:10500   (UID2 신원 모듈, 1p 번들)
window.__uid2.init(t);   // ← uid2 SDK(ATS) 차단 → "Cannot read properties of undefined (reading 'init')"
// 같은 청크의 나머지 export가 등록되지 않음 → 그 청크에 의존하는 UI가 동작 안 함
```
```js
// www.nbclosangeles.com/.../unifiedIdentity.*.bundle.min.js  1:3759
c.initialize("localstationsweb", { configLocationHost: "https://id.nbcuni.com/websdk/config", ... });
// ← c는 NBCU 신원 SDK. 차단되면 "c.initialize is not a function" → 로그인 버튼과 링크 핸들러 미설치
```
- 다른 예:
  - gables.com: `CallTrk is not defined`. CallRail 전화번호 추적이고, 체인은 `utag.js (Tealium) → cdn.callrail.com/group/… (차단)`.
  - browserstack.com: `Sentry.configureScope`.
  - abeautifuldominion.com: `FacebookSignal is not defined`. 인라인 스크립트, 112:32.
  - brownbagcoffee.co.kr: `kakaoPixel is not defined`.
- 변주: 큐 객체만 있는 경우(googletag)는 큐에 넣는 동안은 무사하다. **API를 직접 부르는 순간** 터진다.
- 통계: 사례 99 / 1,810 (5.5%), 사이트 99 / 1,110 (8.9%). 그중 70건은 "약한 증거"로 분류했다. 정의되지 않은 전역 읽기만 있고 해당 에러 기록이 없는 경우다.
  - 드러나는 시점: 전부 상호작용 때다. 숨어 있다가 클릭에서 드러난다.
  - 복구: stub 9.7%, late 64.5%, shadow 77.4%. 하나라도 통하면 82.3%.
  - stub이 낮은 이유: 템플릿에 있는 API가 `cmd.push`, `ga()` 정도뿐이다. `defineSlot`, `__uid2.init`, `CallTrk` 같은 API는 없다.
- 대처:
  - T0: 무력화 로드. 진짜 SDK가 돌기 때문에 API 모양을 맞출 필요가 없다.
  - LLM patch: 사이트별 전역(CallTrk, FacebookSignal, kakaoPixel)의 **최소 API surrogate**를 만든다. 입력은 에러 메시지, 소비자 코드 ±400자, 호출된 멤버 목록이다(§4.2).

### P5. 로드 콜백 사슬 (onload, Promise, RequireJS)

```js
// health.confused.com/build/app_o99vturqfe2b.js  58:13681  (Vue 앱 번들, 1p)
function initGoogleAnalytics(w, d, tag, src) {
  return new Promise((resolve, reject) => {
    const s = d.createElement(tag); s.src = src;               // gtag/js?id=G-…  ← 차단
    s.onload = () => resolve();  s.onerror = () => reject();  // 차단 → reject
    d.head.appendChild(s);
  });
}
async function init(cfg) { loadDataset(); await initGoogleAnalytics(window, document, "script", GTAG + cfg.tagId); ... }

(async () => {
  const pinia = createPinia();
  await googleAnalytics.init({ appName, tagId });   // ← reject → 아래 줄 영원히 미실행
  createApp(App).use(pinia).use(router).mount("#app");   // 앱 전체가 안 뜸 (P9 결과)
})();
```
```js
// goislanders.com/components/js/components/evergreen.js  (Sidearm Sports 플랫폼, 1p, RequireJS)
define(['knockout', 'components/component', 'jquery', 'gpt', 'tsdist/cbs-surround', 'ssGptHeaderBidding'],
  function (ko, Component, $) { ... });
// ← 'gpt'(securepubads.g.doubleclick.net/tag/js/gpt.js) 차단
//   "Script error for "gpt", needed by: components/evergreen" → 컴포넌트 전체 미정의
```
```js
// 반례 (방어 코드): it.ign.com/s/js/videoplayer/main.js?708  20:31
script.onload = resolve;
if (url.includes('ima3.js')) script.onerror = resolve;   // 광고 SDK 실패는 무시하고 진행
else script.onerror = reject;
```
- 출처와 체인:
  - confused.com: `page → app_o99vturqfe2b.js (1p) → googletagmanager.com/gtag/js (차단)`. hook 기록으로는 load_handler `58:13681`과 `58:13701`.
  - Sidearm 사이트: goislanders.com, bradleybraves.com, cmumavericks.com. 같은 플랫폼이고 같은 증상이다.
- 통계: 사례 61 / 1,810 (3.4%), 사이트 61. 그중 57건이 "약한 증거"다. 차단된 스크립트에 load 핸들러가 붙어 있다는 기록만 있고, 해당 에러 기록이 없는 경우다.
  - 복구: stub 9.1%, late 42.4%, shadow 60.6%.
- 대처:
  - T0 무력화. 스크립트가 "로드 성공"하므로 콜백이 온다.
  - 템플릿: 차단된 `<script>`에 load 이벤트를 위장 발화한다. RequireJS면 `define('gpt', …)` 빈 모듈을 등록한다.
  - LLM: 위장 로드 뒤 콜백이 API를 부르면 P4로 넘어간다. 그 API의 surrogate가 필요하다.

### P6. ATS 로더(태그 매니저·광고 로더) 하위 트리 소실

```js
// cdn.taboola.com/libtrc/sinclair-network/loader.js  8:170958  (추천 광고 로더, 차단됨)
if (deviceData.isDeeperDive !== "true") return;
...  // 조건을 만족하면 DeeperDive AI Q&A 위젯을 페이지에 삽입
insertScript("https://deeperdive.ai/askMeWidget.js");    // ← 로더가 차단되면 위젯이 원래 없는 것처럼 보임
```
- 출처와 체인:
  - abc3340.com(Sinclair 방송국 사이트). 체인은 `page → cdn.taboola.com/libtrc/sinclair-network/loader.js (차단) → deeperdive.ai/askMeWidget.js (차단 목록에 없음)`.
  - 결과: 질문 입력창(`input.dd-widget-input-field-textarea`)과 전송 버튼이 사라졌다.
  - deeperdive.ai는 22개 사이트(0.9%)에서 이렇게 사라졌다(§6.3).
- 다른 예:
  - delfi.lt: GTM 차단 → 콘텐츠 블록 소실.
  - digitaltrends.com: 기능 코드가 GTM 아래에 있었다.
- 통계: 사례 148 / 1,810 (8.2%), 사이트 143 (12.9%).
  - 판정 근거: 사라진 요소의 핸들러 소유 스크립트가 vanilla 방문에서 차단된 스크립트에 의해 삽입됐다. 또는 콘텐츠가 사라졌고 태그 매니저가 차단됐다.
  - 에러가 없다. vanilla 비교 없이는 보이지 않는다.
  - 복구: late 46.2%, shadow 60.0%.
- 대처:
  - T0 무력화. 로더가 돌아야 하위 기능이 들어온다. 하위의 추적 전송은 다시 가짜 응답으로 끝난다.
  - 데이터 보존: 사이트별 "로더 → 기능 스크립트" 체인을 저장해 두면, 다음 방문에 로더 없이 기능 스크립트만 직접 삽입할 수 있다(LLM 없이).

### P7. 추적과 기능이 한 스크립트·호스트에 섞임

- 출처:
  - abc3340.com: deeperdive askMeWidget. 로더는 Taboola다(P6과 겹친다).
  - samsonite.com.my: Bazaarvoice. `could not load https://apps.bazaarvoice.com/analytics/bv-analytics.js` 때문에 리뷰 위젯이 뜨지 않았다.
  - buzz.ie, crewechronicle.co.uk: Reach plc. 한 SystemJS 번들 안에 prebid와 기사 UI가 섞여 있다.
  - catfootwear.com(v3): Bazaarvoice 리뷰.
- 실제 코드(Bazaarvoice 구조, 간소화):
  ```js
  // 리뷰 위젯 로더가 분석 모듈을 먼저 불러야 렌더 단계로 넘어감
  await loadScript("https://apps.bazaarvoice.com/analytics/bv-analytics.js");  // ← EasyPrivacy 차단 → reject
  renderReviews();   // 미실행
  ```
  samsonite의 원본 페이지는 크롤 이후 봇 차단(빈 응답)으로 다시 받지 못했다. 위 코드는 에러 문자열에서 재구성한 것이다.
- 통계: 사례 57 / 1,810 (3.1%), 사이트 57.
  - 판정 근거: 기능 요소의 소유 스크립트가 차단 호스트에 있다(`F6`).
  - 복구: stub 2.4%, late 57.1%, shadow 66.7%.
- 대처: T0 무력화가 먼저다. 무력화로 안 되면 T4(허용 묻기)로 간다. 기능이 서버의 개인화 데이터를 요구하는 경우다(로그인 위젯, 채팅 이력).

### P8. ATS 응답 데이터 의존

```js
// cdn.production.townsquareblogs.com/aleph/ 42:22, 85:18  (Townsquare 라디오 사이트 공통, 1p iframe)
getData() {
  return fetch("/rest/high/api/cogitoergosum", { method: "POST", body: JSON.stringify({ type: "aleph", url: location.href }) })  // ← 차단
    .then(r => r.json())
    .then(j => ({ aleph: j?.result?.aleph?.value }));   // 실패 처리가 없음 → unhandled rejection
}
init() { this.getData(); this.initPostMessageConverstaion(); }   // 부모 페이지의 getAleph 요청에 답 못 함
```
- 출처:
  - Townsquare 계열 사이트(1025kiss.com, 103gbfrocks.com …). 에러는 `TypeError: Failed to fetch at Aleph.getData`이다.
  - 이 에러가 난 사이트는 44개다. 그중 breakage 라벨이 붙은 곳은 12개뿐이므로, 이 실패가 곧 breakage라는 인과는 확인되지 않았다. 구조를 보여 주는 예로만 든다.
  - 다른 예: dailysteals.com, firststatesuper.com.au(Zendesk 위젯 `Failed to fetch`), freenet.de.
- 통계: 사례 48 / 1,810 (2.7%), 사이트 46. 그중 24건은 "약한 증거"다(콘텐츠·스피너 차이만 있음).
  - 복구: late 66.7%, shadow 70.4%. 무력화가 가짜 `{}` 응답을 주어도 복구되는 경우가 많다. 실패 처리만 있으면 되기 때문이다.
- 대처:
  - T0 무력화(가짜 응답).
  - 응답 형태를 전제한 코드(`res.country.toLowerCase()`)는 가짜 `{}`로는 안 된다. **vanilla 응답의 형태만**(키 이름과 타입, 값은 제거) 기록한 사이트별 사전이 필요하다. 그걸로도 안 되면 T4(허용 묻기)다.

### P9. 앱 부팅(하이드레이션) 중단

- 실제 코드: P5의 confused.com 예가 그대로 P9의 결과다. `await googleAnalytics.init()` 다음 줄이 `createApp(...).mount("#app")`이다.
- 다른 예: fxstreet-vn.com. Next.js 청크(`_next/static/chunks/…`, 1:5793)가 gpt.js에 load 핸들러를 걸고 기다린다.
- 통계: 이 판정으로 잡힌 사례는 1 / 1,810이다. 실제로는 P5로 분류된 confused.com처럼 P5와 겹친다. 별도 판정 규칙(프레임워크 청크 에러 + body 수준 요소 무반응)이 보수적이기 때문이다.
- 대처: T0 무력화. 앱 진입점이 추적 Promise를 기다리는 구조라 템플릿은 "load 위장"(P5)만으로 충분하다.

### P10. 링크 이동이 추적에 걸림

- 증거:
  - 사례 94건 모두 "vanilla에서 이동함, block에서 이동 안 함 또는 3배 이상 느림"이다.
  - 예: 4-bike.pl `/FAQ`. vanilla에서는 gtag.js의 click 리스너가 실행됐고, block에서는 그 리스너가 없고 이동도 없었다.
  - 다른 사이트: actu.orange.fr, championat.com, delfi.lt, nbclosangeles.com(P4의 `c.initialize` 실패 뒤 링크 핸들러 미설치).
- 실제 코드: 아직 확보하지 못했다. 4-bike.pl 번들에서 `hitCallback`, `event_callback` 류의 대기 코드를 찾지 못했다. 이동 실패가 추적 대기 때문인지, 크롤의 클릭 타이밍 문제인지 사례별로 확인해야 한다. 일반형은 다음과 같다.
  ```js
  a.onclick = e => { e.preventDefault(); gtag('event', 'click', { event_callback: () => location = a.href }); };
  ```
- 통계: 사례 94 / 1,810 (5.2%), 사이트 94 (8.5%).
  - 복구: fixed 42.0%, stub 44.0%, late 42.0%, shadow 38.0%. 하나라도 통하면 62.0%.
  - shadow가 가장 낮다. 무력화된 GA가 `event_callback`을 부르지 않을 수 있다. **가짜 응답 후 콜백 호출**을 템플릿에 추가해야 한다.
- 대처:
  - T0: `gtag`, `ga`, `dataLayer.push`의 `event_callback`, `hitCallback`, `eventCallback`을 즉시 호출하는 stub.
  - T2: 클릭 가드. 클릭 후 300 ms 안에 이동이나 DOM 변화가 없고 href가 있으면 직접 이동한다.

### P11. 폼 제출이 추적에 걸림

- 증거:
  - thelocal.fr. `TypeError: Failed to fetch at sendEvent (<anonymous>:86:17) at runAnalyticsEvents`. 제출 핸들러 안의 분석 전송이 실패한 뒤 제출이 진행되지 않았다.
  - ehow.com(v3): 검색 폼 제출 시 `_googCsa`(Google 맞춤 검색 광고) 미정의.
- 실제 코드: thelocal.fr의 해당 코드는 `<anonymous>`(eval된 코드)라 URL로 다시 받을 수 없다.
- 통계: 사례 1 / 1,810. 크롤이 폼을 거의 제출하지 않아서 실제보다 적게 잡힌다.
- 대처: T0 stub(분석 전송은 즉시 resolve). T2 제출 가드(네이티브 `HTMLFormElement.prototype.submit` 호출).

### P12. 클릭 핸들러 중간 throw

- 출처: it.ign.com(P4의 `googletag.defineSlot` 예와 같은 사이트), pewresearch.org, homedepot.ca, laleggepertutti.it, radiorur.de.
- 통계: 사례 11 / 1,810 (0.6%). 복구: late 62.5%, shadow 50.0%.
- 대처: T0 무력화. LLM patch는 핸들러 안에서 throw하는 호출을 try로 감싸는 래퍼다. 입력은 소비자 코드와 throw 위치다.

### P13. 광고 SDK에 묶인 미디어 재생

```js
// cdn.getadjacent.com/amd/2.0.58/ned-adjacent-player.min.js  1:11683  (vtv.com.hn의 동영상 플레이어)
const n = document.createElement("script");
n.src = "https://imasdk.googleapis.com/js/sdkloader/ima3.js";     // ← 차단
n.addEventListener("load", onReady);                              // 플레이어 초기화는 load 뒤에만
n.addEventListener("error", () => { a(); });                     // a(): reject → 플레이어 미생성
document.head.appendChild(n);
```
```js
// hunter.fm/_nuxt/d042b82.js  1:113842  (같은 구조인데 실패하면 감지 벽을 띄움 → P19)
script.src = "https://imasdk.googleapis.com/js/sdkloader/ima3.js";
script.onload  = () => { google.ima.settings.setLocale("pt-BR"); resolve(google); };
script.onerror = () => { l = null; if (!c) { bus.$emit("show-secret"); c = true; }   // ← 광고 차단 안내 표시
                         reject(new Error("IMA SDK failed to load")); };
```
- 출처와 체인:
  - vtv.com.hn: `page → ned-adjacent-player.min.js (허용) → ima3.js (차단)`.
  - motortrend.com: `page → _assets/fre/scopes/… (1p) → ima3.js`.
  - express.co.uk: primis 플레이어. 체인은 `load-third-party.js → eval → live.primis.tech`.
- 통계: 사례 45 / 1,810 (2.5%), 사이트 45 (4.1%). 복구: stub 37.0%, shadow 55.6%.
- 대처:
  - T0 IMA stub: `google.ima`의 최소 API로, 광고 없음 이벤트를 바로 발생시킨다. 그리고 빈 VAST 응답(v4에 구현됨)을 준다.
  - 플레이어마다 IMA를 쓰는 방식이 달라서 stub이 모자라는 몫은 LLM patch로 만든다.

### P14. 결제·로그인 서버 검증

- 측정되지 않는다. 크롤이 로그인이나 결제를 실행하지 않는다.
- 단서: 지문 수집 API 호출(`fp_getParameter`, `fp_toDataURL` 등)이 hook에 기록된다. 예: 01net.com의 Cloudflare Turnstile, afternic.com의 봇 탐지 스크립트. 이런 스크립트가 차단 목록에 걸리면 이 패턴 후보다.
- 대처: T4(허용 묻기). 실패 비용이 크므로 사용자 결정에 맡긴다.

### P15. 전송 전용, 무해

- 통계: ATS를 차단했지만 아무 breakage도 없는 사이트는 1,222 / 2,470 (49.5%)이다. 라벨 대상 중 에러만 남은 사이트는 P16으로 따로 센다.
- 대처: 진짜 차단. 차단 요청 중 ping과 image(전송 전용이 대부분)는 5,976 / 37,120건(16.1%)이다(§6.1). fetch·xhr 9,585건(25.8%)도 대부분 응답을 아무도 쓰지 않는다. 다만 이 둘은 무력화(가짜 응답)가 차단보다 안전하다(P8).

### P16. 콘솔 에러만 남음

- 통계: 사례 216 / 1,810 (11.9%). 사이트 216개가 새 에러만 있고 다른 증상은 없다.
- 대처: 없음. 탐지기가 이것을 breakage로 착각하지 않게만 한다(v4 실시간 탐지 B의 정밀도 저하 원인).

### P17. 정적 자원(이미지·폰트·임베드) 누락

- 출처:
  - adweek.com: `Cannot read properties of undefined (reading 'onLoad')`. lazy-load가 ATS 콜백에 걸려 이미지 2장이 깨졌다.
  - capitalgazette.com: `MG2Loader is not defined`. 신문 페이월·로더 SDK가 차단되어 이미지가 로드되지 않았다.
  - cosmopolitan.com: 임베드 소실.
  - corkbeo.ie, ladbible.com, elkjop.no: 폰트 실패. 차단 목록에 폰트 URL은 없었다. 폰트를 넣는 스크립트가 차단된 간접 사례다.
- 통계: 사례 336 / 1,810 (18.6%), 사이트 301 (27.1%). 복구: shadow 63.5%. 하나라도 통하면 65.5%.
- 대처: T1(첫 화면 비교) → T3 교체. 다음 방문은 T0 무력화.

### P18. 느려짐 (타임아웃 대기)

- 통계: 사례 148 / 1,810 (8.2%), 사이트 148 (13.3%). 복구: fixed 84.6%, shadow 89.0%.
- 메커니즘: 코드가 ATS 응답을 기다리다 폴백 타이머가 끝나야 진행한다(예: prebid `failsafe timeout … 6500`).
- 대처: T0 무력화. 가짜 응답이 즉시 오기 때문에 타이머를 기다리지 않는다.

### P19. 광고 차단 감지 벽

```js
// hunter.fm/_nuxt/d042b82.js 1:113842 → P13 카드의 두 번째 코드: 광고 SDK onerror에서 "show-secret" 발행
```
```js
// gouit.blogspot.com  939:4898  (난독화된 인라인 미끼 검사, 구조만)
var s = document.createElement("script");
s.src = /* adsbygoogle.js */; s.async = true;
s.onerror = function () { showWall(); window.__adblock = true; };   // ← 차단 = 벽
head.insertBefore(s, head.firstChild);
```
- 출처:
  - 벽 문구가 확인된 37개 사이트. 예: downev.com "Please disable your ad blocker", ftuapps.farlad.com `div#uBO-wall`, online-python.com, onlineradiobox.com, stalowemiasto.pl, kpsssorucevapba.com.
  - 문구 없이 막힌 29개 사이트. 광고 스크립트 차단과 화면 가림이 함께 있었다. 예: aflamicose.com, cricket365.com, tennis365.com, planetfootball.com.
- 통계: 사례 66 / 1,810 (3.6%), 사이트 66 (5.9%). load 시점에 드러난 것이 44건이다.
  - 복구: stub 80.0%, shadow 80.0%, late 15.0%.
  - late가 낮은 이유: 이미 벽이 뜬 뒤에는 스크립트를 다시 넣어도 벽이 내려가지 않는다.
- 대처:
  - **T0이 필수다.** 감지는 load 전에 끝나기 때문이다.
  - 광고 스크립트는 차단하지 말고 stub(빈 adsbygoogle, 크기 있는 가짜 광고 요소)이나 무력화로 "로드 성공"을 만든다.
  - 남는 것: cricket365, tennis365, planetfootball(Planet Sport 계열)은 광고 서버 응답까지 검사한다. 무력화도 통하지 않아서 T2 벽 제거(셀렉터)와 LLM 셀렉터 생성으로 간다.

### P20. 문서·이동 자체 차단

- 출처:
  - exoclick.com: 사이트 자체가 광고망이다.
  - evernote.com, qub.ca, tvlicensing.co.uk, static.foxnews.com, newton.by, lektsii.org, xstream.top: 문서 요청이나 리다이렉트 경로가 목록에 걸렸다.
- 통계: 사례 8 / 1,810 (0.4%). 기존 예외 규칙(fixed)으로 평가 대상 3/3이 복구됐다.
- 대처: T1(문서 차단 감지 즉시 무력화 모드로 재요청). 최상위 문서는 원칙적으로 차단하지 않는다.

### P? 증거 부족

- 통계: 사례 16 / 1,810 (0.9%). 기능 요소가 사라졌지만 에러, 의존 흔적, 체인 중 어느 것도 없다.
- 복구: shadow 81.8%. 원인은 몰라도 무력화가 대부분 해결한다.

---

## 4. patch 방법 일괄 정리

### 4.1 패턴 → 처리 수단

| 패턴 | 사례 (/1,810) | T0 미리 처리 | 그 다음 | LLM이 필요한 몫 |
|---|---|---|---|---|
| P1 가림 | 4 (0.2%) | HTML 정적 검사 → 로더 무력화 | T2 숨김 해제 (템플릿) | 없음 |
| P2 CMP | 2 (0.1%) | 조건부 `__tcfapi` stub | T2 스크롤 잠금 해제 | 없음 |
| P3 레이아웃 | 449 (24.8%) | 무력화 | T1 → T3 교체 | 교체도 실패한 28.0%: 레이아웃 CSS patch |
| P4 전역 미정의 | 99 (5.5%) | 무력화 | T3 교체 | 사이트별 전역의 최소 API surrogate |
| P5 로드 콜백 | 61 (3.4%) | 무력화, load 위장, RequireJS 빈 모듈 | T3 | 위장 뒤 호출되는 API surrogate |
| P6 로더 하위 트리 | 148 (8.2%) | 무력화 | 체인 기록으로 기능 스크립트 직접 삽입 | 거의 없음 (체인 기록으로 해결) |
| P7 섞임 | 57 (3.1%) | 무력화 | T4 허용 묻기 | 스크립트 안의 전송 함수만 끄는 patch |
| P8 데이터 | 48 (2.7%) | 무력화 (가짜 `{}`) | 응답 형태 사전 → T4 | 응답 형태 추정 |
| P9 앱 부팅 | 1 (0.1%) | 무력화, load 위장 | T3 | 없음 |
| P10 링크 | 94 (5.2%) | 콜백 즉시 호출 stub | T2 클릭 가드 | 클릭 경로의 대기 함수 식별 |
| P11 폼 | 1 (0.1%) | 전송 즉시 resolve stub | T2 제출 가드 | 없음 |
| P12 핸들러 throw | 11 (0.6%) | 무력화 | T3 | 핸들러 try 래핑 |
| P13 광고 SDK 미디어 | 45 (2.5%) | IMA stub, 빈 VAST | T3 | 플레이어별 IMA 사용 방식 |
| P14 결제·로그인 | – | – | T4 | – |
| P15 전송 전용 | (사이트 1,222) | 진짜 차단 | – | – |
| P16 에러만 | 216 (11.9%) | 없음 | – | – |
| P17 정적 자원 | 336 (18.6%) | 무력화 | T1 → T3 | 교체 실패 34.5% |
| P18 느려짐 | 148 (8.2%) | 무력화 (가짜 응답 즉시) | – | 없음 |
| P19 감지 벽 | 66 (3.6%) | adsbygoogle·광고 요소 stub, 무력화 | T2 벽 제거 | 벽 셀렉터 (egress 검사형) |
| P20 문서 차단 | 8 (0.4%) | 최상위 문서는 차단하지 않음 | T1 | 없음 |

### 4.2 LLM 입력과 출력 (사례 하나당)

입력(크롤 기록과 실시간 hook에서 모두 얻을 수 있는 것만):

```json
{
  "site": "health.confused.com",
  "pattern_hint": "P5",
  "blocked": {"url": "https://www.googletagmanager.com/gtag/js?id=G-T2Q7P4CCSC", "type": "script", "filter": "||googletagmanager.com^"},
  "chain": ["https://health.confused.com/", "https://health.confused.com/build/app_o99vturqfe2b.js", "https://www.googletagmanager.com/gtag/js?id=G-T2Q7P4CCSC"],
  "consumer": {"url": "https://health.confused.com/build/app_o99vturqfe2b.js", "loc": "58:13681", "code": "<±400자 원문>"},
  "evidence": {"load_handler": ["load", "error"], "errors": ["Uncaught (in promise)"], "global_reads_undefined": ["gtag"], "missing_elements": ["div#app > *"]},
  "tried": {"stub": "fail", "neutral": "ok", "late": "fail"},
  "visible_at": "load"
}
```

출력(검증 가능한 patch 명세):

```json
{
  "action": "neutral_load | stub | fake_load_event | define_empty_module | dom_fix | click_guard | ask_user",
  "target": "https://www.googletagmanager.com/gtag/js*",
  "code": "/* surrogate 또는 DOM patch, 300줄 이하, 네트워크 호출 금지 */",
  "expect": {"no_error": "Uncaught (in promise)", "element_present": "#app > *"},
  "privacy": {"sends_data": false}
}
```

검증은 같은 브라우저 안의 숨은 무력화 페이지에서 한다. `expect`가 맞으면 사이트별 규칙으로 저장하고, 다음 방문부터 T0에서 쓴다.

---

## 5. 패턴 통계 (사례 1,810건, breakage 사이트 1,110개)

복구 열은 실시간 평가(7개 모드 전부 있는 사이트)에 포함된 사례만 센다.

| 패턴 | 사례 | 사이트 | 처음 드러남: load / 이후 / 상호작용 | fixed | stub | late | shadow 교체 | 셋 중 하나 |
|---|---|---|---|---|---|---|---|---|
| P1 가림 | 4 / 1,810 (0.2%) | 2 / 1,110 (0.2%) | 2 / 2 / 0 | 2/2 | 2/2 | 0/2 | 2/2 | 2/2 |
| P2 CMP | 2 (0.1%) | 2 (0.2%) | 1 / 1 / 0 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 |
| P3 레이아웃 | 449 (24.8%) | 281 (25.3%) | 163 / 286 / 0 | 109/289 (37.7%) | 124/289 (42.9%) | 96/289 (33.2%) | 194/289 (67.1%) | 208/289 (72.0%) |
| P4 전역 미정의 (약한 증거 70) | 99 (5.5%) | 99 (8.9%) | 0 / 0 / 99 | 10/62 (16.1%) | 6/62 (9.7%) | 40/62 (64.5%) | 48/62 (77.4%) | 51/62 (82.3%) |
| P5 로드 콜백 (약한 증거 57) | 61 (3.4%) | 61 (5.5%) | 0 / 0 / 61 | 5/33 (15.2%) | 3/33 (9.1%) | 14/33 (42.4%) | 20/33 (60.6%) | 21/33 (63.6%) |
| P6 로더 하위 트리 | 148 (8.2%) | 143 (12.9%) | 53 / 54 / 41 | 25/80 (31.2%) | 22/80 (27.5%) | 37/80 (46.2%) | 48/80 (60.0%) | 50/80 (62.5%) |
| P7 섞임 | 57 (3.1%) | 57 (5.1%) | 0 / 0 / 57 | 3/42 (7.1%) | 1/42 (2.4%) | 24/42 (57.1%) | 28/42 (66.7%) | 28/42 (66.7%) |
| P8 데이터 (약한 증거 24) | 48 (2.7%) | 46 (4.1%) | 16 / 13 / 19 | 6/27 (22.2%) | 5/27 (18.5%) | 18/27 (66.7%) | 19/27 (70.4%) | 20/27 (74.1%) |
| P9 앱 부팅 | 1 (0.1%) | 1 (0.1%) | 0 / 0 / 1 | – | – | – | – | – |
| P10 링크 | 94 (5.2%) | 94 (8.5%) | 0 / 0 / 94 | 21/50 (42.0%) | 22/50 (44.0%) | 21/50 (42.0%) | 19/50 (38.0%) | 31/50 (62.0%) |
| P11 폼 | 1 (0.1%) | 1 (0.1%) | 0 / 0 / 1 | – | – | – | – | – |
| P12 핸들러 throw | 11 (0.6%) | 11 (1.0%) | 0 / 0 / 11 | 2/8 | 1/8 | 5/8 | 4/8 | 5/8 |
| P13 광고 SDK 미디어 | 45 (2.5%) | 45 (4.1%) | 12 / 33 / 0 | 11/27 (40.7%) | 10/27 (37.0%) | 9/27 (33.3%) | 15/27 (55.6%) | 15/27 (55.6%) |
| P16 에러만 | 216 (11.9%) | 216 (19.5%) | 216 / 0 / 0 | – | – | – | – | – |
| P17 정적 자원 | 336 (18.6%) | 301 (27.1%) | 143 / 193 / 0 | 77/197 (39.1%) | 84/197 (42.6%) | 87/197 (44.2%) | 125/197 (63.5%) | 129/197 (65.5%) |
| P18 느려짐 | 148 (8.2%) | 148 (13.3%) | 103 / 45 / 0 | 77/91 (84.6%) | 70/91 (76.9%) | 71/91 (78.0%) | 81/91 (89.0%) | 85/91 (93.4%) |
| P19 감지 벽 | 66 (3.6%) | 66 (5.9%) | 44 / 22 / 0 | 20/40 (50.0%) | 32/40 (80.0%) | 6/40 (15.0%) | 32/40 (80.0%) | 34/40 (85.0%) |
| P20 문서 차단 | 8 (0.4%) | 8 (0.7%) | 8 / 0 / 0 | 3/3 | 2/3 | 1/3 | 2/3 | 2/3 |
| P? 증거 부족 | 16 (0.9%) | 16 (1.4%) | 0 / 0 / 16 | 5/11 | 3/11 | 9/11 | 9/11 | 9/11 |

- 약한 증거 사례: 168 / 1,810 (9.3%). 판정 규칙은 `catalog_ats.py`의 `why` 필드에 사례마다 남는다.
- 패턴 판정은 규칙 기반이다. P4·P5·P8은 약한 증거 비율이 높아서 표본을 손으로 검증해야 한다(§7).

---

## 6. ATS 전체 통계 (2,532개 사이트, cdp·block 둘 다 정상)

### 6.1 무엇이 차단되나

| 항목 | 값 |
|---|---|
| ATS 요청이 하나라도 차단된 사이트 | 2,365 / 2,532 (93.4%) |
| ATS 스크립트가 하나라도 차단된 사이트 | 2,267 / 2,532 (89.5%) |
| 사이트 코드가 차단된 ATS에 의존하는 흔적이 있는 사이트 | 1,730 / 2,532 (68.3%) |

| 차단 요청 유형 | 요청 |
|---|---|
| script | 20,424 / 37,120 (55.0%) |
| fetch | 5,899 / 37,120 (15.9%) |
| xhr | 3,686 / 37,120 (9.9%) |
| ping | 3,141 / 37,120 (8.5%) |
| image | 2,835 / 37,120 (7.6%) |
| document (주로 iframe 문서) | 762 / 37,120 (2.1%) |
| stylesheet | 352 / 37,120 (0.9%) |
| 기타 (other, font, media) | 21 / 37,120 (0.1%) |

| 분류 | 요청 |
|---|---|
| tracking (EasyPrivacy) | 28,946 / 37,120 (78.0%) |
| ads (EasyList) | 8,174 / 37,120 (22.0%) |

자주 차단되는 도메인(상위 15개):

| 도메인 | 사이트 / 2,532 |
|---|---|
| googletagmanager.com | 1,668 (65.9%) |
| doubleclick.net | 582 (23.0%) |
| googlesyndication.com | 504 (19.9%) |
| cloudflareinsights.com | 496 (19.6%) |
| google-analytics.com | 273 (10.8%) |
| scorecardresearch.com | 226 (8.9%) |
| googleapis.com | 200 (7.9%) |
| amazon-adsystem.com | 198 (7.8%) |
| chartbeat.com | 183 (7.2%) |
| google.com | 177 (7.0%) |
| facebook.net | 156 (6.2%) |
| permutive.app | 148 (5.8%) |
| blueconic.net | 137 (5.4%) |
| taboola.com | 126 (5.0%) |
| amazonaws.com | 126 (5.0%) |

(전체 30개 목록은 `reports/ats_v4_interim/catalog_03.md`.)

### 6.2 체인: 차단된 스크립트를 누가 넣었나 (vanilla 방문 기준)

차단된 스크립트 요청 20,424건 중 vanilla 방문에서 같은 URL의 삽입 기록을 찾은 9,804건(48.0%)이 대상이다. 나머지는 URL에 캐시 버스터·타임스탬프가 붙어 두 방문의 URL이 다르다.

| 직접 삽입한 쪽 | 차단 스크립트 요청 | 사이트 / 2,532 |
|---|---|---|
| 페이지 HTML·인라인 | 6,097 / 9,804 (62.2%) | 1,451 (57.3%) |
| 다른 ATS | 1,380 / 9,804 (14.1%) | 457 (18.0%) |
| 1p 스크립트 (번들) | 911 / 9,804 (9.3%) | 212 (8.4%) |
| CMP (동의 후 삽입) | 689 / 9,804 (7.0%) | 99 (3.9%) |
| 비-ATS 3p 스크립트 (플레이어, 위젯) | 500 / 9,804 (5.1%) | 155 (6.1%) |
| 태그 매니저 (자신은 차단 안 된 것) | 139 / 9,804 (1.4%) | 37 (1.5%) |
| 알 수 없음 | 88 / 9,804 (0.9%) | 53 (2.1%) |

| 차단 스크립트 위의 ATS 조상 수 | 요청 |
|---|---|
| 0 (페이지나 비-ATS 코드가 직접 넣음) | 7,378 / 9,804 (75.3%) |
| 1 | 1,735 / 9,804 (17.7%) |
| 2 | 435 / 9,804 (4.4%) |
| 3 이상 | 256 / 9,804 (2.6%) |

(block 방문에서 같은 표를 만들면 CMP가 스크립트 생성을 가로채는 사이트(Osano 등) 때문에 직접 삽입자가 왜곡된다. 체인은 vanilla 기준으로 본다.)

### 6.3 차단된 ATS가 끌고 들어오던 비-ATS 코드 (부수 손실)

vanilla에서 차단 대상 스크립트가 삽입했지만 그 자신은 차단 목록에 없는 스크립트·프레임이 있다. block 방문에서는 부모가 막혀서 이것들이 아예 로드되지 않는다.

| 항목 | 값 |
|---|---|
| 부수 손실이 있는 사이트 | 683 / 2,532 (27.0%) |

| 부수 손실 도메인 (상위 15개) | 사이트 / 2,532 | 무엇인가 |
|---|---|---|
| privacymanager.io | 107 (4.2%) | CMP (동의 창) |
| mrf.io | 60 (2.4%) | 광고·측정 |
| cookielaw.org | 35 (1.4%) | CMP (OneTrust) |
| yastatic.net | 32 (1.3%) | Yandex 정적 자원 |
| 152media-ssp.com | 31 (1.2%) | 광고 |
| ocmthood.com | 28 (1.1%) | 광고 |
| google.com | 24 (0.9%) | reCAPTCHA·지도 등 |
| yimg.jp | 24 (0.9%) | Yahoo Japan 자원 |
| deeperdive.ai | 22 (0.9%) | AI Q&A 위젯 (P6 예) |
| rtbwise.com | 19 (0.8%) | 광고 |
| googleapis.com | 19 (0.8%) | 지도·폰트 등 |
| sbgi.net | 18 (0.7%) | Sinclair 방송 자원 |
| inmobi.com | 16 (0.6%) | CMP (InMobi Choice) |
| cookiebot.com | 16 (0.6%) | CMP |
| consentmanager.net | 14 (0.6%) | CMP |

판정은 차단 목록(EasyList·EasyPrivacy, 예외 제거)으로 했다. 광고 도메인이 섞인 것은 목록에 아직 없는 광고 호스트들이다. **CMP가 다섯 개(privacymanager.io, cookielaw.org, inmobi.com, cookiebot.com, consentmanager.net) 들어 있다.** 태그 매니저나 광고 스크립트가 동의 창을 띄우는 사이트에서 차단하면 동의 창이 사라진다.

### 6.4 사이트 코드가 기다리거나 읽는 ATS

| 흔적 종류 | 건수 |
|---|---|
| 정의되지 않은 ATS 전역 읽기 | 7,880 / 11,183 (70.5%) |
| 차단된 스크립트에 load/error 핸들러 | 3,292 / 11,183 (29.4%) |
| ATS 전역 이름이 들어간 에러 | 11 / 11,183 (0.1%) |

| 읽힌 전역 (상위 11개) | 사이트 / 2,532 |
|---|---|
| googletag | 743 (29.3%) |
| `__gpp` | 492 (19.4%) |
| `__tcfapi` | 386 (15.2%) |
| OneTrust | 303 (12.0%) |
| `__uspapi` | 297 (11.7%) |
| gtag | 271 (10.7%) |
| adsbygoogle | 266 (10.5%) |
| ga | 257 (10.2%) |
| pbjs | 206 (8.1%) |
| `_comscore` | 206 (8.1%) |
| fbq | 185 (7.3%) |

이 목록이 stub 템플릿의 우선순위다. 상위는 googletag, CMP 계열(`__gpp`, `__tcfapi`, `__uspapi`, OneTrust), gtag/ga, adsbygoogle, pbjs의 다섯 묶음이다.

---

## 7. 재현과 남은 일

```bash
cd ats_trace
A=/home/user/atr_data/an_v4c
python3 extract_cases.py --runs /home/user/atr_data/runs_v4 --out $A/cases.jsonl --summary $A/cases.md
python3 extract_all.py --runs /home/user/atr_data/runs_v4 --shots /home/user/atr_data/shots_v4 --cases $A/cases.jsonl --out $A/all.jsonl --summary $A/all.md
python3 eval_shadow.py --runs /home/user/atr_data/runs_v4 --shots /home/user/atr_data/shots_v4 --labels $A/all.jsonl --cases $A/cases.jsonl --out $A/eval.jsonl --summary $A/eval.md
python3 catalog_ats.py --runs /home/user/atr_data/runs_v4 --labels $A/all.jsonl --cases $A/cases.jsonl --eval $A/eval.jsonl --out $A/catalog.jsonl --summary $A/catalog.md --exemplars $A/exemplars.jsonl --prevalence $A/prevalence.jsonl --descendants $A/descendants.jsonl
node classify_urls.mjs < $A/descendants.jsonl > $A/descendants_class.jsonl
python3 catalog_ats.py ... --desc-class $A/descendants_class.jsonl   # 위와 같은 인자에 추가
```

남은 일:
1. **크롤 완료**(약 37시간) 후 전체 재계산.
2. **약한 증거 168건의 수동 검증.** P4·P5·P8 표본 각 20건에서 실제 코드를 확인한다. 이번 카드의 코드는 강한 증거 사례에서만 가져왔다.
3. **P10 링크 실패의 원인 확정.** 크롤 클릭 타이밍 문제와 추적 대기를 구분한다. 클릭 시점 stack을 기록하는 hook을 추가한다.
4. **무력화의 사이트별 URL 문제.** `gtm.js?id=` 같은 사이트 식별 URL을 일반 사본으로 바꾸는 실험.
5. **무력화 템플릿 보강.** `event_callback`/`hitCallback`/`eventCallback` 즉시 호출(P10). IMA 최소 API(P13). `define('gpt')` 빈 모듈(P5).
