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
  const QUEUES = new Set(['dataLayer', '_gaq', '_paq', '_hsq', 'criteo_q', '_kmq', '_mfq', 'adsbygoogle', '_tfa', '_comscore', 'pp_gemius_hit']);
  const CB_KEY = /callback|^(success|done|complete|onload|onready|onReady|then)$/i;
  const later = (fn, args) => setTimeout(() => { try { fn(...args); } catch (e) { /* ignore */ } }, 0);
  const runCbs = (args, cbArgs) => {
    for (const x of args) {
      if (typeof x === 'function') later(x, cbArgs);
      else if (x && typeof x === 'object' && !Array.isArray(x)) {
        for (const k of Object.keys(x)) if (CB_KEY.test(k) && typeof x[k] === 'function') later(x[k], []);
      } else if (x && typeof x === 'object' && Array.isArray(x)) runCbs(x, cbArgs);
    }
  };
  // depth-limited: past 3 levels unknown properties are undefined, so code that walks a chain
  // (while (x.next) x = x.next) terminates
  const mk = (depth = 0) => {
    const kids = new Map();
    let p; let ret = null;
    const push = function (...items) { runCbs(items, []); return items.length; };
    const f = function () {};
    p = new Proxy(f, {
      get(t, k) {
        if (k === 'then' || typeof k === 'symbol') return k === Symbol.toPrimitive ? () => '' : undefined;
        if (k === 'push') return push;
        if (k === 'toString' || k === 'valueOf') return () => '';
        if (k === 'length') return 0;
        if (k === 'prototype') return f.prototype;
        if (!kids.has(k)) { if (depth >= 3) return undefined; kids.set(k, mk(depth + 1)); }
        return kids.get(k);
      },
      set(t, k, v) { kids.set(k, v); return true; },
      apply(t, self, args) { runCbs(args, [{}, true]); if (!window.__ATS_STUB_V2__) return p; if (!ret) ret = mk(0); return ret; },
      construct() { return p; },
    });
    return p;
  };
  const queue = () => { const q = []; q.push = function (...items) { runCbs(items, []); return Array.prototype.push.apply(this, items); }; return q; };
  const cmp = (data) => function (cmd, ver, cb) { if (typeof cb === 'function') later(cb, [data, true]); };
  const monitor = () => {
    const o = {};
    for (const m of ['init', 'captureException', 'captureMessage', 'captureEvent', 'configureScope', 'withScope', 'setUser', 'setTag', 'setTags', 'setExtra', 'setContext', 'addBreadcrumb', 'config', 'install', 'setUserContext', 'forceLoad']) o[m] = () => o;
    o.onLoad = (cb) => { if (typeof cb === 'function') later(cb, []); };
    return o;
  };
  const SPECIAL = {
    __tcfapi: () => cmp({ eventStatus: 'tcloaded', cmpStatus: 'loaded', gdprApplies: false, tcString: '', purpose: { consents: {}, legitimateInterests: {} }, vendor: { consents: {}, legitimateInterests: {} } }),
    __uspapi: () => cmp({ version: 1, uspString: '1---' }),
    __gpp: () => cmp({ gppVersion: '1.1', cmpStatus: 'loaded', signalStatus: 'ready', applicableSections: [-1], gppString: '' }),
    __cmp: () => cmp({ gdprApplies: false, consentData: '' }),
    // error monitors: plain no-op objects (the generic proxy sent Sentry's loader snippet on vevo.com into a hang)
    Sentry: () => monitor(),
    Raven: () => monitor(),
  };
  // V2: an inlined New Relic agent takes the browser's own functions from NREUM.o (PR = Promise, ST = setTimeout ...);
  // a generic fake there breaks every promise the page makes afterwards
  if (window.__ATS_STUB_V2__) SPECIAL.NREUM = () => { const o = mk(); o.o = { ST: window.setTimeout, SI: window.setImmediate, CT: window.clearTimeout, XHR: window.XMLHttpRequest, REQ: window.Request, EV: window.Event, PR: window.Promise, MO: window.MutationObserver, FETCH: window.fetch }; return o; };
  for (const g of NAMES) {
    if (Object.prototype.hasOwnProperty.call(window, g)) continue;
    const v = SPECIAL[g] ? SPECIAL[g]() : QUEUES.has(g) ? queue() : mk();
    try { Object.defineProperty(window, g, { value: v, writable: true, configurable: true, enumerable: true }); } catch (e) { /* ignore */ }
  }
  if (window.top !== window) return;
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
