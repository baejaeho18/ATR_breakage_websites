# 라벨 잡음 2단계: 원인 연결 검사 (기존 방문 기록, 오프라인)

Cases: 3,936 (eval labels, E_error 제외). Script: ats_trace/noise_step2.py (판정 정의는 docstring).

| 신호 | cases | cause_direct | cause_indirect | no_cause | margin_weak | needs_repeat | ATS 제품 자체(X1) |
|---|---|---|---|---|---|---|---|
| F_func | 826 |  |  |  |  | 826 / 826 (100.0%) | 0 / 826 (0.0%) |
| V_layout | 641 |  |  |  |  | 641 / 641 (100.0%) | 60 / 641 (9.4%) |
| V_pixels | 384 |  |  |  | 48 / 384 (12.5%) | 336 / 384 (87.5%) | 0 / 384 (0.0%) |
| P_perf | 360 |  |  |  | 90 / 360 (25.0%) | 270 / 360 (75.0%) | 0 / 360 (0.0%) |
| M_images | 319 | 102 / 319 (32.0%) | 4 / 319 (1.3%) | 33 / 319 (10.3%) |  | 180 / 319 (56.4%) | 55 / 319 (17.2%) |
| M_media | 317 | 152 / 317 (47.9%) | 101 / 317 (31.9%) | 64 / 317 (20.2%) |  |  | 138 / 317 (43.5%) |
| M_embeds | 279 |  | 102 / 279 (36.6%) | 177 / 279 (63.4%) |  |  | 32 / 279 (11.5%) |
| C_content | 268 |  |  |  |  | 268 / 268 (100.0%) | 0 / 268 (0.0%) |
| G_gate | 229 |  |  |  |  | 229 / 229 (100.0%) | 32 / 229 (14.0%) |
| V_blank | 160 |  |  |  |  | 160 / 160 (100.0%) | 0 / 160 (0.0%) |
| L_placeholder | 65 |  |  |  |  | 65 / 65 (100.0%) | 0 / 65 (0.0%) |
| V_fonts | 55 | 20 / 55 (36.4%) | 12 / 55 (21.8%) | 23 / 55 (41.8%) |  |  | 0 / 55 (0.0%) |
| N_nav | 33 | 1 / 33 (3.0%) |  | 32 / 33 (97.0%) |  |  | 0 / 33 (0.0%) |
| all | 3,936 | 275 / 3,936 (7.0%) | 219 / 3,936 (5.6%) | 329 / 3,936 (8.4%) | 138 / 3,936 (3.5%) | 2,975 / 3,936 (75.6%) | 317 / 3,936 (8.1%) |

## no_cause 예 (신호별 5개)
- M_embeds: 13tv.co.il (13tv.co.il); 13wham.com (13wham.com); 22thepoint.com (www.mynetworktv.com); 4029tv.com (www.4029tv.com); 555fap.com (girlxxx.vip)
- M_images: aiarticlespinner.co (aiarticlespinner.co); canada.com (); canoe.com (); digisport.ro (cdn.iw.ro); egotastic.com (www.egotastic.com)
- M_media: 1minx.com (no media/ad-SDK request blocked or loaded by blocked code); 555fap.com (no media/ad-SDK request blocked or loaded by blocked code); addictinggames.com (no media/ad-SDK request blocked or loaded by blocked code); ai18.pics (no media/ad-SDK request blocked or loaded by blocked code); airbrush.com (no media/ad-SDK request blocked or loaded by blocked code)
- N_nav: asianembed.cam (502); baominh.tech (page.goto: Timeout 30000ms exceeded.); cinecloud.site (site timeout 90s); classbasic.com (500); coupdepouce.com (page.goto: net::ERR_TOO_MANY_REDIRECTS at https://coupdepouc)
- P_perf: 321movies.xyz ([3224, 2388, 2432]); adnan-tech.com ([2864, 1524, 1208]); ads.tekhnodom.ru ([3532, 1308, 1528]); ads2.bid ([1144, 896, 716]); afisha.timepad.ru ([2876, 1320, 3552])
- V_fonts: blindtyping.com (Noto Sans Mono Fallback); break.com (__mabry_Fallback_88da60,__sharp_Fallback_d3fb35); clutchpoints.com (Archivo Fallback,Public Sans Fallback); crazygames.com (Artex SemiExtended Fallback); digitalocean.com (Inter Fallback)
- V_pixels: 103gbfrocks.com (diff 55.2 / noise 13.4); 1061evansville.com (diff 70.8 / noise 20.4); 1079ishot.com (diff 59.1 / noise 17.8); 4gtv.tv (diff 48.2 / noise 13.1); abeautifuldominion.com (diff 109.6 / noise 35.8)
