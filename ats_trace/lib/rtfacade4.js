// Real-time facade v4 (2026-12-18 night). Same inputs as v2 (this visit only: blocked
// requests, queued ATS calls, DOM links), but every hole is first classified:
//   ATS     the hole was ATS content (ad slot, ad frame, ad image). It should stay empty.
//           Action: tidy. Hide the blocked frame/image and collapse the empty ad container
//           (and empty ad wrappers up to 3 levels, with their "Advertisement" labels).
//   benign  the hole was the site's own content that an ATS carried. It should come back.
//           Action by carrier: lazy media -> set the real URL from data-*; <noscript>
//           fallback next to the blocked script -> insert it; video id in the container ->
//           thumbnail; otherwise a sized "loading" box (content only via neutralised
//           execution / patch). Non-ATS tags of a blocked tag manager are injected by the
//           crawler (crawl.mjs, RTF_V4), not here.
// Evidence used to classify: ad markers on the element or 3 ancestors (id/class/data-ad*,
// gpt div, ins.adsbygoogle), IAB ad size, the category of the matching filter rule
// (ads vs tracking), and the kind of resource blocked.
(() => {
  const R = (window.__atrRTF = { calls: [] });
  const rec = (path) => new Proxy(function () {}, {
    get: (t, k) => (k === 'then' ? undefined : k === Symbol.toPrimitive ? () => '' : rec(path + '.' + String(k))),
    apply: (t, th, args) => { if (R.calls.length < 400) R.calls.push({ f: path, a: args.map((x) => (typeof x === 'function' ? '[fn]' : x)).slice(0, 4) }); return rec(path + '()'); },
  });
  R.replay = () => {
    const out = { gpt: 0, err: 0 };
    const g = window.googletag;
    if (g && Array.isArray(g.cmd)) {
      const real = window.googletag; window.googletag = rec('googletag');
      for (const fn of g.cmd.slice(0, 200)) { if (typeof fn === 'function') { try { fn(); out.gpt++; } catch (e) { out.err++; } } }
      window.googletag = real;
    }
    return out;
  };
  const AD_RE = /(^|[\s_\-])(ad|ads|adv|advert\w*|adslot\w*|adunit\w*|adbox|adwrap\w*|banner\w*|sponsor\w*|dfp|gpt|adsense|taboola|outbrain|teads|mgid|prebid|mrec|leaderboard|skyscraper|billboard|commercial|werbung|anzeige|publicidad|pub)([\s_\-]|\d|$)|div-gpt-ad|google_ads|ad-slot|ad_slot|adslot|ad-container|adcontainer/i;
  const LABEL_RE = /^\s*(advertisement|advertising|ad|ads|sponsored|anzeige|werbung|publicidad|publicité|pubblicità|reklama|reklame|annonce|광고|広告|реклама)\s*$/i;
  const IAB = new Set(['300x250', '728x90', '160x600', '300x600', '320x50', '970x250', '336x280', '970x90', '468x60', '320x100', '300x50', '120x600', '250x250', '200x200', '980x120', '930x180', '300x1050', '970x66', '320x480']);
  const marks = (el) => { const s = ((el.id || '') + ' ' + (typeof el.className === 'string' ? el.className : (el.getAttribute && el.getAttribute('class')) || '')); if (AD_RE.test(s)) return true; for (const a of el.attributes || []) if (/^data-(ad|ads|adslot|ad-unit|google-query-id|freestar|aps)/i.test(a.name)) return true; return el.tagName === 'INS' && /adsbygoogle/.test(el.className); };
  const adAround = (el) => { for (let e = el, i = 0; e && i < 4 && e !== document.body; e = e.parentElement, i++) if (marks(e)) return true; return false; };
  const vis = (el) => { const r = el.getBoundingClientRect(); if (r.width < 20 || r.height < 20) return false; const cs = getComputedStyle(el); return cs.display !== 'none' && cs.visibility !== 'hidden' && cs.opacity !== '0'; };
  // does the element show anything but ad labels? (text, loaded media of a non-blocked host)
  const content = (el, isB) => {
    const t = (el.innerText || '').split('\n').map((x) => x.trim()).filter((x) => x && !LABEL_RE.test(x)).join(' ');
    if (t.length > 2) return true;
    for (const m of el.querySelectorAll('img,video,iframe,svg,canvas')) { if (!vis(m)) continue; const u = m.currentSrc || m.src || ''; if (m.tagName === 'IMG' && (!m.complete || !m.naturalWidth)) continue; if (u && isB(u)) continue; if (m.tagName === 'IFRAME' && (!u || u === 'about:blank')) continue; return true; }
    return false;
  };
  R.remnants = (isB) => {
    // visible things a user would read as ad debris: blocked frames/images, empty ad containers, lone ad labels
    let n = 0; const seen = new Set();
    for (const el of document.querySelectorAll('iframe,img,embed')) { const u = el.src || ''; if (u && isB(u) && vis(el)) { n++; seen.add(el); } }
    for (const el of document.querySelectorAll('[id],[class],ins')) { if (!marks(el) || !vis(el)) continue; const r = el.getBoundingClientRect(); if (r.height > 1500) continue; if ([...seen].some((s) => el.contains(s))) continue; if (!content(el, isB)) { n++; seen.add(el); } }
    return n;
  };
  R.run = (blockedList) => {
    const t0 = performance.now();
    const cat = new Map(blockedList.map((b) => [b.url.split('#')[0], b.category || '']));
    const keys = [...cat.keys()];
    const find = (u) => { if (!u) return null; const k = u.split('#')[0]; if (cat.has(k)) return k; return keys.find((b) => b.length > 30 && k.startsWith(b.slice(0, 200))) || null; };
    const isB = (u) => !!find(u);
    const stat = { replay: R.replay(), holes: 0, ats: 0, benign: 0, by: {}, lazy: 0, pre: { rem: R.remnants(isB), h: document.documentElement.scrollHeight }, ev: [] };
    const bump = (k) => (stat.by[k] = (stat.by[k] || 0) + 1);
    const done = new WeakSet();
    const note = (el, cls, why, act, extra) => { if (stat.ev.length < 60) { const r = el.getBoundingClientRect(); stat.ev.push({ cls, why, act, tag: el.tagName.toLowerCase(), id: (el.id || '').slice(0, 60), c: String(typeof el.className === 'string' ? el.className : '').slice(0, 80), w: Math.round(r.width), h: Math.round(r.height), ...extra }); } };
    const tidy = (el, why) => {
      // ATS hole: hide the remnant, then collapse empty ad wrappers upward (max 3 levels)
      if (done.has(el)) return; done.add(el); stat.ats++; bump('ats_' + why);
      el.style.setProperty('display', 'none', 'important');
      let p = el.parentElement;
      for (let i = 0; i < 3 && p && p !== document.body; i++, p = p.parentElement) {
        if (!marks(p) && i > 0) break;
        if (content(p, isB)) break;
        if (p.getBoundingClientRect().height > 1500) break;
        p.style.setProperty('display', 'none', 'important'); bump('ats_wrap');
      }
    };
    const loadingBox = (host, w, h, why) => {
      if (!host || done.has(host) || !(h >= 20)) return false;
      const r = host.getBoundingClientRect(); if (r.height >= h - 4 && host.children.length) return false;
      done.add(host);
      const d = document.createElement('div'); d.className = 'atr-rtf atr-loading'; d.setAttribute('data-atr-why', why);
      d.style.cssText = `display:block;box-sizing:border-box;width:${w ? w + 'px' : '100%'};max-width:100%;height:${h}px;margin:0 auto;background:#f3f4f5;border-radius:4px`;
      host.appendChild(d); bump('benign_box_' + why); return true;
    };
    const benign = (el, why, slot) => {
      if (done.has(el)) return; stat.benign++;
      // (a) <noscript> fallback next to the blocked script / in the slot
      const ns = [el.nextElementSibling, el.previousElementSibling, ...(slot ? slot.querySelectorAll('noscript') : [])].filter((x) => x && x.tagName === 'NOSCRIPT');
      for (const n of ns) {
        const tp = document.createElement('template'); tp.innerHTML = n.textContent || '';
        const good = [...tp.content.querySelectorAll('img[src],iframe[src],a[href]')].filter((x) => !isB(x.getAttribute('src') || x.getAttribute('href')) && !/1x1|pixel|track|beacon|facebook\.com\/tr|noscript\.gif/i.test(x.getAttribute('src') || ''));
        if (good.length && tp.content.textContent.trim().length + tp.content.querySelectorAll('img,iframe').length > 0) { const w = document.createElement('div'); w.className = 'atr-rtf atr-noscript'; w.appendChild(tp.content.cloneNode(true)); n.after(w); done.add(el); bump('benign_noscript'); return; }
      }
      // (b) video id in the container -> thumbnail
      const host = slot || el;
      const vid = host.closest && (host.closest('[data-video-id],[data-youtube-id],[data-ytid]') || host.querySelector('[data-video-id],[data-youtube-id],[data-ytid]'));
      const yid = vid && (vid.getAttribute('data-youtube-id') || vid.getAttribute('data-ytid') || (/^[\w-]{11}$/.test(vid.getAttribute('data-video-id') || '') ? vid.getAttribute('data-video-id') : ''));
      if (yid) { const im = document.createElement('img'); im.className = 'atr-rtf atr-thumb'; im.src = `https://i.ytimg.com/vi/${yid}/hqdefault.jpg`; im.style.cssText = 'display:block;width:100%;max-width:640px;aspect-ratio:16/9;object-fit:cover'; vid.appendChild(im); done.add(el); bump('benign_thumb'); return; }
      // (c) sized loading box when the slot declares a size
      const w = parseInt(host.getAttribute && (host.getAttribute('width') || host.style.width || host.getAttribute('data-width')) || '') || 0;
      const h = parseInt(host.getAttribute && (host.getAttribute('height') || host.style.minHeight || host.style.height || host.getAttribute('data-height')) || '') || parseInt(getComputedStyle(host).minHeight) || 0;
      if (h >= 20 && h < 2000 && loadingBox(host, w, h, why)) { done.add(el); return; }
      if (el.tagName === 'IMG' || el.tagName === 'IFRAME') { el.style.setProperty('visibility', 'hidden'); bump('benign_hidden_' + why); }
      else bump('benign_none_' + why);
    };
    // gpt slots and adsense units are ATS by definition
    for (const c of R.calls) {
      if (!/\.define(OutOfPage)?Slot$/.test(c.f)) continue;
      const id = c.a[2] || c.a[1]; if (typeof id !== 'string') continue;
      const el = document.getElementById(id); if (!el) continue; stat.holes++;
      if (!content(el, isB)) { note(el, 'ats', 'gpt_slot', 'tidy'); tidy(el, 'gpt_slot'); }
    }
    for (const el of document.querySelectorAll('ins.adsbygoogle')) { stat.holes++; if (!content(el, isB)) { note(el, 'ats', 'adsense', 'tidy'); tidy(el, 'adsense'); } }
    // blocked frames / images / embeds / in-body scripts
    for (const el of document.querySelectorAll('iframe[src],img[src],embed[src],script[src]')) {
      const k = find(el.src); if (!k || done.has(el)) continue; stat.holes++;
      const c = cat.get(k) || '';
      const r = el.getBoundingClientRect();
      const size = `${Math.round(r.width)}x${Math.round(r.height)}`; const decl = `${el.getAttribute('width') || ''}x${el.getAttribute('height') || ''}`;
      const slot = el.tagName === 'SCRIPT' ? el.parentElement : el;
      if (el.tagName === 'SCRIPT' && (!slot || slot === document.head || slot === document.body || slot === document.documentElement)) continue;
      if (el.tagName === 'SCRIPT' && /googletagmanager\.com|gtag\/js|tagmanager|tealium|segment\.com\/analytics|cdn\.matomo/.test(el.src)) { bump('loader_script'); continue; } // a tag manager is a loader, not a slot (its benign tags: crawler side)
      const ad = c === 'ads' || adAround(slot) || IAB.has(size) || IAB.has(decl);
      const ex = { host: (() => { try { return new URL(el.src).hostname; } catch (e) { return ''; } })(), rule: c };
      if (ad) { if (el.tagName === 'SCRIPT') { if (!content(slot, isB) && slot.getBoundingClientRect().height < 1500) { note(slot, 'ats', 'script_slot', 'tidy', ex); tidy(slot, 'script_slot'); } } else { note(el, 'ats', el.tagName.toLowerCase(), 'tidy', ex); tidy(el, el.tagName.toLowerCase()); } }
      else { note(slot, 'benign', el.tagName.toLowerCase(), 'fill', ex); benign(el, el.tagName.toLowerCase(), el.tagName === 'SCRIPT' ? slot : null); }
    }
    // benign lazy content whose loader was an ATS: the real URL is in the DOM
    for (const im of document.querySelectorAll('img[data-src],img[data-lazy-src],img[data-original],img[data-srcset],source[data-srcset]')) {
      if (adAround(im)) continue;
      const real = im.getAttribute('data-src') || im.getAttribute('data-lazy-src') || im.getAttribute('data-original');
      const cur = im.getAttribute('src') || '';
      if (im.tagName === 'SOURCE') { if (!im.getAttribute('srcset')) { im.setAttribute('srcset', im.getAttribute('data-srcset')); stat.lazy++; } continue; }
      if (im.getAttribute('data-srcset') && !im.getAttribute('srcset')) im.setAttribute('srcset', im.getAttribute('data-srcset'));
      if (real && !isB(real) && (cur === '' || cur.startsWith('data:') || /blank|placeholder|spacer|lazy|1x1|pixel|transparent/i.test(cur)) && real !== cur) { im.src = real; stat.lazy++; }
      im.classList.add('lazyloaded'); if (im.style.opacity === '0') im.style.opacity = '1';
    }
    for (const el of document.querySelectorAll('[data-bg],[data-background-image],[data-bg-src]')) {
      if (adAround(el)) continue;
      const u = el.getAttribute('data-bg') || el.getAttribute('data-background-image') || el.getAttribute('data-bg-src');
      if (u && !isB(u) && !el.style.backgroundImage) { el.style.backgroundImage = `url("${u}")`; stat.lazy++; }
    }
    stat.post = { rem: R.remnants(isB), h: document.documentElement.scrollHeight };
    stat.ms = Math.round((performance.now() - t0) * 10) / 10;
    return stat;
  };
})();
