# 실시간 tracking patch 파이프라인 (측정 기반 정리)

목표: 페이지가 실행되는 동안 tracking 기능만 무력화하는 patch를 적용하면서, 사용자가 체감하는 로딩·기능은 해치지 않는다.
이 문서는 "어디를, 언제 고쳐야 하는가"와 "LLM 입력에 무엇을 넣을 수 있는가"를 breakage dataset 사이트 측정으로 정리한다. "어떻게 고칠 것인가"(patch 생성 방법)는 다루지 않는다.

측정 도구와 원자료 위치: `ats_trace/` (README 참고). 숫자는 `reports/ats_trace_sample/summary.md`에서 가져왔다.

---

## 0. 측정 개요

| 항목 | 값 |
|---|---|
| 대상 | uAssets · AdGuard · EasyList의 사이트별 fix rule(exception / redirect / scriptlet) 중 ATS 관련 9,366개 사이트. 그중 anti-adblock 전용을 뺀 tracking 관련 4,426개 |
| ATS 판정 | 리소스가 EasyList(ads) 또는 EasyPrivacy(tracking)의 **차단 규칙**에 걸리면 ATS. 리스트 자체의 exception은 제외 |
| 표본 | tracking 관련 4,426개 중 무작위 400개 → 정상 방문 281개 (403/429 봇 차단 18%, 5xx·접속 불가 등 12%) |
| 조건 | `cdp`(계측 브라우저), `ext`(MV3 확장), `block`(차단 규칙 적용, exception 제거) 세 번 방문. 차단 시 깨진 사이트는 leave-one-out으로 원인 호스트를 확인 |
| 한계 | 홈페이지만 방문하고 상호작용은 스크롤만 함. 실제 이슈가 특정 페이지나 로그인 이후에서 나는 경우는 놓친다 |

전수 크롤(4,426개, `cdp`)은 진행 중이며, 끝나면 §1 숫자를 갱신한다.

---

## 1. 측정 결과: ATS가 언제, 누구에 의해, 어디에 붙는가

### 1.1 언제 요청되나 (main document 요청 기준; 중앙값 FCP 1.56s, DCL 2.04s, load 4.37s)

| 구간 | tracking script (2,878 loads) | ads script (2,335 loads) |
|---|---|---|
| FCP 이전 | 18.6% | 7.3% |
| FCP ~ DCL | 12.6% | 5.1% |
| DCL ~ load | 43.2% | 45.5% |
| load 이후 3초 이내 | 13.1% | 13.1% |
| load 3초 이후 | 12.5% | 28.9% |

- tracking script를 쓰는 사이트의 74%(179/241)는 **FCP 전에 tracking script를 하나 이상 요청**한다. 대부분 GTM과 analytics 부트스트랩이다.
- 83개 사이트(그중 tracking은 66개)는 top frame에서 parser가 삽입한 high-priority ATS script를 갖는다. 이는 렌더링을 막는 위치이므로, 이 script를 붙잡아 두면 화면 표시가 늦어진다.
- 반대로 전체 tracking 로드의 69%는 DCL 이후에 일어난다. 이 로드들은 화면이 그려진 뒤라서 처리할 시간 여유가 있다.

### 1.2 누가 로드하나 (CDP initiator stack 기준)

| loader | tracking | ads |
|---|---|---|
| 다른 tracking script | 24.3% | 6.6% |
| tag manager (GTM 등) | 21.7% | 1.4% |
| 다른 ads script | 4.9% | 57.5% |
| 3p non-ATS script (위젯, 프레임워크 CDN) | 12.9% | 7.2% |
| 1p 외부 script (사이트 번들) | 11.4% | 1.5% |
| HTML 정적 태그 | 10.1% | 5.4% (+iframe HTML 15.8%) |
| 1p inline script | 9.4% | 2.1% |
| CMP (OneTrust, Didomi 등) | 3.8% | 2.4% |

- top frame에서 페이지가 직접 참조한 것(chain depth 1)은 22%뿐이고, 78%는 **다른 script가 로드한 2~8단계 chain의 일부**다. 그래서 정적 HTML만 봐서는 무엇이 로드될지 알 수 없다. 개입 지점은 tag manager나 CMP 같은 **loader**이거나, 요청이 나가는 순간(network)이다.
- 3.2%의 ATS 요청은 사이트 자신의 eTLD+1에서 나간다(1p로 위장한 경우). 3p 호스트 기준으로만 막으면 이 요청들을 놓친다.

### 1.3 어디에 붙나 (페이지 hook 기준; script 로드 1건 단위)

| 행동 | tracking | ads |
|---|---|---|
| 보이는 영역을 소유 | **0.5%** | 1.8% (ads 로드의 62%는 iframe 안) |
| 요소 삽입 / 리소스 삽입 | 8.7% / 28.7% | 14.2% / 34.3% |
| event listener 등록 | 52.3% | 49.4% |
| network sink (fetch/XHR/beacon) | 28.1% | 35.5% |
| cookie 쓰기 / storage | 32.3% / 35.0% | 7.7% / 30.8% |
| 감시 대상 전역 객체 정의 | 38.0% | 16.5% |
| ATS가 아닌 코드가 그 전역을 사용 | **25.4%** | 7.2% |

- tracking script가 등록하는 listener의 상위 유형: `pagehide@window`, `visibilitychange@document`, `load`, `click@document`, `message`, `focus/blur`, `popstate`, `submit@document`.
  - 사이트의 89%(215/241)가 페이지 이탈 시점 beacon을 쓴다.
  - 81%(195/241)가 document 수준 click/submit을 가로챈다. 링크 이동 지연(hitCallback)이 깨지기 쉬운 지점이다.
- **tracking은 화면을 거의 그리지 않는다.** 결국 사용자 경험을 해칠 수 있는 경로는 (a) 렌더링을 막는 로드, (b) 다른 코드가 그 API에 의존하는 것, (c) click·submit·navigation 가로채기, 세 가지다.

### 1.4 누가 의존하나 (ATS 전역 객체 read/call 감시, probing script 제외)

- 정상 방문 사이트의 75%(211/281)에서 ATS가 아닌 script가 ATS 전역을 읽거나 호출한다. 1p 코드(inline 또는 외부 번들)가 의존하는 사이트는 145개(52%)다.
- 의존 대상 상위(사이트 수):

  | 전역 | 사이트 수 |
  |---|---|
  | `dataLayer` | 160 |
  | `google_tag_data` | 100 |
  | `googletag` | 98 |
  | `google_tag_manager` | 95 |
  | `__tcfapi` | 88 |
  | `__gpp` | 77 |
  | `OneTrust` | 45 |
  | `__uspapi` | 29 |
  | `pbjs` | 27 |
  | `gtag` | 25 |
  | `chartbeat` | 20 |

- 소비자 유형: 3p non-ATS 787건, 1p 외부 528건, CMP 401건, eval 220건, 1p inline 81건. CMP가 tracking API의 큰 소비자이자 loader라는 점이 눈에 띈다.
- edge의 15.4%는 **ATS script가 전역을 정의하기 전에** 읽는다. 55개 사이트에서는 1p 코드가 그렇다(`dataLayer = dataLayer || []`, `__tcfapi` stub 패턴).
- Slack = (ATS가 아닌 코드가 그 전역을 처음 쓰는 시각) − (tracking script 요청 시각):
  - 중앙값 −70ms, p25 −1.27s, p75 +0.50s.
  - 즉 **page code가 tracker 요청과 거의 동시에, 혹은 그보다 먼저 API를 찾는다.** 그래서 interface stub은 document_start에 이미 있어야 하고, patch를 기다릴 수 있는 시간은 사실상 0이다.

### 1.5 막으면 무엇이 깨지나 (`block` vs `cdp`, 홈페이지 기준)

- 280개 사이트 중 ATS가 아닌 요소의 보이는 영역이 2% 이상 사라진 사이트는 53개(18.9%, 단 재방문에서 재현된 것은 아래 LOO 참고), 새 JS 오류가 생긴 사이트는 55개(19.6%)다.
- 새 오류가 발생한 위치: 3p non-ATS script 229건, 1p 외부 58건, 1p inline 16건. 오류가 tracker 자신이 아니라 **소비자 쪽**에서 난다.
- 오류 메시지에 나온 이름:
  - tracker가 정의했어야 할 이름: `FacebookSignal`, `urchinTracker`, `gdmGoogleTagManager`, `Visitor`(Adobe), `ns_`(comScore), `Tapad`, `bugsnag`, `smartech`
  - 부수적으로 사라진 공용 의존성: `jQuery`/`$`(ATS 호스트를 통해 함께 로드됨), `split` of undefined(cookie·storage 값이 없음)
- 계측으로 찾은 원인 chain(사라진 요소의 소유 script → 소비한 ATS 전역 → 차단된 writer)이 있는 사이트는 30개다. 예: `plazavea.com.pe` 1p 번들 → `dataLayer`, `health.confused.com` 앱 번들 → `dataLayer`.
- leave-one-out 결과 (영역 손실 ≥2% 또는 새 오류가 있던 95개 사이트; 차단 상태를 다시 방문한 뒤, 차단된 호스트 중 요청이 많은 상위 5개를 하나씩 허용):
  - 다시 차단해도 2% 이상 손실이 재현된 사이트는 54개다. 나머지 41개는 광고 슬롯·회전 배너처럼 방문마다 달라지는 잡음이었을 가능성이 크다. **단일 방문 diff만으로 breakage를 판정하면 안 된다**는 뜻이다.
  - 재현된 54개 중 **호스트 하나만 풀어 줘도 회복된 사이트는 17개(31%)**다. 원인 호스트: `www.googletagmanager.com` 7, `securepubads.g.doubleclick.net` 3, 그 외 `cdn.bc0a.com`(zoom.us, 22% 회복), `cdn.eu.amplitude.com`, `o708.ingest.sentry.io`, `activity-flow.vtex.com`, `cdn.attn.tv`, `pagead2.googlesyndication.com`, `kledgeb.github.io` 각 1.
  - 17개 중 5개는 계측으로 찾은 원인 chain의 writer와 같은 호스트다. 정적 chain만으로는 원인을 다 못 짚는다. 확인이 필요하면 반복 방문으로 인과를 검증해야 한다(I9).
  - 나머지 37개는 단일 호스트로 회복되지 않았다. 여러 호스트가 함께 필요하거나(tag manager → 하위 tracker), 원인이 상위 5개 밖에 있다. 그래서 fix는 호스트 단위 allow가 아니라 **소비자가 기대하는 인터페이스 단위**(stub, P2)가 기본이어야 한다.

### 1.6 전수 크롤 중간 결과 (4,426개 중 2,735개 방문, 정상 1,905개)

전수 크롤이 아직 진행 중이라, 끝난 사이트만 따로 분석했다. 표본(400개)에서 얻은 결론은 그대로 유지된다.

| 지표 | 표본 (281) | 전수 중간 (1,905) |
|---|---|---|
| 봇 차단(403/429) | ~18% | 17.7% |
| tracking script 로드 중 FCP 전 | 18.6% | 18.9% |
| DCL 이후 (DCL–load + load 이후) | 68.8% | 70.5% |
| loader: 다른 tracker / tag manager | 24.3% / 21.7% | 27.5% / 22.1% |
| loader: 페이지가 직접 참조 (static HTML + inline 1p) | 19.5% | 20.0% |
| 보이는 영역을 소유하는 tracking script | 0.5% | 0.6% |
| tracking script가 listener 추가 / 쿠키 설정 | 52% / 32% | 51.6% / 35.2% |
| ATS가 아닌 코드가 ATS 전역을 쓰는 사이트 | 75% | 76.6% |
| 전역 정의 전에 읽는 edge (queue/stub 패턴) | 15.4% | 15.2% |
| slack 중앙값 (p25, p75) | −70ms (−1.27s, +0.50s) | −299ms (−2.09s, +0.51s) |
| render-blocking 위치의 tracking script가 있는 사이트 | 66 | 447 (23%) |

- 많이 쓰이는 tracker: `www.googletagmanager.com` 74%, `connect.facebook.net` 33%, `pagead2.googlesyndication.com` 27%, `securepubads.g.doubleclick.net` 27%.
- 비ATS 소비자가 있는 전역: `dataLayer` 1,126개 사이트, `google_tag_data` 750, `google_tag_manager` 746, `googletag` 721, `__gpp` 610, `__tcfapi` 545, `OneTrust` 400. 앞쪽 몇 개 전역 stub만으로 대부분의 의존을 덮을 수 있다는 결론이 그대로다.
- slack 중앙값이 더 음수로 갔다. stub이 document_start에 있어야 한다는 결론이 더 강해진다.
- 전수 크롤은 `cdp` 모드만 돌린다. `ext`/`block` 비교와 leave-one-out은 표본 결과(§1.5, §2)를 쓴다.

---

## 2. 계측 방법: 확장으로 충분한가

두 모드에 같은 hook(`extension/hooks.js`)을 넣고 같은 사이트를 따로 방문해 비교했다.

| 신호 | 계측 브라우저 (CDP) | MV3 확장 | 판단 |
|---|---|---|---|
| ATS script/frame URL 관측 | 6,224 | 6,980 (겹침 5,689) | 동등. 차이는 방문 간 광고 회전 때문 |
| ATS 로드의 **loader script** 식별 | **99.9%** (async 부모를 포함한 initiator stack) | **66.0%** (hook이 삽입을 본 경우만) | 확장의 약점. parser 삽입, `<link rel=preload>`, CSS, async 경계가 빠진다 |
| dependency edge (전역, 소비자) | 12,927 | 12,962 (겹침 94%) | 동등. 어느 쪽이든 page-world hook이 핵심 |
| page script보다 hook이 먼저 설치됨 | 99.6% | 100% | MAIN world + document_start로 충분 |
| 오류의 발생 script와 stack | `Runtime.exceptionThrown`(cross-origin script도 URL·stack 있음) | `window.onerror`(cross-origin은 "Script error."로 가려짐) | CDP가 우세 |
| 함수 단위 실행 정보 | Precise coverage. ATS script 함수의 중앙값 56%가 실행됨 | 불가 | patch 크기 산정에는 CDP가 필요 |
| 응답 본문 수정 | Fetch domain으로 가능 | Chrome MV3에서는 불가 (Firefox는 `filterResponseData`) | 배포 시 patch는 hook/stub 형태가 현실적 |

**결론**: 런타임 **적용·관측은 확장으로 충분**하다. 필요한 것은 전역 의존성, sink, listener, 요소 소유 관계이고, 이는 page-world hook으로 다 잡힌다. **원인 규명과 입력 생성(loader chain, 오류 stack, 함수 coverage, 소스)은 계측 브라우저**에서 하는 것이 맞다. 따라서 역할을 나눈다:

- 오프라인/서버(계측): `cdp` 크롤러 또는 그것을 headless 서비스로 만든 것. 처음 보는 script나 사이트에 대한 분석과 LLM 입력 생성을 맡는다.
- 클라이언트(확장): stub, sink guard, 소비 관측, 이상 신호 보고, 캐시된 patch 적용을 맡는다.

### 다른 방법 (시도한 것 / 고려할 것)

| 방법 | 무엇을 주나 | 상태 |
|---|---|---|
| **Leave-one-out 차단** | 계측 없이 "어느 호스트가 원인인가"를 인과적으로 확인. 계측 chain을 검증하는 ground truth | 시도 중 (`loo.mjs`) |
| **CDP precise coverage** | ATS script에서 실제로 실행된 함수 목록. patch 단위와 LLM 입력 slice를 정하는 데 쓴다 | 시도함 (§2 표) |
| PageGraph (Brave) | 요소·리소스·script·event 사이의 완전한 provenance graph. async와 parser 삽입까지 포함 | 미시도. 별도 브라우저 빌드가 필요. loader 식별 66%의 공백을 메우는 기준선으로 가치가 있음 |
| VisibleV8 | 모든 Web API 호출 로그(함수 단위) | 미시도. fingerprinting과 sink 위치를 더 정밀하게 잡으려면 유용 |
| DevTools performance trace | 렌더링·layout 시간과 script 실행의 겹침 | 미시도. "사용자 경험 저해"를 ms 단위로 재려면 필요 |
| MITM proxy에서 JS rewrite (Jalangi/Iroh류) | 함수 진입·종료 trace | 비권장. 무겁고 페이지를 바꿔버림 |
| 정적 HTML·JS 분석 | 1단계 참조만 보임 | 단독으로는 부족 (chain depth 1이 22%뿐) |

---

## 3. 사용자 경험 저해를 최소화하는 방안

측정에서 나온 제약 세 가지:

1. tracking은 화면을 거의 그리지 않는다(0.5%).
2. 74% 사이트가 FCP 전에 tracking을 요청하고, 그중 일부는 렌더링을 막는 위치에 있다.
3. page code가 tracker API를 요청 전후 ±1초 안에 찾는다(slack 중앙값 −70ms).

따라서 **"tracker를 늦추고 patch를 기다리는" 방식은 API 의존이 없는 경우에만 안전하다.** API 의존이 있는 경우는 "interface는 즉시 주고, 내부 동작은 나중에 정한다"로 가야 한다.

| 경우 (판별 신호) | 첫 방문 처리 | patch 도착 후 | UX 영향 |
|---|---|---|---|
| A. 렌더링 경로의 동기 tracker (parser 삽입, high priority) | 실행을 막지 않음. 대신 network sink guard(외부 전송 차단)와 cookie/storage 쓰기 격리 | 다음 로드부터 patch된 버전. 같은 세션의 이후 sink에는 즉시 적용 | 없음 |
| B. 비동기 tracker이고 ATS가 아닌 소비자가 없음 (전체의 약 75%) | **실행 보류**. universal stub이 호출을 queue에 쌓음 | patch된 script 실행 후 queue를 replay | 없음 (원래 async) |
| C. 비동기 tracker이고 1p나 3p 소비자가 있음 (`dataLayer`, `googletag`, `__tcfapi`, `gtag`, `fbq` 등) | document_start에 **interface stub**을 두어 소비자가 읽는 전역의 모양을 맞춤(queue array, 함수, promise·callback resolve). 원본은 보류 | patch로 교체. stub queue replay | 소비자 오류가 나지 않음 |
| D. click·submit·이탈을 가로채는 listener (81%, 89%) | listener는 등록되게 두고 그 안의 network sink만 guard. `hitCallback` 같은 callback은 즉시 호출 | 해당 함수만 patch | 링크 이동 지연이나 멈춤 방지 |
| E. tag manager나 CMP 같은 loader | 실행은 허용하고 **자식 로드를 분류** (같은 정책 A~D를 재귀 적용) | loader 설정(GTM container)에서 tracking tag만 제거하는 patch | 없음 |
| F. 1p로 위장한 경우 (eTLD+1 동일, 3.2%) | sink guard(요청 URL·payload 규칙)로만 처리 | 1p 번들 안의 함수 단위 patch (coverage와 stack으로 국소화) | 번들 전체를 막지 않으므로 없음 |

핵심 설계 원칙:

- **interface와 behaviour를 분리한다.** 소비자가 보는 것은 전역 객체의 모양(타입, 메서드, callback 계약)뿐이다. 이것은 상위 15개 전역이 ATS가 아닌 소비자 edge의 90%, 상위 5개가 66%를 차지할 만큼 집중돼 있어서, 템플릿(stub library)으로 미리 준비할 수 있다. 사이트마다 다른 것은 behaviour(무엇을 보내는가)이고, 이것만 patch 대상이다.
- **sink guard를 기본 안전망으로 둔다.** patch가 오기 전에도 tracker endpoint로 데이터가 나가지 않게 한다. tracker 코드는 실행되므로 소비자는 깨지지 않는다. 첫 방문에서 남는 유출은 tracker 실행 자체에 따른 부작용(cookie·storage)뿐이고, 이것도 격리로 막을 수 있다.
- **patch가 늦게 와도 UX는 그대로다.** 늦어질수록 줄어드는 것은 차단 범위(privacy)이지 기능이 아니다.

---

## 4. 어디를, 언제 고쳐야 하나

### 4.1 Fix point 분류 (측정된 연결 유형에서 도출)

| fix point | 측정 근거 | 언제까지 (deadline) |
|---|---|---|
| **P1. 전역 API surface** (`dataLayer.push`, `googletag.cmd`, `__tcfapi`, `fbq`, `gtag`, ...) | ATS가 아닌 소비자가 있는 사이트 75%. edge 15%가 정의 전에 읽음 | document_start (첫 소비자 read 전. slack이 0에 가까움) |
| **P2. network sink** (fetch, XHR, sendBeacon, img.src, WebSocket) | tracking script의 28%. 이탈 beacon 89% 사이트 | 첫 전송 전. tracker 실행 후 수백 ms 안 |
| **P3. loader 경계** (tag manager, CMP, ATS → ATS chain) | tracking 로드의 46%가 ATS·GTM이 로드. chain depth 2 이상이 78% | 자식 script 요청 시점 (DCL ~ load 구간이 43%) |
| **P4. 상호작용 listener** (click, submit, pagehide, visibilitychange) | tracking script의 52%가 listener 등록 | 첫 사용자 상호작용 전 (보통 수 초 여유) |
| **P5. 식별자 저장** (cookie, localStorage) | tracking script의 32%와 35% | tracker 실행 즉시 (격리하면 deadline이 사라짐) |
| **P6. 렌더링 경로 동기 로드** | 83개 사이트의 parser 삽입 high-priority ATS | 막으면 안 됨. sink guard로만 처리하고 patch는 다음 로드부터 |

### 4.2 "언제 고치나"의 타임라인

```
nav ──► document_start ───────► FCP(1.6s) ──► DCL(2.0s) ──────────► load(4.4s) ──► 상호작용/이탈
         │                       │              │                     │              │
         │ P1 interface stub      │ P6 동기 tracker│ P3 GTM·CMP가 자식을   │ 늦은 ads/      │ P4 click/submit
         │ P2 sink guard 설치      │   (막지 않음)   │   로드 (tracking 43%) │ tracking 25%   │   pagehide beacon
         │ P5 storage 격리         │                │ ← 서버 patch 대부분이 │                │
         │ (모두 cache·template,   │                │   여기 전에 도착해야 함│                │
         │  LLM 없음)               │                │                      │                │
         └─ 클라이언트가 계측 slice를 서버로 전송 ───► LLM patch (cache miss만) ──► 같은 세션의 이후 로드와 replay에 적용
```

---

## 5. LLM 입력: 무엇을, 어떻게 얻나

LLM에는 script 전체가 아니라 **fix point 단위의 slice**를 준다. 측정된 신호를 그대로 쓸 수 있다.

| 입력 요소 | 내용 | 얻는 방법 | 확장에서 |
|---|---|---|---|
| I1. 대상 script 식별 | URL, content hash, ATS 분류(리스트와 매칭된 규칙), 1p/3p | network 이벤트 + filter engine | 가능 (webRequest) |
| I2. loader chain | 누가 이 script를 로드했나 (HTML → GTM → tracker), 깊이 | CDP initiator stack (async 포함) | 66%만 가능 |
| I3. interface 계약 | 이 script가 정의하는 전역, 그것을 읽거나 호출하는 소비자(script URL, 시점, 정의 전 read 여부, 호출 인자 형태) | 전역 accessor hook (`global_read/call/write`) | 가능 (CDP와 94% 일치) |
| I4. sink 목록 | fetch/XHR/beacon/img 요청 URL과 그것을 보낸 함수 위치(script:line:col) | sink hook의 stack, CDP initiator | 가능 (위치는 sync stack만) |
| I5. listener 목록 | event 유형, target, 등록 위치 | `addEventListener` hook | 가능 |
| I6. 실행된 함수 | 실행된 함수 목록과 offset (전체의 중앙값 56%) | CDP precise coverage | 불가 |
| I7. 코드 slice | I4·I5·I3 위치를 포함하는 함수 본문 (AST로 자른 것) | `Debugger.getScriptSource` + AST | 서버에서 URL로 가져와야 함 |
| I8. breakage 증거 (있을 때) | 새 오류(메시지, 발생 script, stack), 사라진 요소와 그 소유 script, 원인 chain | `block` 대 `cdp` 비교, `Runtime.exceptionThrown` | 오류만 부분적으로 가능 |
| I9. 인과 확인 (있을 때) | leave-one-out으로 확인한 원인 호스트 | 반복 방문 | 불가 (서버에서) |

입력 구성 순서(prefix cache를 위해 변하지 않는 것부터):

1. 고정 지시 + patch DSL 명세
2. **script 단위 정보** (I1, I6, I7): 같은 script를 쓰는 모든 사이트가 공유한다. GTM은 표본의 70%가 쓴다.
3. **사이트 단위 정보** (I2, I3, I4, I5, I8)

출력은 fix point(P1~P5) 단위의 patch다.

---

## 6. 전체 파이프라인

```
┌──────────────────────────── OFFLINE: 수집 · 템플릿 ───────────────────────────────┐
│ Stage-1 corpus ─► select_sites ─► crawl(cdp/ext/block) ─► analyze ─► LOO 검증       │
│   (fix rules)      (ATS 판정)       (§1 측정)               (fix point,   (원인 확인)   │
│                                                            의존 edge)                  │
│        └──► interface 템플릿 라이브러리 (상위 전역의 stub: dataLayer, googletag,        │
│             __tcfapi, gtag, fbq, ...) + 사람이 만든 scriptlet/surrogate를 seed로       │
└──────────────────────────────────────────────┬──────────────────────────────────────┘
                                               │ 템플릿 · patch cache 배포
┌──────────────── CLIENT: MV3 확장 (페이지 로드마다, LLM 없음) ┼──────────────────────────┐
│ document_start (MAIN world)                                  ▼                          │
│   ① interface stub (P1)   ② sink guard (P2)   ③ storage 격리 (P5)   ④ 관측 hook          │
│ 요청마다: ATS 분류 → patch cache 조회                                                    │
│   hit  → patch 적용                                                                      │
│   miss → 경우 A~F 정책 (§3): 보류+queue / 실행+guard / loader 자식 재귀 분류              │
│ 관측 slice(I1, I3, I4, I5 + 오류) ─────────────┐                                         │
└────────────────────────────────────────────────┼────────────────────────────────────────┘
                                                 ▼
┌──────────────── SERVER: 비동기 ──────────────────────────────────────────────────────────┐
│ 재현 방문 (계측 브라우저): I2, I6, I7, I8 보강 (필요하면 I9 LOO)                          │
│ → slice 구성 (fix point 단위) → 템플릿 매칭 → (miss) LLM patch → 재현 검증                │
│   (breakage 없음 + tracker endpoint 전송 0건) → patch cache 등록 → 클라이언트              │
└────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 7. 한계와 다음 단계

1. **재현 URL**: 홈페이지 대신 stage 1의 issue 본문에서 재현 URL을 받아 다시 측정한다. 지금의 "차단 시 깨짐 19%"는 홈페이지 기준이라 실제보다 낮게 잡혔을 가능성이 크다.
2. **봇 차단 18%**: 정상적인 headed 브라우저 환경(예: Xvfb 위 headed Chromium)에서 재측정할지 정한다.
3. **상호작용**: P4(click/submit) 의존은 지금 등록만 보고 실제 호출은 보지 않았다. 클릭 시뮬레이션이나 녹화된 상호작용 replay가 필요하다.
4. **loader 식별 공백(확장 66%)**: PageGraph로 기준선을 만들고, 확장에서 무엇이 빠지는지 정량화한다.
5. **UX 지표**: performance trace로 경우 A~F 정책이 FCP·LCP·INP에 주는 영향을 측정한다. 다음 단계에서 patch를 실제로 적용해 보면서 할 일이다.
