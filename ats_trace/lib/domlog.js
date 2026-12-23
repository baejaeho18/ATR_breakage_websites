// DOM life log for a few target elements (facade pilot). Injected at document start with
// window.__ATR_KEYS__ set. Keys use the same form as the interaction probe (hooks.js elKey):
// tag|id|first class|direct text.
// For each key: when it first appears (and whether the HTML parser inserted it), when it is
// removed or hidden, and the last good snapshot (outerHTML, box, parent) so a facade can be
// put back in its place.
(() => {
  const KEYS = new Set(window.__ATR_KEYS__ || []);
  if (!KEYS.size || window.__atrDom) return;
  const T0 = performance.now();
  const now = () => Math.round(performance.now() - T0);
  const TAGS = new Set([...KEYS].map((k) => k.split('|')[0]));
  const keyOf = (el) => {
    const tag = el.tagName.toLowerCase();
    // body/html: one per document; their class and direct text nodes change when scripts are blocked
    // (the old key put one space per empty text node, so a blocked script made "the same body" unfindable)
    if (tag === 'body' || tag === 'html') return `${tag}|||`;
    const tx = [...el.childNodes].filter((c) => c.nodeType === 3).map((c) => c.textContent.trim()).filter(Boolean).join(' ').slice(0, 60);
    const cls = typeof el.className === 'string' && el.className ? el.className.trim().slice(0, 80) : '';
    return `${tag}|${el.id ? String(el.id).slice(0, 80) : ''}|${cls.split(/\s+/)[0] || ''}|${tx}`;
  };
  const log = {}; // key -> entry
  const refs = new Map(); // key -> WeakRef(element)
  const pathOf = (el) => {
    const p = [];
    for (let e = el; e && e.nodeType === 1 && p.length < 6; e = e.parentElement) p.push(e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + (typeof e.className === 'string' && e.className.trim() ? '.' + e.className.trim().split(/\s+/)[0] : ''));
    return p.join(' < ');
  };
  const visible = (el) => {
    if (!el.isConnected) return false;
    const r = el.getBoundingClientRect(); const cs = getComputedStyle(el);
    return r.width >= 4 && r.height >= 4 && cs.display !== 'none' && cs.visibility !== 'hidden' && +cs.opacity > 0.05;
  };
  const snap = (k, el) => {
    const e = log[k];
    if (!el.isConnected) return;
    if (!visible(el)) { if (e.shown_ms != null && e.hidden_ms == null) e.hidden_ms = now(); return; }
    if (e.shown_ms == null) e.shown_ms = now();
    e.hidden_ms = null;
    const r = el.getBoundingClientRect();
    e.snap = { at: now(), html: el.outerHTML.slice(0, 6000), rect: [Math.round(r.x + scrollX), Math.round(r.y + scrollY), Math.round(r.width), Math.round(r.height)], path: pathOf(el.parentElement) };
    e.parent = new WeakRef(el.parentElement); e.next = el.nextSibling ? new WeakRef(el.nextSibling) : null;
  };
  const seen = (el) => {
    let k; try { k = keyOf(el); } catch (err) { return; }
    if (!KEYS.has(k) || el.hasAttribute('data-atr-facade')) return;
    const old = refs.get(k) && refs.get(k).deref();
    if (old === el) return;
    refs.set(k, new WeakRef(el));
    if (!log[k]) log[k] = { first_ms: now(), parser: document.readyState === 'loading', n_added: 0 };
    log[k].n_added += 1; log[k].removed_ms = null;
    setTimeout(() => snap(k, el), 0);
  };
  const scan = (n) => {
    if (n.nodeType !== 1) return;
    if (TAGS.has(n.tagName.toLowerCase())) seen(n);
    for (const t of TAGS) for (const el of n.getElementsByTagName(t)) seen(el);
  };
  const mo = new MutationObserver((ms) => {
    for (const m of ms) {
      if (m.type === 'childList') for (const n of m.addedNodes) scan(n);
      else if (m.target.nodeType === 1 && TAGS.has(m.target.tagName.toLowerCase())) seen(m.target);
    }
  });
  mo.observe(document, { subtree: true, childList: true, attributes: true, attributeFilter: ['class', 'id'] });
  const poll = () => {
    for (const [k, w] of refs) {
      const el = w.deref(); const e = log[k];
      if (!el || !el.isConnected) { if (e.removed_ms == null) e.removed_ms = now(); continue; }
      snap(k, el);
    }
  };
  const iv = setInterval(poll, 400);
  setTimeout(() => clearInterval(iv), 60000);

  // --- facade / hold / swap (driven by the crawler) ---------------------------------
  const facades = new Map(); // key -> element
  const held = []; // {key, t}
  const findReal = (k) => {
    for (const el of document.getElementsByTagName(k.split('|')[0])) if (!el.closest('[data-atr-facade]') && keyOf(el) === k && visible(el)) return el;
    return null;
  };
  const strip = (root) => {
    for (const el of [root, ...root.querySelectorAll('*')]) {
      for (const a of [...el.attributes]) if (/^on/i.test(a.name)) el.removeAttribute(a.name);
      if (/^(script|iframe|object|embed)$/i.test(el.tagName)) el.remove();
    }
  };
  // install a facade for every key that is not currently visible; returns per-key source
  window.__atrFacade = () => {
    poll();
    const out = {};
    for (const k of KEYS) {
      if (findReal(k)) { out[k] = 'present'; continue; }
      const e = log[k];
      const off = window.__ATR_SNAP__ && window.__ATR_SNAP__[k];
      if ((!e || !e.snap) && off && off.html) {
        // offline facade: snapshot from an earlier vanilla visit (site rule cache / our crawl)
        const tpl = document.createElement('template'); tpl.innerHTML = off.html;
        const f = tpl.content.firstElementChild;
        if (!f) { out[k] = 'offline_empty'; continue; }
        strip(f); f.setAttribute('data-atr-facade', k);
        const seg = (off.path || '').split(' < ')[0] || '';
        let parent = null;
        try {
          const m = seg.match(/^([a-z0-9-]+)(?:#([^.]+))?(?:\.(.+))?$/i);
          if (m) {
            const sel = m[1] + (m[2] ? '#' + CSS.escape(m[2]) : '') + (m[3] ? '.' + CSS.escape(m[3]) : '');
            parent = [...document.querySelectorAll(sel)].find((x) => visible(x)) || document.querySelector(sel);
          }
        } catch (err) { parent = null; }
        if (parent && parent !== document.documentElement && !(parent === document.body && seg.indexOf('body') !== 0)) { parent.appendChild(f); out[k] = 'offline_in_place'; }
        else {
          const [x, y, w, h] = off.rect || [0, 0, 0, 0];
          Object.assign(f.style, { position: 'absolute', left: x + 'px', top: y + 'px', width: w + 'px', height: h + 'px', zIndex: 2147483000, margin: 0 });
          document.body.appendChild(f); out[k] = 'offline_overlay';
        }
        facades.set(k, f);
        const fr = f.getBoundingClientRect();
        (window.__atrFacadeInfo = window.__atrFacadeInfo || {})[k] = { rect: [Math.round(fr.x + scrollX), Math.round(fr.y + scrollY), Math.round(fr.width), Math.round(fr.height)], vanilla: off.rect };
        if (fr.width < 4 || fr.height < 4) out[k] += '_invisible';
        continue;
      }
      if (!e || !e.snap) { out[k] = e ? 'seen_never_visible' : 'never_seen'; continue; }
      const parent = e.parent && e.parent.deref();
      const tpl = document.createElement('template'); tpl.innerHTML = e.snap.html;
      const f = tpl.content.firstElementChild;
      if (!f) { out[k] = 'snapshot_empty'; continue; }
      strip(f); f.setAttribute('data-atr-facade', k);
      if (parent && parent.isConnected) {
        const nx = e.next && e.next.deref();
        parent.insertBefore(f, nx && nx.parentNode === parent ? nx : null);
        out[k] = 'snapshot_in_place';
      } else {
        // parent gone too: absolute overlay at the old box
        const [x, y, w, h] = e.snap.rect;
        Object.assign(f.style, { position: 'absolute', left: x + 'px', top: y + 'px', width: w + 'px', height: h + 'px', zIndex: 2147483000, margin: 0 });
        document.body.appendChild(f);
        out[k] = 'snapshot_overlay';
      }
      facades.set(k, f);
      const fr = f.getBoundingClientRect();
      if (fr.width < 4 || fr.height < 4) out[k] += '_invisible';
    }
    return out;
  };
  // hold: clicks on a facade or on a target element are held (not delivered) until swap
  let holding = false;
  const onHold = (ev) => {
    if (!holding) return;
    const t = ev.target && ev.target.closest ? ev.target : null;
    if (!t) return;
    const f = t.closest('[data-atr-facade]');
    let k = f ? f.getAttribute('data-atr-facade') : null;
    if (!k) for (let e = t; e && e.nodeType === 1; e = e.parentElement) { const kk = keyOf(e); if (KEYS.has(kk)) { k = kk; break; } }
    if (!k) return;
    ev.preventDefault(); ev.stopImmediatePropagation();
    if (ev.type === 'click') held.push({ key: k, t: now(), facade: !!f, trusted: ev.isTrusted });
  };
  for (const ty of ['pointerdown', 'mousedown', 'pointerup', 'mouseup', 'click']) window.addEventListener(ty, onHold, true);
  window.__atrHold = (on) => { holding = on; return held.length; };
  // where the user would click: centre of the facade or the real element, in viewport coords
  window.__atrTarget = (k) => {
    const el = facades.get(k) || findReal(k);
    if (!el) return null;
    el.scrollIntoView({ block: 'center' });
    const r = el.getBoundingClientRect();
    const x = r.x + r.width / 2; const y = r.y + r.height / 2;
    const top = document.elementFromPoint(x, y);
    return { x, y, facade: facades.has(k), covered: !!top && top !== el && !el.contains(top) };
  };
  // swap: if the real element is back, remove the facade; report what to replay
  window.__atrSwap = () => {
    poll(); holding = false;
    const out = {};
    for (const k of KEYS) {
      const real = findReal(k); const f = facades.get(k);
      if (real) { if (f) f.remove(); out[k] = { real: true, had_facade: !!f, held: held.filter((h) => h.key === k).length, real_first_ms: log[k] && log[k].first_ms }; } else out[k] = { real: false, had_facade: !!f, held: held.filter((h) => h.key === k).length };
    }
    return out;
  };
  window.__atrReplay = (k) => { const el = findReal(k); return el && window.__atsTrace ? window.__atsTrace.probeEl(el, k) : Promise.resolve({ key: k, found: false }); };
  window.__atrDom = () => {
    poll();
    const o = {};
    for (const [k, e] of Object.entries(log)) o[k] = { first_ms: e.first_ms, parser: e.parser, n_added: e.n_added, shown_ms: e.shown_ms, hidden_ms: e.hidden_ms, removed_ms: e.removed_ms, snap_at: e.snap && e.snap.at, snap_len: e.snap && e.snap.html.length, rect: e.snap && e.snap.rect, path: e.snap && e.snap.path, html: e.snap && e.snap.html };
    return { t: now(), keys: [...KEYS], log: o, held: held.slice(), facade_info: window.__atrFacadeInfo || null };
  };
})();
