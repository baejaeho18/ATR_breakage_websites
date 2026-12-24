"""Page-state breakage tests, version 2: signals.py with the noise sources found by the manual check
(reports/noise/step3.md) removed. Same interface, except every test takes the blocked hosts of the
candidate visit: fn(u1, u2, b, blocked) -> (fires, detail).

Changes from v1, each tied to a noise reason of step 3:
  ads themselves     AD_CELL / AD_HOST extended with the ad vendors seen in the sample (Taboola tbl-,
                     Smart sas_, Mobon, Ezoic, Connatix, Primis, ex.co, MagSrv, Teads, Braze, ...).
                     M_media / M_images / L_placeholder / G_gate overlays ignore elements or sources
                     that are ad-like or come from a blocked host.
  layout reflow      V_layout compares which non-ad elements are visible (containment), never grid
                     positions or page height: removing an ad moves content without losing it.
  tracking pixels    M_images ignores broken images from blocked / tracker hosts and tiny counters;
                     the "loaded count dropped" branch is gone (removed ad images lower it).
  synthetic fonts    V_fonts ignores the "X Fallback" / "-fb" / "name_" faces that next/font and
                     similar tools declare with local() sources.
  consent banners    G_gate ignores overlays whose key or text is a consent / cookie banner.
  walls              an anti-adblock wall (overlay or heading text asking to disable the blocker)
                     always fires G_gate, whatever else the page does (wall()).
v2.1 (after the first recount): wall phrases widened; WEAK lists the signals that are not counted
as breakage on their own (P_perf, L_placeholder: 2/20 and 2/14 real in the manual check).
Signals kept as in v1: V_blank, C_content, P_perf (their noise is variance, handled by the
same-time repeat), M_embeds (with the wider ad lists).
"""
import re
from urllib.parse import urlsplit
import signals as v1

AD_CELL = re.compile(v1.AD_CELL.pattern + r'|tbl-|tbl_|sas_|sas-|mobon|ezoic|connatix|primis|exco|ex-co|magsrv|teads|braze|aniview|vidazoo|gumgum|seedtag|insticator|mgid|adskeeper|revcontent|nativo|yieldlove|admiral|banner|promo|sticky-ad|stickyad|interstitial|dianomi|zergnet|minute-ly|outstream', re.I)
AD_HOST = re.compile(v1.AD_HOST.pattern + r'|connatix|primis|ex\.co|ezoic|magsrv|mobon|aniview|vidazoo|springserve|spotx|adsco\.re|minute-ly|mgid|adskeeper|revcontent|gumgum|seedtag|brightcove\.net/.*ads|imasdk|ads\.|adserver|scorecardresearch|mc\.yandex|top-fwz1\.mail\.ru|counter|pixel|analytics|doubleverify|quantserve|bat\.bing|facebook\.com/tr|t\.co/i|braze|appboy', re.I)
CONSENT = re.compile(r'cookie|consent|gdpr|privacy|cmp|onetrust|didomi|cookiebot|usercentrics|quantcast|we use|utilizamos|nous utilisons|wir verwenden|utilizziamo|używamy|мы используем|personal data|datenschutz', re.I)
WALL = re.compile(r'allowing ads|ads keep|why you.re seeing this|abbiamo notato|aiutaci a tenere|ブロッカー|ad.?block|ad blocker|adblocker|werbeblocker|bloqueur|bloqueador|blocco (degli )?annunci|disattiva\w* (gli )?adblock|disable (your )?ad|allow ads|whitelist|white-list|turn off .{0,20}block|広告ブロック|광고 ?차단|reklam engel|блокировщик|chặn quảng cáo|phát hiện ad|adblock gedetecteerd|blocker gedetecteerd|support us by disabling', re.I)
FALLBACK_FONT = re.compile(r'fallback|-fb$|_$', re.I)


def host(u):
    try:
        return (urlsplit(u).hostname or '') if u and '://' in u else ''
    except Exception:
        return ''

def ats(u, blocked):
    h = host(u)
    return bool(h) and (h in blocked or bool(AD_HOST.search(u or '')))


def wall_text(s):
    s = s or {}
    t = ' '.join([o.get('text') or '' for o in (s.get('overlays') or [])] + list(s.get('headings') or []))
    return bool(WALL.search(t))

def wall(u1, u2, b, blocked=frozenset()):
    """an anti-adblock wall shows in the candidate and in neither reference"""
    return wall_text(b) and not wall_text(u1) and not wall_text(u2)


def t_blank(u1, u2, b, blocked):
    return v1.t_blank(u1, u2, b)

def t_content(u1, u2, b, blocked):
    return v1.t_content(u1, u2, b)

def t_perf(u1, u2, b, blocked):
    return v1.t_perf(u1, u2, b)


def t_layout(u1, u2, b, blocked):
    g1, g2, gb = u1.get('grid'), u2.get('grid'), b.get('grid')
    if not (g1 and g2 and gb):
        return False, None
    na = lambda g: {k for k in g if k and not AD_CELL.search(k)}
    cont = lambda x, y: len(x & y) / len(x) if x else 1.0
    s_uu = min(cont(na(g1), na(g2)), cont(na(g2), na(g1)))
    s_ub = max(cont(na(g1), na(gb)), cont(na(g2), na(gb)))
    if len(na(g1) & na(g2)) < 5:
        return False, None
    return s_uu >= 0.7 and s_ub <= s_uu - 0.3, {'cont_uu': round(s_uu, 2), 'cont_ub': round(s_ub, 2)}


def t_images(u1, u2, b, blocked):
    g = lambda s: (s.get('images') or {})
    real = lambda s: [x for x in (g(s).get('broken_src') or []) if not ats(x, blocked)]
    base = set(real(u1)) | set(real(u2))
    new = [x for x in real(b) if x not in base]
    # broken_src is capped; when the cap hides some, count the excess only if no listed one is ATS
    capped = g(b).get('broken', 0) > len(g(b).get('broken_src') or []) and len(real(b)) == len(g(b).get('broken_src') or [])
    extra = g(b).get('broken', 0) - max(g(u1).get('broken', 0), g(u2).get('broken', 0)) if capped else 0
    return len(new) + max(0, extra) >= 1 and (len(new) >= 1 or extra >= 3), {'new_broken': new[:5], 'extra': extra}


def t_media(u1, u2, b, blocked):
    keep = lambda s: [m for m in (s.get('media') or []) if m.get('w', 0) >= 100 and not AD_CELL.search(m.get('k') or '')
                      and not ats(m.get('src') or '', blocked)]
    ready = lambda s: sum(1 for m in keep(s) if m.get('rs', 0) >= 2)
    ru, rb = min(ready(u1), ready(u2)), ready(b)
    nu, nb = min(len(keep(u1)), len(keep(u2))), len(keep(b))
    return ru > rb or nu > nb, {'ready_u': ru, 'ready_b': rb, 'players_u': nu, 'players_b': nb}


def t_fonts(u1, u2, b, blocked):
    fam = lambda s: {x for x in ((s.get('fonts') or {}).get('error_fam') or []) if not FALLBACK_FONT.search(x)}
    new = fam(b) - fam(u1) - fam(u2)
    return bool(new), {'fam': sorted(new)[:5]}


def t_gate(u1, u2, b, blocked):
    if wall(u1, u2, b):
        return True, {'wall': True, 'overlay_k': [o['k'] for o in (b.get('overlays') or []) if WALL.search(o.get('text') or '')][:3]}
    d = lambda s: s.get('doc') or {}
    hid = lambda s: (d(s).get('html_opacity') == 0 or d(s).get('body_opacity') == 0 or d(s).get('html_vis') == 'hidden' or d(s).get('body_vis') == 'hidden')
    lock = lambda s: bool(d(s).get('scroll_lock'))
    ok_ov = lambda o: not AD_CELL.search(o.get('k') or '') and not CONSENT.search(o.get('text') or '')
    ov = lambda s: max([o['area'] for o in (s.get('overlays') or []) if ok_ov(o)] + [0])
    fires_hide = hid(b) and not hid(u1) and not hid(u2)
    fires_lock = lock(b) and not lock(u1) and not lock(u2) and not any(CONSENT.search(o.get('text') or '') for o in (b.get('overlays') or []))
    fires_ov = ov(b) >= 0.3 and max(ov(u1), ov(u2)) < 0.15
    return fires_hide or fires_lock or fires_ov, {'wall': False, 'hidden': fires_hide, 'scroll_lock': fires_lock, 'overlay': fires_ov,
                                                   'overlay_k': [o['k'] for o in (b.get('overlays') or []) if o['area'] >= 0.3 and ok_ov(o)][:3]}


def t_placeholder(u1, u2, b, blocked):
    p = lambda s: [k for k in ((s.get('placeholders') or {}).get('k') or []) if not AD_CELL.search(k)]
    n = lambda s: (s.get('placeholders') or {}).get('n', 0)
    # the key list is capped; scale the count by the non-ad share of the listed keys
    eff = lambda s: n(s) * (len(p(s)) / len((s.get('placeholders') or {}).get('k') or [1])) if (s.get('placeholders') or {}).get('k') else n(s)
    d = eff(b) - max(eff(u1), eff(u2))
    return d >= 2, {'placeholders+': round(d, 1), 'k': p(b)[:4]}


def t_embeds(u1, u2, b, blocked):
    hv = lambda s: {f['host'] for f in (s.get('iframes') or []) if f.get('vis') and f.get('host') and f.get('w', 0) >= 100
                    and not AD_CELL.search(f.get('k') or '') and not AD_HOST.search(f['host'])}
    base = (hv(u1) & hv(u2)) - set(blocked)
    lost = base - hv(b)
    return bool(lost), {'lost': sorted(lost)[:8]}


TESTS = [('V_blank', t_blank), ('V_layout', t_layout), ('C_content', t_content), ('M_images', t_images),
         ('M_media', t_media), ('V_fonts', t_fonts), ('G_gate', t_gate), ('L_placeholder', t_placeholder),
         ('P_perf', t_perf), ('M_embeds', t_embeds)]

# F_func: element keys that are not page function
FUNC_SKIP = re.compile(r'^(body|html)\|', re.I)

def func_case_ok(c, blocked):
    k = c.get('key') or ''
    if c['kind'] == 'link':
        return not ats(c.get('href') or '', blocked)
    if FUNC_SKIP.search(k) or AD_CELL.search(k):
        return False
    if c.get('who') and ats(c['who'], blocked):  # element made by an ATS script: its own UI
        return False
    return True

# not breakage on their own: timing variance and loaders that the manual check found mostly noise
WEAK = {'P_perf', 'L_placeholder'}

def vanilla_popup(u1, u2, b):
    """a large overlay shows in an unblocked visit and not in the candidate (promo / paywall / consent
    popup that blocking removed): layout, pixel and text differences then describe the popup"""
    ov = lambda s: max([o['area'] for o in ((s or {}).get('overlays') or [])] + [0])
    return max(ov(u1), ov(u2)) >= 0.3 and ov(b) < 0.15
