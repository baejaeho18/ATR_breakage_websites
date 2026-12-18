// Real-time facade (mode `rtf`, 2026-12-18). No earlier visit, no snapshot: the stand-in is
// built from what the blocked visit itself shows.
//   1. blocked-request trace: DOM nodes whose src / data-src is a blocked URL (iframe, img,
//      script, embed); the script tag's slot is the element the script was meant to fill
//   2. dependency trace: calls site code queued for blocked ATS (googletag.cmd, adsbygoogle,
//      apstag) are replayed against a recording proxy (no ATS code runs, nothing is sent) to
//      learn which DOM slot each call targets and at what size
//   3. DOM links: containers ATS was supposed to fill (ins.adsbygoogle, gpt divs, empty
//      [data-ad*] boxes) and content an ATS-loaded helper was supposed to reveal
//      (lazy images: data-src / data-srcset / data-bg with no real src)
// Each hole gets: a reserved, neutral box of the size the trace gives (keeps the layout the
// page was designed for), or, for lazy content whose real URL is in the DOM, the content itself.
(() => {
  const R = (window.__atrRTF = { calls: [] });
  // recording proxy: chainable, records the path of calls and their arguments
  const rec = (path) => new Proxy(function () {}, {
    get: (t, k) => (k === 'then' ? undefined : k === Symbol.toPrimitive ? () => '' : rec(path + '.' + String(k))),
    apply: (t, th, args) => { if (R.calls.length < 400) R.calls.push({ f: path, a: args.map((x) => (typeof x === 'function' ? '[fn]' : x)).slice(0, 4) }); return rec(path + '()'); },
  });
  R.replay = () => {
    const out = { gpt: 0, ads: 0, aps: 0, err: 0 };
    const g = window.googletag;
    if (g && Array.isArray(g.cmd)) {
      const real = window.googletag; const fake = rec('googletag');
      window.googletag = fake;
      for (const fn of g.cmd.slice(0, 200)) { if (typeof fn === 'function') { try { fn(); out.gpt++; } catch (e) { out.err++; } } }
      window.googletag = real;
    }
    if (Array.isArray(window.adsbygoogle)) out.ads = window.adsbygoogle.length;
    if (window.apstag && Array.isArray(window.apstag._Q)) out.aps = window.apstag._Q.length;
    return out;
  };
  R.run = (blocked) => {
    const t0 = performance.now();
    const B = new Set(blocked.map((u) => u.split('#')[0]));
    const isB = (u) => !!u && (B.has(u.split('#')[0]) || [...B].some((b) => b.length > 30 && u.startsWith(b.slice(0, 200))));
    const stat = { replay: R.replay(), holes: 0, boxes: 0, lazy: 0, by: {} };
    const W = document.documentElement.clientWidth;
    const done = new WeakSet();
    const bump = (k) => (stat.by[k] = (stat.by[k] || 0) + 1);
    const sizeOf = (el) => { const r = el.getBoundingClientRect(); return [r.width, r.height]; };
    const pick = (sizes, maxW) => {
      // googletag sizes: [w,h] | [[w,h],...] | 'fluid'
      const L = Array.isArray(sizes) && typeof sizes[0] === 'number' ? [sizes] : (Array.isArray(sizes) ? sizes.filter((s) => Array.isArray(s) && typeof s[0] === 'number') : []);
      const fit = L.filter((s) => s[0] <= maxW + 1).sort((a, b) => b[0] * b[1] - a[0] * a[1]);
      return fit[0] || null;
    };
    const box = (host, w, h, why, mode) => {
      if (!host || done.has(host) || !(h >= 20)) return false;
      const [cw, ch] = sizeOf(host);
      if (ch >= h - 4 && host.children.length) return false; // already holds its space
      done.add(host);
      const d = document.createElement('div');
      d.className = 'atr-rtf';
      d.setAttribute('data-atr-why', why);
      d.style.cssText = `display:block;box-sizing:border-box;width:${w ? Math.min(w, Math.max(cw, w)) + 'px' : '100%'};max-width:100%;height:${h}px;margin:0 auto;background:#f3f4f5;border:1px solid #e3e5e7;border-radius:4px`;
      if (mode === 'replace') host.replaceWith(d); else host.appendChild(d);
      stat.boxes++; bump(why);
      return true;
    };
    // (2) dependency trace: googletag slots
    for (const c of R.calls) {
      if (/\.defineSlot$/.test(c.f) || /\.defineOutOfPageSlot$/.test(c.f)) {
        const id = c.a[2] || c.a[1]; if (typeof id !== 'string') continue;
        const el = document.getElementById(id); if (!el) continue;
        if (!el.getClientRects().length && getComputedStyle(el).display === 'none') continue;
        stat.holes++;
        const s = pick(c.a[1], el.parentElement ? el.parentElement.getBoundingClientRect().width || W : W);
        if (s) box(el, s[0], s[1], 'gpt_slot');
      }
    }
    // (3) DOM links: adsense ins, size-declared ad containers
    for (const el of document.querySelectorAll('ins.adsbygoogle')) {
      stat.holes++;
      const st = el.style; let w = parseInt(st.width) || parseInt(el.getAttribute('data-ad-width')) || 0; let h = parseInt(st.height) || parseInt(el.getAttribute('data-ad-height')) || 0;
      if (!h) { const f = el.getAttribute('data-ad-format') || ''; h = /horizontal/.test(f) ? 90 : /vertical/.test(f) ? 600 : /rectangle/.test(f) ? 250 : 0; }
      if (!h && el.parentElement) h = parseInt(getComputedStyle(el.parentElement).minHeight) || 0;
      if (h) { el.style.display = 'block'; box(el, w || 0, h, 'adsense_ins'); }
    }
    // (1) blocked-request trace: nodes whose src is a blocked URL
    for (const el of document.querySelectorAll('iframe[src],img[src],embed[src],object[data],script[src]')) {
      const u = el.src || el.getAttribute('data') || '';
      if (!isB(u)) continue;
      stat.holes++;
      if (el.tagName === 'SCRIPT') {
        // a blocked script placed inside the body: its parent is the slot it meant to fill
        const p = el.parentElement;
        if (!p || p === document.head || p === document.body || p === document.documentElement) continue;
        const h = parseInt(p.getAttribute('height') || p.style.minHeight || p.style.height || p.getAttribute('data-height') || '') || 0;
        const w = parseInt(p.getAttribute('width') || p.style.width || p.getAttribute('data-width') || '') || 0;
        if (h) box(p, w, h, 'script_slot');
        continue;
      }
      const w = parseInt(el.getAttribute('width')) || 0; const h = parseInt(el.getAttribute('height')) || 0;
      const [cw, ch] = sizeOf(el);
      if (ch >= 20 && el.tagName !== 'IMG') continue; // frame keeps its box (empty but sized)
      if (h >= 20 && h < 2000) { box(el, w, h, 'blocked_' + el.tagName.toLowerCase(), 'replace'); continue; }
      if (el.tagName === 'IMG' && !done.has(el)) {
        // no declared size: the CSS box if it has one, else take the broken-image icon away
        if (ch >= 20 && cw >= 20) box(el, cw, ch, 'blocked_img_css', 'replace');
        else { el.style.display = 'none'; done.add(el); bump('hide_img'); }
      }
    }
    // lazy content an ATS-carried loader should have revealed: real URL is in the DOM
    for (const im of document.querySelectorAll('img[data-src],img[data-lazy-src],img[data-original],img[data-srcset],source[data-srcset]')) {
      const real = im.getAttribute('data-src') || im.getAttribute('data-lazy-src') || im.getAttribute('data-original');
      const cur = im.getAttribute('src') || '';
      if (im.tagName === 'SOURCE') { if (!im.getAttribute('srcset')) { im.setAttribute('srcset', im.getAttribute('data-srcset')); stat.lazy++; } continue; }
      if (im.getAttribute('data-srcset') && !im.getAttribute('srcset')) im.setAttribute('srcset', im.getAttribute('data-srcset'));
      if (real && !isB(real) && (cur === '' || cur.startsWith('data:') || /blank|placeholder|spacer|lazy|1x1|pixel|transparent/i.test(cur)) && real !== cur) { im.src = real; stat.lazy++; }
      im.classList.add('lazyloaded'); im.style.opacity = im.style.opacity === '0' ? '1' : im.style.opacity;
    }
    for (const el of document.querySelectorAll('[data-bg],[data-background-image],[data-bg-src]')) {
      const u = el.getAttribute('data-bg') || el.getAttribute('data-background-image') || el.getAttribute('data-bg-src');
      if (u && !isB(u) && !el.style.backgroundImage) { el.style.backgroundImage = `url("${u}")`; stat.lazy++; }
    }
    stat.ms = Math.round((performance.now() - t0) * 10) / 10;
    return stat;
  };
})();
