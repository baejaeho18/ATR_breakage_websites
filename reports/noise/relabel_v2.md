# 라벨 재집계 (신호 v2 + 같은 시각 반복 확인)

Sites with both unblocked visits fine: 6,159. v1 label: 3,936 cases (E_error excluded) on 2,127 sites.

| 신호 | v1 라벨 | v2 t0 발화 | clean | dropped (반복에서 안 남) | pending (반복 측정 없음) | weak (단독으로는 깨짐 아님) | clean 중 v1에 없던 것 |
|---|---|---|---|---|---|---|---|
| V_layout | 641 | 424 | 334 | 72 | 18 | 0 | 12 |
| V_pixels | 384 | 347 | 283 | 50 | 14 | 0 | 0 |
| G_gate | 229 | 232 | 232 | 0 | 0 | 0 | 28 |
| F_func | 826 | 370 | 206 | 123 | 41 | 0 | 0 |
| C_content | 268 | 238 | 190 | 40 | 8 | 0 | 0 |
| M_embeds | 279 | 186 | 145 | 35 | 6 | 0 | 0 |
| V_blank | 160 | 160 | 136 | 22 | 2 | 0 | 0 |
| M_media | 317 | 171 | 128 | 38 | 5 | 0 | 0 |
| M_images | 319 | 65 | 33 | 10 | 22 | 0 | 14 |
| N_nav | 33 | 33 | 8 | 17 | 8 | 0 | 0 |
| V_fonts | 55 | 2 | 2 | 0 | 0 | 0 | 0 |
| P_perf | 360 | 360 | 0 | 0 | 0 | 360 | 0 |
| L_placeholder | 65 | 52 | 0 | 0 | 0 | 52 | 0 |
| 전체 | 3,936 | 2,640 | 1,697 | 407 | 124 | 412 | 54 |

- 깨진 사이트(clean 신호 ≥1): 965 (15.7%) (v1: 2,127 (34.5%)).
- 광고 차단 경고창 사이트: 157 (clean 사이트의 16.3%).
- clean 중 반복 확인 없이 가림·경고창 규칙으로 남은 사례: 562.
- 사이트 수 기준 깨짐 종류 (clean, 사이트당 복수 가능):
  - V_layout: 334
  - V_pixels: 283
  - G_gate: 232
  - F_func: 206
  - C_content: 190
  - M_embeds: 145
  - V_blank: 136
  - M_media: 128
  - M_images: 33
  - N_nav: 8
  - V_fonts: 2

## 수동 판정 228건과 비교 (3단계 표본, 규칙을 만든 표본이라 낙관적)

| 수동 \ v2 | clean | dropped | pending | weak |
|---|---|---|---|---|
| real | 36 | 8 | 2 | 4 |
| noise | 16 | 99 | 12 | 26 |
| unclear | 7 | 11 | 3 | 4 |

- clean의 정밀도(real / (real+noise)): 36 (69.2%). v1 라벨 전체는 50/203 (24.6%).
- real 중 clean으로 남은 비율: 36 (72.0%).

놓친 real:
- #16 lihatgambar.my.id C_content (adblock_wall_t0) → dropped
- #21 kanaloco.jp F_func (login_link_piano) → dropped
- #29 popads.net F_func (site_is_ad_network_link) → dropped
- #47 fox42kptm.com G_gate (adblock_wall) → dropped
- #64 kinopoisk.ru L_placeholder (stuck_skeleton_carousel) → weak
- #66 dtf.ru L_placeholder (sidebar_widget_skeleton) → weak
- #87 vokrug.tv M_embeds (video_embed_rutube_lost) → pending
- #103 puna.nl M_images (image_proxy_blocked_x2) → dropped
- #115 abc7.com M_media (content_video_stalls) → dropped
- #117 wfgxtv.com M_media (adblock_wall) → dropped
- #155 lemino.docomo.ne.jp P_perf (page_never_paints_both_times) → weak
- #157 myonlineradio.hu P_perf (perf_lcp_plus2s_both_times) → weak
- #176 lihatgambar.my.id V_blank (adblock_wall) → pending
- #177 kanobu.ru V_blank (layout_broken_giant_image) → dropped

남은 noise:
- #0 subway.com C_content (transient_t0_block_blank)
- #32 kunptv.com F_func (ats_product_widget_deeperdive)
- #35 watchdocumentaries.com F_func (ad_close_button)
- #43 livenewsnow.com G_gate (same_popup_in_vanilla)
- #84 m.kinomax.ru M_embeds (vanilla_bot_page)
- #97 zkillboard.com M_images (no_visible_diff)
- #120 javtele.net M_media (age_gate_all)
- #121 ukussa.net M_media (ad_video_player)
- #165 osubeavers.com V_blank (site_flaky_vanilla_broken)
- #171 lewdsenpai.com V_blank (parked_domain_ad_page)
- #196 xxlmag.com V_layout (ad_removal_shift)
- #204 manisteenews.com V_layout (vanilla_paywall_popup)
- #220 journaldequebec.com V_pixels (ad_removal_shift)
- #221 statesman.com V_pixels (vanilla_paywall_popup)
- #222 zonerai.com V_pixels (transient_spinner)
- #226 classic-retro-games.com V_pixels (ad_banner)
