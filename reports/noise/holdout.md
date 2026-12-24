# 신호 v2 재집계의 hold-out 검증

규칙을 만들 때 쓴 3단계 표본(228건)에 없는 사이트에서 90건(clean 60, dropped 30; 사이트당 1건, F_func·N_nav 제외)을 뽑아 화면 4장(t0 vanilla, t0 block, t1 vanilla, t1 block)으로 판정했다. 판정자는 한 명이고 v2 판정을 가린 순서로 보았다.

| v2 판정 | real | noise | unclear | real / (real+noise) |
|---|---|---|---|---|
| clean | 27 | 32 | 1 | 27/59 (45.8%, 95% CI 33.7–58.3) |
| dropped | 4 | 24 | 2 | 4/28 (14.3%, 95% CI 5.7–31.5) |

## clean을 세 층으로 나누면

| 층 | 전체 clean 건수 | 사이트 | 표본 real | 표본 noise | 정밀도 |
|---|---|---|---|---|---|
| A. 차단 경고창이 뜬 사이트의 신호 | 562 (33.1%) | 232 | 16 | 1 | 16/17 (94.1%, 95% CI 73.0–99.0) |
| B. 경고창 없음, 화면 신호 (V_layout·V_pixels·C_content·V_blank) | 653 (38.5%) | 448 | 11 | 16 | 11/27 (40.7%, 95% CI 24.5–59.3) |
| C. 경고창 없음, 요소 신호만 (M_media·M_embeds·M_images·V_fonts) | 482 (28.4%) | 435 | 0 | 15 | 0/15 (0.0%, 95% CI -0.0–20.4) |

- 층별 정밀도를 전체 clean 1,697건에 적용한 추정: 실제 깨짐 약 795건 (46.8%).
- 층 구분은 이 표본을 보고 정했으므로 층별 수치는 다시 낙관적이다. 표의 첫 행(clean 전체)만 사전에 정한 규칙의 hold-out 값이다.

## clean인데 noise였던 이유

| 이유 | 건수 |
|---|---|
| no_visible_diff | 9 |
| ad_removal_shift | 6 |
| ad_banner | 3 |
| age_gate_all | 2 |
| parked_domain | 2 |
| carousel_rotation | 2 |
| ad_widget_discover_more | 2 |
| blurred_all | 1 |
| content_variation | 1 |
| ad_video_popup | 1 |
| ad_popup | 1 |
| ats_marketing_popup | 1 |
| blank_all | 1 |

## dropped인데 real이었던 것

- marketmovers.it C_content (adblock_wall)
- nebraska.tv M_media (adblock_wall_t1)
- stablediffusionxl.com V_blank (adblock_wall)
- leeapk.com V_layout (adblock_wall_t0)

## clean real의 종류

| 종류 | 건수 |
|---|---|
| adblock_wall | 19 |
| hero_image_lost | 2 |
| main_content_block_missing | 1 |
| app_fails_to_load | 1 |
| adblock_notice_banner | 1 |
| map_embed_lost | 1 |
| consent_paywall_only_under_block | 1 |
| adblock_wall_t1 | 1 |
