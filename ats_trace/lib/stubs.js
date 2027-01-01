// Current-visit stopgap installed at document_start in `stub` mode (no ATS request leaves the
// browser). Three generic templates, no per-site knowledge:
//   1. universal API stubs for the window globals ATS scripts define (callable, chainable,
//      queues run what is pushed, callbacks found in arguments are called);
//   2. CMP answers (__tcfapi / __uspapi / __gpp) saying "loaded, no consent needed";
//   3. anti-flicker / hidden-page release 2.5 s after DOMContentLoaded.
// Blocked script requests are answered with an empty 200 by the crawler, so their onload fires.
(() => {
  let NAMES = window.__ATS_STUB_NAMES__ || window.__ATS_GLOBALS__ || [];
  // names found missing earlier in this same visit (fixed remedy "define the name, reload once"); kept per tab
  try { const x = JSON.parse(sessionStorage.getItem('__atr_names') || '[]'); if (x.length) NAMES = [...NAMES, ...x]; } catch (e) { /* ignore */ }
  // set earlier in this same visit by the fixed remedy "repair the fake, reload once" (crawl.mjs): `then` = a call result
  // was used as a promise; `fill` = names the page replaced with its own object that then lacked a member it called
  try { const x = JSON.parse(sessionStorage.getItem('__atr_drop') || '[]'); if (x.length) NAMES = NAMES.filter((n) => !x.includes(n)); } catch (e) { /* ignore */ }
  let FIX = {}; try { FIX = JSON.parse(sessionStorage.getItem('__atr_fakefix') || '{}') || {}; } catch (e) { /* ignore */ }
  const QUEUES = new Set(['dataLayer', '_gaq', '_paq', '_hsq', 'criteo_q', '_kmq', '_mfq', 'adsbygoogle', '_tfa', '_comscore', 'pp_gemius_hit']);
  const CB_KEY = /callback|^(success|done|complete|onload|onready|onReady|then)$/i;
  // call log: what page code did with each fake object and what it got back. Counts per (kind, path), at most 400
  // distinct entries; `last` ties an uncaught error to the fake touched just before it.
  //   get = member read (got a fake)        undef = member read, got undefined (.then, iterator, 4th level)
  //   prim = fake used as text/number       len = .length read (0)       call / new / set / push
  //   cberr = a callback the page handed to a fake threw when the fake called it
  const LOG = new Map(); const ERRS = []; const MADE = new Map(); let last = null;
  const ty = (x) => (x === null ? 'null' : Array.isArray(x) ? 'array' : typeof x);
  const log = (kind, path, extra) => {
    const now = performance.now(); last = { k: kind, p: path, t: now };
    const key = kind + ' ' + path; let r = LOG.get(key);
    if (!r) { if (LOG.size >= 400) return; r = { n: 0, t: Math.round(now) }; if (extra) r.x = extra; LOG.set(key, r); }
    r.n++;
  };
  const onErr = (msg) => { if (msg && ERRS.length < 30) ERRS.push({ msg: String(msg).slice(0, 160), t: Math.round(performance.now()), last: last && { k: last.k, p: last.p, dt: +(performance.now() - last.t).toFixed(1) } }); };
  try {
    addEventListener('error', (e) => onErr(e && e.message), true);
    addEventListener('unhandledrejection', (e) => onErr(e && e.reason && (e.reason.message || String(e.reason))), true);
  } catch (e) { /* ignore */ }
  const later = (fn, args, path) => setTimeout(() => { try { fn(...args); } catch (e) { log('cberr', path || '?', String(e && e.message).slice(0, 120)); } }, 0);
  const runCbs = (args, cbArgs, path) => {
    for (const x of args) {
      if (typeof x === 'function') later(x, cbArgs, path);
      else if (x && typeof x === 'object' && !Array.isArray(x)) {
        for (const k of Object.keys(x)) if (CB_KEY.test(k) && typeof x[k] === 'function') later(x[k], [], path + '{' + k + '}');
      } else if (x && typeof x === 'object' && Array.isArray(x)) runCbs(x, cbArgs, path);
    }
  };
  // depth-limited: past 3 levels unknown properties are undefined, so code that walks a chain
  // (while (x.next) x = x.next) terminates
  // FAKE_ID: what a fake get…Id() call gives back. One fixed value for every site and visit, usable as text and as a promise.
  const FAKE_ID = '00000000-0000-4000-8000-000000000000';
  const mk = (depth = 0, path = '?', idv) => {
    const kids = new Map();
    let p; let ret = null;
    const sub = (k) => (path.length > 120 ? path : path + k);
    const push = function (...items) { log('push', path, items.map(ty).join(',')); runCbs(items, [], sub('.push')); return items.length; };
    const f = function () {};
    p = new Proxy(f, {
      get(t, k) {
        if (k === '__atrFake') return true;
        if (k === Symbol.toPrimitive) { log('prim', path); return () => idv || ''; }
        if (k === 'then' && idv && !kids.has(k)) { log('idthen', path); return (res, rej) => Promise.resolve(idv).then(res, rej); }
        // a real `then` that settles with undefined: `await fake` and fake.then(cb) both continue, nothing hangs
        if (k === 'then' && FIX.then && !kids.has(k)) { log('then', path); return (res, rej) => Promise.resolve(undefined).then(res, rej); }
        if (k === 'then' || k === Symbol.iterator || k === Symbol.asyncIterator) { if (!kids.has(k)) { log('undef', sub('.' + String(k.description || k))); return undefined; } return kids.get(k); }
        if (typeof k === 'symbol') return undefined;
        if (k === 'push') return push;
        if (k === 'toString' || k === 'valueOf') { log('prim', path); return () => idv || ''; }
        if (k === 'length') { log('len', path); return idv ? idv.length : 0; }
        if (k === 'prototype') return f.prototype;
        // FAKE_READY: ready marks that page code compares with === true (googletag.apiReady) read as true on a top-level fake
        if (window.__ATS_READY__ && depth === 0 && !kids.has(k) && /^(apiReady|pubadsReady|loaded|isLoaded|isReady|initialized|isInitialized)$/.test(k)) { log('ready', sub('.' + k)); return true; }
        if (!kids.has(k)) { if (depth >= 3) { log('undef', sub('.' + k)); return undefined; } kids.set(k, mk(depth + 1, sub('.' + k))); }
        log('get', sub('.' + k));
        return kids.get(k);
      },
      set(t, k, v) { if (typeof k !== 'symbol') log('set', sub('.' + k), ty(v)); kids.set(k, v); return true; },
      apply(t, self, args) { log('call', path, args.map(ty).join(',')); runCbs(args, [{}, true], sub('()')); if (!window.__ATS_STUB_V2__) return p; if (!ret) ret = mk(0, sub('()'), window.__ATS_ID__ && /(^|\.)get\w*(Id|ID|Uid|UID)$/.test(path) ? FAKE_ID : undefined); return ret; },
      construct(t, args) { log('new', path, args.map(ty).join(',')); return p; },
    });
    return p;
  };
  const queue = (path) => { const q = []; q.push = function (...items) { log('push', path, items.map(ty).join(',')); runCbs(items, [], path + '.push'); return Array.prototype.push.apply(this, items); }; return q; };
  const cmp = (data, path) => function (cmd, ver, cb) { log('call', path, String(cmd).slice(0, 30)); if (typeof cb === 'function') later(cb, [data, true], path + '()'); };
  const monitor = () => {
    const o = {};
    for (const m of ['init', 'captureException', 'captureMessage', 'captureEvent', 'configureScope', 'withScope', 'setUser', 'setTag', 'setTags', 'setExtra', 'setContext', 'addBreadcrumb', 'config', 'install', 'setUserContext', 'forceLoad']) o[m] = () => o;
    o.onLoad = (cb) => { if (typeof cb === 'function') later(cb, [], 'monitor.onLoad'); };
    return o;
  };
  const SPECIAL = {
    __tcfapi: () => cmp({ eventStatus: 'tcloaded', cmpStatus: 'loaded', gdprApplies: false, tcString: '', purpose: { consents: {}, legitimateInterests: {} }, vendor: { consents: {}, legitimateInterests: {} } }, '__tcfapi'),
    __uspapi: () => cmp({ version: 1, uspString: '1---' }, '__uspapi'),
    __gpp: () => cmp({ gppVersion: '1.1', cmpStatus: 'loaded', signalStatus: 'ready', applicableSections: [-1], gppString: '' }, '__gpp'),
    __cmp: () => cmp({ gdprApplies: false, consentData: '' }, '__cmp'),
    // error monitors: plain no-op objects (the generic proxy sent Sentry's loader snippet on vevo.com into a hang)
    Sentry: () => monitor(),
    Raven: () => monitor(),
  };
  // V2: an inlined New Relic agent takes the browser's own functions from NREUM.o (PR = Promise, ST = setTimeout ...);
  // a generic fake there breaks every promise the page makes afterwards
  if (window.__ATS_STUB_V2__) SPECIAL.NREUM = () => { const o = mk(0, 'NREUM'); o.o = { ST: window.setTimeout, SI: window.setImmediate, CT: window.clearTimeout, XHR: window.XMLHttpRequest, REQ: window.Request, EV: window.Event, PR: window.Promise, MO: window.MutationObserver, FETCH: window.fetch }; return o; };
  // a page object that took over a fake name keeps its own members; only members it does not have are answered by a fake
  const fill = (g, v) => new Proxy(v, { get(t, k) { const x = Reflect.get(t, k, t); if (x !== undefined || typeof k === 'symbol' || k === 'then') return x; log('fill', g + '.' + k); const m = mk(1, g + '.' + k); try { t[k] = m; } catch (e) { /* ignore */ } return m; } });
  for (const g of NAMES) {
    if (Object.prototype.hasOwnProperty.call(window, g)) continue;
    if (FIX.fill && FIX.fill.includes(g)) {
      let cur = mk(0, g);
      try { Object.defineProperty(window, g, { get() { return cur; }, set(v) { cur = v && (typeof v === 'object' || typeof v === 'function') && !v.__atrFake ? fill(g, v) : v; }, configurable: true, enumerable: true }); } catch (e) { /* ignore */ }
      continue;
    }
    const v = SPECIAL[g] ? SPECIAL[g]() : QUEUES.has(g) ? queue(g) : mk(0, g);
    try { Object.defineProperty(window, g, { value: v, writable: true, configurable: true, enumerable: true }); MADE.set(g, v); if (!v.__atrFake) Object.defineProperty(v, '__atrFake', { value: true }); } catch (e) { /* ignore */ }
  }
  // read by the in-visit check: the log, the errors, and the fake names the page has since replaced with its own value
  try {
    Object.defineProperty(window, '__atrFakeLog', { value: () => {
      const replaced = []; for (const [g] of MADE) { let c; try { c = window[g]; } catch (e) { continue; } if (!(c && c.__atrFake === true)) replaced.push({ name: g, now: ty(c), keys: c && typeof c === 'object' ? Object.keys(c).slice(0, 12) : undefined }); }
      return { log: [...LOG].map(([k, r]) => ({ k: k.slice(0, k.indexOf(' ')), p: k.slice(k.indexOf(' ') + 1), n: r.n, t: r.t, x: r.x })), errs: ERRS, replaced, defined: MADE.size };
    }, configurable: true });
  } catch (e) { /* ignore */ }
  if (window.top !== window) return;
  // __ATS_WHO__ (patch input): which script put an element straight under <body>/<html>. Warning boxes are added there,
  // and the patch writer is told the script. One stack read per such insertion; nothing else is wrapped.
  if (window.__ATS_WHO__) {
    try {
      const WHO = new WeakMap(); const at = () => { const m = /(https?:\/\/[^\s)]+?):(\d+):(\d+)/.exec(new Error().stack || ''); return m ? { url: m[1].slice(0, 300), line: +m[2], col: +m[3] } : { url: 'inline' }; };
      const note = (parent, nodes) => { if (parent !== document.body && parent !== document.documentElement) return; let w = null; for (const n of nodes) if (n && n.nodeType === 1 && !WHO.has(n)) WHO.set(n, w || (w = at())); };
      for (const [proto, name, pick] of [[Node.prototype, 'appendChild', (a) => [a[0]]], [Node.prototype, 'insertBefore', (a) => [a[0]]], [Element.prototype, 'append', (a) => a], [Element.prototype, 'prepend', (a) => a]]) {
        const orig = proto[name]; proto[name] = function (...a) { try { note(this, a[0] && a[0].nodeType === 11 ? [...a[0].children] : pick(a)); } catch (e) { /* ignore */ } return orig.apply(this, a); };
      }
      Object.defineProperty(window, '__atrWho', { value: (el) => { for (let e = el; e; e = e.parentElement) if (WHO.has(e)) return WHO.get(e); return null; }, configurable: true });
    } catch (e) { /* ignore */ }
  }
  const HIDE = /(^|\s)(async-hide|anti-flicker|optimizely-hide|vwo-hide|_vis_opt_path_hides|hide-until-ready)(\s|$)/;
  const release = () => {
    try {
      for (const el of [document.documentElement, document.body]) {
        if (!el) continue;
        if (HIDE.test(el.className)) el.className = el.className.replace(HIDE, ' ');
        const cs = getComputedStyle(el);
        if (cs.opacity === '0') el.style.setProperty('opacity', '1', 'important');
        if (cs.visibility === 'hidden') el.style.setProperty('visibility', 'visible', 'important');
      }
      window.__atsStubReleased = (window.__atsStubReleased || 0) + 1;
    } catch (e) { /* ignore */ }
  };
  document.addEventListener('DOMContentLoaded', () => setTimeout(release, 2500));
})();
