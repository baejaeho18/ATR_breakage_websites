#!/usr/bin/env node
// Turn raw visits (crawl.mjs output) into per-site facts and an aggregate summary.
//
//   node analyze.mjs --runs <dir> --out <dir> [--lists <dir>]
//
// <runs> holds cdp/, and optionally ext/ and block/, from the same site list.
// Writes:
//   <out>/ats_scripts.csv      one row per ATS script load (cdp): when, who loaded it,
//                              what it attaches to, who depends on it
//   <out>/dependency_edges.csv one row per (ATS global, consumer script) edge
//   <out>/site_facts.jsonl     per-site facts (incl. ext and block comparisons)
//   <out>/summary.json         aggregates used by the report
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import { loadBlockingEngine, classifyUrl, etld1 } from './lib/classify.mjs';

function parseArgs(argv) {
  const o = { runs: null, out: null, lists: process.env.ATS_LISTS_DIR || '/home/user/atr_data/lists' };
  for (let i = 0; i < argv.length; i += 1) {
    if (argv[i] === '--runs') o.runs = argv[++i];
    else if (argv[i] === '--out') o.out = argv[++i];
    else if (argv[i] === '--lists') o.lists = argv[++i];
  }
  if (!o.runs || !o.out) throw new Error('--runs and --out are required');
  return o;
}
const opt = parseArgs(process.argv.slice(2));
const engine = loadBlockingEngine(opt.lists);
const read = (f) => JSON.parse(zlib.gunzipSync(fs.readFileSync(f)));
const bare = (u) => (typeof u === 'string' ? u : '').split('#')[0];
const noQuery = (u) => bare(u).split('?')[0];

// ------------------------------------------------------------------ helpers
// Visits that did not reach a real page: network error, HTTP error, tiny
// bot-challenge pages. Kept in the facts, excluded from attachment stats.
function pageStatus(v) {
  if (v.error && !v.nav) return 'crawler_error';
  if (!v.nav || v.nav.error) return v.nav && /ERR_NAME_NOT_RESOLVED|ERR_CONNECTION|ERR_CERT|ERR_SSL|ERR_ADDRESS/.test(v.nav.error) ? 'unreachable' : 'nav_error';
  if (v.nav.status >= 400) return `http_${v.nav.status >= 500 ? '5xx' : v.nav.status === 403 || v.nav.status === 429 ? '403_429' : '4xx'}`;
  return 'ok';
}

function topHooks(v) { return (v.hooks || []).find((h) => h.snap && h.snap.meta && h.snap.meta.is_top) || null; }
function allHookEvents(v) {
  const out = [];
  for (const h of v.hooks || []) {
    if (!h.snap || typeof h.snap !== 'object' || !h.snap.events) continue;
    for (const e of h.snap.events) out.push({ ...e, frame_url: h.snap.meta.href, top: h.snap.meta.is_top });
  }
  return out;
}

function phaseOf(t, ms) {
  if (t == null) return 'unknown';
  if (ms.fcp != null && t < ms.fcp) return 'before_fcp';
  if (ms.dcl != null && t < ms.dcl) return 'before_dcl';
  if (ms.load != null && t < ms.load) return 'dcl_to_load';
  if (ms.load != null) return t < ms.load + 3000 ? 'load_to_+3s' : 'after_+3s';
  return 'no_load_event';
}

const CMP_RE = /osano\.com|cookielaw\.org|onetrust\.com|didomi\.io|cookiebot\.com|usercentrics\.eu|quantcast\.com\/choice|consensu\.org|trustarc\.com|sourcepoint|privacy-mgmt\.com|consentmanager\.net|iubenda\.com|cookieyes\.com|termly\.io|axept\.io|sirdata\.com|cmp\./;
function loaderKind(loaderUrl, docUrl, site1, atsOf) {
  if (!loaderUrl) return 'unknown';
  if (bare(loaderUrl) === bare(docUrl)) return 'inline_1p';
  if (loaderUrl === 'eval') return 'eval';
  if (loaderUrl === '<anonymous>') return 'anonymous_eval';
  if (CMP_RE.test(loaderUrl)) return 'cmp';
  const a = atsOf(loaderUrl);
  if (a) return /googletagmanager\.com\/gtm|tags\.tiqcdn|assets\.adobedtm|tealium|ensighten|segment\.com\/analytics|gtm\.js/.test(loaderUrl) ? 'tag_manager' : `ats_${a.category}`;
  return etld1(loaderUrl) === site1 ? 'external_1p' : 'external_3p_nonats';
}

// ------------------------------------------------------------------ cdp visit
function analyzeCdp(v) {
  const status = pageStatus(v);
  const finalUrl = (v.nav && v.nav.final_url) || v.url;
  const site1 = etld1(finalUrl);
  const facts = { site: v.site, status, final_url: finalUrl, load_ms: v.nav && v.nav.load_ms };
  if (status !== 'ok' || !v.net) return { facts, rows: [], edges: [] };

  const reqs = new Map();
  for (const e of v.net) {
    if (e.ev === 'req') {
      if (reqs.has(e.id)) continue; // keep first hop of redirect chains
      reqs.set(e.id, { ...e });
    } else if (reqs.has(e.id)) Object.assign(reqs.get(e.id), e.ev === 'resp' ? { status: e.status, mime: e.mime, t_resp: e.ts } : e.ev === 'done' ? { t_done: e.ts, bytes: e.bytes } : { failed: e.error });
  }
  const list = [...reqs.values()];
  const mainDoc = list.find((r) => r.type === 'Document');
  if (!mainDoc) return { facts: { ...facts, status: 'no_main_document' }, rows: [], edges: [] };
  const mainFrame = mainDoc.frame;
  const navTs = mainDoc.ts; const navWall = mainDoc.wall * 1000;
  const rel = (ts) => (ts == null ? null : Math.round((ts - navTs) * 1000));
  const relWall = (w) => (w == null ? null : Math.round(w - navWall));
  const ms = {};
  for (const l of v.lifecycle || []) {
    if (l.frame !== mainFrame || l.ts < navTs) continue; // skip the initial about:blank
    const k = { DOMContentLoaded: 'dcl', load: 'load', firstContentfulPaint: 'fcp' }[l.name];
    if (k && ms[k] == null) ms[k] = rel(l.ts);
  }
  facts.milestones = ms;

  const atsCache = new Map();
  const atsOf = (u) => {
    if (!u || !/^https?:/.test(u)) return null;
    if (!atsCache.has(u)) atsCache.set(u, classifyUrl(engine, u, finalUrl, 'script'));
    return atsCache.get(u);
  };
  const typeMap = { Script: 'script', Image: 'image', XHR: 'xhr', Fetch: 'xhr', Ping: 'ping', Document: 'sub_frame', Stylesheet: 'stylesheet', Media: 'media', Font: 'font', Other: 'other' };

  // first request time per URL (for chain reconstruction)
  const byUrl = new Map();
  for (const r of list) if (!byUrl.has(bare(r.url))) byUrl.set(bare(r.url), r);

  const loaderOf = (r) => {
    const i = r.initiator || {};
    if (i.type === 'parser') return { how: 'parser', url: i.url || r.url };
    if (i.type === 'script' && i.stack && i.stack.length) {
      // our own hook frames wrap appendChild & co.; they are never the loader
      const st = i.stack.filter((f) => f.url && f.url !== '__ats_hooks__');
      const sync = st.find((f) => !f.async);
      const any = st[0];
      const f = sync || any;
      return { how: sync ? 'script' : 'script_async_parent', url: f ? f.url : null, fn: f && f.fn, async_desc: !sync && any ? any.async : undefined };
    }
    return { how: i.type || 'unknown', url: i.url || null };
  };

  const atsReqs = [];
  const counts = { requests: list.length, ats_requests: 0, ats_scripts: 0, ats_by_type: {}, ats_3p: 0, ats_1p_hosted: 0, ats_iframe_docs: 0 };
  for (const r of list) {
    if (r === mainDoc || !/^https?:/.test(r.url)) continue;
    const c = classifyUrl(engine, r.url, finalUrl, typeMap[r.type] || 'other');
    if (!c) continue;
    counts.ats_requests += 1;
    counts.ats_by_type[r.type] = (counts.ats_by_type[r.type] || 0) + 1;
    if (etld1(r.url) === site1) counts.ats_1p_hosted += 1; else counts.ats_3p += 1;
    if (r.type === 'Script') counts.ats_scripts += 1;
    if (r.type === 'Document') counts.ats_iframe_docs += 1;
    atsReqs.push({ r, c });
  }
  facts.counts = counts;

  // hooks: attachment per script URL
  const events = allHookEvents(v);
  const by = new Map();
  const get = (u) => { const k = bare(u); if (!by.has(k)) by.set(k, { inserted_elements: 0, inserted_resources: 0, inserted_iframes: 0, listeners: new Set(), sinks: 0, beacons: 0, cookie_set: 0, cookie_get: 0, storage: 0, fp: new Set(), globals_written: new Set(), doc_write: 0 }); return by.get(k); };
  const firstRead = new Map(); // global -> earliest read by a non-ATS script
  const edges = [];
  const writers = new Map(); // global -> first writer url
  for (const e of events) {
    if (!e.who) continue;
    const a = get(e.who);
    switch (e.kind) {
      case 'insert_element': a.inserted_elements += 1; break;
      case 'insert_resource': a.inserted_resources += 1; if (e.el && e.el.tag === 'iframe') a.inserted_iframes += 1; break;
      case 'insert_html': a.inserted_elements += 1; break;
      case 'document_write': a.doc_write += 1; break;
      case 'listen': a.listeners.add(`${e.type}@${/^(window|document|body|html)$/.test(e.target) ? e.target : 'el'}`); break;
      case 'fetch': case 'xhr': case 'websocket': a.sinks += 1; break;
      case 'beacon': a.beacons += 1; a.sinks += 1; break;
      case 'cookie_set': a.cookie_set += e.n || 1; break;
      case 'cookie_get': a.cookie_get += e.n || 1; break;
      case 'storage_getItem': case 'storage_setItem': case 'storage_removeItem': a.storage += e.n || 1; break;
      case 'global_write': a.globals_written.add(e.g); if (!writers.has(e.g)) writers.set(e.g, { url: e.who, t: relWall(e.t) }); break;
      default: if (e.kind && e.kind.startsWith('fp_')) a.fp.add(e.kind.slice(3));
    }
  }
  // Scripts that read many undefined ATS globals are probing the environment
  // (bot detection, ad-block detection, fingerprinting), not using an API.
  const probeCount = new Map();
  for (const e of events) {
    if (e.kind === 'global_read' && e.defined === false && e.who) probeCount.set(bare(e.who), (probeCount.get(bare(e.who)) || 0) + 1);
  }
  const isProbe = (u) => (probeCount.get(bare(u)) || 0) >= 6;
  for (const e of events) {
    if ((e.kind !== 'global_read' && e.kind !== 'global_call') || !e.who) continue;
    const readerAts = atsOf(e.who);
    const w = writers.get(e.g);
    const writerUrl = w ? w.url : null;
    if (writerUrl && bare(writerUrl) === bare(e.who)) continue; // self use
    const consumer = readerAts ? (/googletagmanager|gtm/.test(e.who) ? 'tag_manager' : 'ats') : bare(e.who) === bare(finalUrl) ? 'inline_1p' : CMP_RE.test(e.who) ? 'cmp' : e.who === '<anonymous>' ? 'anonymous_eval' : etld1(e.who) === site1 ? 'external_1p' : 'external_3p';
    const t = relWall(e.t);
    edges.push({
      site: v.site, global: e.g, kind: e.kind, consumer_kind: consumer, consumer: noQuery(e.who).slice(0, 200),
      writer: writerUrl ? noQuery(writerUrl).slice(0, 200) : '', writer_kind: !writerUrl ? 'none' : writerUrl === '<anonymous>' ? 'anonymous' : bare(writerUrl) === bare(finalUrl) ? 'inline_1p' : atsOf(writerUrl) ? 'ats' : etld1(writerUrl) === site1 ? 'external_1p' : 'external_3p',
      before_defined: e.defined === false, t, phase: phaseOf(t, ms), arg0: e.arg0 || '', top: e.top, probe: isProbe(e.who) ? 1 : 0,
    });
    if (isProbe(e.who)) continue;
    if (!readerAts && (!firstRead.has(e.g) || t < firstRead.get(e.g))) firstRead.set(e.g, t);
  }

  // per ATS script rows
  const rows = [];
  const visible = (topHooks(v) && topHooks(v).snap.elements) || [];
  const ownedArea = new Map(); const ownedAbove = new Map();
  for (const el of visible) {
    if (!el.owner || !el.direct) continue;
    const k = bare(el.owner);
    ownedArea.set(k, (ownedArea.get(k) || 0) + el.box[2] * el.box[3]);
    if (el.above_fold) ownedAbove.set(k, (ownedAbove.get(k) || 0) + 1);
  }
  const parsedAt = new Map();
  for (const s of v.scripts || []) if (s.url && !parsedAt.has(bare(s.url))) parsedAt.set(bare(s.url), s);
  const covByUrl = new Map();
  for (const c of v.coverage || []) if (c.url && !covByUrl.has(bare(c.url))) covByUrl.set(bare(c.url), c);

  const depth = (url, seen = new Set()) => {
    const r = byUrl.get(bare(url));
    if (!r || seen.has(r.id)) return 0;
    seen.add(r.id);
    const l = loaderOf(r);
    if (l.how === 'parser' || !l.url || bare(l.url) === bare(finalUrl) || r.frame !== mainFrame && l.how === 'parser') return 1;
    return 1 + depth(l.url, seen);
  };

  for (const { r, c } of atsReqs) {
    if (r.type !== 'Script' && r.type !== 'Document') continue;
    const l = loaderOf(r);
    const t = rel(r.ts);
    const a = by.get(bare(r.url));
    const ps = parsedAt.get(bare(r.url));
    const cov = covByUrl.get(bare(r.url));
    const gw = a ? [...a.globals_written] : [];
    const consumers = edges.filter((e) => !e.probe && gw.includes(e.global) && !['ats', 'tag_manager'].includes(e.consumer_kind));
    rows.push({
      site: v.site, url: noQuery(r.url).slice(0, 200), host: (() => { try { return new URL(r.url).hostname; } catch (e) { return ''; } })(),
      category: c.category, rtype: r.type, frame: r.frame === mainFrame ? 'top' : 'iframe',
      party: etld1(r.url) === site1 ? '1p_hosted' : '3p',
      t_request: t, phase: phaseOf(t, ms), t_done: rel(r.t_done), blocked_net: r.failed ? 1 : 0, priority: r.prio,
      loaded_by: l.how, loader: l.url ? noQuery(l.url).slice(0, 200) : '', loader_kind: l.how === 'parser' ? (r.frame === mainFrame ? 'static_html' : 'static_html_iframe') : loaderKind(l.url, finalUrl, site1, atsOf),
      chain_depth: depth(r.url),
      parsed: ps ? 1 : 0,
      inserted_elements: a ? a.inserted_elements : 0, inserted_resources: a ? a.inserted_resources : 0, inserted_iframes: a ? a.inserted_iframes : 0,
      visible_area: ownedArea.get(bare(r.url)) || 0, visible_above_fold: ownedAbove.get(bare(r.url)) || 0,
      listeners: a ? [...a.listeners].slice(0, 12).join(' ') : '', n_listener_kinds: a ? a.listeners.size : 0,
      net_sinks: a ? a.sinks : 0, beacons: a ? a.beacons : 0, cookie_set: a ? a.cookie_set : 0, storage: a ? a.storage : 0, fp: a ? [...a.fp].join(' ') : '',
      globals_written: gw.join(' '), consumers_non_ats: [...new Set(consumers.map((e) => e.consumer_kind))].join(' '),
      n_consumer_edges: consumers.length, first_consumer_read: consumers.length ? Math.min(...consumers.map((e) => e.t)) : '',
      consumer_before_load: consumers.some((e) => e.t != null && e.t < t) ? 1 : 0,
      cov_fns: cov ? cov.fns : '', cov_called: cov ? cov.called : '',
    });
  }

  // first-party consumers of ATS globals: how early do they need the API?
  facts.globals = {};
  for (const [g, t] of firstRead) facts.globals[g] = { first_non_ats_read: t, writer: writers.has(g) ? noQuery(writers.get(g).url).slice(0, 150) : null };
  const top = topHooks(v);
  facts.hooks = top ? { installed_rel: relWall(top.snap.meta.installed_at), scripts_in_dom_at_install: top.snap.meta.scripts_in_dom_at_install, frames: (v.hooks || []).length, frames_with_hooks: (v.hooks || []).filter((h) => h.snap && h.snap.meta).length } : null;
  facts.lcp = top && top.snap.meta.lcp ? { t: relWall(top.snap.meta.lcp.at), url: top.snap.meta.lcp.url ? noQuery(top.snap.meta.lcp.url).slice(0, 150) : null, owner: (() => { const id = top.snap.meta.lcp.el && top.snap.meta.lcp.el.id; const el = visible.find((x) => x.id === id); return el ? el.owner : null; })() } : null;
  facts.exceptions = (v.exceptions || []).length;
  facts.ats_script_rows = rows.length;
  // what fraction of ATS script loads have a known loader, by signal
  facts.attribution = {
    ats_loads: rows.length,
    cdp_initiator_known: rows.filter((x) => x.loader).length,
    hooks_insert_seen: rows.filter((x) => hookSawInsert(events, x.url)).length,
  };
  return { facts, rows, edges, vanillaExceptions: v.exceptions || [], ctx: { finalUrl, site1, atsOf, visible, events, rows } };
}

function hookSawInsert(events, url) {
  const u = noQuery(url);
  return events.some((e) => (e.kind === 'insert_resource' && e.el && e.el.src && noQuery(e.el.src) === u) || (e.kind === 'set_src' && noQuery(e.url) === u) || (e.kind === 'document_write' && (e.srcs || []).some((s) => noQuery(s.split(':').slice(1).join(':')) === u)));
}

// ------------------------------------------------------------------ ext visit
function analyzeExt(v, cdpRes) {
  const status = pageStatus(v);
  const out = { status };
  if (status !== 'ok') return out;
  const finalUrl = v.nav.final_url;
  const wr = (v.webrequest || []).filter((e) => e.ev === 'req');
  const ats = wr.filter((e) => e.type !== 'main_frame' && classifyUrl(engine, e.url, finalUrl, e.type === 'sub_frame' ? 'sub_frame' : e.type));
  const atsScripts = ats.filter((e) => e.type === 'script' || e.type === 'sub_frame');
  const events = allHookEvents(v);
  out.webrequest_requests = wr.length;
  out.ats_requests = ats.length;
  out.ats_script_loads = atsScripts.length;
  out.ats_loader_from_hooks = atsScripts.filter((e) => hookSawInsert(events, e.url)).length;
  // webRequest initiator is an origin only: it tells 1p vs 3p, not which script
  out.ats_initiator_origin_known = atsScripts.filter((e) => e.initiator).length;
  const top = topHooks(v);
  out.hooks = top ? { scripts_in_dom_at_install: top.snap.meta.scripts_in_dom_at_install, frames_with_hooks: (v.hooks || []).filter((h) => h.snap && h.snap.meta).length, frames: (v.hooks || []).length } : null;
  const kinds = (ev) => new Set(ev.filter((e) => e.kind === 'global_read' || e.kind === 'global_call').map((e) => `${e.g}|${noQuery(e.who)}`));
  out.dep_edges = kinds(events).size;
  if (cdpRes && cdpRes.ctx) {
    const cdpEdges = kinds(cdpRes.ctx.events);
    const extEdges = kinds(events);
    out.dep_edges_cdp = cdpEdges.size;
    out.dep_edges_both = [...extEdges].filter((k) => cdpEdges.has(k)).length;
    const cdpAts = new Set(cdpRes.rows.map((r) => r.url));
    const extAts = new Set(atsScripts.map((e) => noQuery(e.url)));
    out.ats_scripts_cdp = cdpAts.size; out.ats_scripts_ext = extAts.size;
    out.ats_scripts_both = [...extAts].filter((u) => cdpAts.has(u)).length;
  }
  return out;
}

// ------------------------------------------------------------------ block visit
const normMsg = (m) => String(m || '').replace(/https?:\/\/\S+/g, 'URL').replace(/\d+/g, 'N').slice(0, 160);
const elKey = (e) => `${e.tag}|${e.eid || ''}|${(e.cls || '').split(/\s+/)[0] || ''}|${e.text || ''}`;

function analyzeBlock(v, cdpRes) {
  cdpRes.vanillaExceptions = cdpRes.vanillaExceptions || [];
  const status = pageStatus(v);
  const out = { status };
  if (status !== 'ok' || !cdpRes || !cdpRes.ctx) return out;
  const { atsOf, visible: vanillaEls, finalUrl, site1 } = cdpRes.ctx;
  out.blocked = (v.blocked || []).length;
  out.blocked_scripts = (v.blocked || []).filter((b) => b.type === 'script').length;
  // exceptions that appear only when ATS is blocked (CDP Runtime.exceptionThrown:
  // has the throwing script URL and a stack even for cross-origin scripts)
  const vanillaMsgs = new Set((cdpRes.vanillaExceptions || []).map((e) => normMsg(e.text.split('\n')[0])));
  const newErrs = (v.exceptions || []).filter((e) => !vanillaMsgs.has(normMsg(e.text.split('\n')[0])));
  const atsGlobalsRe = /\b(ga|gtag|_gaq|dataLayer|googletag|adsbygoogle|fbq|_paq|_hsq|mixpanel|amplitude|analytics|hj|_satellite|utag|s_gi|Sentry|NREUM|newrelic|__tcfapi|ym|twq|ttq|pintrk|criteo_q|apstag|pbjs|OneTrust|Optanon|Didomi|Cookiebot|clarity|optimizely|google_tag_manager|_linkedin|lintrk|snaptr|COMSCORE|Raven|FS|LogRocket)\b/;
  out.new_errors = newErrs.slice(0, 15).map((e) => {
    const file = e.url || (e.stack && e.stack.find((f) => f.url) || {}).url || '';
    const msg = e.text.split('\n')[0];
    return {
      msg: msg.slice(0, 160), file: noQuery(file).slice(0, 160),
      file_kind: !file ? 'unknown' : bare(file) === bare(finalUrl) ? 'inline_1p' : atsOf(file) ? 'ats' : CMP_RE.test(file) ? 'cmp' : etld1(file) === site1 ? 'external_1p' : 'external_3p',
      error_type: (msg.match(/^(?:Uncaught )?(\w*Error)/) || [])[1] || 'other',
      names_ats_global: (msg.match(atsGlobalsRe) || [])[1] || null,
      undefined_name: (msg.match(/(\S+) is not defined|Cannot read properties of (?:undefined|null) \(reading '([^']+)'\)|(\S+) is not a function/) || []).slice(1).find(Boolean) || null,
    };
  });
  // resource-load failures caught by the hooks' capture-phase error listener
  out.resource_errors = allHookEvents(v).filter((e) => e.kind === 'js_error' && e.msg === 'undefined' && !e.file).length;
  out.n_new_errors = newErrs.length;
  // visible elements present without blocking but missing with blocking
  const blockTop = topHooks(v);
  const blockEls = blockTop ? blockTop.snap.elements : [];
  const have = new Set(blockEls.map(elKey));
  const totalArea = vanillaEls.reduce((s, e) => s + e.box[2] * e.box[3], 0) || 1;
  const missing = vanillaEls.filter((e) => !have.has(elKey(e)));
  const kindOf = (o) => (!o ? 'parser_html' : bare(o) === bare(finalUrl) ? 'inline_1p' : atsOf(o) ? 'ats' : etld1(o) === site1 ? 'external_1p' : 'external_3p');
  const miss = {};
  for (const e of missing) {
    const k = kindOf(e.owner);
    miss[k] = miss[k] || { n: 0, area: 0, above_fold: 0, clickable: 0 };
    miss[k].n += 1; miss[k].area += e.box[2] * e.box[3];
    if (e.above_fold) miss[k].above_fold += 1;
    if (e.clickable) miss[k].clickable += 1;
  }
  for (const k of Object.keys(miss)) miss[k].area_frac = +(miss[k].area / totalArea).toFixed(4);
  // candidate cause of collateral loss: the non-ATS owner script consumed an
  // ATS global whose writer was blocked in this run
  const blockedSet = new Set((v.blocked || []).map((b) => noQuery(b.url)));
  const ownerEdges = new Map();
  for (const e of cdpRes.edges) {
    if (e.probe || !e.writer) continue;
    if (!ownerEdges.has(e.consumer)) ownerEdges.set(e.consumer, []);
    ownerEdges.get(e.consumer).push(e);
  }
  const chains = new Map();
  for (const e of missing) {
    const k = kindOf(e.owner);
    if (k === 'ats' || k === 'parser_html') continue;
    for (const ed of ownerEdges.get(noQuery(e.owner)) || []) {
      const key = `${noQuery(e.owner)} -> ${ed.global} <- ${ed.writer}`;
      const c = chains.get(key) || { owner: noQuery(e.owner).slice(0, 150), owner_kind: k, global: ed.global, writer: ed.writer, writer_blocked: blockedSet.has(ed.writer), missing_n: 0, area: 0 };
      c.missing_n += 1; c.area += e.box[2] * e.box[3];
      chains.set(key, c);
    }
  }
  out.cause_chains = [...chains.values()].sort((a, b) => b.area - a.area).slice(0, 10);
  out.missing = miss;
  out.vanilla_elements = vanillaEls.length; out.block_elements = blockEls.length;
  // non-ATS-owned visible content lost: the signal of collateral breakage
  const coll = ['parser_html', 'inline_1p', 'external_1p', 'external_3p'].reduce((s, k) => s + (miss[k] ? miss[k].area_frac : 0), 0);
  out.collateral_area_frac = +coll.toFixed(4);
  out.collateral_missing_n = ['parser_html', 'inline_1p', 'external_1p', 'external_3p'].reduce((s, k) => s + (miss[k] ? miss[k].n : 0), 0);
  out.load_ms = v.nav.load_ms;
  return out;
}

// ------------------------------------------------------------------ main
function csv(rows) {
  if (!rows.length) return '';
  const cols = Object.keys(rows[0]);
  const esc = (x) => { const s = x == null ? '' : String(x); return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; };
  return `${cols.join(',')}\n${rows.map((r) => cols.map((c) => esc(r[c])).join(',')).join('\n')}\n`;
}

fs.mkdirSync(opt.out, { recursive: true });
const cdpDir = path.join(opt.runs, 'cdp');
const files = fs.readdirSync(cdpDir).filter((f) => f.endsWith('.json.gz')).sort();
const allRows = []; const allEdges = [];
const factsOut = fs.createWriteStream(path.join(opt.out, 'site_facts.jsonl'));
for (const f of files) {
  let v;
  try { v = read(path.join(cdpDir, f)); } catch (e) { continue; }
  let res;
  try { res = analyzeCdp(v); } catch (e) { console.error(`skip ${f}: ${e.message}`); continue; }
  allRows.push(...res.rows); allEdges.push(...res.edges);
  const facts = res.facts;
  for (const mode of ['ext', 'block']) {
    const p = path.join(opt.runs, mode, f);
    if (!fs.existsSync(p)) continue;
    try {
      const mv = read(p);
      facts[mode] = mode === 'ext' ? analyzeExt(mv, res) : analyzeBlock(mv, res);
    } catch (e) { facts[mode] = { status: 'read_error' }; }
  }
  factsOut.write(`${JSON.stringify(facts)}\n`);
}
factsOut.end();
fs.writeFileSync(path.join(opt.out, 'ats_scripts.csv'), csv(allRows));
fs.writeFileSync(path.join(opt.out, 'dependency_edges.csv'), csv(allEdges));
console.error(`analyzed ${files.length} visits: ${allRows.length} ATS script/frame loads, ${allEdges.length} dependency edges`);
