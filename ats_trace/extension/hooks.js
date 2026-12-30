// ATS attachment tracer: page-world instrumentation shared by both modes.
//   cdp mode : injected with Page.addScriptToEvaluateOnNewDocument (all frames)
//   ext mode : MV3 content script, world MAIN, run_at document_start, all_frames
// It only observes: every wrapper calls the original and returns its result.
// Events go to window.__atsTrace (read by the crawler at the end of a visit).
// Each event carries `who`: the script URL that caused it, taken from the
// first stack frame that is not this file.
(function atsHooks() {
  'use strict';
  if (window.__atsTrace) return;
  const SELF = '__ats_hooks__';
  const T0 = performance.timeOrigin;
  const now = () => Math.round((performance.now() + T0) * 10) / 10;
  const MAX_EVENTS = 20000;
  const trace = {
    installed_at: now(),
    ready_state_at_install: document.readyState,
    scripts_in_dom_at_install: document.scripts ? document.scripts.length : -1,
    href: location.href,
    is_top: window === window.top,
    events: [],
    dropped: 0,
  };
  Object.defineProperty(window, '__atsTrace', { value: trace, enumerable: false });

  try { Error.stackTraceLimit = Math.max(Error.stackTraceLimit || 10, 40); } catch (e) { /* frozen */ }

  const FRAME_RE = /(?:at |@)\(?((?:https?|blob|data|chrome-extension|file):[^\s)]+?|<anonymous>):(\d+):(\d+)\)?\s*$/;
  // Returns [{url,line,col}] for frames outside this file, innermost first.
  function stack() {
    const raw = new Error().stack || '';
    const out = [];
    for (const l of raw.split('\n')) {
      if (l.includes(SELF) || l.includes('chrome-extension://')) continue;
      const m = l.match(FRAME_RE);
      if (m) out.push({ url: m[1].length > 300 ? m[1].slice(0, 300) : m[1], line: +m[2], col: +m[3] });
      else if (l.includes('eval at')) out.push({ url: 'eval', line: 0, col: 0 });
    }
    return out;
  }
  function who(st) { return st.length ? st[0].url : null; }

  function emit(kind, data, st) {
    if (trace.events.length >= MAX_EVENTS) { trace.dropped += 1; return; }
    const s = st || stack();
    const cs = document.currentScript;
    trace.events.push({
      t: now(), kind, who: who(s),
      // distinct script URLs on the stack, innermost first (dependency chains)
      chain: [...new Set(s.map((f) => f.url))].slice(0, 8),
      loc: s.length ? `${s[0].line}:${s[0].col}` : null,
      cur: cs ? (cs.src || `inline#${[...document.scripts].indexOf(cs)}`) : null,
      ...data,
    });
  }

  // --- element identity / attribution -------------------------------------
  const ids = new WeakMap();
  let nextId = 1;
  const owner = new WeakMap(); // element -> script URL that inserted it
  function idOf(el) {
    if (!ids.has(el)) ids.set(el, nextId++);
    return ids.get(el);
  }
  function describe(el) {
    if (!el || el.nodeType !== 1) return null;
    return {
      id: idOf(el), tag: el.tagName.toLowerCase(),
      eid: el.id ? String(el.id).slice(0, 80) : undefined,
      cls: typeof el.className === 'string' && el.className ? el.className.slice(0, 80) : undefined,
      src: el.src || el.href || undefined,
    };
  }
  const RES_TAGS = new Set(['SCRIPT', 'IFRAME', 'IMG', 'LINK', 'EMBED', 'OBJECT', 'VIDEO', 'AUDIO', 'SOURCE']);
  function attribute(node, w, st, via) {
    if (!node || !w) return;
    const visit = (el) => {
      if (el.nodeType !== 1) return;
      if (!owner.has(el)) owner.set(el, w);
    };
    if (node.nodeType === 11) { for (const c of node.children) attribute(c, w, st, via); return; }
    if (node.nodeType !== 1) return;
    visit(node);
    if (node.querySelectorAll) for (const d of node.querySelectorAll('*')) visit(d);
    const res = RES_TAGS.has(node.tagName) ? [node]
      : node.querySelectorAll ? [...node.querySelectorAll('script,iframe,img,link,embed,object')] : [];
    for (const r of res) {
      emit('insert_resource', {
        via, el: describe(r), parent: describe(node.parentElement),
        async: r.async || undefined, defer: r.defer || undefined, type: r.type || undefined,
      }, st);
    }
    if (!res.length || res[0] !== node) emit('insert_element', { via, el: describe(node), parent: describe(node.parentElement) }, st);
  }

  // --- DOM insertion APIs ----------------------------------------------------
  function wrapMethod(proto, name, nodeArgIdx) {
    const orig = proto && proto[name];
    if (typeof orig !== 'function') return;
    proto[name] = function atsWrapped(...args) {
      const r = orig.apply(this, args);
      try {
        const st = stack();
        const w = who(st);
        if (w) {
          const nodes = nodeArgIdx === 'all' ? args : [args[nodeArgIdx]];
          for (const n of nodes) if (n && typeof n === 'object') attribute(n, w, st, name);
        }
      } catch (e) { /* never break the page */ }
      return r;
    };
  }
  wrapMethod(Node.prototype, 'appendChild', 0);
  wrapMethod(Node.prototype, 'insertBefore', 0);
  wrapMethod(Node.prototype, 'replaceChild', 0);
  wrapMethod(Element.prototype, 'append', 'all');
  wrapMethod(Element.prototype, 'prepend', 'all');
  wrapMethod(Element.prototype, 'after', 'all');
  wrapMethod(Element.prototype, 'before', 'all');
  wrapMethod(Element.prototype, 'replaceWith', 'all');
  wrapMethod(Element.prototype, 'insertAdjacentElement', 1);

  function wrapHtmlSetter(proto, prop) {
    const d = Object.getOwnPropertyDescriptor(proto, prop);
    if (!d || !d.set) return;
    Object.defineProperty(proto, prop, {
      ...d,
      set(v) {
        d.set.call(this, v);
        try {
          const st = stack(); const w = who(st);
          if (w && this.nodeType === 1) {
            for (const c of this.children) attribute(c, w, st, prop);
          }
        } catch (e) { /* ignore */ }
      },
    });
  }
  wrapHtmlSetter(Element.prototype, 'innerHTML');
  const iah = Element.prototype.insertAdjacentHTML;
  Element.prototype.insertAdjacentHTML = function atsIAH(pos, html) {
    const before = this.parentElement ? this.parentElement.children.length : 0;
    const r = iah.call(this, pos, html);
    try {
      const st = stack(); const w = who(st);
      if (w) emit('insert_html', { via: 'insertAdjacentHTML', el: describe(this), len: String(html).length, before }, st);
    } catch (e) { /* ignore */ }
    return r;
  };
  for (const name of ['write', 'writeln']) {
    const orig = Document.prototype[name];
    Document.prototype[name] = function atsWrite(...args) {
      try {
        const html = args.join('');
        const srcs = [...html.matchAll(/<(script|iframe|img)[^>]*\bsrc\s*=\s*["']?([^"'\s>]+)/gi)].map((m) => `${m[1]}:${m[2]}`);
        emit('document_write', { len: html.length, srcs: srcs.slice(0, 10) });
      } catch (e) { /* ignore */ }
      return orig.apply(this, args);
    };
  }

  // src setters on resource elements (covers `s.src = x` before/after insertion)
  for (const [C, prop] of [[HTMLScriptElement, 'src'], [HTMLIFrameElement, 'src'], [HTMLImageElement, 'src']]) {
    const d = Object.getOwnPropertyDescriptor(C.prototype, prop);
    if (!d || !d.set) continue;
    Object.defineProperty(C.prototype, prop, {
      ...d,
      set(v) {
        try {
          const st = stack();
          if (who(st)) emit('set_src', { tag: this.tagName.toLowerCase(), url: String(v).slice(0, 500), connected: this.isConnected, el: describe(this) }, st);
        } catch (e) { /* ignore */ }
        return d.set.call(this, v);
      },
    });
  }

  // --- network sinks -----------------------------------------------------------
  const origFetch = window.fetch;
  if (origFetch) {
    window.fetch = function atsFetch(input, init) {
      try {
        const url = typeof input === 'string' ? input : (input && input.url) || String(input);
        emit('fetch', { url: String(url).slice(0, 500), method: (init && init.method) || 'GET', keepalive: !!(init && init.keepalive) || undefined });
      } catch (e) { /* ignore */ }
      return origFetch.apply(this, arguments);
    };
  }
  const xo = XMLHttpRequest.prototype.open;
  XMLHttpRequest.prototype.open = function atsXhrOpen(method, url) {
    try { emit('xhr', { url: String(url).slice(0, 500), method }); } catch (e) { /* ignore */ }
    return xo.apply(this, arguments);
  };
  if (navigator.sendBeacon) {
    const sb = navigator.sendBeacon;
    navigator.sendBeacon = function atsBeacon(url, data) {
      try { emit('beacon', { url: String(url).slice(0, 500), bytes: data && (data.length || data.size) }); } catch (e) { /* ignore */ }
      return sb.apply(this, arguments);
    };
  }
  if (window.WebSocket) {
    const WS = window.WebSocket;
    window.WebSocket = new Proxy(WS, {
      construct(t, a) { try { emit('websocket', { url: String(a[0]).slice(0, 500) }); } catch (e) { /* ignore */ } return Reflect.construct(t, a); },
    });
  }
  const origImage = window.Image;
  window.Image = new Proxy(origImage, {
    construct(t, a, nt) { return Reflect.construct(t, a, nt); }, // src setter hook catches the URL
  });

  // --- storage / identifiers / fingerprinting (counted per script, not per call)
  const counters = new Map();
  function count(kind, extra) {
    const st = stack(); const w = who(st);
    const key = `${kind}|${w}`;
    const c = counters.get(key);
    if (c) { c.n += 1; return; }
    const ev = { kind, who: w, n: 1, first_t: now(), chain: [...new Set(st.map((f) => f.url))].slice(0, 8), ...extra };
    counters.set(key, ev);
  }
  trace.counters = counters;
  const ck = Object.getOwnPropertyDescriptor(Document.prototype, 'cookie');
  if (ck) {
    Object.defineProperty(Document.prototype, 'cookie', {
      ...ck,
      get() { try { count('cookie_get'); } catch (e) { /* ignore */ } return ck.get.call(this); },
      set(v) {
        try { count('cookie_set', { name: String(v).split('=')[0].trim().slice(0, 60) }); } catch (e) { /* ignore */ }
        return ck.set.call(this, v);
      },
    });
  }
  for (const [store, name] of [['localStorage', 'ls'], ['sessionStorage', 'ss']]) {
    try {
      const S = Storage.prototype;
      if (name === 'ls') {
        for (const m of ['getItem', 'setItem', 'removeItem']) {
          const o = S[m];
          S[m] = function atsStorage(...a) {
            try { count(`storage_${m}`, { store: this === window.localStorage ? 'local' : 'session' }); } catch (e) { /* ignore */ }
            return o.apply(this, a);
          };
        }
      }
    } catch (e) { /* storage disabled */ }
    void store;
  }
  const fp = [
    [HTMLCanvasElement.prototype, 'toDataURL'], [HTMLCanvasElement.prototype, 'toBlob'],
    [CanvasRenderingContext2D.prototype, 'getImageData'],
    [window.WebGLRenderingContext && WebGLRenderingContext.prototype, 'getParameter'],
    [window.AudioContext && AudioContext.prototype, 'createOscillator'],
    [window.OfflineAudioContext && OfflineAudioContext.prototype, 'startRendering'],
  ];
  for (const [proto, m] of fp) {
    if (!proto || typeof proto[m] !== 'function') continue;
    const o = proto[m];
    proto[m] = function atsFp(...a) { try { count(`fp_${m}`); } catch (e) { /* ignore */ } return o.apply(this, a); };
  }

  // --- event listeners (where scripts hook into the page) ------------------------
  // Interaction-type listeners are wrapped so we see whether they actually run and throw.
  // Listeners on script/link/img/iframe for load/error record a load-outcome dependency.
  const ael = EventTarget.prototype.addEventListener;
  const rel = EventTarget.prototype.removeEventListener;
  const INTER = new Set(['click', 'submit', 'input', 'change', 'keydown', 'keyup', 'mousedown', 'mouseup', 'pointerdown', 'pointerup', 'touchstart', 'touchend', 'focus']);
  const LOADTAGS = new Set(['SCRIPT', 'LINK', 'IMG', 'IFRAME']);
  const wrapped = new WeakMap(); // fn -> wrapper
  const interactives = []; // [WeakRef(el), counter]
  const loadDeps = new Set();
  function loadDep(el, type, how, st) {
    const w = who(st);
    const src = String(el.src || el.href || '').slice(0, 300);
    const key = `${w}|${type}|${src}`;
    if (loadDeps.has(key) || loadDeps.size > 400) return;
    loadDeps.add(key);
    emit('load_handler', { tag: el.tagName.toLowerCase(), type, how, src }, st);
  }
  EventTarget.prototype.addEventListener = function atsAEL(type, fn, opts) {
    let f = fn;
    try {
      const tgt = this === window ? 'window' : this === document ? 'document'
        : (this && this.nodeType === 1) ? (this.tagName.toLowerCase() + (this.id ? `#${this.id}` : '')) : (this && this.constructor && this.constructor.name);
      const st = stack(); const w = who(st);
      const key = `listen|${w}|${type}|${tgt}`;
      let c = counters.get(key);
      if (!c) {
        c = { kind: 'listen', who: w, type: String(type), target: tgt, n: 1, first_t: now(), el: this && this.nodeType === 1 ? describe(this) : undefined, chain: [...new Set(st.map((x) => x.url))].slice(0, 8), runs: 0, throws: 0 };
        counters.set(key, c);
        if (this && this.nodeType === 1 && INTER.has(String(type)) && interactives.length < 600 && window.WeakRef) interactives.push([new WeakRef(this), c]);
      } else c.n += 1;
      if (this && this.nodeType === 1 && LOADTAGS.has(this.tagName) && (type === 'load' || type === 'error')) loadDep(this, type, 'listener', st);
      if (typeof fn === 'function' && INTER.has(String(type))) {
        f = wrapped.get(fn);
        if (!f) {
          f = function atsListener(...a) {
            c.runs += 1; if (!c.last_run) c.first_run = now(); c.last_run = now();
            try { return fn.apply(this, a); } catch (e) { c.throws += 1; c.err = String(e && e.message || e).slice(0, 160); throw e; }
          };
          wrapped.set(fn, f);
        }
      }
    } catch (e) { f = fn; }
    return ael.call(this, type, f, opts);
  };
  EventTarget.prototype.removeEventListener = function atsREL(type, fn, opts) {
    return rel.call(this, type, (typeof fn === 'function' && wrapped.get(fn)) || fn, opts);
  };
  for (const C of [window.HTMLScriptElement, window.HTMLLinkElement, window.HTMLImageElement, window.HTMLIFrameElement]) {
    if (!C) continue;
    for (const prop of ['onload', 'onerror']) {
      const d = Object.getOwnPropertyDescriptor(HTMLElement.prototype, prop) || Object.getOwnPropertyDescriptor(C.prototype, prop);
      if (!d || !d.set) continue;
      try {
        Object.defineProperty(C.prototype, prop, {
          configurable: true, enumerable: d.enumerable, get() { return d.get.call(this); },
          set(v) { try { if (typeof v === 'function') loadDep(this, prop.slice(2), 'property', stack()); } catch (e) { /* ignore */ } return d.set.call(this, v); },
        });
      } catch (e) { /* ignore */ }
    }
  }

  // Interaction probe, driven by the crawler: list elements with interaction handlers, then
  // activate one and report whether its handlers ran, threw, or changed the DOM.
  trace.interactives = function () {
    const out = [];
    for (let i = 0; i < interactives.length; i += 1) {
      const el = interactives[i][0].deref(); const c = interactives[i][1];
      if (!el || !el.isConnected) continue;
      const r = el.getBoundingClientRect();
      const cs = getComputedStyle(el);
      if (r.width < 4 || r.height < 4 || cs.visibility === 'hidden' || cs.display === 'none') continue;
      out.push({ i, who: c.who, type: c.type, el: describe(el), text: (el.innerText || el.value || '').trim().slice(0, 40), href: el.getAttribute && el.getAttribute('href') });
    }
    return out;
  };
  // body/html: one per document; blocking scripts changes their class and direct text nodes, and the old key
  // (one space per empty text node) then failed to find the same body. Key them by tag; drop empty text nodes.
  const elKey = (el) => { const d = describe(el); if (d.tag === 'body' || d.tag === 'html') return `${d.tag}|||`; const tx = [...el.childNodes].filter((c) => c.nodeType === 3).map((c) => c.textContent.trim()).filter(Boolean).join(' ').slice(0, 60); return `${d.tag}|${d.eid || ''}|${(d.cls || '').trim().split(/\s+/)[0] || ''}|${tx}`; };
  trace.keyOf = (i) => { const el = interactives[i] && interactives[i][0].deref(); return el ? elKey(el) : null; };
  // probe the element with this key (as found in another visit); it may have no handlers here
  trace.probeKey = function (key) {
    for (let i = 0; i < interactives.length; i += 1) { const el = interactives[i][0].deref(); if (el && el.isConnected && elKey(el) === key) return trace.probeEl(el, key); }
    for (const el of document.querySelectorAll('*')) if (elKey(el) === key) return trace.probeEl(el, key);
    return Promise.resolve({ key, found: false });
  };
  // navigation probe: one same-site link, preferably in the header/nav
  trace.pickLink = function () {
    const host = location.hostname.replace(/^www\./, '');
    const cands = [...document.querySelectorAll('a[href]')].filter((a) => {
      try {
        const u = new URL(a.href, location.href);
        if (!/^https?:$/.test(u.protocol) || !u.hostname.replace(/^www\./, '').endsWith(host) || u.pathname === location.pathname || a.target === '_blank') return false;
        const r = a.getBoundingClientRect(); return r.width > 8 && r.height > 8 && getComputedStyle(a).visibility !== 'hidden';
      } catch (e) { return false; }
    });
    const inNav = cands.filter((a) => a.closest('nav,header,[role=navigation]'));
    const a = inNav[0] || cands[0];
    return a ? { key: elKey(a), href: a.href } : null;
  };
  trace.clickLink = function (key, href) {
    const all = [...document.querySelectorAll('a[href]')];
    const a = all.find((x) => elKey(x) === key && x.href === href) || all.find((x) => x.href === href);
    if (!a) return { found: false };
    a.scrollIntoView({ block: 'center' });
    setTimeout(() => { try { a.click(); } catch (e) { /* ignore */ } }, 0);
    return { found: true };
  };
  trace.probe = function (i) { const el = interactives[i] && interactives[i][0].deref(); return el ? trace.probeEl(el, elKey(el)) : Promise.resolve({ i, found: false }); };
  trace.probeEl = function (el, key) {
    return new Promise((resolve) => {
      if (!el || !el.isConnected) { resolve({ key, found: false }); return; }
      const mine = interactives.filter((x) => x[0].deref() === el).map((x) => x[1]);
      const before = mine.map((c) => [c.runs, c.throws]);
      const errs0 = trace.events.filter((e) => e.kind === 'js_error').length;
      let muts = 0;
      const mo = new MutationObserver((l) => { muts += l.length; });
      mo.observe(document.documentElement, { subtree: true, childList: true, attributes: true, characterData: true });
      const stop = (ev) => { ev.preventDefault(); };
      ael.call(window, 'click', stop); ael.call(window, 'submit', stop);
      const t = now();
      try {
        el.scrollIntoView({ block: 'center' });
        const types = new Set(mine.map((c) => c.type));
        if (types.has('focus')) el.focus();
        if (types.has('input') || types.has('change') || types.has('keydown') || types.has('keyup')) {
          if ('value' in el && !/checkbox|radio/.test(el.type || '')) { el.value = 'test'; }
          for (const ty of ['keydown', 'input', 'keyup', 'change']) el.dispatchEvent(new Event(ty, { bubbles: true }));
        }
        for (const ty of ['pointerdown', 'mousedown', 'touchstart']) if (types.has(ty)) el.dispatchEvent(new Event(ty, { bubbles: true }));
        el.click();
      } catch (e) { /* ignore */ }
      setTimeout(() => {
        mo.disconnect(); rel.call(window, 'click', stop); rel.call(window, 'submit', stop);
        resolve({
          key, found: true, t, el: describe(el), who: mine[0] && mine[0].who, n_handlers: mine.length, types: [...new Set(mine.map((c) => c.type))],
          ran: mine.some((c, k) => c.runs > before[k][0]), threw: mine.some((c, k) => c.throws > before[k][1]),
          err: (mine.find((c) => c.err) || {}).err, muts, new_errors: trace.events.filter((e) => e.kind === 'js_error').length - errs0,
        });
      }, 500);
    });
  };

  // --- ATS globals: who defines, who reads, who calls -----------------------------
  const GLOBALS = (window.__ATS_GLOBALS__ || []);
  const edgeSeen = new Set();
  function edge(kind, g, extra) {
    const st = stack(); const w = who(st);
    const key = `${kind}|${g}|${w}|${extra && extra.prop ? extra.prop : ''}`;
    if (edgeSeen.has(key)) return;
    edgeSeen.add(key);
    emit(kind, { g, ...extra }, st);
  }
  const callWrap = new WeakMap();
  function observe(g, v) {
    if (typeof v !== 'function' || callWrap.has(v)) return v;
    const p = new Proxy(v, {
      apply(t, thisArg, a) {
        try { edge('global_call', g, { arg0: typeof a[0] === 'string' ? a[0].slice(0, 60) : typeof a[0] }); } catch (e) { /* ignore */ }
        return Reflect.apply(t, thisArg, a);
      },
    });
    callWrap.set(v, p); callWrap.set(p, p);
    return p;
  }
  for (const g of GLOBALS) {
    const existing = Object.getOwnPropertyDescriptor(window, g);
    if (existing && !existing.configurable) continue;
    if (existing && (existing.get || existing.set)) continue; // a fake that manages its own value (lib/stubs.js fill)
    let value = existing ? existing.value : undefined;
    let wrapped = observe(g, value);
    try {
      Object.defineProperty(window, g, {
        configurable: true,
        enumerable: true,
        get() {
          try { edge('global_read', g, { defined: value !== undefined, vtype: typeof value }); } catch (e) { /* ignore */ }
          return wrapped;
        },
        set(v) {
          try { edge('global_write', g, { vtype: typeof v, replaced: value !== undefined }); } catch (e) { /* ignore */ }
          value = v; wrapped = observe(g, v);
        },
      });
    } catch (e) { /* ignore */ }
  }

  // --- errors -----------------------------------------------------------------------------
  ael.call(window, 'error', (ev) => {
    try {
      const tg = ev.target;
      if (tg && tg !== window && tg.nodeType === 1) {
        emit('res_error', { tag: tg.tagName.toLowerCase(), src: String(tg.src || tg.href || '').slice(0, 300) }, []);
        return;
      }
      emit('js_error', {
        msg: String(ev.message).slice(0, 300), file: ev.filename, line: ev.lineno, col: ev.colno,
        estack: ev.error && ev.error.stack ? String(ev.error.stack).slice(0, 1500) : undefined,
      }, []);
    } catch (e) { /* ignore */ }
  }, true);
  ael.call(window, 'unhandledrejection', (ev) => {
    try {
      const r = ev.reason;
      const isEv = r && typeof Event !== 'undefined' && r instanceof Event;
      const tg = isEv ? r.target : null;
      emit('js_rejection', {
        msg: String(r && r.message ? r.message : r).slice(0, 300), estack: r && r.stack ? String(r.stack).slice(0, 1500) : undefined,
        reason_event: isEv ? r.type : undefined, reason_src: tg && tg.nodeType === 1 ? String(tg.src || tg.href || '').slice(0, 300) : undefined,
      }, []);
    } catch (e) { /* ignore */ }
  });

  // --- milestones -----------------------------------------------------------------------
  ael.call(document, 'DOMContentLoaded', () => emit('milestone', { name: 'dcl' }, []));
  ael.call(window, 'load', () => emit('milestone', { name: 'load' }, []));
  try {
    new PerformanceObserver((l) => {
      for (const e of l.getEntries()) emit('milestone', { name: e.entryType === 'paint' ? e.name : 'lcp', at: Math.round(e.startTime + T0) }, []);
    }).observe({ type: 'paint', buffered: true });
    new PerformanceObserver((l) => {
      const es = l.getEntries(); const e = es[es.length - 1];
      if (e) trace.lcp = { at: Math.round(e.startTime + T0), el: describe(e.element), url: e.url || undefined };
    }).observe({ type: 'largest-contentful-paint', buffered: true });
  } catch (e) { /* ignore */ }

  // --- snapshot (called by the crawler at the end) --------------------------------------
  // Visible elements with an owner script, and the owner of each visible
  // element's nearest attributed ancestor.
  trace.snapshot = function snapshot() {
    const out = [];
    const vw = window.innerWidth; const vh = window.innerHeight;
    const all = document.body ? document.body.querySelectorAll('*') : [];
    let n = 0;
    for (const el of all) {
      if (n > 4000) break;
      const r = el.getBoundingClientRect();
      if (r.width < 8 || r.height < 8) continue;
      let o = owner.get(el); let a = el;
      while (!o && a.parentElement) { a = a.parentElement; o = owner.get(a); }
      const cs = getComputedStyle(el);
      if (cs.visibility === 'hidden' || cs.display === 'none' || +cs.opacity === 0) continue;
      const leafText = [...el.childNodes].filter((c) => c.nodeType === 3).map((c) => c.textContent.trim()).join(' ').slice(0, 60);
      out.push({
        ...describe(el), owner: o || null, direct: owner.has(el),
        box: [Math.round(r.x), Math.round(r.y + window.scrollY), Math.round(r.width), Math.round(r.height)],
        above_fold: r.y < vh && r.x < vw,
        text: leafText || undefined,
        clickable: el.tagName === 'A' || el.tagName === 'BUTTON' || el.onclick != null || cs.cursor === 'pointer' || undefined,
      });
      n += 1;
    }
    const events = trace.events.concat([...counters.values()]);
    return { meta: { installed_at: trace.installed_at, ready_state_at_install: trace.ready_state_at_install, scripts_in_dom_at_install: trace.scripts_in_dom_at_install, href: location.href, is_top: trace.is_top, dropped: trace.dropped, lcp: trace.lcp, vw, vh }, events, elements: out };
  };
}());
//# sourceURL=__ats_hooks__
