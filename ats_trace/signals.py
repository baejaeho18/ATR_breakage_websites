"""Page-state breakage tests shared by extract_all.py (vanilla vs block) and eval_shadow.py
(shadow vs block, and restoration by fixed / shadow / stub). Each test takes three page-state
captures u1, u2 (references) and b (candidate) and returns (fires, detail)."""
import collections
import re

# Elements and frames that belong to ads / consent UI / ATS widgets. Their disappearance under
# blocking is what the user wants, not breakage, so layout, pixel and embed tests ignore them.
AD_CELL = re.compile(r'(^|[\s#|._/-])(ad|ads|adv|advert\w*|adhesion|dfp|gpt|sponsor\w*|ot)([\s|._/-]|$)|adContent|ad-slot|adslot|adunit|ad_unit|aswift|google_ads|google-anno|adsbygoogle|adfox|taboola|trc_|outbrain|teads|criteo|optidigital|onetrust|optanon|didomi|cookiebot|axeptio|qc-cmp|sp_message|cmp|consent|cookie|gdpr|privacy|permutive|primis|ex\.co/|tldw|geniee|pbs|fb_lightbox', re.I)
AD_HOST = re.compile(r'googlesyndication|doubleclick|2mdn\.net|adnxs|amazon-adsystem|criteo|taboola|outbrain|adsafeprotected|moatads|teads|rubiconproject|pubmatic|openx|casalemedia|smartadserver|yieldmo|sharethrough|adform|media\.net|privacy-mgmt|onetrust|cookielaw|consensu|cookiebot|didomi|unwrap\.ai|adsrvr|yandex\.ru/ads|an\.yandex', re.I)


def ad_mask(*grids):
    """cell indexes to compare: those no reference grid assigns to an ad/consent element"""
    n = min(len(g) for g in grids if g) if any(grids) else 0
    return [i for i in range(n) if not any(g and AD_CELL.search(g[i] or '') for g in grids)]

def jacc(x, y):
    x, y = set(x or []), set(y or [])
    return 1.0 if not x and not y else len(x & y) / max(1, len(x | y))


def grid_sim(g1, g2, cells=None):
    if not g1 or not g2:
        return None
    cells = range(min(len(g1), len(g2))) if cells is None else cells
    if len(cells) < 0.3 * len(g1):  # mostly ads/consent UI: nothing left to compare
        return None
    return sum(1 for i in cells if g1[i] == g2[i]) / len(cells)


# ---- per-signal tests: return (fires: bool, detail) given the three states u1=cdp, u2=ext, b=block
def t_blank(u1, u2, b):
    br = lambda s: s.get('blank_ratio')
    if None in (br(u1), br(u2), br(b)):
        return False, None
    g = b.get('grid') or []
    dom = collections.Counter(g).most_common(1)[0][1] / len(g) if g else 0
    domu = max((collections.Counter(s.get('grid') or ['x']).most_common(1)[0][1] / max(1, len(s.get('grid') or ['x']))) for s in (u1, u2))
    fires = (br(b) - max(br(u1), br(u2)) >= 0.4) or (dom >= 0.8 and domu < 0.5)
    return fires, {'blank': br(b), 'blank_u': max(br(u1), br(u2)), 'dominant': round(dom, 2)}


def ad_share(*grids):
    g = [x for x in grids if x]
    return 1 - len(ad_mask(*g)) / len(g[0]) if g else 0.0


def t_layout(u1, u2, b):
    g1, g2, gb = u1.get('grid'), u2.get('grid'), b.get('grid')
    if not (g1 and g2 and gb):
        return False, None
    h = [(s.get('doc') or {}).get('scroll_h') or 0 for s in (u1, u2, b)]
    hu = max(h[0], h[1]) or 1
    hchg = abs(h[2] - (h[0] + h[1]) / 2) / hu
    share = ad_share(g1, g2)
    if share >= 0.1:
        # big ads in the unblocked viewport push everything else; positions cannot be compared,
        # so check whether the non-ad elements the unblocked visits show are still visible at all
        # (containment, not Jaccard: content moving up reveals extra elements, which is fine)
        na = lambda g: {k for k in g if k and not AD_CELL.search(k)}
        cont = lambda x, y: len(x & y) / len(x) if x else 1.0
        s_uu, s_ub = min(cont(na(g1), na(g2)), cont(na(g2), na(g1))), max(cont(na(g1), na(gb)), cont(na(g2), na(gb)))
        how = 'set'
    else:
        cells = ad_mask(g1, g2)
        s_uu, s_ub1, s_ub2 = grid_sim(g1, g2, cells), grid_sim(g1, gb, cells), grid_sim(g2, gb, cells)
        if None in (s_uu, s_ub1, s_ub2):
            return False, None
        s_ub, how = max(s_ub1, s_ub2), 'grid'
    # unblocked visits agree on layout but block does not; or page height changes a lot
    # (height only when ads are a small share, since removed ads also shorten the page)
    fires = (s_uu >= 0.7 and s_ub <= s_uu - 0.3) or (share < 0.1 and abs(h[0] - h[1]) / hu < 0.1 and hchg >= 0.5)
    return fires, {'grid_uu': round(s_uu, 2), 'grid_ub': round(s_ub, 2), 'how': how, 'ad_share': round(share, 2), 'h_u': hu, 'h_b': h[2]}


def t_content(u1, u2, b):
    base = set(u1.get('text_blocks') or []) & set(u2.get('text_blocks') or [])
    if len(base) < 5:
        return False, None
    lost = base - set(b.get('text_blocks') or [])
    hd = set(u1.get('headings') or []) & set(u2.get('headings') or [])
    hl = hd - set(b.get('headings') or [])
    frac = len(lost) / len(base)
    return frac >= 0.2 or (len(hd) >= 2 and len(hl) / len(hd) >= 0.3), {'stable_blocks': len(base), 'lost': len(lost), 'lost_frac': round(frac, 2), 'headings_lost': sorted(hl)[:5]}


def t_images(u1, u2, b):
    g = lambda s: (s.get('images') or {})
    ub = max(g(u1).get('in_view_broken', 0), g(u2).get('in_view_broken', 0))
    lb = max(g(u1).get('broken', 0), g(u2).get('broken', 0))
    d_iv, d_all = g(b).get('in_view_broken', 0) - ub, g(b).get('broken', 0) - lb
    loaded_u = min(g(u1).get('loaded', 0), g(u2).get('loaded', 0))
    drop = loaded_u - g(b).get('loaded', 0)
    return d_iv >= 1 or d_all >= 3 or (loaded_u >= 5 and drop / loaded_u >= 0.3), {'in_view_broken+': d_iv, 'broken+': d_all, 'loaded_u': loaded_u, 'loaded_b': g(b).get('loaded', 0), 'src': (g(b).get('broken_src') or [])[:5]}


def t_embeds(u1, u2, b, ats_hosts):
    hv = lambda s: {f['host'] for f in (s.get('iframes') or []) if f.get('vis') and f.get('host') and f.get('w', 0) >= 100
                    and not AD_CELL.search(f.get('k') or '') and not AD_HOST.search(f['host'])}
    base = (hv(u1) & hv(u2)) - ats_hosts
    lost = base - hv(b)
    return bool(lost), {'lost': sorted(lost)[:8]}


def t_media(u1, u2, b):
    ready = lambda s: sum(1 for m in (s.get('media') or []) if m.get('rs', 0) >= 2 and m.get('w', 0) >= 100)
    n = lambda s: sum(1 for m in (s.get('media') or []) if m.get('w', 0) >= 100)
    ru, rb = min(ready(u1), ready(u2)), ready(b)
    nu, nb = min(n(u1), n(u2)), n(b)
    return ru > rb or nu > nb, {'ready_u': ru, 'ready_b': rb, 'players_u': nu, 'players_b': nb}


def t_fonts(u1, u2, b):
    e = lambda s: (s.get('fonts') or {}).get('error', 0)
    d = e(b) - max(e(u1), e(u2))
    return d >= 1, {'font_errors+': d, 'fam': ((b.get('fonts') or {}).get('error_fam') or [])[:5]}


def t_gate(u1, u2, b):
    d = lambda s: s.get('doc') or {}
    hid = lambda s: (d(s).get('html_opacity') == 0 or d(s).get('body_opacity') == 0 or d(s).get('html_vis') == 'hidden' or d(s).get('body_vis') == 'hidden')
    lock = lambda s: bool(d(s).get('scroll_lock'))
    ov = lambda s: max([o['area'] for o in (s.get('overlays') or [])] + [0])
    fires_hide = hid(b) and not hid(u1) and not hid(u2)
    fires_lock = lock(b) and not lock(u1) and not lock(u2)
    fires_ov = ov(b) >= 0.3 and max(ov(u1), ov(u2)) < 0.15
    return fires_hide or fires_lock or fires_ov, {'hidden': fires_hide, 'scroll_lock': fires_lock, 'overlay': fires_ov,
                                                   'overlay_k': [o['k'] for o in (b.get('overlays') or []) if o['area'] >= 0.3][:3]}


def t_placeholder(u1, u2, b):
    p = lambda s: (s.get('placeholders') or {}).get('n', 0)
    d = p(b) - max(p(u1), p(u2))
    return d >= 2, {'placeholders+': d, 'k': ((b.get('placeholders') or {}).get('k') or [])[:4]}


def t_perf(u1, u2, b):
    pf = lambda s, k: (s.get('perf') or {}).get(k)
    out, fire = {}, False
    for k, abs_ms in (('fcp', 1000), ('lcp', 1500)):
        x, y, z = pf(u1, k), pf(u2, k), pf(b, k)
        if None in (x, y):
            continue
        if z is None:
            out[k] = 'never'
            fire = True
            continue
        hi = max(x, y)
        out[k] = [x, y, z]
        if z - hi >= abs_ms and z >= 1.5 * hi:
            fire = True
    cl = [pf(s, 'cls') for s in (u1, u2, b)]
    if None not in cl and cl[2] - max(cl[0], cl[1]) >= 0.25:
        fire, out['cls'] = True, cl
    return fire, out


TESTS = [('V_blank', t_blank), ('V_layout', t_layout), ('C_content', t_content), ('M_images', t_images),
         ('M_media', t_media), ('V_fonts', t_fonts), ('G_gate', t_gate), ('L_placeholder', t_placeholder), ('P_perf', t_perf)]
LABEL = {
    'N_nav': 'page does not load / error page / different final page',
    'V_blank': 'page (mostly) blank or covered by one element',
    'V_layout': 'layout differs (element grid / page height)',
    'C_content': 'text content or headings missing',
    'M_images': 'images broken or not loaded',
    'M_embeds': 'non-ATS embedded frame missing (video, map, widget)',
    'M_media': 'audio/video player missing or not playable',
    'V_fonts': 'web fonts / icon fonts fail',
    'G_gate': 'page hidden, scroll locked or covered by a new overlay',
    'L_placeholder': 'loading spinners/skeletons stay',
    'P_perf': 'first paint / largest paint much later, or big layout shift',
    'V_pixels': 'screenshot differs beyond the unblocked-vs-unblocked noise',
    'F_func': 'interaction or link breaks (extract_cases.py)',
    'E_error': 'new non-ATS JS error only (no other symptom)',
}



def pixel_diff(x, y, cells=None):
    """mean absolute difference of two 96x64 grayscale screenshots, over the 12x8 grid cells
    given (8x8 pixels each; default all)"""
    if cells is None:
        return float(abs(x - y).mean())
    if not cells:
        return None
    tot = 0.0
    for i in cells:
        r, c = divmod(i, 12)
        tot += float(abs(x[r * 8:(r + 1) * 8, c * 8:(c + 1) * 8] - y[r * 8:(r + 1) * 8, c * 8:(c + 1) * 8]).mean())
    return tot / len(cells)
