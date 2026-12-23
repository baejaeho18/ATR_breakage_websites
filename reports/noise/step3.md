# 라벨 잡음 3·4단계: 표본 수동 확인과 전체 추정

Sample: 228 cases, signal x automatic verdict strata, up to 5 per stratum (seed 3). Manual verdict per case: real / noise / unclear.

## 3단계: 수동 판정

| 판정 | 사례 |
|---|---|
| real | 50 / 228 (21.9%) |
| noise | 153 / 228 (67.1%) |
| unclear | 25 / 228 (11.0%) |

### 자동 판정(1·1b·2단계)과 수동 판정

| 자동 판정 | 표본 | real | noise | unclear | real 비율 (unclear 제외) |
|---|---|---|---|---|---|
| keep | 65 | 27 | 32 | 6 | 27 / 59 (45.8%) |
| drop | 65 | 9 | 54 | 2 | 9 / 63 (14.3%) |
| conflict | 40 | 3 | 29 | 8 | 3 / 32 (9.4%) |
| unknown | 58 | 11 | 38 | 9 | 11 / 49 (22.4%) |

### 신호별 수동 판정

| 신호 | 표본 | real | noise | unclear |
|---|---|---|---|---|
| C_content | 19 | 4 | 10 | 5 |
| F_func | 20 | 3 | 15 | 2 |
| G_gate | 17 | 14 | 3 | 0 |
| L_placeholder | 14 | 2 | 10 | 2 |
| M_embeds | 20 | 2 | 14 | 4 |
| M_images | 20 | 2 | 17 | 1 |
| M_media | 20 | 3 | 13 | 4 |
| N_nav | 15 | 3 | 10 | 2 |
| P_perf | 20 | 2 | 16 | 2 |
| V_blank | 16 | 9 | 5 | 2 |
| V_fonts | 12 | 1 | 11 | 0 |
| V_layout | 20 | 1 | 19 | 0 |
| V_pixels | 15 | 4 | 10 | 1 |

### noise의 원인

| 원인 | 사례 |
|---|---|
| 광고 자체(배너·iframe·영상·위젯·자리) | 53 |
| 일시적(로딩·빈 화면, 반복 방문에서 사라짐) | 16 |
| 성능 수치 흔들림 | 12 |
| Next.js 합성 대체 폰트 오류 | 11 |
| 눈에 보이는 차이 없음 | 9 |
| 사이트 자체 장애·봇 차단 | 7 |
| body 키 착시 | 7 |
| 캐러셀·내용 회전 | 6 |
| 쿠키 배너(CMP) | 5 |
| ATS 제품 UI(마케팅 팝업·위젯) | 5 |
| vanilla 쪽 이상(봇 페이지·팝업·로딩) | 5 |
| 서버 오류(429·502·403) | 5 |
| 추적 픽셀을 이미지로 셈 | 4 |
| 페이지 실패·빈 화면 | 2 |
| handlers_present_in_block | 1 |
| same_popup_in_vanilla | 1 |
| drift | 1 |
| house_promo_ad | 1 |
| age_gate_all | 1 |
| redirect_variant | 1 |

### real의 내용

| 내용 | 사례 |
|---|---|
| 광고 차단 경고창(anti-adblock wall) | 32 |
| 페이지 실패·빈 화면 | 3 |
| 광고 자체(배너·iframe·영상·위젯·자리) | 2 |
| login_link_piano | 1 |
| chart_svg_gstatic | 1 |
| 캐러셀·내용 회전 | 1 |
| sidebar_widget_skeleton | 1 |
| support_chat_widget | 1 |
| video_embed_rutube_lost | 1 |
| image_proxy_blocked_x2 | 1 |
| content_video_stalls | 1 |
| redirect_under_block_both_times | 1 |
| redirect_loop_both_times | 1 |
| 성능 수치 흔들림 | 1 |
| layout_broken_giant_image | 1 |
| icon_font_missing | 1 |

## 4단계: 전체 추정 (층별 가중)

| 신호 | 라벨 사례 | 추정 real | 추정 real 비율 |
|---|---|---|---|
| C_content | 268 | 224 | 83.7% |
| F_func | 826 | 135 | 16.4% |
| G_gate | 229 | 221 | 96.6% |
| L_placeholder | 65 | 14 | 22.2% |
| M_embeds | 279 | 49 | 17.5% |
| M_images | 319 | 52 | 16.3% |
| M_media | 317 | 79 | 25.0% |
| N_nav | 33 | 8 | 24.2% |
| P_perf | 360 | 58 | 16.1% |
| V_blank | 160 | 119 | 74.1% |
| V_fonts | 55 | 5 | 8.4% |
| V_layout | 641 | 101 | 15.7% |
| V_pixels | 384 | 136 | 35.5% |
| 전체 | 3,936 | 1,201 | 30.5% |

- 표본 전체(가중 전) real 비율 24.6% (95% Wilson 19.2–31.0%). 층별 표본이 5건 이하라 신호별 추정의 오차는 크다.
- E_error는 표본 밖(이 비교 방식으로 판정 불가)이라 위 표에 없다.
- unclear는 첫 화면 밖 변화, 반복 방문 실패 등으로 화면 증거가 없는 사례다. 비율 계산에서 뺐다.
