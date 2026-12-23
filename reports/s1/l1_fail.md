# L1 (존재·API·콜백 의존) 템플릿 stub 실패 분석

Input: 503 L1 cases (reports/s1/dep_levels_cases.json); stub restores 70 / 503 (13.9%), fails 433. Script: ats_trace/l1_fail.py; rows in l1_fail_rows.json.

L1 근거가 약함(에러 없이 전역 읽기·핸들러만 있음): 337 / 503 (67.0%); stub 실패 중 307 / 433 (70.9%).

| stub 실패 원인 | cases | 뜻 |
|---|---|---|
| 1 어떤 모드로도 복구 안 됨 | 107 / 433 (24.7%) | 템플릿 문제가 아님: 라벨 잡음이거나 더 깊은 의존 |
| 4 의존 대상이 전역이 아니라 스크립트 URL (onload 사슬) | 99 / 433 (22.9%) | stub은 빈 200을 줘 onload는 불리지만 실제 코드의 부수 효과(로더가 하위 코드를 넣음, 플레이어 초기화)가 없다. 템플릿으로 못 푼다. 예: googletagmanager.com 25, s.go-mpulse.net 20, castlereach.com 15, jwpcdn googima 12, gpt.js 11 |
| 5 stub이 새 에러를 만듦 (템플릿 모양이 틀림) | 21 / 433 (4.8%) | `U9.all(...).then is not a function`(Promise 자리에 프록시, animeanime.jp·mdpr.jp), `function is not iterable`(OneTrust 프록시를 순회, duolingo.com), 짝 전역 누락(`OnetrustActiveGroups` nbcolympics.com, `_rakuten_automate.run` gadgetbond.com) |
| 2 stub 뒤에도 에러가 culprit을 가리킴 | 1 / 433 (0.2%) | |
| 3 culprit 기록 없음 | 56 / 433 (12.9%) | 근거 부족 |
| 6 에러 없음, 실제 코드(shadow/late)는 복구 | 149 / 433 (34.4%) | 전부 P4, 근거가 전역 읽기뿐(147), 약한 근거 118. googletag 46, __tcfapi 27, OneTrust 26, ga 26. 사이트 코드가 프록시 값으로는 다른 분기로 간 것으로 보이나 사례 확인 전 |

- ATS 로더가 비-ATS 스크립트를 실어 나르는지(vanilla에서 차단 호스트가 initiator인 비-ATS 스크립트): 원인 6에서 22 / 149 (15%)뿐이라 주원인이 아니다.

## 설계에 주는 뜻
- L1은 둘로 나뉜다. L1a 호출 표면만 필요(템플릿으로 가능, 원인 5는 Promise·iterable·짝 전역을 넣으면 고칠 수 있음), L1b 실제 코드의 부수 효과가 필요(원인 4, 아마 6 대부분): 무력화 실행이 기본이어야 한다.
- L1 판정 근거의 70%가 "전역을 읽었다"뿐이다. 실시간 도구가 의존 수준을 정하려면, 깨진 요소의 핸들러가 실행될 때 어떤 ATS 속성을 실제로 썼는지 추적하는 신호가 필요하다.
