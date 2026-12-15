# 기능적 breakage: 측정 정의, 유형, 임시조치, LLM 입출력

목표: ATS를 막았을 때 생기는 **기능적** breakage를 9,366개 사이트 전체에서 하나하나 추적한다. 각 사례에 "patch가 오기 전까지 사용자가 이상을 느끼지 않게 하는 임시조치"를 매기고, 그다음 일반 임시조치를 도출한다. 구체적인 patch 생성 방법은 다루지 않는다. 여기서 정하는 것은 **LLM에 줄 수 있는 입력**과 **LLM이 내야 하는 출력**이다.

이 문서는 `pipeline.md`의 §1.5(시각적 손실 위주)를 대체한다. 모든 표는 `개수 / 모수 (비율)` 형식으로 쓴다.

---

## 0. 측정 개요 (재정의)

| 항목 | 이전 | 지금 (v3, 진행 중) |
|---|---|---|
| 대상 사이트 | tracking 관련 4,426개, 그중 block·ext 비교는 무작위 400개 | **fix rule이 있는 9,366개 전부**. 모든 모드를 모든 사이트에 적용 |
| ATS 판정 | EasyList/EasyPrivacy 차단 규칙에 걸리는 리소스 (ads와 tracking 모두) | 같음 + 요청마다 **fix rule 대상 여부**를 표시 (그 사이트의 exception·redirect 규칙이 가리키는 리소스) |
| 방문 조건 | `cdp`, `block`, `ext` (각각 다른 시각에 일괄 실행) | 한 사이트에서 연달아 `cdp`(차단 없음) → `block`(fix 이전: 차단 규칙만) → `fixed`(fix 이후: 리스트의 exception + 사이트 fix rule, redirect는 빈 200) → `ext`(차단 없음, 두 번째 방문 = 잡음 기준선) |
| 기능 측정 | 없음 (보이는 요소 면적과 오류만) | 상호작용 probe(요소 최대 8개 클릭·입력) + 링크 1개 이동 + handler 실행 여부 + load 결과 hook |
| 관심 범위 | ATS 리소스 | ATS 리소스(+fix rule 대상)가 중심. 다른 리소스는 의존·오류·기능 손실로 ATS와 엮일 때만 따라간다 |

- `block`과 `fixed`의 차이는 fix rule 대상 리소스뿐이다. 그래서 "`block`에서 깨지고 `fixed`에서 정상"이면 **그 fix rule이 허용한 리소스가 원인**이라는 직접 증거다. LOO보다 비용이 싸고 정확하다.
- `fixed`는 uBO·AdGuard의 일반 surrogate나 scriptlet은 재현하지 않는다. 사이트별 exception과 redirect만 재현한다. scriptlet rule(2,996개)은 다루는 전역 이름만 표시한다.
- ads만 고친 사이트 4,041개는 이전에 아예 방문하지 않았다. v3에서 모두 포함된다.

### 0.1 새로 추가한 계측 (브라우저 hook)

| 신호 | 무엇을 보나 | 왜 필요한가 |
|---|---|---|
| handler 실행 | click·submit·input·keydown 등 listener가 **실제로 실행됐는지, 던졌는지** (listener를 감싸 기록) | 등록은 됐는데 실행 시 실패하는 경우를 구분 |
| load 결과 의존 | `<script>`·`<link>`·`<img>`·`<iframe>`에 `onload`/`onerror`를 건 script와 그 대상 src | "tracker가 로드돼야 진행"하는 코드 (health.confused.com 유형) |
| 리소스 실패 | 실패한 리소스 요소의 tag와 src | 차단된 리소스와 그 결과를 연결 |
| promise reject 이유 | reject 값이 Event면 그 target의 src | `Event`로만 보이던 오류(표본 33건)를 원인 리소스와 연결 |
| 오류의 frame | 각 exception이 어느 frame에서 났나 | iframe 안 breakage 구분 |
| 상호작용 probe | 첫 방문에서 handler가 있는 요소 최대 8개를 골라 **같은 요소를 모든 모드에서** 활성화. handler 실행, DOM 변화, 요청 수, 오류 기록 | 기능이 실제로 동작하는가 |
| 이동 probe | 같은 사이트 링크 하나를 클릭해 5초 안에 이동하는지, 걸린 시간, 그동안의 요청 수 | "tracking을 보내야 이동" 유형 |

시험(4개 사이트): health.confused.com은 `block`에서 상호작용 요소 6개 중 0개만 존재·반응하고, `fixed`와 `ext`에서는 6/6이다. `fixed`가 고친다는 것은 그 사이트 fix rule(GTM 허용)이 실제로 이 breakage를 위한 것이라는 뜻이다.

---

## 1. 지금까지의 근거 (표본 280개, 이전 계측)

v3 이전 데이터로 확인한 것. v3 결과가 나오면 9,366개 기준으로 다시 쓴다.

### 1.1 "19% / 20%"는 무엇이었나

이전 요약의 두 숫자는 **같은 280개 사이트에 대한 서로 다른 두 지표**였다. "19%가 유실되고 추가로 20%에서 오류"가 아니다.

| 지표 | 정의 | 값 |
|---|---|---|
| 보이는 영역 손실 | 페이지 load 후 6초 + 스크롤 뒤, top frame에서 8×8px 이상이고 보이는(display·visibility·opacity) 요소를 수집. 키 = tag·id·첫 class·텍스트. 차단 없는 방문에 있고 차단 방문에 없는 요소 중 **소유 script가 ATS가 아닌 것**의 면적 합 ÷ 전체 면적 ≥ 2% | 53 / 280 (18.9%) |
| 새 JS 오류 | CDP `Runtime.exceptionThrown` 중 차단 없는 방문에 없던 메시지가 하나 이상 | 55 / 280 (19.6%) |

- 보이는 영역 손실은 광고·위젯·CMP 배너 자신을 대부분 포함했다. 잡음(두 번 방문해 두 번 다 보인 요소만 기준)과 ATS 요소를 빼면 10 / 280 (3.6%)이다.
- 두 지표 모두 **기능**을 재지 않는다. 그래서 아래 신호를 새로 봤다.

### 1.2 오류는 기능 손실인가

중복 제거 후(사이트·메시지·script 단위) 새 오류는 55개 사이트에서 106건이다.

| 원인 | 건수 |
|---|---|
| 기타 (`Event` reject 33, 대부분 script 로드 실패; `Unexpected token '<'` 13; Magento RequireJS 모듈 로드 실패 등) | 56 / 106 (52.8%) |
| 로드 실패 (reject, fetch/script 오류) | 27 / 106 (25.5%) |
| ATS 전역 없음 (`X is not defined`) | 15 / 106 (14.2%) |
| ATS 객체 멤버 없음 (`X.y is not a function`) | 8 / 106 (7.5%) |

| 발생 경로 | 건수 | | 발생 시점 | 건수 |
|---|---|---|---|---|
| promise / await | 46 (43.4%) | | DCL 전 | 29 (27.4%) |
| script 평가 중 | 32 (30.2%) | | DCL ~ load | 38 (35.8%) |
| event handler | 19 (17.9%) | | load 이후 | 39 (36.8%) |
| timer | 4 (3.8%) | | | |

- 오류를 던진 script: 3p 비ATS 47 (44.3%), 1p 외부 40 (37.7%), 1p inline 19 (17.9%).
- 52 / 106 (49.1%)은 **cross-origin script**에서 났다. 확장의 `window.onerror`로는 "Script error."만 보인다(§4).
- 오류를 던진 script가 차단 상태에서 일을 절반 이상 덜 했는가(listener 등록·DOM 삽입·요청 수, hook 기준): 비교 가능한 64건 중 6건 (9.4%). **오류 대부분은 그 script의 나머지 동작을 멈추지 않았다.**
- 반대로 **오류 없이 멈춘 script**가 더 많다. 비ATS script가 일을 절반 이상 덜 한 사이트: 차단 141 / 279 (50.5%), 잡음 기준선(차단 없는 두 번째 방문) 50 / 279 (17.9%). 약 91개 사이트가 "조용히 멈춤"이다. 대표적인 원인은 tracker의 callback(`googletag.cmd`, `__tcfapi` 응답, consent 신호)을 기다리다 영원히 오지 않는 경우다.

### 1.3 사라진 상호작용 handler

"차단 없는 두 방문 모두에서 비ATS script가 요소에 click·submit·input 등의 handler를 달았는데, 차단 방문에서는 달지 않은 것"을 셌다.

| 항목 | 값 |
|---|---|
| 사라진 (요소, event) 쌍 | 274 (ATS UI 643쌍 제외: 광고·CMP 요소, 1p로 위장한 CMP proxy `/plugin/plugin/`, Axeptio 등) |
| 사라진 handler가 있는 사이트 | 65 / 279 (23.3%) |
| 잡음 기준선 (두 번째 비차단 방문과 비교) | 20 / 279 (7.2%) |

예: sotctours.com 예약 위젯(날짜 선택·검색 버튼, 67쌍), apteka22.ru 헤더 메뉴·상품 슬라이더(13), youtube.com 플레이어 컨트롤(17), kledgeb 좌측 내비게이션(8), health.confused.com 견적 폼 입력칸(5), goduke.com 탭·폼 submit(7).

**결론: 기능 손실은 보이는 손실보다 훨씬 흔하다.** 사라진 handler가 23% 대 잡음 7%, 조용히 멈춘 script가 51% 대 잡음 18%다. 반면 보이는 손실은 3.6%다. 단 이 수치들은 "handler가 없음"까지만 본 것이다. 실제로 눌렀을 때 동작하는지는 v3 probe가 잰다.

---

## 2. 기능적 breakage 유형과 임시조치

각 breakage 사례를 아래 유형으로 분류한다. **판별 신호**는 자동으로 붙일 수 있는 증거이고, **임시조치**는 patch 전까지 쓸 일반 수단이다(구체 구현은 나중).

| 유형 | 사용자가 겪는 것 | 판별 신호 (v3 데이터) | 임시조치 (일반형) | 근거 사례 |
|---|---|---|---|---|
| **F1. 전송 대기 이동** | 링크·버튼·submit을 눌러도 이동이 안 되거나 늦음 | 이동 probe: 비차단에서는 이동, 차단에서는 5초 안에 안 됨 또는 지연. 해당 요소나 document에 ATS의 click·submit listener | 막힌 전송에 **가짜 성공 응답**(beacon·XHR 200·`hitCallback`/`eventCallback` 즉시 호출). 실제로는 보내지 않음 | GA `hitCallback`, GTM `eventCallback` 패턴 (§1.3 D) |
| **F2. 초기화 중단 (load 결과 의존)** | 화면 일부·전체가 안 뜨거나 폼이 비활성 | `load_handler`가 차단된 리소스에 걸려 있음 + 그 리소스 `res_error` + 같은 script의 reject·활동 급감 | abort 대신 **빈 200 응답**(noop)으로 onload를 발생 | health.confused.com: 100% 손실 → noop으로 0% |
| **F3. 이름 없음 (handler가 던짐)** | 버튼을 눌러도 반응 없음, 콘솔 오류 | probe: handler 실행됨 + throw. 메시지 `X is not defined`, `X.y is not a function`. X는 차단된 리소스가 정의하는 전역 | 그 이름에 **모양이 맞는 stub**. provider가 실제로 막혔을 때만, 진짜 provider에 양보 | abeautifuldominion.com `FacebookSignal`, `urchinTracker`, `ns_` |
| **F4. 조용한 정지 (callback 대기)** | 기능이 아예 초기화 안 됨, 오류 없음 | 비ATS script의 활동 급감 + handler 미등록, 오류 없음. 그 script가 ATS 전역을 읽음(`googletag.cmd`, `__tcfapi`, `dataLayer` 이벤트 대기) | stub이 **callback을 실제로 호출**(queue 실행, consent "적용 안 됨" 응답) | §1.2의 약 91개 사이트 |
| **F5. 데이터 결합** | 기능이 tracker 요청의 **응답**에 의존 (A/B 설정, 개인화, 지역 판정), 또는 한 요청에 tracking과 기능 데이터가 같이 실림 | 차단된 요청 뒤에 같은 script가 응답 값을 읽음(XHR/fetch 응답 사용). 또는 요청 payload에 식별자와 기능 데이터가 공존 | 응답 결합: **중립값 가짜 응답**(기본 variant, 빈 개인화). 요청 결합: 요청은 보내되 **식별자 필드만 제거** | geolocation.onetrust.com, Optimizely 류 |
| **F6. ATS가 제공하는 기능** | 채팅·동영상·댓글·리뷰 위젯이 안 뜸 | 사라진 요소의 소유 script가 ATS 판정 리소스이고, 사이트 fix rule이 그 리소스를 허용 | **실행은 허용, 전송만 차단**(sink guard), 식별자 저장 격리 | Qualtrics, Amazon Connect 채팅, HubSpot |
| **F7. anti-adblock** | 콘텐츠가 가려지거나 "광고 차단을 끄세요" | 오류 없이 화면 전체 손실, 탐지용 요청(`ads.js` 류)과 미끼 요소 | 탐지 무력화 (미끼 리소스는 빈 성공, 미끼 요소는 보이는 척) | kledgeb.blogspot.com |

하나의 사례가 여러 유형에 걸칠 수 있다(예: F2로 초기화가 멈춰 F4처럼 보임). 분류는 증거가 가장 이른 원인부터 붙인다.

### 2.1 임시조치의 공통 원칙

- **사용자에게 보이는 결과(이동, 화면, 입력)는 성공으로 만들고, 외부로 나가는 데이터만 없앤다.** 가짜 응답, callback 즉시 호출, 빈 200은 모두 이 원칙의 변형이다.
- 임시조치는 **리소스·이름 단위의 규칙**이라 LLM 없이 즉시 적용할 수 있어야 한다. LLM은 "어떤 임시조치를 어디에 걸지"를 정하고, 사이트 고유 코드 수정(F5 요청 결합, F3의 복잡한 타입)이 필요할 때만 쓴다.
- 임시조치마다 검증이 붙는다. `block`에서 실패한 probe가 임시조치 적용 후 `cdp`와 같아지는지, 그리고 tracker endpoint 전송이 0건인지를 본다.

---

## 3. 사례 단위 기록 = LLM 입력과 출력

9,366개 사이트의 모든 breakage 사례를 아래 형식으로 기록한다. 이 형식이 그대로 LLM 입력이 되고, 출력 칸은 지금은 자동 규칙과 `fixed`·전략 재방문 결과로 채운다(정답 라벨). 나중에 LLM 출력과 비교할 기준이 된다.

### 3.1 입력 (사례 하나)

| 칸 | 내용 | 출처 |
|---|---|---|
| `symptom` | 무엇이 안 되나: probe 요소(키, 텍스트, handler 소유 script), 결과(실행 안 됨 / 던짐 / 변화 없음 / 이동 안 됨 / 지연 ms), 비차단 방문과의 차이 | 상호작용·이동 probe |
| `errors` | 새 오류 메시지, 던진 script, stack(async 경계 포함), 시점, frame | CDP exception |
| `blocked` | 차단된 ATS 리소스 목록(URL, 유형, 매칭 규칙, ads/tracking), 그중 **fix rule 대상** 표시 | 라우팅 기록 + fix-target 엔진 |
| `links` | 증상 script ↔ 차단 리소스 연결: 그 script가 읽은 ATS 전역(정의 전 read 여부, 읽은 속성, 호출 인자), 차단 리소스에 건 onload/onerror, reject 이유의 src | page hook |
| `activity_diff` | 증상 script의 활동(등록 handler, DOM 삽입, 요청)이 비차단 대비 얼마나 줄었나 | page hook |
| `code` | 증상 위치와 연결 위치를 포함한 함수 본문 (stack의 script:line:col 기준) | script 소스 |
| `restorers` | `fixed`에서 회복되는가, 회복시킨 규칙 | `fixed` 방문 |

### 3.2 출력 (LLM이 내야 하는 것)

| 칸 | 내용 |
|---|---|
| `type` | F1 ~ F7 중 하나 이상 |
| `culprit` | 원인 리소스(URL 패턴)와 의존 지점(전역 이름·속성, load 이벤트, 응답 사용 위치) |
| `stopgap` | 임시조치 하나: 대상(리소스 패턴 또는 전역 이름), 종류(빈 200 / 가짜 응답과 그 본문 형태 / callback 호출 / stub과 그 모양 / 실행 허용+sink guard / 필드 제거), 필요한 값의 형태 |
| `privacy_cost` | 이 임시조치로 남는 유출 (예: sink guard는 script fetch와 3p 쿠키가 남음) |
| `check` | 검증 조건: 어떤 probe가 어떤 결과를 내야 하고, 어떤 endpoint로 전송이 0이어야 하는가 |

### 3.3 확장인가 계측 브라우저인가: 입력 칸 기준

입력을 어디서 얻을 수 있느냐로 정한다.

| 입력 칸 | 확장만 (MAIN world hook + webRequest) | 확장 + `chrome.debugger` (사용자 브라우저에서 CDP) | 서버 계측 브라우저 |
|---|---|---|---|
| `symptom` (사용자가 실제로 겪은 것) | 가능. handler 실행·오류·이동 실패를 hook으로 관찰. **실사용자 상호작용이라 probe보다 정확** | 가능 | probe로 재현해야 함 (재현 안 될 수 있음) |
| `errors` 메시지·위치 | 1p 오류만. cross-origin script 오류는 "Script error."로 가려짐 (표본 오류의 49.1%) | 가능 (CDP는 cross-origin도 URL·stack 제공) | 가능 |
| `errors` async stack | 불가 (Error.stack은 async 경계에서 끊김) | 가능 | 가능 |
| `blocked`, fix rule 대상 | 가능 (확장이 차단 주체) | 가능 | 가능 |
| `links` 전역 read·write, onload/onerror | 가능 (CDP와 의존 edge 94% 일치) | 가능 | 가능 |
| `links` loader chain (누가 로드했나) | 66.0% | 99.9% | 99.9% |
| `activity_diff` | 가능 (hook) | 가능 | 가능 |
| `code` | script URL로 다시 받아올 수 있음 (응답이 다를 수 있음) | `Debugger.getScriptSource`로 실행된 그대로 | 가능 |
| `restorers` (`fixed`·전략 재방문) | 불가 (사용자 페이지를 여러 번 다시 열 수 없음) | 불가 | 가능 |

정리:

- **증상은 확장이 가장 잘 안다**(실제 사용자의 클릭). **원인 증거(cross-origin 오류, async stack, 실행된 소스)는 CDP가 필요하다.**
- 원인 증거는 두 경로로 얻을 수 있다. (a) 확장이 `chrome.debugger`로 사용자 브라우저에서 직접 얻는다. 이 경우 "디버깅 중" 배너가 뜨므로 UX 비용이 있어, 이상이 감지된 탭에서만 잠깐 켜는 방식이 현실적이다. (b) 서버가 같은 페이지를 재현 방문해 얻는다. 이 경우 재현되지 않을 수 있다.
- **검증(`restorers`)은 서버에서만 가능하다.**
- 따라서 역할은 이렇게 나뉜다. 확장은 `symptom`, `blocked`, `links`, `activity_diff`를 실시간으로 만들고 임시조치를 적용한다. 서버(또는 필요할 때의 `chrome.debugger`)는 `errors` 상세와 `code`를 채운다. 서버는 `restorers`로 검증한다.

---

## 4. 진행 계획

1. **v3 전수 크롤** (실행 중): 9,366개 × 4 모드, 사이트 순서는 무작위. 예상 약 2.5~3일. 중간 결과는 그때까지의 무작위 부분 집합으로 낸다.
2. **사례 추출기**: v3 데이터에서 §3.1 형식의 사례를 모두 뽑는다. 잡음 기준선(`ext`)과 비교해 재현되는 것만 남긴다. 자동 규칙으로 §2 유형을 붙인다.
3. **사례별 임시조치 시험**: 깨진 사이트마다 유형별 임시조치 후보(빈 200, 가짜 응답, callback 호출, 조건부 stub, sink guard)를 하나씩 적용해 재방문하고, 무엇이 고치는지 기록한다. 이것이 `stopgap`의 정답 라벨이다.
4. **일반 임시조치 도출**: 유형별로 가장 많이 고친 임시조치와, 아무것도 못 고친 사례(= LLM이 필요한 사례)를 정리한다.
5. 상호작용 probe의 한계: 클릭은 첫 화면의 요소 8개와 링크 1개뿐이다. 로그인·결제·폼 제출은 하지 않는다(실제 데이터 전송 부작용). 이런 흐름은 stage 1 issue의 재현 절차가 있는 사이트에서 따로 시험해야 한다.
