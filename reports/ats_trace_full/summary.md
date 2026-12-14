# ATS attachment survey

## 1. Visits

| status | sites | share |
|---|---|---|
| ok | 3001 | 67.8% |
| http_403_429 | 835 | 18.9% |
| http_5xx | 272 | 6.1% |
| nav_error | 223 | 5.0% |
| http_4xx | 50 | 1.1% |
| unreachable | 33 | 0.7% |
| crawler_error | 12 | 0.3% |

## 2. ATS volume

- usable visits: 3001; with ≥1 ATS request: 2832 (94.4%); with ≥1 tracking script: 2543 (84.7%)
- ATS requests / page: {'p25': 11, 'p50': 28, 'p75': 68, 'p90': 259, 'n': 3001}
- ATS scripts / page: {'p25': 3, 'p50': 10, 'p75': 23, 'p90': 56, 'n': 3001}
- ATS requests served from the site's own eTLD+1: 3.0%

Top ATS script hosts (sites loading them):

| host | sites | share of usable |
|---|---|---|
| www.googletagmanager.com | 2095 | 69.8% |
| connect.facebook.net | 873 | 29.1% |
| pagead2.googlesyndication.com | 793 | 26.4% |
| securepubads.g.doubleclick.net | 765 | 25.5% |
| ep2.adtrafficquality.google | 683 | 22.8% |
| cdn.id5-sync.com | 573 | 19.1% |
| sb.scorecardresearch.com | 526 | 17.5% |
| static.cloudflareinsights.com | 447 | 14.9% |
| googleads.g.doubleclick.net | 399 | 13.3% |
| static.chartbeat.com | 391 | 13.0% |
| static.criteo.net | 381 | 12.7% |
| www.google-analytics.com | 359 | 12.0% |
| c.amazon-adsystem.com | 350 | 11.7% |
| config.aps.amazon-adsystem.com | 331 | 11.0% |
| image6.pubmatic.com | 321 | 10.7% |

## 3. When ATS scripts are requested (top frame + iframes, relative to the main document request)

**tracking** (33583 script loads): t_request ms {'p25': 2293.0, 'p50': 4241.0, 'p75': 7048.0, 'p90': 10915.0, 'n': 33583}

| phase | loads | share |
|---|---|---|
| before_fcp | 6432 | 19.2% |
| before_dcl | 3889 | 11.6% |
| dcl_to_load | 13467 | 40.1% |
| load_to_+3s | 4521 | 13.5% |
| after_+3s | 5274 | 15.7% |

**ads** (26373 script loads): t_request ms {'p25': 3874.0, 'p50': 7925.0, 'p75': 13803.0, 'p90': 20766.0, 'n': 26373}

| phase | loads | share |
|---|---|---|
| before_fcp | 2288 | 8.7% |
| before_dcl | 1510 | 5.7% |
| dcl_to_load | 11171 | 42.4% |
| load_to_+3s | 3737 | 14.2% |
| after_+3s | 7667 | 29.1% |

Parser-inserted, high-priority ATS scripts in the top frame (likely render-blocking): 1379 loads on 893 sites (732 sites for tracking).

## 4. Who loads them

**tracking**

| loader | loads | share |
|---|---|---|
| ats_tracking | 9722 | 28.9% |
| tag_manager | 6987 | 20.8% |
| inline_1p | 3657 | 10.9% |
| static_html | 3223 | 9.6% |
| external_3p_nonats | 3214 | 9.6% |
| ats_ads | 2786 | 8.3% |
| external_1p | 2774 | 8.3% |
| cmp | 834 | 2.5% |
| static_html_iframe | 320 | 1.0% |
| unknown | 66 | 0.2% |

**ads**

| loader | loads | share |
|---|---|---|
| ats_ads | 15783 | 59.8% |
| static_html_iframe | 3560 | 13.5% |
| ats_tracking | 1768 | 6.7% |
| static_html | 1600 | 6.1% |
| external_3p_nonats | 1585 | 6.0% |
| inline_1p | 638 | 2.4% |
| cmp | 502 | 1.9% |
| external_1p | 450 | 1.7% |
| tag_manager | 442 | 1.7% |
| unknown | 45 | 0.2% |

Chain depth (top frame; 1 = referenced from the page itself, 2 = loaded by a script the page referenced, ...):

| depth | loads |
|---|---|
| 1 | 9766 |
| 2 | 15021 |
| 3 | 9848 |
| 4 | 4637 |
| 5 | 1694 |
| 6 | 457 |
| 7 | 134 |
| 8 | 64 |
| 9 | 32 |
| 10 | 10 |
| 11 | 1 |

Frame: ads/iframe=15388, ads/top=10985, tracking/iframe=2904, tracking/top=30679

## 5. What ATS scripts attach to (top-frame + iframe hooks, per script load)

| behaviour | tracking scripts | ads scripts |
|---|---|---|
| inserts_elements | 10.3% | 16.0% |
| inserts_resources | 31.6% | 34.9% |
| owns_visible_area | 0.7% | 1.9% |
| owns_above_fold | 0.4% | 1.3% |
| adds_listeners | 51.0% | 50.6% |
| network_sinks | 29.5% | 34.1% |
| sendBeacon | 6.0% | 1.4% |
| sets_cookies | 33.4% | 6.9% |
| uses_storage | 37.2% | 29.7% |
| fingerprint_apis | 0.6% | 0.5% |
| defines_watched_global | 36.7% | 18.3% |
| has_non_ats_consumer | 24.2% | 8.2% |

Most common listeners added by tracking scripts (event@target): `pagehide@window` 9166, `visibilitychange@document` 6466, `load@window` 6382, `click@document` 4491, `message@window` 4038, `focus@window` 3688, `pageshow@window` 3668, `blur@window` 3507, `popstate@window` 2803, `hashchange@window` 2001, `load@el` 1886, `auxclick@document` 1804, `mousedown@document` 1762, `submit@document` 1691

## 6. Who depends on ATS globals (dependency edges, probing scripts excluded)

- sites where a non-ATS script reads/calls an ATS global: 2147 (71.5% of usable)
- consumer kind: {'external_1p': 5212, 'cmp': 3879, 'external_3p': 8104, 'anonymous_eval': 2559, 'inline_1p': 782}
- reads/calls before the ATS script defined the global (queue/stub pattern): 16.2% of edges

| global | sites with non-ATS consumer |
|---|---|
| dataLayer | 1576 |
| google_tag_data | 1012 |
| google_tag_manager | 1011 |
| googletag | 941 |
| __tcfapi | 784 |
| __gpp | 748 |
| OneTrust | 455 |
| __uspapi | 270 |
| gtag | 237 |
| pbjs | 229 |
| ga | 152 |
| chartbeat | 151 |
| _satellite | 131 |
| __cmp | 125 |
| fbq | 116 |

When non-ATS code first touches an ATS global: dcl_to_load=9869, load_to_+3s=3765, after_+3s=2928, before_dcl=2873, before_fcp=1101

Slack = (first non-ATS use of a global the tracking script defines) − (tracking script request): {'p25': -1671.0, 'p50': -127.0, 'p75': 583.0, 'p90': 1901.0, 'n': 8125} (negative: page code touches the API before the script is even requested)
