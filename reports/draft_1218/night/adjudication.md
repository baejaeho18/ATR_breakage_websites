# Manual adjudication of 52 sampled breakage cases

Sample: 8 per group (A1, A2, B, C, D, E) + 4 unexplained (?), random. Evidence per case: same-time vanilla and blocked visits (full-page screenshots, visible text, iframes, broken images, fixed overlays, page height), the stored first-screen screenshots, the F_func target and the script that handles it.

R = real breakage (non-ATS content or function lost, or the page is blocked); N-ats = the only difference is ATS's own UI (ads, consent, marketing popups, ad players, tracker handlers); N-noise = no difference / timestamps / rotating content; U = undecidable.

| group | cases | R | N-ats | N-noise | U | R among decidable |
|---|---|---|---|---|---|---|
| A1 | 8 | 1 | 5 | 2 | 0 | 1 / 8 (12.5%) |
| A2 | 8 | 4 | 2 | 2 | 0 | 4 / 8 (50.0%) |
| B | 8 | 1 | 5 | 1 | 1 | 1 / 7 (14.3%) |
| C | 8 | 8 | 0 | 0 | 0 | 8 / 8 (100.0%) |
| D | 8 | 0 | 1 | 5 | 2 | 0 / 6 (0.0%) |
| E | 8 | 1 | 1 | 5 | 1 | 1 / 7 (14.3%) |
| ? | 4 | 0 | 0 | 2 | 2 | 0 / 2 (0.0%) |
| **all** | 52 | 15 | 14 | 17 | 6 | 15 / 46 (32.6%) |

Per case:

- #0 ns.nl (A1, V_layout): **N-ats**, consent dialog removed
- #1 cybermania.ws (A1, V_pixels): **R**, ad-block wall (mis-grouped: C)
- #2 cnxx.me (A1, V_layout): **N-ats**, ads removed; rotating video list
- #3 mundoprimaria.com (A1, V_pixels): **N-ats**, ad space collapsed, content intact
- #4 983thesnake.com (A1, V_layout): **N-ats**, newsletter popup and ads removed
- #5 kcci.com (A1, V_layout): **N-noise**, no difference
- #6 berkley-fishing.com (A1, V_pixels): **N-ats**, marketing popup removed
- #7 mykhel.com (A1, V_layout): **N-noise**, no difference (screenshot)
- #8 sinarharian.com.my (A2, C_content): **R**, page lost 263 of 364 text lines, height 11951->2843: article lists missing
- #9 aruba.it (A2, M_images): **N-ats**, cookie banner removed
- #10 edinburghlive.co.uk (A2, M_embeds): **N-noise**, no difference
- #11 dailyherald.com (A2, C_content): **R**, "Recommended for you" section (sophi.io) missing
- #12 komonews.com (A2, F_func): **R**, DeeperDive Q&A widget missing
- #13 myfox28columbus.com (A2, M_embeds): **R**, ad-block wall + scroll lock (mis-grouped: C)
- #14 ktvl.com (A2, C_content): **N-noise**, no difference (screenshot)
- #15 pomponik.pl (A2, L_placeholder): **N-ats**, pre-roll ad notice removed
- #16 vietjetair.com (B, F_func): **R**, 116 of 135 text lines missing (site sections); label target was a body class (mis-grouped: A2)
- #17 deadspin.com (B, F_func): **N-ats**, body class set by comment widget tag
- #18 4029tv.com (B, F_func): **N-ats**, ad player (mixpo) elements
- #19 animestore.docomo.ne.jp (B, F_func): **N-ats**, click tracker on body
- #20 phoenixnewtimes.com (B, F_func): **N-ats**, marketing overlay (sailthru)
- #21 telehit.com (B, F_func): **U**, jw-video element missing, no visible difference
- #22 picrew.me (B, F_func): **N-ats**, adsense click handler; ad video
- #23 kentlive.news (B, F_func): **N-noise**, no difference
- #24 planetf1.com (C, G_gate): **R**, ad-block wall
- #25 680thefan.com (C, G_gate): **R**, ad-block wall
- #26 ge-map-overlays.appspot.com (C, G_gate): **R**, ad-block wall
- #27 mad4wheels.com (C, G_gate): **R**, ad-block wall
- #28 kinsfarmmarket.com (C, G_gate): **R**, page hidden (0 text lines)
- #29 dumpert.nl (C, G_gate): **R**, ad-block wall
- #30 fortune.com (C, G_gate): **R**, ad-block wall
- #31 onepiecelabs.tonuriaz.info (C, G_gate): **R**, ad-block wall
- #32 news4jax.com (D, F_func): **N-noise**, timestamps; fixed ad
- #33 mynbc15.com (D, F_func): **N-noise**, sponsored links + rotating headlines
- #34 ktxs.com (D, F_func): **N-noise**, same platform as #33
- #35 wsls.com (D, F_func): **N-noise**, timestamps
- #36 laleggepertutti.it (D, F_func): **N-ats**, sponsored search links
- #37 popads.net (D, F_func): **U**, visit error
- #38 ht-instruments.de (D, F_func): **U**, visit missing
- #39 webcamera.pl (D, F_func): **N-noise**, no difference
- #40 strp2p.com (E, P_perf): **N-noise**, player page, no content in either
- #41 findernet.com (E, P_perf): **N-ats**, cookie banner removed
- #42 ds.163.com (E, P_perf): **R**, blank page (first-party CDN host blocked)
- #43 herculesstands.com (E, P_perf): **U**, page height differs, nothing visible either way
- #44 funker530.com (E, P_perf): **N-noise**, no difference
- #45 upns.pro (E, P_perf): **N-noise**, no difference
- #46 animeshqip.uns.bio (E, P_perf): **N-noise**, no difference
- #47 apoteket.se (E, P_perf): **N-noise**, no difference
- #48 bearteach.com (?, F_func): **N-noise**, body click, no difference
- #49 twe.no (?, F_func): **U**, blank in both
- #50 vibez.pl (?, F_func): **N-noise**, no difference
- #51 slideshare.net (?, F_func): **U**, almost empty in both

## Signal redesign checked against the adjudication (design, same sample: optimistic)

Rule (blocked visit vs a same-time vanilla visit, visible text):
1. wall: text or a fixed overlay that appears only in the blocked page names an ad blocker ("ad blocker", "disable your ad", "Why you're seeing this", ...)
2. hidden: the blocked page shows no text lines while vanilla shows more than 10
3. content: at least 15 visible text lines and at least 10% of vanilla's lines are gone, after dropping lines that are ATS's own UI or change by themselves (cookie/consent/privacy/sponsored/ad/newsletter, timestamps, player counters)
Everything else (layout grid, pixels, body/html click targets, tracker handlers, paint timing) is not counted as breakage on its own.

On the 40 decidable cases with same-time visits: TP 12, FP 1 (cnxx.me: rotating video titles), FN 2 (mad4wheels.com: wall did not show in this visit; ds.163.com: blank page with one text line, caught by the pixel blank test), TN 25.
Precision 12 / 13 (92.3%), recall 12 / 14 (85.7%). The current labels on the same 40: precision 14 / 40 (35.0%).
