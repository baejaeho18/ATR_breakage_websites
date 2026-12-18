# 소규모 실현성 파일럿 (2026-12-18)

중간보고에서 제시한 두 방법이 실제로 되는지 100개 단위로 확인했다.

- **A. 임시 가림(facade) → hold → swap → replay.** 차단 직후 겉보기를 유지하고, 사용자 클릭을 잡아 두었다가, 패치된 진짜 요소로 갈아끼운 뒤 클릭을 다시 실행한다.
- **B. LLM patch → 검증 → re-patch.** API 키가 없어서 이 세션(Claude)이 LLM 역할을 직접 했다. 입력(`input`)만 보고 패치를 썼고, vanilla 정답(`_eval`)은 보지 않았다.

모든 표는 절대 개수와 비율을 함께 적는다.

---

## A. 임시 가림 파일럿

### 설정

| 항목 | 값 |
|---|---|
| 대상 | 메인 크롤 F_func case 중 body/html이 아닌 key가 있는 262개 사이트에서 100개를 골랐다. 요소 case는 161개다. |
| 방문 | 사이트당 3번: vanilla(cdp) + DOM 기록, block + DOM 기록, swap |
| DOM 기록 | `lib/domlog.js`. key마다 처음 들어온 시각, HTML parser가 넣었는지 script가 넣었는지, 보인 시각, 사라진 시각, 마지막 snapshot(outerHTML·위치·부모)을 남긴다. MutationObserver와 400 ms poll을 쓴다. |
| swap 순서 | load +1 s에 가림 결정 → 가림 삽입 + hold 켜기 → +1 s 사용자 클릭(page.mouse) → 차단했던 script를 재실행(외부 전송은 가짜 응답으로 처리, "패치" 대용) → 3 s 대기 → 진짜 요소로 swap → 잡아 둔 클릭 replay |
| 소요 | 2 worker, 사이트당 41 s(방문 3번). 전체 약 35분. |
| 완료 | 세 방문이 모두 로드된 사이트 95 / 100 (95.0%). 요소 case 151개 |

### 결과

**1. 가림을 결정하는 시점(load +1 s)에 깨진 요소는 어디에 있나**

| 상태 | case |
|---|---|
| DOM에 한 번도 없음 | 91 / 151 (60.3%) |
| 있음(보임) | 53 / 151 (35.1%) |
| DOM에 있으나 보인 적 없음 | 4 / 151 (2.6%) |
| 보였다가 사라짐 | 2 / 151 (1.3%) |
| 기타 | 1 / 151 (0.7%) |

DOM에 한 번도 없던 91개 case가 vanilla에서는 어떻게 생기는지 보면 다음과 같다.

| 생성 방식 | case |
|---|---|
| script가 나중에 넣음 | 61 / 91 (67.0%) |
| HTML parser가 넣음 | 3 / 91 (3.3%) |
| 이번 vanilla 방문에서도 안 보임 | 27 / 91 (29.7%) |

vanilla에서 요소가 처음 DOM에 들어오는 시각은 중앙값 5,072 ms이고, 사분위는 881 / 11,119 ms다.

→ **같은 방문의 snapshot으로 가릴 수 있는 case는 2 / 151 (1.3%)뿐이다.** 깨지는 요소 대부분은 vanilla에서도 load 후 몇 초 뒤에 script가 만든다. 그래서 +1 s 시점에는 원본 자체가 아직 없다. 가림의 원천은 같은 방문이 아니라 **사이트 규칙 캐시나 우리 오프라인 vanilla 크롤**(중간보고의 원천 ⑤⑥)이어야 한다. 원천 ①(같은 방문의 마지막 정상 snapshot)은 거의 쓸 수 없다.

**2. Hold: 패치 전에 한 클릭이 hold 층에 잡히나**

| 항목 | 값 |
|---|---|
| +2 s에 클릭할 대상(가림 또는 진짜 요소)이 있음 | 55 / 151 (36.4%) |
| 그중 hold가 클릭을 잡음 | 31 / 55 (56.4%) |
| 다른 요소(CMP·광고 overlay)가 대상을 가림 | 12 / 55 (21.8%) |
| hold를 했는데도 페이지가 이동해 버림 | 0개 사이트 |

→ hold 층은 대상 요소에 붙이면 안 되고 document 최상단 capture 단계에서 잡아야 한다.

**3. Swap과 replay**

| 시점 상태 | case | 패치 후 진짜 요소 | replay 성공 |
|---|---|---|---|
| DOM에 없음 | 91 | 7 / 91 (7.7%) | 0 / 0 |
| 있음(보임) | 53 | 52 / 53 (98.1%) | 17 / 31 (54.8%) |
| 기타 | 7 | 0 / 7 | 0 / 0 |
| 전체 | 151 | 59 / 151 (39.1%) | 17 / 31 (54.8%) |

replay에 실패한 14개 case를 나누면 다음과 같다.

| 원인 | case | 해석 |
|---|---|---|
| probe 3 s timeout | 10 / 31 (32.3%) | 차단했던 script를 한꺼번에 재실행해서 main thread가 바쁘다. 측정 한계다. |
| 진짜 요소에 handler 없음 | 4 / 31 (12.9%) | |

→ **load 이후에 script를 재실행하는 방식으로는 load 과정에서 만들어지는 요소를 되살리지 못한다(7.7%).** 초기화 순서가 이미 지나갔기 때문이다. 그래서 패치는 "load 후 늦게 주입"이 아니라 **document start 주입**이어야 한다. 즉 숨긴 중립화 페이지에서 검증한 뒤 다음 탐색에 적용하거나, 현재 탭을 조용히 다시 로드해야 한다.

**4. End-to-end: +1 s에 멀쩡해 보이고, swap 후 동작까지 함**

| 메인 크롤에서의 실패 유형 | case | +1 s에 멀쩡해 보임 | 패치 후 진짜 요소 | end-to-end |
|---|---|---|---|---|
| element_missing | 117 | 21 (17.9%) | 26 (22.2%) | 11 (9.4%) |
| handler_no_effect | 21 | 21 (100%) | 20 (95.2%) | 16 (76.2%) |
| no_handler | 13 | 13 (100%) | 13 (100%) | 11 (84.6%) |
| 전체 | 151 | 55 (36.4%) | 59 (39.1%) | 38 (25.2%) |

**정리**
- **handler 계열 breakage**(요소는 있고 동작만 안 함): 요소가 그대로 있으니 겉보기는 자동으로 멀쩡하다. hold → 패치 → replay로 76~85%가 end-to-end 성공했다. 중간보고의 "겉보기 유지 + 사용 시점에 시간 벌기"가 그대로 성립한다.
- **element_missing**(80%를 차지): 같은 방문 안에서는 가림의 원천도 없고, 늦은 패치로도 거의 복구되지 않는다(9.4%). 오프라인 가림 template, document-start 패치, 조용한 재로드가 필요하다.

---

## B. LLM 패치 파일럿 (이 세션이 직접 작성)

### 설정

| 항목 | 값 |
|---|---|
| 대상 | 기존 전술(stub·late·shadow)이 모두 실패한 F_func/G_gate case 25개 |
| 패턴 분포 | P10 6 · P5 6 · P4 5 · P6 3 · P7 3 · P19 2 |
| LLM 입력 | `llm_inputs.jsonl`의 `input`만 사용 |
| 패치 형식 | `{id, inject: start\|load, code, expect}` |
| 검증 방문 | 사이트마다 3번: ① vanilla(패치 없음, expect만 측정) ② 중립화(shadow, 패치 없음) ③ 중립화 + 패치 |
| 유효 case | ①에서 동작하고 ②에서 실패한 case |
| 성공 기준(expect) | 아래 별도 표 |
| re-patch | 실패하면 신호를 보고 최대 2번 더 시도한다 |

LLM 입력(`input`)에 들어간 항목:
- symptoms: 중립화 페이지에서 본 diff, block 규칙 신호
- 차단된 script 목록, suspect
- 소비자 코드 발췌(`⟦HERE⟧` 위치 표시)
- 죽은 요소와 그 owner script, 죽은 링크 href
- 새 오류

성공 기준(expect):

| expect | 판정 |
|---|---|
| `click_works` | handler가 실행되고, 예외가 없고, DOM 변화가 2보다 큼 |
| `link_navigates` | 클릭 후 5 s 안에 URL 변경이 commit됨 |
| `js` | GATE: 벽·스크롤 잠금 없음. CLEAN: 보이는 빈 광고 슬롯 0개 + GATE |

### 측정 버그 수정

링크 이동 판정이 새 페이지의 **load 완료까지** 기다리고 있었다. 중립화 페이지는 load가 느려서 이동이 실제로 일어났는데도 실패로 잡혔다. 디버그해 보니 클릭 후 URL은 이미 목표 href였다. 판정을 `waitUntil: 'commit'`으로 바꾸고 링크 case 6개를 세 방문 모두 다시 돌렸다.

**그 결과 P10 dead-link 6개 중 6개(100%)가 중립화 페이지에서도 정상 이동했다.** (retrohahn은 링크는 되지만 채팅 버튼이 없어서 유효로 남았다.) 메인 eval의 링크 판정도 같은 방식이면 shadow의 링크 실패가 데이터셋 전체에서 과대 집계됐을 수 있다. 재확인이 필요하다.

### 유효성

| 항목 | case |
|---|---|
| 선택 | 25 |
| 유효(vanilla에서 동작 또는 cosmetic 대상, 중립화에서 실패) | 12 / 25 (48.0%) |
| 무효: 중립화에서도 이미 동작(P10 링크 5, rbbtoday, pocketnow/hotcars는 이미 깨끗함) | 8 / 25 (32.0%) |
| 무효: vanilla에서도 재현 안 됨(foxnebraska, inquirer, journaldesfemmes, katu, meteoblue) | 5 / 25 (20.0%) |

→ **"모든 전술 실패" case의 절반 이상이 재측정하면 실제 breakage가 아니다.** 측정 artifact이거나 라벨이 불안정하다.

### 결과 (유효 12개)

| 단계 | 고침 |
|---|---|
| 첫 패치 | 7 / 12 (58.3%) |
| re-patch 후(최대 2회 추가) | 8 / 12 (66.7%) |
| 누출 때문에 기각(기능은 살아남) | 1 / 12 (8.3%) |
| 라벨 오류로 판명 | 1 / 12 (8.3%) |
| 2번 re-patch 후에도 실패 → T3/T4로 넘김 | 2 / 12 (16.7%) |

| 패치 종류 | 유효 | 고침 |
|---|---|---|
| 빈 광고 자리 접기 + 벽 제거(cosmetic+ungate) | 3 | 3 (100%) |
| 오류 숨기기 + cosmetic(ad-shield 벽) | 1 | 1 (100%) |
| cosmetic + 링크 guard | 1 | 1 (100%) |
| 범용 stub(정의 안 된 전역) | 1 | 1 (100%) |
| 벽 제거 DOM 수정(P19) | 2 | 1 → re-patch 후 2 (100%) |
| 의존 스크립트 직접 로드(load_dependency) | 1 | 0 (누출로 기각) |
| 큐 실행 stub | 1 | 0 (라벨 오류) |
| 링크 guard | 1 | 0 |
| 동의 + 큐 stub | 1 | 0 |

### ATS 차단 유지 여부

판정 방법은 다음과 같다. ②와 ③의 요청을 비교해서, 패치 후 새로 나타났고 필터 목록에 없는 제3자 host를 센다. 그리고 ATS 처리 횟수(run = 중립화 실행, fake = 외부 전송을 가짜로 응답)를 비교한다.

| 항목 | case |
|---|---|
| 패치 후 목록에 없는 새 제3자 host가 생김 | 4 / 25 (16.0%) |
| 그중 실제 추적 누출 | 1(13wham), 아마 2(katu) |

- **13wham.com.** deeperdive 위젯 script를 직접 로드했더니, 그 script가 Taboola/prebid 묶음을 끌고 왔다.
  - ATS 처리: run 46 → 100, fake 108 → 239
  - 목록에 없는 새 host 13개: pubmatic, smartadserver, quantserve, tynt, mobilefuse, yahoo pbs 등
  - 기능은 살아났지만 차단 목표를 위반했으므로 **기각**했다. 검증 단계에 **egress diff 검사가 반드시 있어야 한다**는 근거다.
- **katu.com.** 새 host는 deeperdive.ai 하나다.
- **target.com.au, eitb.eus.** 사이트 자체 콘텐츠다(newsletter 이미지, walls.io/firebase). 방문마다 달라지는 변동이다.

### 새 breakage 여부

| 항목 | case |
|---|---|
| 패치 코드가 예외를 냄 | 0 / 25 (0.0%) |
| 패치 후 새 JS 예외 | 5 / 25 (20.0%) |
| cosmetic 패치의 본문 텍스트 변화 | 0.0~0.7% |

새 JS 예외 5건의 내역:
- 13wham: 끌려온 prebid 오류
- retrohahn: serviceWorker SecurityError(환경 문제)
- 나머지 3건: 무효 case

cosmetic 패치의 본문 텍스트 변화는 wdsu 5,733→5,727, titantv 197,197→196,741 정도다. 콘텐츠를 지우지 않았다.

**주의:** cosmetic 성공은 패치가 쓰는 휴리스틱(id/class의 광고 패턴 + 미디어·텍스트 없음)과 같은 기준으로 판정했다. 그래서 순환 판정이다. vanilla 광고 차단 스크린샷과 비교하는 시각 검증이 필요하다.

### re-patch에 쓴 입력 신호

| case | 1차 실패 신호 | 추가로 쓴 정보 | 결과 |
|---|---|---|---|
| dumpert.nl | GATE `locked: true`(벽은 없고 스크롤 잠금만 남음) | 없음 | CSS `!important` unlock + 1 s 반복 → **성공** |
| eitb.eus | handler는 실행되지만 DOM 변화 2(vanilla 8) | 입력 코드 발췌(`_gaq.push(fn)`)로 메커니즘을 직접 검사 | 중립화만 해도 `_gaq.push(fn)`가 실행된다. 측정 대상 key `body\|home` 자체가 linkid.js(추적기)의 handler였다 → **라벨 오류** |
| 13wham.com | 요소 생김, 그러나 egress diff에 새 host 13개 | 네트워크 diff | **기각**, T4(1회 허용 질문) 대상 |
| retrohahn.com | 요소 없음, 패치 오류 없음 | 오프라인 vanilla와의 요청 diff: Shopify agent-iframe·judge.me 체인이 빠짐 | geoplugin 전역 stub → 실패(2회) → T4 |
| livenewsnow.com | 요소 없음 | 요청 diff: 빠진 것은 vlitag·IMA·prebid **광고 영상** | 대상이 광고 UI → cosmetic으로 재분류. 덮개(cover)가 남아 실패 → T5(알림) |

→ re-patch에서 가장 쓸모 있던 신호는 세 가지다.
1. expect 결과의 세부(locked/cover/handler 수/DOM 변화)
2. **egress diff**
3. **오프라인 vanilla 요청 diff**(요소를 만든 체인이 무엇인지)

1차 입력에 없어서 아쉬웠던 정보는 세 가지다.
1. 대상 요소의 owner가 광고·추적 UI인지 여부. eitb와 livenewsnow를 처음부터 다르게 처리했을 것이다.
2. vanilla에서 그 요소를 만든 script 체인. domlog로 얻을 수 있다.
3. 스크린샷.

### 시간

| 항목 | 값 |
|---|---|
| 검증 방문 1회(중립화 + 패치, settle 4 s) | 중앙값 18.5 s (10.8~55.4 s) |
| 1차 패치 작성(11개) | 입력 보기 정리 11:22 → 패치 파일 11:24 (사전 열람 시간 별도) |
| 2차 작성(14개) | 약 10분 |
| 3차 re-patch(4개) | 약 10분 |
| 사이트당 검증 비용 | 기준선 2번 + 패치 방문 1번 = 약 60 s |

LLM API 지연과는 비교할 수 없다. 실시간 경로에서 병목은 작성보다 **검증 방문**이다. 그래서 현재 방문에서는 T1~T3(가림·hold)으로 시간을 벌고, 검증된 패치는 그다음 탐색이나 조용한 재로드에 적용하는 구조가 맞다.

---

## 파이프라인에 주는 함의

1. **가림의 원천.** 같은 방문의 snapshot은 1.3%만 쓸 수 있다. 오프라인 vanilla 크롤이나 사이트 캐시에서 가림 template을 미리 준비해야 한다.
2. **handler 계열.** hold + replay가 76~85% 성공한다. 지금 설계를 그대로 쓰면 된다.
3. **element_missing.** load 후 늦은 패치로는 9.4%만 복구된다. document-start 패치와 숨긴 페이지 검증, 그다음 조용한 재로드 또는 다음 방문 적용이 필요하다.
4. **검증기.** expect만으로는 부족하다. **egress diff**(누출)와 본문 변화 검사가 필수다. 실제로 1건을 기각했다.
5. **LLM 입력에 추가할 것.**
   - 대상 owner의 성격(광고·추적 UI인지)
   - vanilla 생성 체인(domlog)
   - vanilla 요청 diff
   - expect 세부 결과(re-patch용)
6. **라벨 품질.**
   - P10 dead-link은 판정 버그 가능성이 있다.
   - F_func 대상에 추적기 handler(body/linkid/recaptcha)와 광고 UI가 섞여 있다.
   - 전체 재측정과 정제가 필요하다.

## 파일

| 파일 | 내용 |
|---|---|
| `facade_pilot.md` | A 결과 표(`ats_trace/analyze_facade_pilot.py`) |
| `llm_pilot2.md`, `llm_pilot2_rows.jsonl` | B 결과(`ats_trace/score_llm_pilot2.py`). re-patch(3차) 결과는 이 README에 반영 |
| `llm_sel.json` | 25개 case의 입력 |
| `llm_patches*.json` | 1·2·3차 패치 |
| `llm_decisions.json` | case별 판단과 근거 |
| `base_patches.json` | 기준선 expect |
