# 실시간 tracking patch 파이프라인 (측정 기반 정리)

> **2026-12-17: 전체 구조의 기준 문서는 [`realtime_pipeline.md`](realtime_pipeline.md)다.** 처음 방문한 사이트에서 무엇을 어떻게 결정하는지, LLM 입력 생성(모든 ATS 사례), 데이터 범위가 거기 있다. 이 문서는 이전 측정 기록으로 남긴다.

목표: 페이지가 실행되는 동안 tracking 기능만 무력화하는 patch를 적용하면서, 사용자가 체감하는 로딩·기능은 해치지 않는다.
이 문서는 "어디를, 언제 고쳐야 하는가"와 "LLM 입력에 무엇을 넣을 수 있는가"를 breakage dataset 사이트 측정으로 정리한다. "어떻게 고칠 것인가"(patch 생성 방법)는 다루지 않는다.

측정 도구와 원자료 위치: `ats_trace/` (README 참고). §1.1~1.5 숫자는 표본(`reports/ats_trace_sample/`), §1.6은 전수(`reports/ats_trace_full/`), §1.7은 patch 전략 비교(`reports/ats_trace_strategies/`), §1.8은 patch 재사용·시간 예산(`reports/ats_trace_full/reuse.json`)에서 가져왔다.

---

> **2026-12-15 갱신**: 측정 대상과 방식을 다시 정했다(9,366개 전부, fix rule 대상 표시, 기능적 breakage 계측). 기능적 breakage의 정의, 유형, 임시조치, LLM 입출력은 [`functional_breakage.md`](functional_breakage.md)를 본다. 아래 §1의 숫자는 이전 측정(tracking 관련 4,426개, 표본 400개)이며 v3 전수 크롤이 끝나면 다시 쓴다.

## 0. 측정 개요

| 항목 | 값 |
|---|---|
| 대상 | uAssets · AdGuard · EasyList의 사이트별 fix rule(exception / redirect / scriptlet) 중 ATS 관련 9,366개 사이트. 그중 anti-adblock 전용을 뺀 tracking 관련 4,426개 |
| ATS 판정 | 리소스가 EasyList(ads) 또는 EasyPrivacy(tracking)의 **차단 규칙**에 걸리면 ATS. 리스트 자체의 exception은 제외 |
| 표본 | tracking 관련 4,426개 중 무작위 400개 → 정상 방문 281개 (403/429 봇 차단 18%, 5xx·접속 불가 등 12%) |
| 조건 | `cdp`(계측 브라우저), `ext`(MV3 확장), `block`(차단 규칙 적용, exception 제거) 세 번 방문. 차단 시 깨진 사이트는 leave-one-out으로 원인 호스트를 확인 |
| 한계 | 홈페이지만 방문하고 상호작용은 스크롤만 함. 실제 이슈가 특정 페이지나 로그인 이후에서 나는 경우는 놓친다 |

전수 크롤(4,426개, `cdp`)은 끝났다. 정상 방문 3,001개이며 결과는 §1.6에 있다. 표본에서 얻은 결론은 모두 유지된다.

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

- 280개 사이트 중 ATS가 아닌 요소의 보이는 영역이 2% 이상 사라진 사이트는 53개(18.9%). **단 이 수치는 광고·위젯·CMP 배너 자신이 사라진 것을 대부분 포함한다.** ATS 요소와 방문 간 잡음을 빼면 약 4%다(§1.7), 새 JS 오류가 생긴 사이트는 55개(19.6%)다.
- 새 오류가 발생한 위치: 3p non-ATS script 229건, 1p 외부 58건, 1p inline 16건. 오류가 tracker 자신이 아니라 **소비자 쪽**에서 난다.
- 오류 메시지에 나온 이름:
  - tracker가 정의했어야 할 이름: `FacebookSignal`, `urchinTracker`, `gdmGoogleTagManager`, `Visitor`(Adobe), `ns_`(comScore), `Tapad`, `bugsnag`, `smartech`
  - 부수적으로 사라진 공용 의존성: `jQuery`/`$`(ATS 호스트를 통해 함께 로드됨), `split` of undefined(cookie·storage 값이 없음)
- 계측으로 찾은 원인 chain(사라진 요소의 소유 script → 소비한 ATS 전역 → 차단된 writer)이 있는 사이트는 30개다. 예: `plazavea.com.pe` 1p 번들 → `dataLayer`, `health.confused.com` 앱 번들 → `dataLayer`.
- leave-one-out 결과 (영역 손실 ≥2% 또는 새 오류가 있던 95개 사이트; 차단 상태를 다시 방문한 뒤, 차단된 호스트 중 요청이 많은 상위 5개를 하나씩 허용):
  - 다시 차단해도 2% 이상 손실이 재현된 사이트는 54개다. 나머지 41개는 광고 슬롯·회전 배너처럼 방문마다 달라지는 잡음이었을 가능성이 크다. **단일 방문 diff만으로 breakage를 판정하면 안 된다**는 뜻이다.
  - 재현된 54개 중 **호스트 하나만 풀어 줘도 회복된 사이트는 17개(31%)**다. 원인 호스트: `www.googletagmanager.com` 7, `securepubads.g.doubleclick.net` 3, 그 외 `cdn.bc0a.com`(zoom.us, 22% 회복), `cdn.eu.amplitude.com`, `o708.ingest.sentry.io`, `activity-flow.vtex.com`, `cdn.attn.tv`, `pagead2.googlesyndication.com`, `kledgeb.github.io` 각 1.
  - 17개 중 5개는 계측으로 찾은 원인 chain의 writer와 같은 호스트다. 정적 chain만으로는 원인을 다 못 짚는다. 확인이 필요하면 반복 방문으로 인과를 검증해야 한다(I9).
  - 나머지 37개는 단일 호스트로 회복되지 않았다. 여러 호스트가 함께 필요하거나(tag manager → 하위 tracker), 원인이 상위 5개 밖에 있다. 이 결론은 §1.7 실험으로 보정됐다. 일반 interface stub만으로는 고쳐지지 않았고, 차단 방식(noop)과 sink guard가 더 효과적이었다.

### 1.6 전수 크롤 결과 (4,426개, 정상 방문 3,001개)

| 지표 | 표본 (281) | 전수 (3,001) |
|---|---|---|
| 봇 차단(403/429) | ~18% | 18.9% |
| 중앙값 FCP / DCL / load / LCP | 1.56 / 2.04 / 4.37 / 2.09s | 1.56 / 2.11 / 4.32 / 2.16s |
| FCP 전에 tracking script를 요청하는 사이트 | 74% | 78% (1,984/2,543) |
| tracking script 로드 중 FCP 전 | 18.6% | 19.2% |
| DCL 이후 (DCL–load + load 이후) | 68.8% | 69.3% |
| loader: 다른 tracker / tag manager | 24.3% / 21.7% | 29.0% / 20.8% |
| 페이지가 직접 참조 (chain depth 1) | 22% | 23.4% |
| 사이트 자신의 eTLD+1에서 나가는 ATS 요청 | 3.2% | 3.0% |
| 보이는 영역을 소유하는 tracking script | 0.5% | 0.7% |
| tracking script: listener / sink / 쿠키 / storage | 52 / 28 / 32 / 35% | 51.0 / 29.5 / 33.4 / 37.2% |
| ATS가 아닌 코드가 ATS 전역을 쓰는 사이트 | 75% | 71.5% (2,147) |
| 전역 정의 전에 읽는 edge (queue/stub 패턴) | 15.4% | 16.2% |
| slack 중앙값 (p25, p75) | −70ms (−1.27s, +0.50s) | −127ms (−1.67s, +0.58s) |
| render-blocking 위치의 tracking script가 있는 사이트 | 66 | 732 (24%) |

- 비ATS 소비자가 있는 전역(사이트 수): `dataLayer` 1,576, `googletag` 941, `__tcfapi` 784, `__gpp` 748, `OneTrust` 455.
- 전수 크롤은 `cdp` 모드만 돌렸다. `ext`/`block` 비교와 leave-one-out은 표본 결과(§1.5, §2)를 쓴다.

### 1.7 patch 전략 비교 실험 (새로 추가)

§3의 설계("interface stub을 먼저 주고, 동작은 나중에 고친다")가 실제로 깨짐을 막는지 직접 시험했다(`strategies.mjs`).
대상은 LOO에서 차단 시 손실이 재현된 54개(broken 그룹)와, 표본에서 무작위로 뽑은 정상 사이트 66개(control 그룹)다. 각 사이트를 11가지 조건으로 방문했다.

| 조건 | 내용 |
|---|---|
| vanilla, vanilla2 | 차단 없음. 두 번 방문해서 **두 번 모두 보인 요소만** 기준으로 삼는다(회전 광고·배너 잡음 제거) |
| block | EasyList/EasyPrivacy 매칭 요청을 network error로 중단 |
| stub_named / stub_universal / stub_learned | block + `extension/stubs.js` (상위 전역의 수작업 surrogate / + 모든 감시 전역에 no-op proxy / + block 오류에서 배운 이름) |
| noop / noop_stub | 매칭 요청에 network error 대신 **빈 200 응답**(빈 script, 1×1 gif 등). uBO `redirect=noop`과 같은 방식 |
| sink_guard | ATS script·frame·CSS는 그대로 받고, beacon·XHR·pixel·WebSocket만 중단 |
| hold_1s / hold_3s | 아무것도 막지 않고 ATS script 요청만 탐색 시작 후 1초/3초까지 붙잡아 둠. "patch가 올 때까지 기다리는" 비용 |

ATS가 그린 요소(소유 script가 ATS이거나, src가 ATS이거나, 광고·CMP 컨테이너 class/id)는 손실 계산에서 뺐다. 이 요소가 사라지는 것은 의도된 결과이기 때문이다.

결과 (사이트 117개 사용; broken 53, control 64):

| 조건 | broken: 안정 영역 ≥2% 손실 | control: ≥2% 손실 | broken: 새 JS 오류 | control: 새 JS 오류 | 나간 ATS 요청 (broken 중앙값) | 나간 tracking sink | 3p 쿠키 |
|---|---|---|---|---|---|---|---|
| vanilla | – | – | – | – | 46 | 24 | 14 |
| block | 10/53 | 0/64 | 16 | 0 | 0 | 0 | 0 |
| stub_named | 10/53 | 2/64 | 18 | **13** | 0 | 0 | 0 |
| stub_universal | 13/53 | 3/64 | 18 | 3 | 0 | 0 | 0 |
| noop | 11/52 | 1/64 | 13 | 3 | 0 | 0 | 0 |
| sink_guard | **5/53** | 2/64 | 16 | 10 | 16 | **0** | 3 |
| hold_1s | 3/53 | 1/64 | 1 | 0 | 46 | 21 | 13 |
| hold_3s | 1/53 | 0/64 | 1 | 2 | 50 | 23 | 13 |

block에서 손실이 난 10개 사이트를 다른 조건이 고쳤는지:

| 조건 | 고침 | block의 새 오류 16개 사이트 중 오류가 사라진 곳 |
|---|---|---|
| stub_named / stub_universal | 0/10 | 1 / 1 |
| stub_learned | 0/10 | 4 |
| noop | 1/10 (health.confused.com, 100% 손실 → 0%) | 5 |
| sink_guard | 6/10 | 10 |
| hold_1s / hold_3s | 10/10 (아무것도 막지 않으므로 당연) | – |

hold의 체감 비용 (vanilla 대비 FCP 지연, 117개 사이트):

| 조건 | FCP 지연 p75 / p90 | FCP가 500ms 넘게 늦어진 사이트 | LCP 지연 p90 |
|---|---|---|---|
| vanilla2 (잡음) | −28 / +240ms | 7 | +468ms |
| hold_1s | +76 / +356ms | 6 | +764ms |
| hold_3s | +180 / **+1,676ms** | **23 (20%)** | +1,736ms |

이 실험으로 바뀐 판단:

1. **홈페이지에서 "보이는" 깨짐은 생각보다 드물다.** ATS 자신의 요소와 방문 간 잡음을 빼자, LOO에서 재현된 54개 중 손실이 남은 곳은 10개뿐이었다. 표본 280개 기준으로는 약 4%다. §1.5의 18.9%는 광고·위젯·CMP 배너가 사라진 것을 대부분 포함한 수치였다. 반면 **새 JS 오류는 broken 그룹의 30%(16/53)에 남는다.** 보이지 않는 기능 깨짐(폼, 로그인, 결제 흐름)이 주된 위험이며, 이것은 상호작용 없이 홈페이지만 봐서는 잡히지 않는다.
2. **일반 interface stub은 보이는 깨짐을 하나도 고치지 못했고(0/10), 오히려 정상 사이트를 깨뜨렸다.** 원인은 두 가지다.
   - 타입이 맞지 않음: page code는 queue를 진짜 배열로 쓴다(`googletag.cmd.unshift`, `forEach`). push만 있는 객체로는 깨진다. 배열로 바꿔도 오류가 남았다.
   - **막지 않는 provider를 가림**: OneTrust는 차단 목록에 없는데, 자신의 snippet이 `if (!window.__gpp)`일 때만 queue를 만든다. stub이 먼저 `__gpp`를 정의하자 OneTrust가 queue를 건너뛰고 `t.forEach is not a function`으로 죽었다(control 11개 사이트). 따라서 **stub은 해당 provider가 실제로 막힌 경우에만, 진짜 provider가 들어오면 양보하는 형태로** 설치해야 한다. CMP stub을 "load 때까지 어떤 CMP도 정의하지 않았을 때만" 설치하도록 바꾸고 다시 돌리자(같은 시각의 vanilla와 비교), stub이 만든 새 오류는 **control 13개 → 0개, broken 6개 → 3개**로 줄었다. 남은 3개는 GPT의 `OutOfPageFormat` 같은 상수 누락과 `Fennec` 생성자처럼 **surrogate가 API 표면을 다 덮지 못한** 경우다.
3. **새로운 의존 유형: "load 결과" 의존.** health.confused.com은 앱 번들이 GA script를 넣고 `await new Promise(res, rej => { s.onload = res; s.onerror = rej })` 한다. 차단(network error) 시 `onerror`로 promise가 reject되어 앱 초기화가 멈추고 화면 전체가 빈다. 이 의존은 전역 read/write hook에는 보이지 않는다. 빈 200 응답(noop)으로 `onload`를 발생시키면 ATS 요청 0건으로 완전히 복구된다. 차단의 **방식**(abort vs noop)이 fix point다.
4. **sink guard가 가장 많이 고친다(6/10, 오류 10/16 해소). 그러나 tracker script 자체는 받아 온다.** 중앙값 16개 ATS 요청과 3p 쿠키 3개가 남는다(IP·referrer·script 응답의 Set-Cookie). tracking sink 전송은 0이다. 즉 "첫 방문 안전망"으로는 적절하지만 최종 상태는 아니다.
5. **남은 깨짐은 type-correct한 값을 요구한다.** abeautifuldominion.com은 `FacebookSignal is not defined`로 페이지 전체가 사라진다. 이름을 배워 no-op proxy를 넣어도(stub_learned) 복구되지 않는다. 코드가 그 객체로 무엇을 하는지 알아야 한다. LLM이 필요한 곳은 여기다. kledgeb.blogspot.com은 오류 없이 전체가 사라지는 anti-adblock이다.
6. **기다리는 비용은 1초까지는 작고, 3초는 크다.** hold_1s는 FCP p90 +356ms로 잡음 수준이다. hold_3s는 사이트의 20%에서 FCP를 500ms 넘게 늦춘다. parser-blocking 위치의 tracker를 붙잡으면 렌더링 자체가 멈추기 때문이다(zoom.us: FCP 1.3s → 3.4s). **patch를 기다리는 예산은 약 1초**이며, 렌더링 경로(경우 A)는 기다리면 안 된다.

### 1.8 patch 재사용과 시간 예산 (새로 추가, 전수 기준)

"patch need" = 한 사이트에서 ATS가 아닌 script(소비자)가 ATS 전역을 쓰는 한 쌍. probing script와 tag manager 자신은 뺐다. 2,128개 사이트, 17,333건.

**캐시 키를 무엇으로 잡나**

| 키 | need 적중률 (사이트를 무작위 순서로 처리, 마지막 20%) | 모든 need가 적중한 사이트 |
|---|---|---|
| 소비자 script (URL path, 버전 숫자 정규화) | 38% | 9% |
| ATS interface (전역 이름) 상위 10개 | 82% | 42% |
| ATS interface 상위 20개 | 92% | 69% |
| ATS interface 상위 40개 | 99% | 91% |

- 소비자의 43%가 사이트 고유 코드(1p 번들 4,539, eval 2,288, inline 724)다. 그래서 소비자 단위 patch는 거의 재사용되지 않는다. 반복되는 3p 소비자는 대부분 CMP(OneTrust, Didomi, Cookiebot, privacymanager)와 Minute Media 같은 퍼블리셔 플랫폼이다.
- 반면 **interface(전역) 단위로는 20개로 92%를 덮는다.** 템플릿은 interface 단위로, LLM patch는 "이 소비자가 이 interface에서 무엇을 기대하는가"(소비자 단위)로 나누는 것이 맞다.
- 주의: 감시한 전역은 미리 정한 69개뿐이다(`lib/ats_globals.mjs`). 목록 밖의 전역(`FacebookSignal`, `MG2Loader` 등)은 이 수치에 없다. 이런 것은 §1.7의 오류에서 나왔다.

**시간 예산: need가 처음 쓰이는 시각 (탐색 시작 기준)**

| 시점 | 그 이후에 처음 쓰이는 need | 첫 need가 그 이후인 사이트 |
|---|---|---|
| 1초 | 99% | 94% |
| 2초 | 85% | 55% |
| 3초 | 66% | 32% |
| 5초 | 36% | 11% |

- 서버 LLM patch가 **2초 안에 오면 need의 85%를 첫 사용 전에 덮는다.** 그러나 사이트 단위로는 절반이 2초 전에 이미 첫 need가 있다. 그래서 첫 방문은 template/stub/sink guard로 버티고, LLM patch는 "같은 페이지의 늦은 need와 다음 방문"용이다.
- slack 음수(§1.4)와 합치면 결론은 같다. **interface 계층은 미리 준비된 것(cache, template)이어야 하고, LLM은 그 뒤를 채운다.**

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
| **Leave-one-out 차단** | 계측 없이 "어느 호스트가 원인인가"를 인과적으로 확인. 계측 chain을 검증하는 ground truth | 시도함 (§1.5). 단일 호스트로 회복 31% |
| **전략별 재방문 (differential replay)** | 같은 사이트를 abort/noop/stub/sink guard/hold로 방문해 무엇이 고치는지 확인. patch 검증기로 그대로 쓸 수 있음 | 시도함 (§1.7, `strategies.mjs`) |
| **CDP precise coverage** | ATS script에서 실제로 실행된 함수 목록. patch 단위와 LLM 입력 slice를 정하는 데 쓴다 | 시도함 (§2 표) |
| PageGraph (Brave) | 요소·리소스·script·event 사이의 완전한 provenance graph. async와 parser 삽입까지 포함 | 미시도. 별도 브라우저 빌드가 필요. loader 식별 66%의 공백을 메우는 기준선으로 가치가 있음 |
| VisibleV8 | 모든 Web API 호출 로그(함수 단위) | 미시도. fingerprinting과 sink 위치를 더 정밀하게 잡으려면 유용 |
| DevTools performance trace | 렌더링·layout 시간과 script 실행의 겹침 | 미시도. "사용자 경험 저해"를 ms 단위로 재려면 필요 |
| MITM proxy에서 JS rewrite (Jalangi/Iroh류) | 함수 진입·종료 trace | 비권장. 무겁고 페이지를 바꿔버림 |
| 정적 HTML·JS 분석 | 1단계 참조만 보임 | 단독으로는 부족 (chain depth 1이 22%뿐) |

---

## 3. 사용자 경험 저해를 최소화하는 방안

측정과 실험(§1.7)에서 나온 제약:

1. tracking은 화면을 거의 그리지 않는다(0.7%). 보이는 깨짐은 홈페이지 기준 약 4%이고, 주된 위험은 보이지 않는 JS 오류다(broken 그룹의 30%).
2. 78% 사이트가 FCP 전에 tracking을 요청하고, 24%는 렌더링을 막는 위치에 있다. 이것을 3초 붙잡으면 20% 사이트에서 FCP가 0.5초 넘게 늦어진다. 1초는 잡음 수준이다.
3. page code가 tracker API를 요청 전후 ±1초 안에 찾는다(slack 중앙값 −127ms).
4. 막는 **방식**이 깨짐을 정한다. network error(abort)는 `onerror`를 부르고, 빈 200(noop)은 `onload`를 부른다. 일부 앱은 tracker 로드를 `await`한다.
5. 일반 stub은 위험하다. 막지 않는 provider(CMP)를 가리거나 타입이 틀리면 정상 사이트를 깨뜨린다(control 13/64).

따라서 기본 동작은 **"막되 성공한 것처럼 보이게(noop) + 전송은 sink guard로 막기"**이고, interface stub은 조건부로만 쓴다. 기다리기(hold)는 렌더링 경로가 아닌 비동기 tracker에만, 1초 안에서만 쓴다.

| 경우 (판별 신호) | 첫 방문 처리 | patch 도착 후 | UX 영향 (측정) |
|---|---|---|---|
| A. 렌더링 경로의 동기 tracker (parser 삽입, high priority; 24% 사이트) | **기다리지 않는다.** noop 응답으로 즉시 "성공" 처리하거나, 소비자가 있으면 실행시키고 sink guard | 다음 로드부터 patch된 버전 | hold 3s는 FCP p90 +1.7s. noop은 오히려 빨라짐 |
| B. 비동기 tracker이고 ATS가 아닌 소비자가 없음 | noop 응답 (load 이벤트는 정상, 코드는 실행 안 됨) | 필요 없음 | block과 같음. 손실·오류 증가 없음 |
| C. 비동기 tracker이고 소비자가 있음 (`dataLayer`, `googletag`, `fbq` 등) | (1) cache에 이 interface의 검증된 surrogate가 있으면 noop + surrogate. (2) 없으면 **최대 1초 hold**하며 서버 patch를 기다리고, 못 오면 실행 + sink guard | patch(type-correct surrogate 또는 함수 단위 수정)로 교체 | hold 1s: FCP p90 +356ms |
| D. click·submit·이탈 listener | listener 안의 network sink만 guard. `hitCallback`·`eventCallback`은 즉시 호출 | 해당 함수만 patch | 링크 이동 지연이나 멈춤 방지 |
| E. tag manager나 CMP 같은 loader | CMP는 막지 않는다(목록에도 대개 없음). **CMP API를 stub으로 가리지 않는다.** GTM은 noop 또는 자식 분류 | GTM container에서 tracking tag만 제거하는 patch | stub이 OneTrust `__gpp`를 가리면 11개 사이트 오류 |
| F. 1p로 위장한 경우 (3.0%) | sink guard(요청 URL·payload 규칙)로만 처리 | 1p 번들 안의 함수 단위 patch | 번들 전체를 막지 않으므로 없음 |
| G. **load 결과 의존** (tracker 로드를 `await`하거나 `onerror`로 분기) | abort 대신 noop 응답 | 필요 없음 | health.confused.com: 화면 100% 손실 → 0% |

핵심 설계 원칙 (수정):

- **"막기"의 기본값은 abort가 아니라 noop이다.** 같은 privacy(ATS 요청 0건)에서 load 결과 의존을 깨지 않는다.
- **interface와 behaviour를 분리하되, interface stub은 조건부다.** (a) 그 provider의 요청을 실제로 막았을 때만 설치하고, (b) 진짜 provider가 정의하면 양보하고, (c) 값의 타입(배열, thenable, callback 계약)을 맞춘다. 상위 20개 interface가 need의 92%를 덮으므로(§1.8) 이 정도의 정성은 들일 만하다. 단, **배포 전에 control 사이트에서 회귀 시험**을 해야 한다. §1.7에서 수작업 stub이 정상 사이트 13/64를 깨뜨렸고, provider를 가리지 않게 고치자 0으로 줄었다.
- **sink guard를 첫 방문의 안전망으로 둔다.** 측정상 가장 많이 고치고(6/10), tracking sink 전송은 0이다. 남는 유출(script fetch, 3p 쿠키)은 patch가 온 뒤 noop으로 바꿔 없앤다.
- **patch가 늦게 와도 UX는 그대로다.** 늦어질수록 줄어드는 것은 차단 범위(privacy)이지 기능이 아니다. 기다리는 것은 비동기 tracker에 한해 1초까지다.

---

## 4. 어디를, 언제 고쳐야 하나

### 4.1 Fix point 분류 (측정된 연결 유형에서 도출)

| fix point | 측정 근거 | 언제까지 (deadline) |
|---|---|---|
| **P0. 차단 방식 / load 결과** (abort vs noop, `onload`/`onerror`, `await` 된 script 로드) | health.confused.com: abort 시 화면 100% 손실, noop 시 0%. noop이 block 오류 16개 중 5개 해소 | 요청 시점 (network 단계, LLM 없음) |
| **P1. 전역 API surface** (`dataLayer.push`, `googletag.cmd`, `fbq`, `gtag`, ...) | ATS가 아닌 소비자가 있는 사이트 72%. edge 16%가 정의 전에 읽음. 상위 20개 전역이 need의 92% | document_start. 단 provider가 막힐 때만, 진짜 provider에 양보하는 형태로 |
| **P2. network sink** (fetch, XHR, sendBeacon, img.src, WebSocket) | tracking script의 28%. 이탈 beacon 89% 사이트 | 첫 전송 전. tracker 실행 후 수백 ms 안 |
| **P3. loader 경계** (tag manager, CMP, ATS → ATS chain) | tracking 로드의 46%가 ATS·GTM이 로드. chain depth 2 이상이 78% | 자식 script 요청 시점 (DCL ~ load 구간이 43%) |
| **P4. 상호작용 listener** (click, submit, pagehide, visibilitychange) | tracking script의 52%가 listener 등록 | 첫 사용자 상호작용 전 (보통 수 초 여유) |
| **P5. 식별자 저장** (cookie, localStorage) | tracking script의 32%와 35% | tracker 실행 즉시 (격리하면 deadline이 사라짐) |
| **P6. 렌더링 경로 동기 로드** | 732개 사이트(24%)의 parser 삽입 high-priority ATS. 3초 붙잡으면 FCP p90 +1.7s | 기다리면 안 됨. noop 또는 실행+sink guard. patch는 다음 로드부터 |

### 4.2 "언제 고치나"의 타임라인

```
nav ──► document_start ───────► FCP(1.6s) ──► DCL(2.0s) ──────────► load(4.4s) ──► 상호작용/이탈
         │                       │              │                     │              │
         │ P0 noop 응답 정책        │ P6 동기 tracker│ P3 GTM·CMP가 자식을   │ 늦은 ads/      │ P4 click/submit
         │ P1 조건부 stub / P2 guard│   (막지 않음)   │   로드 (tracking 43%) │ tracking 25%   │   pagehide beacon
         │ P5 storage 격리         │                │ ← 서버 patch 대부분이 │                │
         │ (모두 cache·template,   │                │   여기 전에 도착해야 함│                │
         │  LLM 없음)               │                │                      │                │
         └─ 클라이언트가 계측 slice를 서버로 전송 ───► LLM patch (cache miss만) ──► 같은 세션의 이후 로드와 replay에 적용
            (비동기 tracker는 최대 1초 hold 가능: 2초 안에 오면 need의 85%를 첫 사용 전에 덮음)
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
| I9. 인과 확인 (있을 때) | leave-one-out으로 확인한 원인 호스트, 또는 **전략별 재방문 결과**(abort/noop/sink guard 중 무엇이 고쳤나) | 반복 방문 (`loo.mjs`, `strategies.mjs`) | 불가 (서버에서) |
| I10. load 결과 의존 (새로 추가) | ATS script 요소에 `onload`/`onerror`를 건 코드, 그 로드를 감싼 promise와 `await` 위치 | script 요소의 `onload`/`onerror` setter와 `load`/`error` listener hook, 오류 stack의 `await` frame | 가능 (hook 추가 필요) |
| I11. 목록 밖 전역 | 오류 메시지의 `X is not defined`, `X.y is not a function`에서 나온 이름과 그 사용 위치 | `Runtime.exceptionThrown` | 메시지만 가능 |

입력 구성 순서(prefix cache를 위해 변하지 않는 것부터):

1. 고정 지시 + patch DSL 명세
2. **script 단위 정보** (I1, I6, I7): 같은 script를 쓰는 모든 사이트가 공유한다. GTM은 표본의 70%가 쓴다.
3. **사이트 단위 정보** (I2, I3, I4, I5, I8)

출력은 fix point(P0~P5) 단위의 patch다.

캐시 키(§1.8): **template은 interface(전역) 단위**로 만든다(상위 20개가 need의 92%). LLM patch는 소비자가 사이트 고유 코드인 경우가 43%라서 재사용률이 낮다(38%). 따라서 LLM 출력 중 interface에 관한 부분(type-correct surrogate)은 template 라이브러리로 승격하고, 소비자 고유 부분만 사이트 cache에 둔다.

**LLM이 실제로 필요한 경우**(§1.7): noop·조건부 stub·sink guard로 안 고쳐지는 경우다. 목록 밖 전역(`FacebookSignal`)처럼 **값의 의미와 타입을 코드에서 추론해야 하는** 경우, 그리고 1p 번들 안의 함수 단위 수정이다.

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
│   ⓪ noop 응답 정책 (P0)  ① 조건부 stub (P1)  ② sink guard (P2)  ③ storage 격리  ④ 관측 hook │
│ 요청마다: ATS 분류 → patch cache 조회                                                    │
│   hit  → patch 적용                                                                      │
│   miss → 경우 A~F 정책 (§3): 보류+queue / 실행+guard / loader 자식 재귀 분류              │
│ 관측 slice(I1, I3, I4, I5 + 오류) ─────────────┐                                         │
└────────────────────────────────────────────────┼────────────────────────────────────────┘
                                                 ▼
┌──────────────── SERVER: 비동기 ──────────────────────────────────────────────────────────┐
│ 재현 방문 (계측 브라우저): I2, I6, I7, I8 보강 (필요하면 I9 LOO)                          │
│ → slice 구성 (fix point 단위) → 템플릿 매칭 → (miss) LLM patch → 재현 검증                │
│   (strategies.mjs 방식: 같은 사이트 vanilla×2 대비 손실·새 오류 없음 + tracker 전송 0건   │
│    + control 사이트 회귀 없음) → patch cache 등록 (interface 부분은 template로 승격)      │
└────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 7. 한계와 다음 단계

1. **재현 URL과 상호작용**: 보이는 깨짐은 홈페이지 기준 약 4%이고 주된 위험은 보이지 않는 JS 오류다. stage 1 issue의 재현 URL과 로그인·폼·결제 흐름을 녹화해 replay하며 다시 측정해야 실제 breakage를 잡는다.
2. **조건부 stub 구현과 회귀 시험**: "provider가 막힐 때만, 진짜 provider에 양보, type-correct" 원칙으로 stub을 다시 만들고 control 사이트에서 오류 0을 확인한다. uBO·AdGuard의 surrogate/scriptlet을 seed로 비교한다.
3. **load 결과 의존(P0, I10)의 규모**: `onload`/`onerror` hook을 `hooks.js`에 추가해 전수 데이터에서 몇 사이트가 tracker 로드를 기다리는지 센다.
4. **봇 차단 19%**: 정상적인 headed 브라우저 환경(예: Xvfb 위 headed Chromium)에서 재측정할지 정한다.
5. **loader 식별 공백(확장 66%)**: PageGraph로 기준선을 만들고, 확장에서 무엇이 빠지는지 정량화한다.
6. **감시 전역 목록의 편향**: 69개 목록 밖의 의존은 오류로만 보인다. 전역 정의 diff(vanilla 대비 block에서 사라진 window 속성)로 목록을 자동으로 넓힌다.
