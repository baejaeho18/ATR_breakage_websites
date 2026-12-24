# 라벨 재집계 (신호 v2 + 같은 시각 반복 확인)

Sites with both unblocked visits fine: 6,159. v1 label: 3,936 cases (E_error excluded) on 2,127 sites.

| 신호 | v1 라벨 | v2 t0 발화 | clean | dropped (반복에서 안 남) | pending (반복 측정 없음) | clean 중 v1에 없던 것 |
|---|---|---|---|---|---|---|
| V_layout | 641 | 453 | 344 | 84 | 25 | 12 |
| V_pixels | 384 | 384 | 291 | 68 | 25 | 0 |
| G_gate | 229 | 228 | 214 | 10 | 4 | 28 |
| C_content | 268 | 268 | 213 | 44 | 11 | 0 |
| F_func | 826 | 370 | 198 | 124 | 48 | 0 |
| P_perf | 360 | 360 | 154 | 194 | 12 | 0 |
| M_embeds | 279 | 186 | 145 | 35 | 6 | 0 |
| V_blank | 160 | 160 | 131 | 26 | 3 | 0 |
| M_media | 317 | 171 | 127 | 39 | 5 | 0 |
| M_images | 319 | 65 | 33 | 10 | 22 | 14 |
| L_placeholder | 65 | 52 | 27 | 24 | 1 | 1 |
| N_nav | 33 | 33 | 8 | 17 | 8 | 0 |
| V_fonts | 55 | 2 | 2 | 0 | 0 | 0 |
| 전체 | 3,936 | 2,732 | 1,887 | 675 | 170 | 55 |

- 깨진 사이트(clean 신호 ≥1): 1,099 (17.8%) (v1: 2,127 (34.5%)).
- 광고 차단 경고창 사이트: 139 (clean 사이트의 12.6%).
- clean 중 반복 확인이 아니라 경고창 규칙으로 남은 사례: 139.
- 사이트 수 기준 깨짐 종류 (clean, 사이트당 복수 가능):
  - V_layout: 344
  - V_pixels: 291
  - G_gate: 214
  - C_content: 213
  - F_func: 198
  - P_perf: 154
  - M_embeds: 145
  - V_blank: 131
  - M_media: 127
  - M_images: 33
  - L_placeholder: 27
  - N_nav: 8
  - V_fonts: 2

## 수동 판정 228건과 비교 (3단계 표본, 규칙을 만든 표본이라 낙관적)

| 수동 \ v2 | clean | dropped | pending |
|---|---|---|---|
| real | 33 | 11 | 6 |
| noise | 23 | 108 | 22 |
| unclear | 8 | 14 | 3 |

- clean의 정밀도(real / (real+noise)): 33 (58.9%). v1 라벨 전체는 50/203 (24.6%).
- real 중 clean으로 남은 비율: 33 (66.0%).

놓친 real:
- #8 cricket365.com C_content (adblock_wall) → dropped
- #16 lihatgambar.my.id C_content (adblock_wall_t0) → pending
- #21 kanaloco.jp F_func (login_link_piano) → dropped
- #29 popads.net F_func (site_is_ad_network_link) → dropped
- #41 pianetafanta.it G_gate (adblock_wall_intermittent) → dropped
- #42 hyogo.ie-t.net G_gate (adblock_wall_intermittent) → dropped
- #47 fox42kptm.com G_gate (adblock_wall) → dropped
- #51 mad4wheels.com G_gate (adblock_wall_t0) → pending
- #53 vibe.com G_gate (adblock_wall) → pending
- #54 lihatgambar.my.id G_gate (adblock_wall) → pending
- #87 vokrug.tv M_embeds (video_embed_rutube_lost) → pending
- #103 puna.nl M_images (image_proxy_blocked_x2) → dropped
- #115 abc7.com M_media (content_video_stalls) → dropped
- #117 wfgxtv.com M_media (adblock_wall) → dropped
- #170 hyogo.ie-t.net V_blank (adblock_wall_intermittent) → dropped
- #176 lihatgambar.my.id V_blank (adblock_wall) → pending
- #177 kanobu.ru V_blank (layout_broken_giant_image) → dropped

남은 noise:
- #0 subway.com C_content (transient_t0_block_blank)
- #32 kunptv.com F_func (ats_product_widget_deeperdive)
- #57 costco.co.jp L_placeholder (no_visible_diff)
- #63 hypebeast.kr L_placeholder (transient_t0_block_black)
- #67 4gtv.tv L_placeholder (carousel_rotation)
- #84 m.kinomax.ru M_embeds (vanilla_bot_page)
- #97 zkillboard.com M_images (no_visible_diff)
- #120 javtele.net M_media (age_gate_all)
- #121 ukussa.net M_media (ad_video_player)
- #146 globoplay.globo.com P_perf (perf_not_reproduced)
- #148 southpark.cc.com P_perf (perf_not_reproduced)
- #156 play.spotify.com P_perf (perf_not_reproduced)
- #158 misterdonghua.in P_perf (perf_block_faster)
- #159 check-plagiarism.com P_perf (perf_detail_inconsistent)
- #165 osubeavers.com V_blank (site_flaky_vanilla_broken)
- #171 lewdsenpai.com V_blank (parked_domain_ad_page)
- #196 xxlmag.com V_layout (ad_removal_shift)
- #203 ydr.com V_layout (ad_removal_shift)
- #204 manisteenews.com V_layout (vanilla_paywall_popup)
- #207 hvg.hu V_layout (cmp_banner)
- #220 journaldequebec.com V_pixels (ad_removal_shift)
- #221 statesman.com V_pixels (vanilla_paywall_popup)
- #222 zonerai.com V_pixels (transient_spinner)
