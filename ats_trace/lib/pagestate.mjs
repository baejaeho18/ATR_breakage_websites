// Page-state capture for every breakage kind that is not an interaction:
// visual/layout, content, media, embeds, fonts, overlays/scroll lock,
// loading placeholders, paint/layout timing, storage and error pages.
// Evaluated in the main frame with page.evaluate(PAGE_STATE, opts).
// Everything is bounded so one call stays well under a second on large pages.
export const PAGE_STATE = async (o) => {
  const t0 = performance.now();
  const W = innerWidth, H = innerHeight;
  const out = { t: Math.round(t0), url: location.href.slice(0, 300), title: (document.title || '').slice(0, 120), ready: document.readyState };
  const de = document.documentElement, body = document.body;
  const cs = (el) => { try { return getComputedStyle(el); } catch (e) { return null; } };
  const key = (el) => {
    if (!el || el.nodeType !== 1) return null;
    const c = typeof el.className === 'string' ? el.className.trim().split(/\s+/).slice(0, 2).join('.') : '';
    return el.tagName.toLowerCase() + (el.id ? '#' + el.id.slice(0, 40) : '') + (c ? '.' + c.slice(0, 60) : '');
  };
  const visible = (el) => {
    const r = el.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) return null;
    const s = cs(el);
    if (!s || s.visibility === 'hidden' || s.display === 'none' || +s.opacity === 0) return null;
    return r;
  };
  try {
    // --- document / page-level gates (anti-flicker, scroll lock, error page)
    const hs = cs(de), bs = body ? cs(body) : null;
    out.doc = {
      scroll_h: de.scrollHeight, scroll_w: de.scrollWidth, vw: W, vh: H,
      html_opacity: hs ? +hs.opacity : null, body_opacity: bs ? +bs.opacity : null,
      html_vis: hs && hs.visibility, body_vis: bs && bs.visibility,
      scroll_lock: !!((hs && /hidden|clip/.test(hs.overflowY || hs.overflow)) || (bs && (/hidden|clip/.test(bs.overflowY || bs.overflow) || bs.position === 'fixed'))),
      hide_class: /async-hide|anti-flicker|optimize-loading|at-hide|vwo_loaded|_vis_opt/i.test(de.className + ' ' + (body ? body.className : '')),
      error_page: /access denied|forbidden|not found|404|500|error|blocked|captcha|attention required/i.test(document.title || ''),
    };
    // --- element inventory (bounded)
    const all = body ? body.getElementsByTagName('*') : [];
    const N = Math.min(all.length, o.maxEls || 6000);
    let vis = 0;
    const tags = {};
    for (let i = 0; i < N; i++) { const el = all[i]; if (el.getClientRects().length) vis++; }
    for (const t of ['a', 'button', 'input', 'select', 'textarea', 'form', 'img', 'picture', 'video', 'audio', 'iframe', 'canvas', 'svg', 'nav', 'header', 'footer', 'main', 'article', 'section', 'h1', 'h2', 'h3', 'li', 'table', 'ins'])
      tags[t] = document.getElementsByTagName(t).length;
    out.els = { total: all.length, sampled: N, rendered: vis, tags };
    // --- text content: length and hashed visible text blocks (for content diff)
    const txt = body ? (body.innerText || '') : '';
    out.text_len = txt.length;
    const h = (s) => { let x = 2166136261; for (let i = 0; i < s.length; i++) { x ^= s.charCodeAt(i); x = Math.imul(x, 16777619); } return (x >>> 0).toString(36); };
    const blocks = [...new Set(txt.split('\n').map((s) => s.trim()).filter((s) => s.length >= 25))];
    out.text_blocks = blocks.slice(0, 600).map(h);
    out.text_blocks_n = blocks.length;
    out.headings = [...document.querySelectorAll('h1,h2,h3')].slice(0, 30).map((e) => (e.innerText || '').trim().slice(0, 60)).filter(Boolean);
    // --- images (broken, loaded, in viewport, lazy placeholders)
    const imgs = [...document.images].slice(0, 1500);
    const im = { n: document.images.length, loaded: 0, broken: 0, pending: 0, in_view: 0, in_view_broken: 0, broken_src: [] };
    for (const g of imgs) {
      const r = g.getBoundingClientRect(); const iv = r.bottom > 0 && r.top < H && r.width > 4 && r.height > 4;
      if (iv) im.in_view++;
      if (!g.complete) im.pending++;
      else if (g.naturalWidth > 0) im.loaded++;
      else if (g.currentSrc || g.getAttribute('src')) { im.broken++; if (iv) im.in_view_broken++; if (im.broken_src.length < 15) im.broken_src.push((g.currentSrc || g.src || '').slice(0, 200)); }
    }
    out.images = im;
    // --- background images & icon fonts are covered by fonts + screenshot; fonts here
    try {
      const ff = [...document.fonts];
      out.fonts = { n: ff.length, loaded: ff.filter((f) => f.status === 'loaded').length, error: ff.filter((f) => f.status === 'error').length, error_fam: [...new Set(ff.filter((f) => f.status === 'error').map((f) => f.family))].slice(0, 10) };
    } catch (e) { out.fonts = null; }
    // --- embeds (iframes): which exist, how big, visible
    out.iframes = [...document.querySelectorAll('iframe')].slice(0, 60).map((f) => {
      const r = f.getBoundingClientRect(); let host = ''; try { host = new URL(f.src, location.href).host; } catch (e) { /* ignore */ }
      return { host, k: key(f), w: Math.round(r.width), h: Math.round(r.height), vis: !!visible(f) };
    });
    // --- media: does it have data / can it play
    out.media = [...document.querySelectorAll('video,audio')].slice(0, 30).map((m) => ({ k: key(m), rs: m.readyState, ns: m.networkState, err: m.error ? m.error.code : 0, src: (m.currentSrc || '').slice(0, 150), paused: m.paused, w: Math.round(m.getBoundingClientRect().width) }));
    // --- overlays: fixed/sticky elements covering a large viewport share
    const ov = [];
    for (let i = 0; i < N && ov.length < 12; i++) {
      const el = all[i]; const s = cs(el);
      if (!s || (s.position !== 'fixed' && s.position !== 'sticky')) continue;
      const r = visible(el); if (!r) continue;
      const a = (Math.max(0, Math.min(r.right, W) - Math.max(r.left, 0)) * Math.max(0, Math.min(r.bottom, H) - Math.max(r.top, 0))) / (W * H);
      if (a >= 0.05) ov.push({ k: key(el), area: +a.toFixed(3), z: s.zIndex, text: (el.innerText || '').trim().slice(0, 80) });
    }
    out.overlays = ov;
    // --- loading placeholders that are still visible (spinners/skeletons)
    let spin = 0; const spinK = [];
    for (const el of document.querySelectorAll('[class*="spinner" i],[class*="loading" i],[class*="loader" i],[class*="skeleton" i],[class*="placeholder" i],[aria-busy="true"]')) {
      if (spin > 200) break; if (visible(el)) { spin++; if (spinK.length < 8) spinK.push(key(el)); }
    }
    out.placeholders = { n: spin, k: spinK };
    // --- layout fingerprint: element at each grid point of the viewport
    const GX = 12, GY = 8, grid = [];
    let blank = 0;
    for (let y = 0; y < GY; y++) for (let x = 0; x < GX; x++) {
      const el = document.elementFromPoint((x + 0.5) * W / GX, (y + 0.5) * H / GY);
      const k = key(el); grid.push(k);
      if (!el || el === body || el === de) blank++;
    }
    out.grid = grid;
    out.blank_ratio = +(blank / (GX * GY)).toFixed(3);
    // --- timing: paint, LCP, CLS, navigation timing
    const paint = {}; for (const p of performance.getEntriesByType('paint')) paint[p.name] = Math.round(p.startTime);
    const nav = performance.getEntriesByType('navigation')[0];
    const buf = (type) => new Promise((res) => {
      try { const po = new PerformanceObserver((l) => { res(l.getEntries()); po.disconnect(); }); po.observe({ type, buffered: true }); setTimeout(() => res([]), 150); } catch (e) { res([]); }
    });
    const [lcp, ls] = await Promise.all([buf('largest-contentful-paint'), buf('layout-shift')]);
    const last = lcp[lcp.length - 1];
    out.perf = {
      fcp: paint['first-contentful-paint'] || null,
      lcp: last ? Math.round(last.startTime) : null, lcp_el: last && last.element ? key(last.element) : null,
      cls: +ls.filter((e) => !e.hadRecentInput).reduce((a, e) => a + e.value, 0).toFixed(4),
      dcl: nav ? Math.round(nav.domContentLoadedEventEnd) : null, load: nav ? Math.round(nav.loadEventEnd) : null,
      res_n: performance.getEntriesByType('resource').length,
    };
    // --- state that features rely on
    let ls_n = null; try { ls_n = localStorage.length; } catch (e) { /* ignore */ }
    out.storage = { cookies: document.cookie ? document.cookie.split(';').length : 0, local: ls_n };
  } catch (e) {
    out.err = String(e && e.message).slice(0, 200);
  }
  out.cost_ms = Math.round(performance.now() - t0);
  return out;
};
