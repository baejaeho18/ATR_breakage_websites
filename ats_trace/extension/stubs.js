// Interface stubs for blocked ATS (the "template tier" of the patch pipeline).
// Installed at document_start in the main world, before any page script.
// window.__STUB_MODE__: 'named'  -> curated surrogates for the most-consumed ATS APIs
//                       'universal' -> named + a callable no-op proxy for every other ATS global
// window.__STUB_EXTRA__: extra global names (learned from errors) that get the no-op proxy.
(function () {
  'use strict';
  if (window.__atsStubs) return;
  const mode = window.__STUB_MODE__ || 'named';
  const installed = [];
  // queues must stay real arrays (pages call forEach/unshift/length on them); only push runs callbacks
  const runQ = (run) => { const q = []; Object.defineProperty(q, 'push', { configurable: true, writable: true, value(...a) { for (const x of a) if (typeof x === 'function') { if (run) { try { x(); } catch (e) { /* ignore */ } } else later(x); } return Array.prototype.push.apply(this, a); } }); return q; };
  const later = (fn, ...a) => { if (typeof fn === 'function') { try { setTimeout(() => { try { fn(...a); } catch (e) { /* ignore */ } }, 0); } catch (e) { /* ignore */ } } };
  const def = (name, value) => {
    if (name in window && window[name] !== undefined) return;
    try { Object.defineProperty(window, name, { value, writable: true, configurable: true }); installed.push(name); } catch (e) { /* ignore */ }
  };

  // A callable, chainable no-op: any property is the proxy again, calling returns the proxy,
  // and it behaves like an empty queue (push/length) and is not "thenable".
  function chain(label) {
    const target = function () { return proxy; };
    const proxy = new Proxy(target, {
      get(t, p) {
        if (p === 'then') return undefined;
        if (p === Symbol.toPrimitive) return () => '';
        if (p === 'toString' || p === 'valueOf') return () => '';
        if (p === 'length') return 0;
        if (p === 'push') return (...args) => { for (const a of args) if (typeof a === 'function') later(a); return 0; };
        if (p === Symbol.iterator) return [][Symbol.iterator].bind([]);
        if (typeof p === 'symbol') return undefined;
        if (p in t) return t[p];
        return proxy;
      },
      set(t, p, v) { try { t[p] = v; } catch (e) { /* ignore */ } return true; },
      apply() { for (const a of arguments[2]) if (typeof a === 'function' && label === 'cb') later(a); return proxy; },
      construct() { return proxy; },
      has() { return true; },
    });
    return proxy;
  }

  // dataLayer / GTM: honour eventCallback so that "submit after tracking" flows continue.
  const patchDL = (dl) => {
    if (!dl || dl.__stubbed) return dl;
    const orig = dl.push;
    try {
      Object.defineProperty(dl, 'push', { configurable: true, writable: true, value(...args) {
        for (const a of args) if (a && typeof a === 'object' && typeof a.eventCallback === 'function') later(a.eventCallback);
        return orig.apply(this, args);
      } });
      Object.defineProperty(dl, '__stubbed', { value: true });
    } catch (e) { /* ignore */ }
    return dl;
  };
  let dlVal = window.dataLayer ? patchDL(window.dataLayer) : undefined;
  try {
    Object.defineProperty(window, 'dataLayer', { configurable: true, get() { return dlVal; }, set(v) { dlVal = Array.isArray(v) ? patchDL(v) : v; } });
  } catch (e) { /* ignore */ }

  def('google_tag_manager', {});
  def('google_tag_data', { ics: { entries: {}, addListener() {}, notifyListeners() {}, setDefault() {}, update() {}, wasSetLate() { return false; } }, tidr: {}, tcf: {} });
  def('gtag', function gtag() {
    try { (window.dataLayer = window.dataLayer || []).push(arguments); } catch (e) { /* ignore */ }
    const p = arguments[2];
    if (p && typeof p === 'object' && typeof p.event_callback === 'function') later(p.event_callback);
    if (arguments[0] === 'get' && typeof arguments[3] === 'function') later(arguments[3]);
  });

  // analytics.js / ga.js
  const tracker = { get() {}, set() {}, send() {}, require() {}, provide() {} };
  const ga = function () {
    const a = arguments;
    if (typeof a[0] === 'function') later(a[0], tracker);
    for (const x of a) if (x && typeof x === 'object' && typeof x.hitCallback === 'function') later(x.hitCallback);
  };
  ga.create = () => tracker; ga.getByName = () => tracker; ga.getAll = () => []; ga.remove = () => {}; ga.loaded = true; ga.answer = 42; ga.q = [];
  def('ga', ga);
  def('_gaq', runQ(false));
  def('_gat', { _getTracker: () => chain(), _getTrackerByName: () => chain(), _createTracker: () => chain() });
  def('urchinTracker', function () {});

  // GPT
  const pubads = chain();
  const slot = chain();
  def('googletag', {
    apiReady: true, pubadsReady: true,
    cmd: runQ(true),
    pubads: () => pubads, companionAds: () => chain(), content: () => chain(),
    defineSlot: () => slot, defineOutOfPageSlot: () => slot, destroySlots: () => true, display() {}, enableServices() {},
    sizeMapping: () => chain(), setConfig() {}, getVersion: () => '', openConsole() {}, disablePublisherConsole() {},
  });
  def('adsbygoogle', Object.assign(runQ(false), { loaded: true }));

  // CMP / consent APIs: report "loaded, not applicable" so consumers proceed.
  const tcData = { gdprApplies: false, cmpStatus: 'loaded', eventStatus: 'tcloaded', cmpLoaded: true, tcString: '', listenerId: 1, purpose: { consents: {}, legitimateInterests: {} }, vendor: { consents: {}, legitimateInterests: {} } };
  // CMPs are usually NOT blocked: a stub defined first would shadow the real CMP (its snippet
  // checks `if (!window.__gpp)`). Install consent stubs only if no CMP defined them by load.
  const cmpStubs = () => {
    def('__tcfapi', function (cmd, ver, cb) { if (typeof cb === 'function') later(cb, cmd === 'ping' ? { gdprApplies: false, cmpLoaded: true, cmpStatus: 'loaded', displayStatus: 'hidden' } : tcData, true); });
    def('__cmp', function (cmd, ver, cb) { if (typeof cb === 'function') later(cb, { gdprApplies: false, consentData: '' }, true); });
    def('__uspapi', function (cmd, ver, cb) { if (typeof cb === 'function') later(cb, { version: 1, uspString: '1---' }, true); });
    def('__gpp', function (cmd, cb) { if (typeof cb === 'function') later(cb, { gppVersion: '1.1', cmpStatus: 'loaded', cmpDisplayStatus: 'hidden', signalStatus: 'ready', applicableSections: [-1], gppString: '' }, true); return { cmpStatus: 'loaded', signalStatus: 'ready' }; });
  };
  addEventListener('load', () => setTimeout(cmpStubs, 0), { once: true });

  // Meta pixel and other queue-style trackers.
  const fbq = function () { const p = arguments[arguments.length - 1]; if (p && typeof p.eventCallback === 'function') later(p.eventCallback); };
  fbq.callMethod = () => {}; fbq.queue = []; fbq.push = fbq; fbq.loaded = true; fbq.version = '2.0';
  def('fbq', fbq); def('_fbq', fbq);
  for (const n of ['_paq', '_hsq', 'criteo_q', '_kmq', '_linkedin_data_partner_ids']) def(n, runQ(false));
  def('pbjs', { que: runQ(true), cmd: runQ(true), offEvent() {}, getAdserverTargeting: () => ({}), getHighestCpmBids: () => [], getAllWinningBids: () => [], requestBids(o) { if (o && typeof o.bidsBackHandler === 'function') later(o.bidsBackHandler, {}); }, setTargetingForGPTAsync() {}, addAdUnits() {}, onEvent() {}, getBidResponses: () => ({}), setConfig() {}, getConfig() {}, removeAdUnit() {}, adUnits: [] });
  def('apstag', { init() {}, fetchBids(o, cb) { later(cb, []); }, setDisplayBids() {}, targetingKeys: () => [] });

  if (mode === 'universal') for (const n of (window.__ATS_GLOBALS__ || [])) def(n, chain());
  for (const n of (window.__STUB_EXTRA__ || [])) def(n, chain());

  Object.defineProperty(window, '__atsStubs', { value: installed });
})();
//# sourceURL=__ats_stubs__
