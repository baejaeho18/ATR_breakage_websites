
# loader 유실은 실제로 몇 건인가

## 옛 X2 1,260건을 다시 나눔

패턴으로 원인 가설을 나누고(P6 = loader 하위 트리 소실, P17 = 정적 자원 누락, P20 = 문서 차단), 확정 라벨의 최종 상태를 붙였다.

| 옛 X2의 패턴 | 건수 | 확정 real | noise (수동) | v2 규칙이 제외 | v2 신호 미발화 | 보류 |
|---|---|---|---|---|---|---|
| P6 loader 하위 트리 소실 | 361 | 81 (22.4%) | 83 (23.0%) | 80 (22.2%) | 70 (19.4%) | 47 (13.0%) |
| P17 정적 자원 누락 (이미지·임베드·미디어·폰트) | 866 | 23 (2.7%) | 215 (24.8%) | 75 (8.7%) | 538 (62.1%) | 15 (1.7%) |
| P20 문서·이동 차단 | 33 | 0 (0.0%) | 0 (0.0%) | 17 (51.5%) | 0 (0.0%) | 16 (48.5%) |
| 합계 | 1,260 | 104 (8.3%) | 298 (23.7%) | 172 (13.7%) | 608 (48.3%) | 78 (6.2%) |

확정 real 104건을 사이트의 깨짐 종류와 2단계 원인 연결로 다시 보면:

| 구분 | 건수 | 사이트 |
|---|---|---|
| 경고창·벽 사이트의 부수 신호 (원인은 벽) | 89 (85.6%) | 87 |
| 진짜 loader 유실 (정상 자식이 안 실림) | 14 (13.5%) | 14 |
| 원인 미확인 | 1 (1.0%) | 1 |

- noise로 판정된 옛 X2 298건의 이유: ad 106, nodiff 98, gate_all 31, cmp_removed 19, mkt_popup 9, parked 9, cmp_all 7, shift 7.

## 경고창이 아닌 깨짐 40개 사이트의 원인 자원

| 사이트 | 깨짐 | 확정 case의 필요 | 지목된 서비스 | shadow 복구 | stub 복구 |
|---|---|---|---|---|---|
| abeautifuldominion.com | page_blank | T1, T3, T4 | googletagmanager.com | O | O |
| ads.tekhnodom.ru | app_fails | T1 | – | O | X |
| ads2.bid | css_lost | T1 | – | O | X |
| bookoffonline.co.jp | content_block_missing | T1, T4 | googletagmanager.com | X | X |
| clickorlando.com | video_unavailable | T2 | ex.co, googleapis.com | O | X |
| ds.163.com | page_blank | T1, T8 | – | O | O |
| eldo.lu | page_blank | T1, T4 | googletagmanager.com | O | X |
| enoteca.co.jp | app_fails | T1, T4 | googletagmanager.com | O | X |
| foxla.com | map_embed_lost | T1 | – | X | X |
| gamemod.blog.fc2.com | page_blank | T1, T4 | googletagmanager.com | O | X |
| gingerfulhair.com | page_blank | T1, T4 | googletagmanager.com | X | X |
| gmapgis.com | page_blank | T1 | – | O | O |
| golfroyale.io | app_fails | T1 | – | X | X |
| health.confused.com | page_blank | T1, T4 | googletagmanager.com | O | O |
| helpsupport.blog.fc2.com | page_blank | T1, T4 | googletagmanager.com | O | X |
| hotelfountaingate.com.au | info_banner_lost | T1 | – | O | X |
| indigenousoap.com | image_lost | T1 | – | O | O |
| kedronparkhotel.com.au | info_banner_lost | T1, T4 | googletagmanager.com | O | X |
| kinsfarmmarket.com | page_blank | T1, T3, T4 | googletagmanager.com | O | O |
| kledgeb.blogspot.com | page_blank | T1, T4 | googletagmanager.com | O | X |
| kmlviewer.nsspot.net | map_embed_lost | T1 | – | O | O |
| m.renrenche.com | page_blank | T1 | – | O | X |
| my.goabode.com | app_fails | T1, T3 | – | O | X |
| nap-camp.com | images_lost | T1 | – | O | X |
| onetz.de | page_blank | T1 | – | X | X |
| pixel.facebook.com | image_lost | T1 | – | X | X |
| prizehometickets.com.au | images_lost | T1 | – | O | X |
| rbbtoday.com | content_block_missing | T1, T4 | googletagmanager.com | X | X |
| retroradio.hu | content_block_missing | T4 | googletagmanager.com | O | X |
| roaringapps.com | page_blank | T1 | – | O | O |
| rootzaffiliates.com | css_lost | T1 | – | X | X |
| school.yangcongxueyuan.com | page_blank | T1 | – | O | X |
| sharpen-free-design-generator.netlify.app | app_fails | T1 | – | O | X |
| sunnybankhotel.com.au | info_banner_lost | T1 | – | O | X |
| taboolanews.com | images_lost | T1 | – | X | X |
| taughtie.campusfrance.org | app_data_fail | T1, T4 | aticdn.net | O | X |
| tauron.pl | info_banner_lost | T1 | – | X | X |
| thesandshotel.com.au | info_banner_lost | T1 | – | O | X |
| tii.la | css_lost | T1 | – | X | X |
| uclabruins.com | images_lost | T1 | – | O | O |

| 요약 | 사이트 |
|---|---|
| 필요에 T1 자리 포함 | 38 (95.0%) |
| 필요에 T2 로드 신호 포함 | 1 (2.5%) |
| 필요에 T3 API·콜백 포함 | 3 (7.5%) |
| 필요에 T4 자식(loader) 포함 | 14 (35.0%) |
| 필요에 T8 전체 허용 포함 | 1 (2.5%) |
| 원인 경로: 미확인 | 25 (62.5%) |
| 원인 경로: loader(자식) | 14 (35.0%) |
| 원인 경로: 직접 차단 | 1 (2.5%) |
| shadow로 전부 복구 | 29 (72.5%) |
| stub으로 전부 복구 | 9 (22.5%) |

- "필요"는 신호와 패턴에서 자동으로 붙인 것이다(화면 신호 → T1 자리). 이 40개에서는 화면이 실제로 깨진 것이므로 T1은 "원인 미확인"으로 읽어야 한다. 원인 자원을 확정하려면 사이트별로 자원을 하나씩 풀어 보는 측정이 필요하다.
