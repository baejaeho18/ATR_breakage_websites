# ATS attachment survey

## 1. Visits

| status | sites | share |
|---|---|---|
| ok | 1905 | 69.7% |
| http_403_429 | 484 | 17.7% |
| nav_error | 137 | 5.0% |
| http_5xx | 136 | 5.0% |
| http_4xx | 35 | 1.3% |
| unreachable | 29 | 1.1% |
| crawler_error | 9 | 0.3% |

## 2. ATS volume

- usable visits: 1905; with ≥1 ATS request: 1812 (95.1%); with ≥1 tracking script: 1704 (89.4%)
- ATS requests / page: {'p25': 11, 'p50': 35, 'p75': 66, 'p90': 268, 'n': 1905}
- ATS scripts / page: {'p25': 4, 'p50': 13, 'p75': 22, 'p90': 56, 'n': 1905}
- ATS requests served from the site's own eTLD+1: 2.6%

Top ATS script hosts (sites loading them):

| host | sites | share of usable |
|---|---|---|
| www.googletagmanager.com | 1407 | 73.9% |
| connect.facebook.net | 637 | 33.4% |
| pagead2.googlesyndication.com | 517 | 27.1% |
| securepubads.g.doubleclick.net | 510 | 26.8% |
| cdn.id5-sync.com | 462 | 24.3% |
| sb.scorecardresearch.com | 459 | 24.1% |
| ep2.adtrafficquality.google | 444 | 23.3% |
| static.chartbeat.com | 369 | 19.4% |
| b-code.liadm.com | 314 | 16.5% |
| monti-config.bqstreamer.com | 285 | 15.0% |
| ups-library.bqstreamer.com | 285 | 15.0% |
| static.cloudflareinsights.com | 284 | 14.9% |
| ad491600-d805-4a2c-870f-efe057881bc2.edge.permutive.app | 279 | 14.6% |
| mm.blueconic.net | 259 | 13.6% |
| googleads.g.doubleclick.net | 241 | 12.7% |

## 3. When ATS scripts are requested (top frame + iframes, relative to the main document request)

**tracking** (22738 script loads): t_request ms {'p25': 2292.0, 'p50': 4385.0, 'p75': 7040.0, 'p90': 11075.0, 'n': 22738}

| phase | loads | share |
|---|---|---|
| before_fcp | 4306 | 18.9% |
| before_dcl | 2406 | 10.6% |
| dcl_to_load | 9097 | 40.0% |
| load_to_+3s | 2791 | 12.3% |
| after_+3s | 4138 | 18.2% |

**ads** (16821 script loads): t_request ms {'p25': 3813.0, 'p50': 7913.0, 'p75': 14124.0, 'p90': 21123.0, 'n': 16821}

| phase | loads | share |
|---|---|---|
| before_fcp | 1467 | 8.7% |
| before_dcl | 911 | 5.4% |
| dcl_to_load | 7600 | 45.2% |
| load_to_+3s | 2329 | 13.8% |
| after_+3s | 4514 | 26.8% |

Parser-inserted, high-priority ATS scripts in the top frame (likely render-blocking): 828 loads on 546 sites (447 sites for tracking).

## 4. Who loads them

**tracking**

| loader | loads | share |
|---|---|---|
| ats_tracking | 6254 | 27.5% |
| tag_manager | 5014 | 22.1% |
| external_3p_nonats | 2448 | 10.8% |
| inline_1p | 2343 | 10.3% |
| static_html | 2208 | 9.7% |
| external_1p | 1892 | 8.3% |
| ats_ads | 1822 | 8.0% |
| cmp | 543 | 2.4% |
| static_html_iframe | 170 | 0.7% |
| unknown | 44 | 0.2% |

**ads**

| loader | loads | share |
|---|---|---|
| ats_ads | 9792 | 58.2% |
| static_html_iframe | 2255 | 13.4% |
| ats_tracking | 1209 | 7.2% |
| external_3p_nonats | 1133 | 6.7% |
| static_html | 998 | 5.9% |
| inline_1p | 453 | 2.7% |
| cmp | 346 | 2.1% |
| external_1p | 324 | 1.9% |
| tag_manager | 275 | 1.6% |
| unknown | 36 | 0.2% |

Chain depth (top frame; 1 = referenced from the page itself, 2 = loaded by a script the page referenced, ...):

| depth | loads |
|---|---|
| 1 | 6372 |
| 2 | 10450 |
| 3 | 7020 |
| 4 | 3084 |
| 5 | 1046 |
| 6 | 291 |
| 7 | 72 |
| 8 | 35 |
| 9 | 18 |
| 10 | 5 |

Frame: ads/iframe=9548, ads/top=7273, tracking/iframe=1618, tracking/top=21120

## 5. What ATS scripts attach to (top-frame + iframe hooks, per script load)

| behaviour | tracking scripts | ads scripts |
|---|---|---|
| inserts_elements | 9.7% | 16.0% |
| inserts_resources | 30.9% | 34.4% |
| owns_visible_area | 0.6% | 1.9% |
| owns_above_fold | 0.3% | 1.2% |
| adds_listeners | 51.6% | 50.6% |
| network_sinks | 29.6% | 34.2% |
| sendBeacon | 6.0% | 1.2% |
| sets_cookies | 35.2% | 7.5% |
| uses_storage | 37.5% | 30.5% |
| fingerprint_apis | 0.5% | 0.6% |
| defines_watched_global | 38.3% | 18.8% |
| has_non_ats_consumer | 25.7% | 8.3% |

Most common listeners added by tracking scripts (event@target): `pagehide@window` 6606, `visibilitychange@document` 4626, `load@window` 4223, `click@document` 2964, `message@window` 2927, `focus@window` 2679, `blur@window` 2575, `pageshow@window` 2564, `popstate@window` 1849, `hashchange@window` 1334, `mousedown@document` 1248, `auxclick@document` 1218, `click@body` 1190, `resize@window` 1181

## 6. Who depends on ATS globals (dependency edges, probing scripts excluded)

- sites where a non-ATS script reads/calls an ATS global: 1459 (76.6% of usable)
- consumer kind: {'external_1p': 3647, 'cmp': 2989, 'external_3p': 5937, 'anonymous_eval': 1932, 'inline_1p': 609}
- reads/calls before the ATS script defined the global (queue/stub pattern): 15.2% of edges

| global | sites with non-ATS consumer |
|---|---|
| dataLayer | 1126 |
| google_tag_data | 750 |
| google_tag_manager | 746 |
| googletag | 721 |
| __gpp | 610 |
| __tcfapi | 545 |
| OneTrust | 400 |
| __uspapi | 178 |
| pbjs | 158 |
| chartbeat | 151 |
| gtag | 146 |
| ga | 102 |
| __cmp | 91 |
| _satellite | 91 |
| fbq | 76 |

When non-ATS code first touches an ATS global: dcl_to_load=7225, load_to_+3s=2693, after_+3s=2327, before_dcl=2118, before_fcp=751

Slack = (first non-ATS use of a global the tracking script defines) − (tracking script request): {'p25': -2088.0, 'p50': -299.0, 'p75': 508.0, 'p90': 1714.0, 'n': 5841} (negative: page code touches the API before the script is even requested)
