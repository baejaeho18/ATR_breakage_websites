# ATS attachment survey

## 1. Visits

| status | sites | share |
|---|---|---|
| ok | 281 | 70.2% |
| http_403_429 | 71 | 17.8% |
| http_5xx | 21 | 5.2% |
| nav_error | 15 | 3.8% |
| unreachable | 7 | 1.8% |
| http_4xx | 4 | 1.0% |
| crawler_error | 1 | 0.2% |

## 2. ATS volume

- usable visits: 281; with ≥1 ATS request: 268 (95.4%); with ≥1 tracking script: 241 (85.8%)
- ATS requests / page: {'p25': 9, 'p50': 29, 'p75': 58, 'p90': 175, 'n': 281}
- ATS scripts / page: {'p25': 2, 'p50': 9, 'p75': 20, 'p90': 44, 'n': 281}
- ATS requests served from the site's own eTLD+1: 3.2%

Top ATS script hosts (sites loading them):

| host | sites | share of usable |
|---|---|---|
| www.googletagmanager.com | 196 | 69.8% |
| connect.facebook.net | 84 | 29.9% |
| pagead2.googlesyndication.com | 73 | 26.0% |
| securepubads.g.doubleclick.net | 64 | 22.8% |
| ep2.adtrafficquality.google | 64 | 22.8% |
| cdn.id5-sync.com | 55 | 19.6% |
| sb.scorecardresearch.com | 54 | 19.2% |
| static.chartbeat.com | 45 | 16.0% |
| static.cloudflareinsights.com | 41 | 14.6% |
| b-code.liadm.com | 35 | 12.5% |
| c.amazon-adsystem.com | 34 | 12.1% |
| monti-config.bqstreamer.com | 33 | 11.7% |
| ups-library.bqstreamer.com | 33 | 11.7% |
| ad491600-d805-4a2c-870f-efe057881bc2.edge.permutive.app | 32 | 11.4% |
| mm.blueconic.net | 31 | 11.0% |

## 3. When ATS scripts are requested (top frame + iframes, relative to the main document request)

**tracking** (2878 script loads): t_request ms {'p25': 2047.0, 'p50': 3745.0, 'p75': 6628.0, 'p90': 10016.0, 'n': 2878}

| phase | loads | share |
|---|---|---|
| before_fcp | 536 | 18.6% |
| before_dcl | 364 | 12.6% |
| dcl_to_load | 1243 | 43.2% |
| load_to_+3s | 376 | 13.1% |
| after_+3s | 359 | 12.5% |

**ads** (2335 script loads): t_request ms {'p25': 4091.0, 'p50': 8209.0, 'p75': 13872.0, 'p90': 20426.0, 'n': 2335}

| phase | loads | share |
|---|---|---|
| before_fcp | 171 | 7.3% |
| before_dcl | 120 | 5.1% |
| dcl_to_load | 1063 | 45.5% |
| load_to_+3s | 307 | 13.1% |
| after_+3s | 674 | 28.9% |

Parser-inserted, high-priority ATS scripts in the top frame (likely render-blocking): 120 loads on 83 sites (66 sites for tracking).

## 4. Who loads them

**tracking**

| loader | loads | share |
|---|---|---|
| ats_tracking | 700 | 24.3% |
| tag_manager | 625 | 21.7% |
| external_3p_nonats | 372 | 12.9% |
| external_1p | 327 | 11.4% |
| static_html | 291 | 10.1% |
| inline_1p | 270 | 9.4% |
| ats_ads | 142 | 4.9% |
| cmp | 109 | 3.8% |
| static_html_iframe | 36 | 1.3% |
| unknown | 6 | 0.2% |

**ads**

| loader | loads | share |
|---|---|---|
| ats_ads | 1342 | 57.5% |
| static_html_iframe | 369 | 15.8% |
| external_3p_nonats | 167 | 7.2% |
| ats_tracking | 154 | 6.6% |
| static_html | 126 | 5.4% |
| cmp | 56 | 2.4% |
| inline_1p | 48 | 2.1% |
| external_1p | 34 | 1.5% |
| tag_manager | 32 | 1.4% |
| unknown | 7 | 0.3% |

Chain depth (top frame; 1 = referenced from the page itself, 2 = loaded by a script the page referenced, ...):

| depth | loads |
|---|---|
| 1 | 795 |
| 2 | 1398 |
| 3 | 886 |
| 4 | 406 |
| 5 | 101 |
| 6 | 18 |
| 7 | 5 |
| 8 | 2 |

Frame: ads/iframe=1437, ads/top=898, tracking/iframe=165, tracking/top=2713

## 5. What ATS scripts attach to (top-frame + iframe hooks, per script load)

| behaviour | tracking scripts | ads scripts |
|---|---|---|
| inserts_elements | 8.7% | 14.2% |
| inserts_resources | 28.7% | 34.3% |
| owns_visible_area | 0.5% | 1.8% |
| owns_above_fold | 0.3% | 1.1% |
| adds_listeners | 52.3% | 49.4% |
| network_sinks | 28.1% | 35.5% |
| sendBeacon | 5.6% | 2.0% |
| sets_cookies | 32.3% | 7.7% |
| uses_storage | 35.0% | 30.8% |
| fingerprint_apis | 0.6% | 0.6% |
| defines_watched_global | 38.0% | 16.5% |
| has_non_ats_consumer | 25.4% | 7.2% |

Most common listeners added by tracking scripts (event@target): `pagehide@window` 858, `visibilitychange@document` 604, `load@window` 558, `click@document` 391, `message@window` 373, `pageshow@window` 359, `focus@window` 346, `blur@window` 337, `popstate@window` 244, `hashchange@window` 184, `auxclick@document` 165, `mousedown@document` 161, `submit@document` 155, `resize@window` 145

## 6. Who depends on ATS globals (dependency edges, probing scripts excluded)

- sites where a non-ATS script reads/calls an ATS global: 211 (75.1% of usable)
- consumer kind: {'cmp': 401, 'external_3p': 787, 'anonymous_eval': 220, 'inline_1p': 81, 'external_1p': 528}
- reads/calls before the ATS script defined the global (queue/stub pattern): 15.4% of edges

| global | sites with non-ATS consumer |
|---|---|
| dataLayer | 160 |
| google_tag_data | 100 |
| googletag | 98 |
| google_tag_manager | 95 |
| __tcfapi | 88 |
| __gpp | 77 |
| OneTrust | 45 |
| __uspapi | 29 |
| pbjs | 27 |
| gtag | 25 |
| chartbeat | 20 |
| __cmp | 16 |
| _satellite | 15 |
| Didomi | 13 |
| newrelic | 11 |

When non-ATS code first touches an ATS global: dcl_to_load=1046, load_to_+3s=373, before_dcl=265, after_+3s=227, before_fcp=106

Slack = (first non-ATS use of a global the tracking script defines) − (tracking script request): {'p25': -1267.0, 'p50': -70.0, 'p75': 497.0, 'p90': 1713.0, 'n': 731} (negative: page code touches the API before the script is even requested)

## 7. What breaks when ATS is blocked (blocking lists without their exceptions)

- sites compared: 280; non-ATS visible area lost ≥2%: 53 (18.9%); new JS errors: 55 (19.6%)
- where new errors are thrown: {'external_3p': 229, 'inline_1p': 16, 'external_1p': 58}
- errors whose message names an ATS global: {'gtag': 5, 'analytics': 1}
- error types: {'other': 212, 'ReferenceError': 19, 'TypeError': 41, 'Error': 25, 'NetworkError': 1, 'SyntaxError': 5}
- most common missing names (`X is not defined` / reading 'X' / X is not a function): [('split', 15), ('jQuery', 4), ('$', 4), ('window.lazyload', 2), ('FacebookSignal', 1), ('pa', 1), ('Visitor', 1), ('track', 1), ('init', 1), ('smartech', 1), ('urchinTracker', 1), ('gdmGoogleTagManager', 1), ('ns_', 1), ('bugsnag', 1), ('Tapad', 1)]
- sites where a lost element's owner script consumed an ATS global (instrumented cause chain): 30

| site | lost area | new errors | first new error | cause chain |
|---|---|---|---|---|
| harveynorman.com.au | 1 | 1 | Uncaught Error: Minified React error #418; visit https://rea |  |
| health.confused.com | 1 | 1 | Uncaught (in promise) | https://health.confused.com/build/app_ij → dataLayer |
| mabanque.fortuneo.fr | 1 | 0 |  |  |
| withukor.com | 1 | 24 | SyntaxError: Unexpected token '<' |  |
| abeautifuldominion.com | 0.9997 | 1 | ReferenceError: FacebookSignal is not defined |  |
| apteka22.ru | 0.9948 | 0 |  |  |
| kledgeb.blogspot.com | 0.9118 | 0 |  |  |
| zoom.us | 0.2196 | 0 |  |  |
| plazavea.com.pe | 0.1919 | 0 |  | https://www.plazavea.com.pe/files/homepa → dataLayer |
| traicy.com | 0.1382 | 0 |  |  |
| ign.com | 0.1246 | 0 |  |  |
| kpho.com | 0.1063 | 2 | ReferenceError: gdmGoogleTagManager is not defined |  |

## 8. Extension vs. instrumented browser (same hooks; separate visits)

| signal | cdp | extension | note |
|---|---|---|---|
| ATS script/frame URLs seen | 6224 | 6980 | overlap 5689 |
| loader script of an ATS load identified | 99.9% (initiator stack, async parents) | 66.0% (hook saw the insert) | hooks alone in cdp run: 77.7% |
| dependency edges (global, consumer) | 12927 | 12962 | overlap 12194 |
| hooks installed before any page script | 99.6% | 100.0% |  |

## 9. Function-level coverage of ATS scripts (CDP precise coverage)

fraction of an ATS script's functions that ran during the visit: {'p25': 0.4276729559748428, 'p50': 0.5642673521850899, 'p75': 0.7428571428571429, 'p90': 1.0, 'n': 4864}

## 10. Leave-one-out causal test

- sites tested: 95; one released host restores ≥2% area: 17 (17.9%)
- culprit host is the writer in an instrumented cause chain: 5/17

| culprit host | sites |
|---|---|
| www.googletagmanager.com | 7 |
| securepubads.g.doubleclick.net | 3 |
| activity-flow.vtex.com | 1 |
| o708.ingest.sentry.io | 1 |
| cdn.bc0a.com | 1 |
| cdn.eu.amplitude.com | 1 |
| kledgeb.github.io | 1 |
| cdn.attn.tv | 1 |
| pagead2.googlesyndication.com | 1 |
