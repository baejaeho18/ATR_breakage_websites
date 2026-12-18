"""Commit-based link navigation (2026-12-18 fix).
The crawler waited for the new page's 'load' event (5 s). Neutralized/blocked pages often load slowly, so a click that
did navigate was counted as dead. A link now counts as working if the URL changed at all within the window:
either 'navigated' was true, or the URL read right after the wait ('to') differs from the start URL."""


def norm(u):
    return (u or '').split('#')[0].rstrip('/')


def annotate(d):
    if not d:
        return d
    l = (d.get('probe') or {}).get('link')
    if l and l.get('found'):
        start = (d.get('nav') or {}).get('final_url') or d.get('url')
        l['navigated_load'] = l.get('navigated')
        l['navigated'] = bool(l.get('navigated') or (l.get('to') and norm(l['to']) != norm(start)))
        l['nav_ms'] = None  # load-based time is not comparable with commit-based; drop the slow rule
    return d
