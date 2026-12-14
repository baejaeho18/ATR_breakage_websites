# Patch strategy comparison

sites with two usable vanilla visits: 117 (broken-under-block group 53, control 64)

- visit-to-visit noise (area in vanilla but not vanilla2): median 0.000, sites ≥2%: 13/117


## group: broken (53 sites)

| strategy | sites losing ≥2% stable area | mean lost | sites w/ new JS errors | median ΔFCP ms | median ΔLCP ms | median Δload ms | median ATS req sent | median tracking sinks sent | median 3p cookies |
|---|---|---|---|---|---|---|---|---|---|
| vanilla | – | – | – | 0 | 0 | 0 | 46 | 24 | 14 |
| vanilla2 | 0/53 | 0.000 | 0 | -176 | -58 | -236 | 41 | 20 | 13 |
| block | 10/53 | 0.066 | 16 | -208 | -276 | -1697 | 0 | 0 | 0 |
| stub_named | 10/53 | 0.066 | 18 | -264 | -382 | -1611 | 0 | 0 | 0 |
| stub_named_v2 | 19/53 | 0.072 | 18 | 96 | 64 | -1008 | 0 | 0 | 0 |
| stub_universal | 13/53 | 0.070 | 18 | -326 | -376 | -1924 | 0 | 0 | 0 |
| stub_learned | 13/53 | 0.070 | 15 | -326 | -376 | -1924 | 0 | 0 | 0 |
| noop | 11/52 | 0.051 | 13 | -228 | -300 | -1616 | 0 | 0 | 0 |
| noop_stub | 11/52 | 0.051 | 16 | -306 | -432 | -1700 | 0 | 0 | 0 |
| sink_guard | 5/53 | 0.007 | 16 | -232 | -228 | -649 | 16 | 0 | 3 |
| hold_1s | 3/53 | 0.002 | 1 | -112 | -12 | -289 | 46 | 21 | 13 |
| hold_3s | 1/53 | 0.001 | 1 | -160 | -32 | 442 | 50 | 23 | 13 |

## group: control (64 sites)

| strategy | sites losing ≥2% stable area | mean lost | sites w/ new JS errors | median ΔFCP ms | median ΔLCP ms | median Δload ms | median ATS req sent | median tracking sinks sent | median 3p cookies |
|---|---|---|---|---|---|---|---|---|---|
| vanilla | – | – | – | 0 | 0 | 0 | 16 | 9 | 3 |
| vanilla2 | 0/64 | 0.000 | 0 | -284 | -226 | -382 | 16 | 9 | 3 |
| block | 0/64 | 0.001 | 0 | -310 | -400 | -988 | 0 | 0 | 0 |
| stub_named | 2/64 | 0.002 | 13 | -274 | -290 | -1236 | 0 | 0 | 0 |
| stub_named_v2 | 3/64 | 0.005 | 11 | -84 | -146 | -898 | 0 | 0 | 0 |
| stub_universal | 3/64 | 0.017 | 3 | -376 | -420 | -1030 | 0 | 0 | 0 |
| stub_learned | 3/64 | 0.017 | 3 | -376 | -420 | -1030 | 0 | 0 | 0 |
| noop | 1/64 | 0.016 | 3 | -364 | -390 | -1450 | 0 | 0 | 0 |
| noop_stub | 2/64 | 0.002 | 6 | -314 | -372 | -1012 | 0 | 0 | 0 |
| sink_guard | 2/64 | 0.019 | 10 | -266 | -334 | -758 | 5 | 0 | 1 |
| hold_1s | 1/64 | 0.016 | 0 | -272 | -246 | -468 | 14 | 8 | 3 |
| hold_3s | 0/64 | 0.000 | 2 | -250 | -258 | 29 | 16 | 9 | 3 |

## Repair of sites broken under block in this run (10 sites)

| strategy | repaired (<2% lost) | still broken |
|---|---|---|
| stub_named | 0/10 | abeautifuldominion.com, dailysteals.com, froxy.com, health.confused.com, ign.com, kledgeb.blogspot.com, m.interia.pl, motorsport-total.com, orlandosentinel.com, shop.motorolasolutions.com |
| stub_named_v2 | 0/10 | abeautifuldominion.com, dailysteals.com, froxy.com, health.confused.com, ign.com, kledgeb.blogspot.com, m.interia.pl, motorsport-total.com, orlandosentinel.com, shop.motorolasolutions.com |
| stub_universal | 0/10 | abeautifuldominion.com, dailysteals.com, froxy.com, health.confused.com, ign.com, kledgeb.blogspot.com, m.interia.pl, motorsport-total.com, orlandosentinel.com, shop.motorolasolutions.com |
| stub_learned | 0/10 | abeautifuldominion.com, dailysteals.com, froxy.com, health.confused.com, ign.com, kledgeb.blogspot.com, m.interia.pl, motorsport-total.com, orlandosentinel.com, shop.motorolasolutions.com |
| noop | 1/10 | abeautifuldominion.com, dailysteals.com, froxy.com, ign.com, kledgeb.blogspot.com, m.interia.pl, motorsport-total.com, orlandosentinel.com, shop.motorolasolutions.com |
| noop_stub | 1/10 | abeautifuldominion.com, dailysteals.com, froxy.com, ign.com, kledgeb.blogspot.com, m.interia.pl, motorsport-total.com, orlandosentinel.com, shop.motorolasolutions.com |
| sink_guard | 6/10 | ign.com, m.interia.pl, motorsport-total.com, orlandosentinel.com |
| hold_1s | 10/10 |  |
| hold_3s | 10/10 |  |

Sites with new JS errors under block: 16; errors gone with stub_named 1, stub_named_v2 1, stub_universal 1, stub_learned 4, noop 5, noop_stub 4, sink_guard 10

Names learned from block errors: 4 on 3 sites: FacebookSignal, MG2Loader, gdmGoogleTagManager, ns_

