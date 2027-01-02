#!/usr/bin/env node
// Visit breakage-dataset sites and record where/when ATS resources attach.
//
// Modes (same page-world hooks in every mode, extension/hooks.js):
//   cdp   : hooks + DevTools-protocol signals (network initiator stacks with
//           async parents, scriptParsed, exceptions, frame creation stacks,
//           optional precise coverage). Nothing is blocked.
//   ext   : hooks loaded by an MV3 extension (MAIN world, document_start) +
//           chrome.webRequest / webNavigation from its service worker. No CDP
//           domain is enabled: this is what a deployed extension could see.
//   block : cdp + every request matched by EasyList/EasyPrivacy blocking rules
//           is aborted, with the lists' exceptions removed (the condition the
//           breakage-fix rules were written for).
//   shadow: the same ATS requests are not aborted: code (script, stylesheet, frame document) is
//           fetched without Referer/Cookie and runs; everything else they send (xhr, fetch,
//           beacon, pixel, media, websocket) is answered locally with an empty response and
//           never leaves the browser. Shadow execution: what the page would do with ATS code
//           present, without the tracking egress.
//   stub  : no ATS request leaves the browser: code requests get an empty 200 (onload fires),
//           data requests an empty response, and lib/stubs.js (generic API stubs, CMP answers,
//           anti-flicker release) is installed at document_start. The current-visit stopgap
//           that needs no LLM.
//   late  : in-place recovery inside the same visit: behaves as block until 1 s after the load
//           event (when a real-time detector would have fired), then switches to shadow rules
//           and re-inserts the main-frame scripts it blocked, in order, without reloading.
//
// Usage:
//   node crawl.mjs --mode cdp --sites sites.jsonl --out runs/ [--limit N] [--offset N]
//                  [--workers 3] [--coverage] [--screenshot] [--only a.com,b.com]
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { PAGE_STATE } from './lib/pagestate.mjs';
import { WALL_TXT, REM_CHECK, REM_WALL, missingNames } from './lib/remedy.mjs';
import { buildPatchInput } from './lib/patch_input.mjs';
import { ATS_GLOBALS } from './lib/ats_globals.mjs';
import { loadBlockingEngine, classifyUrl, loadFixedEngine, fixedDecision, loadFixTargetEngine, fixTarget, loadCosmeticEngine, etld1 } from './lib/classify.mjs';
import { extractFeaturesFromDOM, DOMMonitor } from '@ghostery/adblocker-content';

// ---- P5 pre-execution application ----
// PRE_MAP: {site: [registrable domains predicted safe to block]} (pred_eval.py --dump)
const PRE = (() => {
  let m = null;
  return { block: (site) => { if (!m) m = process.env.PRE_MAP ? JSON.parse(fs.readFileSync(process.env.PRE_MAP, 'utf8')) : {}; return new Set(m[site] || []); } };
})();
function regDomain(u) {
  let h = ''; try { h = new URL(u).hostname; } catch (e) { return ''; }
  const p = h.split('.');
  return (p.length > 2 && p[p.length - 1].length === 2 && ['co', 'com', 'ne', 'or', 'ac', 'go'].includes(p[p.length - 2])) ? p.slice(-3).join('.') : p.slice(-2).join('.');
}
// EasyList element-hiding rules (generic + this site's), applied as a stylesheet at document start
// so ad slots never render empty. Extended syntax (#?#, :-abp-, :has-text, ...) is skipped.
let COSMETIC = null;
function cosmetic() {
  if (COSMETIC) return COSMETIC;
  const gen = []; const bySite = new Map(); const exc = new Map();
  for (const f of ['easylist_easylist.txt']) {
    for (const l of fs.readFileSync(path.join(process.env.ATS_LISTS_DIR || '/home/user/atr_data/lists', f), 'utf8').split(/\r?\n/)) {
      if (!l || l[0] === '!' || l.includes('#?#') || l.includes('#$#') || /:-abp-|:has-text|:contains|:matches-|:upward|:remove|:style|:xpath|:min-text/.test(l)) continue;
      let i = l.indexOf('#@#');
      if (i >= 0) { for (const d of l.slice(0, i).split(',')) if (d) { if (!exc.has(d)) exc.set(d, new Set()); exc.get(d).add(l.slice(i + 3)); } continue; }
      i = l.indexOf('##'); if (i < 0) continue;
      const doms = l.slice(0, i); const sel = l.slice(i + 2);
      if (!doms) gen.push(sel);
      else for (const d of doms.split(',')) if (d && d[0] !== '~') { if (!bySite.has(d)) bySite.set(d, []); bySite.get(d).push(sel); }
    }
  }
  COSMETIC = { gen, bySite, exc };
  return COSMETIC;
}
const KIDS = { m: null };
function collapseScript(site) {
  const c = cosmetic();
  const host = site.split('.'); const sels = [...c.gen]; const ex = new Set();
  for (let k = 0; k < host.length - 1; k++) { const d = host.slice(k).join('.'); for (const x of c.bySite.get(d) || []) sels.push(x); for (const x of c.exc.get(d) || []) ex.add(x); }
  const css = sels.filter((x) => !ex.has(x)).map((x) => `${x}{display:none!important}`).join('\n');
  return `(()=>{const s=document.createElement('style');s.id='__atr_collapse';s.textContent=${JSON.stringify(css)};
const put=()=>{const r=document.documentElement;if(!r)return false;(document.head||r).appendChild(s);return true;};
if(!put()){const o=new MutationObserver(()=>{if(put())o.disconnect();});o.observe(document,{childList:true,subtree:true});}
window.__atrCollapseN=${sels.length};})();`;
}
// Visible ad slots left empty at settle (the "neutralized but it shows" cost), plus collapse risk:
// non-ad text hidden by the collapse stylesheet.
const SLOT_MEASURE = () => {
  const AD = /(^|[\s#_-])(ad|ads|adv|advert\w*|adslot|ad-slot|adunit|ad-unit|dfp|gpt|sponsor\w*|banner)([\s_-]|$)|google_ads|adsbygoogle|div-gpt-ad|taboola|outbrain|teads|adfox|criteo/i;
  const vw = innerWidth, vh = innerHeight; const out = { n: 0, area: 0, n_fold: 0, area_fold: 0, filled: 0, list: [] };
  const seen = new Set();
  for (const e of document.querySelectorAll('div,ins,aside,section,iframe,span')) {
    const tag = (e.id || '') + ' ' + (typeof e.className === 'string' ? e.className : '') + ' ' + e.tagName.toLowerCase();
    if (!AD.test(tag)) continue;
    let p = e.parentElement, inner = false; while (p) { if (seen.has(p)) { inner = true; break; } p = p.parentElement; } if (inner) continue;
    const b = e.getBoundingClientRect(); if (b.width < 40 || b.height < 40) continue;
    const cs = getComputedStyle(e); if (cs.visibility === 'hidden' || +cs.opacity === 0) continue;
    seen.add(e);
    const media = [...e.querySelectorAll('img,iframe,video,canvas,svg,object,embed')].some((m) => { const r = m.getBoundingClientRect(); return r.width * r.height >= 0.25 * b.width * b.height && getComputedStyle(m).visibility !== 'hidden'; });
    const text = (e.innerText || '').replace(/\s+/g, '').replace(/^(advertisement|anzeige|publicité|publicidad|pubblicità|реклама|광고|广告|広告|ad|ads)$/i, '').length;
    if (media || text > 20) { out.filled += 1; continue; }
    const top = b.top + scrollY, a = b.width * b.height;
    out.n += 1; out.area += a; if (top < vh) { out.n_fold += 1; out.area_fold += Math.max(0, Math.min(b.bottom, vh) - Math.max(b.top, 0)) * Math.min(b.width, vw); }
    if (out.list.length < 12) out.list.push({ k: tag.slice(0, 80), w: Math.round(b.width), h: Math.round(b.height), y: Math.round(top) });
  }
  out.vp = vw * vh;
  const st = document.getElementById('__atr_collapse');
  if (st && st.sheet) {
    let hid = 0, txt = 0; const ex = [];
    for (const r of st.sheet.cssRules) { let els; try { els = document.querySelectorAll(r.selectorText); } catch (er) { continue; } for (const el of els) { hid += 1; const t = (el.textContent || '').replace(/\s+/g, ' ').trim(); if (t.length > 200 && !AD.test((el.id || '') + ' ' + (typeof el.className === 'string' ? el.className : ''))) { txt += 1; if (ex.length < 5) ex.push({ sel: r.selectorText.slice(0, 80), t: t.slice(0, 80) }); } } if (hid > 3000) break; }
    out.collapse = { rules: st.sheet.cssRules.length, hidden: hid, hidden_text_blocks: txt, ex };
  }
  return out;
};

const require = createRequire(import.meta.url);
const { chromium, request: pwRequest } = require(require.resolve('playwright', { paths: [process.cwd(), '/opt/node-tools/node_modules'] }));
const VER = 4;
const HERE = path.dirname(fileURLToPath(import.meta.url));
const HOOKS = fs.readFileSync(path.join(HERE, 'extension/hooks.js'), 'utf8');
const STUBS = fs.readFileSync(path.join(HERE, 'lib/stubs.js'), 'utf8');
const RTF = fs.readFileSync(path.join(HERE, process.env.RTF_V4 ? 'lib/rtfacade4.js' : 'lib/rtfacade.js'), 'utf8');
// rtfs helpers. SH_LIST runs in the shadow page: visible, non-ad elements with a stable path
// (from the nearest id). US_MISSING runs in the user's page: which of them are missing there
// (top-level only, parent present). US_INSERT puts the shadow image in the user's page.
const SIG_FN = `const sigOf = (e) => { const c = typeof e.className === 'string' ? e.className.trim().split(/\\s+/).filter(Boolean).sort().slice(0, 3).join('.') : ''; const t = (e.textContent || '').replace(/\\s+/g, ' ').trim().slice(0, 40); const im = e.tagName === 'IMG' ? (e.currentSrc || e.src || '').split('?')[0].split('/').pop() : ''; return e.tagName + '|' + c + '|' + t + '|' + im; };`;
const SH_LIST = new Function('blockedHosts', `${SIG_FN}
  const BH = new Set(blockedHosts || []); const V3 = !!blockedHosts;
  const AD2 = /ncu|ad[-_]?(slot|unit|container|wrap|box|zone|place|vert)|advert|sponsor|promo|newsletter|popup|modal|subscribe|klaviyo|attentive|privy|optin|banner|overlay|dialog|toast|cookie|consent/i;
  const host = (u) => { try { return new URL(u, location.href).hostname; } catch (e) { return ''; } };
  const content = (e) => { if ((e.textContent || '').replace(/\\s+/g, '').length >= 20) return true; for (const m of e.querySelectorAll('img,iframe,video,picture source,canvas,svg')) { const u = m.currentSrc || m.src || m.getAttribute('srcset') || ''; if (m.tagName === 'CANVAS' || m.tagName.toLowerCase() === 'svg') return true; if (u && !BH.has(host(u))) return true; } return false; };
  const floating = (e) => { for (let a = e, i = 0; a && a !== document.body && i < 8; a = a.parentElement, i++) { const c = getComputedStyle(a); if (c.position === 'fixed' || c.position === 'sticky' || (c.position === 'absolute' && +c.zIndex > 10)) return true; } return false; };
  const AD = /adViewport|adWrap|adBox|adContainer|(^|[\\s#._-])(ad|ads|adv|advert\\w*|dfp|gpt|sponsor\\w*)([\\s._-]|$)|adsbygoogle|google_ads|aswift|taboola|outbrain|teads|criteo|onetrust|optanon|didomi|cookie|consent|cmp|gdpr/i;
  const out = []; const els = []; const all = document.body ? document.body.getElementsByTagName('*') : [];
  for (let i = 0; i < all.length && out.length < 3000; i++) {
    const e = all[i]; if (/^(SCRIPT|STYLE|LINK|META|NOSCRIPT|BR)$/i.test(e.tagName) || e.namespaceURI !== 'http://www.w3.org/1999/xhtml') continue;
    const id = (e.id || '') + ' ' + (typeof e.className === 'string' ? e.className : '') + ' ' + (e.getAttribute('src') || '');
    if (AD.test(id) || (V3 && AD2.test(id))) continue;
    const b = e.getBoundingClientRect(); if (b.width < 40 || b.height < 20) continue;
    const cs = getComputedStyle(e); if (cs.visibility === 'hidden' || +cs.opacity === 0 || cs.position === 'fixed') continue;
    if (V3 && (b.width * b.height > 0.6 * innerWidth * innerHeight || floating(e) || !content(e))) continue;
    e.setAttribute('data-atr-k', out.length); els.push(e);
    const prev = []; for (let s = e.previousElementSibling; s && prev.length < 3; s = s.previousElementSibling) prev.push(sigOf(s));
    let pe = e.parentElement; const par = []; while (pe && pe !== document.body && par.length < 3) { par.push(sigOf(pe)); pe = pe.parentElement; }
    out.push({ k: out.length, sig: sigOf(e), prev, par, a: b.width * b.height, h: b.height, anc: [] });
  }
  // ancestors among listed elements (for top-level selection)
  for (const it of out) { let pe = els[it.k].parentElement; while (pe && pe !== document.body) { const k = pe.getAttribute('data-atr-k'); if (k !== null) it.anc.push(+k); pe = pe.parentElement; } }
  return out;`);
const US_MISSING = new Function('list', `${SIG_FN}
  const cnt = new Map(); const all = document.body ? document.body.getElementsByTagName('*') : [];
  for (let i = 0; i < all.length; i++) { const e = all[i]; const b = e.getBoundingClientRect(); if (b.width < 10 || b.height < 10) continue; const s = sigOf(e); cnt.set(s, (cnt.get(s) || 0) + 1); }
  const need = new Map(); for (const it of list) need.set(it.sig, (need.get(it.sig) || 0) + 1);
  const missSig = new Set([...need].filter(([s, n]) => (cnt.get(s) || 0) < n).map(([s]) => s));
  const miss = list.filter((it) => missSig.has(it.sig));
  const mk = new Set(miss.map((m) => m.k));
  const top = miss.filter((m) => !m.anc.some((a) => mk.has(a)));
  const pick = top.slice().sort((x, y) => y.a - x.a).slice(0, 8);
  return { n: top.length, pick };`);
const US_INSERT = new Function('o', `${SIG_FN}
  const { m, w, h, url } = o;
  const find = (sig) => { const all = document.body.getElementsByTagName('*'); for (let i = 0; i < all.length; i++) { const e = all[i]; const b = e.getBoundingClientRect(); if (b.width >= 10 && b.height >= 10 && sigOf(e) === sig) return e; } return null; };
  const d = document.createElement('div'); d.className = 'atr-rtfs';
  let where = null, how = null;
  for (const s of m.prev) { const e = find(s); if (e) { where = e; how = 'after'; break; } }
  if (!where) for (const s of m.par) { const e = find(s); if (e) { where = e; how = 'in'; break; } }
  if (!where) return false;
  const pw = (how === 'in' ? where : where.parentElement || where).getBoundingClientRect().width || w; const sc = Math.min(1, pw / w);
  d.style.cssText = 'display:block;width:' + Math.round(w * sc) + 'px;height:' + Math.round(h * sc) + 'px;max-width:100%;background:url("' + url + '") 0 0/100% 100% no-repeat';
  if (how === 'after') where.after(d); else where.prepend(d);
  return how;`);
const DOMLOG = fs.readFileSync(path.join(HERE, 'lib/domlog.js'), 'utf8');
const EXT_DIR = path.join(HERE, 'extension');

function parseArgs(argv) {
  const o = { mode: 'cdp', sites: null, out: 'runs', limit: Infinity, offset: 0, workers: 3, coverage: false, screenshot: false, only: null, lists: process.env.ATS_LISTS_DIR || '/home/user/atr_data/lists', settle: 6000, force: false };
  for (let i = 0; i < argv.length; i += 1) {
    const a = argv[i];
    if (a === '--mode') o.mode = argv[++i];
    else if (a === '--sites') o.sites = argv[++i];
    else if (a === '--out') o.out = argv[++i];
    else if (a === '--limit') o.limit = +argv[++i];
    else if (a === '--offset') o.offset = +argv[++i];
    else if (a === '--workers') o.workers = +argv[++i];
    else if (a === '--modes') o.modes = argv[++i];
    else if (a === '--probe') o.probe = +argv[++i];
    else if (a === '--sites-rules') o.sitesRules = argv[++i];
    else if (a === '--coverage') o.coverage = true;
    else if (a === '--screenshot') o.screenshot = true;
    else if (a === '--shots') o.shots = argv[++i];
    else if (a === '--only') o.only = new Set(argv[++i].split(','));
    else if (a === '--lists') o.lists = argv[++i];
    else if (a === '--settle') o.settle = +argv[++i];
    else if (a === '--force') o.force = true;
    else if (a === '--patches') o.patches = argv[++i]; // {site: [{id, inject: start|load, code, expect}]} for mode patch
    else if (a === '--targets') o.targets = argv[++i]; // {site: [element keys]} for the DOM life log (facade pilot)
    else if (a === '--snaps') o.snaps = argv[++i]; // {site: {key: {html, rect, path}}} offline facade snapshots from a vanilla visit
    else if (a === '--headful') o.headful = true; // real (non-headless) browser; run under xvfb-run
    else throw new Error(`unknown arg ${a}`);
  }
  o.probe = o.probe === undefined ? 8 : o.probe;
  o.sitesRules = o.sitesRules || '/home/user/atr_data/sites.jsonl';
  o.modes = (o.modes || o.mode || '').split(',').filter(Boolean);
  if (!o.modes.length || o.modes.some((m) => !['cdp', 'ext', 'block', 'fixed', 'shadow', 'stub', 'late', 'swap', 'patch', 'rtf', 'rtfs', 'pre', 'pre0', 'block8', 'fixed8', 'stub8', 'shadow8', 'kids'].includes(m))) throw new Error('--modes cdp,block,fixed,ext,shadow,stub,late,swap,patch,rtf,rtfs');
  return o;
}

const COMMON_ARGS = [
  // One renderer target per page, so the page's CDP session also sees
  // cross-site iframes. Applied in every mode so the modes stay comparable.
  '--disable-site-isolation-trials', '--disable-features=IsolateOrigins,site-per-process',
  '--autoplay-policy=no-user-gesture-required', '--no-first-run',
];
const UA_VIEWPORT = { viewport: { width: 1366, height: 900 }, locale: 'en-US', serviceWorkers: 'block', ignoreHTTPSErrors: true };

// a second crawl running alongside must set CRAWL_PROF_ROOT: the cleanup below deletes every extprof-* in it
const PROF_ROOT = process.env.CRAWL_PROF_ROOT || '/tmp/claude-0/s/981676060249/scratchpad';
fs.mkdirSync(PROF_ROOT, { recursive: true });
// profiles left behind by a killed crawl (container restart, ENOSPC): one crawl runs at a time
for (const d of (fs.existsSync(PROF_ROOT) ? fs.readdirSync(PROF_ROOT) : [])) if (d.startsWith('extprof-')) fs.rmSync(`${PROF_ROOT}/${d}`, { recursive: true, force: true });

// --headful: launch a windowed browser (needs a display, e.g. xvfb-run) for sites that refuse headless Chromium
let HEADLESS = true;

async function launch(mode) {
  if (mode === 'ext') {
    const userDir = fs.mkdtempSync(`${PROF_ROOT}/extprof-`);
    const ctx = await chromium.launchPersistentContext(userDir, {
      headless: HEADLESS, channel: 'chromium', ...UA_VIEWPORT,
      args: [...COMMON_ARGS, `--disable-extensions-except=${EXT_DIR}`, `--load-extension=${EXT_DIR}`],
    });
    let sw = ctx.serviceWorkers()[0];
    if (!sw) sw = await ctx.waitForEvent('serviceworker', { timeout: 15000 });
    // delete the profile on close: it grows to ~0.5 GB and is never reused (filled the disk once)
    const close = async () => { await ctx.close().catch(() => {}); try { fs.rmSync(userDir, { recursive: true, force: true }); } catch (e) { /* ignore */ } };
    return { ctx, sw, persistent: true, close, userDir };
  }
  const browser = await chromium.launch({ headless: HEADLESS, args: COMMON_ARGS });
  return { browser, close: () => browser.close().catch(() => {}) };
}

const RTYPE = { document: 'main_frame', stylesheet: 'stylesheet', image: 'image', media: 'media', font: 'font', script: 'script', texttrack: 'other', xhr: 'xhr', fetch: 'xhr', eventsource: 'other', websocket: 'websocket', manifest: 'other', other: 'other', ping: 'ping' };

async function collectHooks(page) {
  const frames = [];
  for (const f of page.frames()) {
    try {
      const snap = await Promise.race([
        f.evaluate(() => (window.__atsTrace && window.__atsTrace.snapshot ? window.__atsTrace.snapshot() : null)),
        new Promise((r) => setTimeout(() => r('timeout'), 5000)),
      ]);
      frames.push({ frame_url: f.url().slice(0, 500), name: f.name(), parent_url: f.parentFrame() ? f.parentFrame().url().slice(0, 500) : null, snap });
    } catch (e) {
      frames.push({ frame_url: f.url().slice(0, 500), error: String(e.message).slice(0, 200) });
    }
  }
  return frames;
}

async function scrollAround(page) {
  try {
    for (const y of [0.33, 0.66, 1.0]) {
      await page.evaluate((r) => window.scrollTo(0, document.documentElement.scrollHeight * r), y);
      await page.waitForTimeout(700);
    }
    await page.mouse.move(400, 300);
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.waitForTimeout(800);
  } catch (e) { /* navigation or closed */ }
}

const GIF = Buffer.from('R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7', 'base64');
function sizedGif(w, h) {
  // 1x1 transparent GIF whose logical screen is w x h (naturalWidth/Height = w, h)
  const b = Buffer.from(GIF); b.writeUInt16LE(Math.min(w, 4000), 6); b.writeUInt16LE(Math.min(h, 4000), 8); return b;
}
function noopBody(type) {
  if (type === 'script') return { status: 200, contentType: 'application/javascript', body: '' };
  if (type === 'stylesheet') return { status: 200, contentType: 'text/css', body: '' };
  if (type === 'image') return { status: 200, contentType: 'image/gif', body: GIF };
  if (type === 'document') return { status: 200, contentType: 'text/html', body: '<!doctype html><html><body></body></html>' };
  return { status: 200, contentType: 'text/plain', body: '' };
}

// shadow/stub answer for an ATS request that must not leave the browser
// Ad-video requests get an empty VAST document ("no ad"), so players continue to the content
// instead of waiting for an ad response that never parses.
const VAST_URL = /vast|vmap|gampad\/ads|pubads\.g\.doubleclick|\/ads\?|imasdk|adserver/i;
function fakeBody(type, url = '') {
  if ((type === 'xhr' || type === 'fetch' || type === 'other') && VAST_URL.test(url)) return { status: 200, contentType: 'text/xml', body: '<?xml version="1.0" encoding="UTF-8"?><VAST version="3.0"></VAST>' };
  if (type === 'xhr' || type === 'fetch') return { status: 200, contentType: 'application/json', body: '{}' };
  if (type === 'ping' || type === 'beacon') return { status: 204, body: '' };
  return noopBody(type);
}

// FAKE_V2 (2026-12-28): pages probe ad script URLs with fetch/XHR and treat a failed or empty answer as
// "blocked". Answer code URLs with a non-empty script body, and always send CORS headers so a
// cross-origin fetch resolves.
// recommendation-list commands the page queued for a service whose script got a fake response (Cxense): the queue stays
// unprocessed, so read it and look at each target slot. empty = slot exists, shows no text and no loaded image.
const CX_CHECK = () => {
  const out = { has: !!window.cX, cmds: [], slots: [], empty: 0 }; const cx = window.cX; if (!cx) return out;
  const ids = {}; const add = (id, how, cmd) => { if (typeof id === 'string' && id && !ids[id]) ids[id] = { how, cmd }; };
  const walk = (a, cmd, d) => { if (d > 3 || a == null) return;
    if (typeof a === 'function') { const t = Function.prototype.toString.call(a); let m; const re = /(targetElementId|insertBeforeElementId)\s*:\s*['"]([^'"]+)['"]/g; while ((m = re.exec(t))) add(m[2], m[1], cmd + ':fn'); if (/widgetId/.test(t)) out.cmds.push(cmd + ':fn-widget'); return; }
    if (Array.isArray(a)) { for (const x of a.slice(0, 30)) walk(x, cmd, d + 1); return; }
    if (typeof a === 'object') { if (a.targetElementId) add(a.targetElementId, 'targetElementId', cmd); if (a.insertBeforeElementId) add(a.insertBeforeElementId, 'insertBeforeElementId', cmd); for (const k of Object.keys(a).slice(0, 30)) if (typeof a[k] === 'object' || typeof a[k] === 'function') walk(a[k], cmd, d + 1); } };
  const scan = (q, src) => { let arr = []; try { arr = Array.from(q || []); } catch (e) { /* not a list */ } for (const c of arr.slice(0, 80)) { const cmd = src + '.' + (Array.isArray(c) ? String(c[0]).slice(0, 30) : typeof c); out.cmds.push(cmd); walk(Array.isArray(c) ? c.slice(1) : c, cmd, 0); } };
  try { scan(cx.callQueue, 'cX'); scan(cx.CCE && cx.CCE.callQueue, 'CCE'); } catch (e) { out.err = String(e).slice(0, 100); }
  for (const id of Object.keys(ids).slice(0, 30)) { const el = document.getElementById(id); const o = { id, ...ids[id], found: !!el };
    if (el) { const r = el.getBoundingClientRect(); o.txt = (el.innerText || '').trim().length; o.img = [...el.querySelectorAll('img')].filter((i) => i.naturalWidth > 1).length; o.kids = el.childElementCount; o.h = Math.round(r.height); o.top = Math.round(r.top + scrollY); o.vis = getComputedStyle(el).display !== 'none';
      o.empty = o.how === 'targetElementId' && o.txt < 20 && o.img === 0; if (o.empty) out.empty++; }
    out.slots.push(o); }
  out.cmds = out.cmds.slice(0, 60); return out;
};
// images still waiting for a lazy-loading script: the real address sits in a data attribute and what is shown is something else
// (a placeholder or nothing). n = in the first screen, n2 = in the first two screens.
const LAZY_CHECK = () => { let n = 0, n2 = 0, n3 = 0, tot = 0; const shared = {}; for (const im of document.images) { const u = im.currentSrc || ''; if (u) shared[u] = (shared[u] || 0) + 1; } const ex = []; const det = []; const abs = (u) => { u = String(u || '').trim(); if (!u || u === '#') return ''; try { return new URL(u, location.href).href; } catch (e) { return ''; } };
  for (const im of document.images) { const r = im.getBoundingClientRect(); if (r.width < 40 || r.height < 40 || r.bottom < 0 || r.top > innerHeight * 2) continue; tot++;
    const park = [im.getAttribute('data-src'), im.getAttribute('data-lazy-src'), im.getAttribute('data-original'), im.getAttribute('data-lazy')].map(abs).filter(Boolean);
    const set = (im.getAttribute('data-srcset') || '').split(',').map((x) => abs(x.trim().split(/\s+/)[0])).filter(Boolean);
    if (!park.length && !set.length) continue; const cs = im.currentSrc || '';
    if (im.complete && im.naturalWidth > 1 && (park.includes(cs) || set.includes(cs))) continue;
    n2++; if (r.top < innerHeight) n++;
    { // stricter count (n3): the shown picture is a placeholder (nothing, a data: address, 1 px, or one picture shared by 2+ images), the loader has not marked the image done, and it is visible
      const c = getComputedStyle(im); const ph = !cs || cs.startsWith('data:') || im.naturalWidth <= 1 || shared[cs] >= 2;
      if (r.top < innerHeight && ph && !/(^|[\s-])(lazyloaded|loaded|entered)(\s|$)/.test(String(im.className)) && +c.opacity > 0 && c.visibility !== 'hidden') n3++; } if (ex.length < 3) ex.push((park[0] || set[0]).slice(0, 120));
    if (det.length < 12) { const c = getComputedStyle(im); det.push({ cs: cs.slice(0, 160), park: (park[0] || set[0]).slice(0, 160), nw: im.naturalWidth, done: im.complete, cls: String(im.className).slice(0, 60), op: c.opacity, vis: c.visibility, top: Math.round(r.top), w: Math.round(r.width), load: im.getAttribute('loading') }); } }
  return { n, n2, n3, tot, ex, det }; };
// SAMPLE_SITE=1: the synthetic page in ../sample_site (site name atr-sample.test). Every request that the crawler lets through
// is answered from the sample's own table instead of the network, so mock trackers run under real tracker host names.
const SAMPLE = process.env.SAMPLE_SITE ? await import('../sample_site/manifest.mjs') : null;
const SAMPLE_TALLY = SAMPLE ? (await import('../sample_site/run.mjs')).tally : null;
const sampleRead = (f) => fs.readFileSync(path.join(HERE, '../sample_site', f));
const STYLE_ALLOW = {}; const STYLE_JS = {};
const FIX_ALLOW = process.env.FIX_ALLOW ? JSON.parse(fs.readFileSync(process.env.FIX_ALLOW, 'utf8')) : {};
// FIX_DENY (reverse tracing): with FIX_ALLOW '*' everything a list matches is let through except these hosts / URL parts
const FIX_DENY = process.env.FIX_DENY ? JSON.parse(fs.readFileSync(process.env.FIX_DENY, 'utf8')) : {};
const JS_PAD = '/* ' + 'x'.repeat(2048) + ' */\n(function(){})();\n';
// FAKE_ADS=1: pages check that the ad script really ran (a "loaded" mark, the script text, the height of the ad slot).
// The fake answer for adsbygoogle.js then leaves the same marks: loaded = true, the name in the text, each slot 1 px high.
const ADS_V = process.env.FAKE_ADS === '0' ? '' : (process.env.FAKE_ADS || 'min'); // default min since 2027-01-01; FAKE_ADS=0 turns it off; // 1 = all marks; mark = loaded mark only; flag = set the mark on the existing object only; text = name in the text only; slot = slots only
const ADS_FAKE = !ADS_V ? '' : ADS_V === 'text' ? '/* adsbygoogle */\n' : ADS_V === 'pad' ? '/* ' + 'y'.repeat(900) + ' */\n' : ADS_V === 'min' ? 'try{(window.adsbygoogle=window.adsbygoogle||[]).loaded=true}catch(e){}\n' : `(function(){var V='${ADS_V}';function fill(){if(V!=='1'&&V!=='slot')return;try{document.querySelectorAll('ins.adsbygoogle:not([data-adsbygoogle-status])').forEach(function(i){i.setAttribute('data-adsbygoogle-status','done');i.style.setProperty('display','block');i.style.setProperty('min-height','1px');var f=document.createElement('iframe');f.style.cssText='display:block!important;width:1px!important;height:1px!important;border:0!important;visibility:hidden!important';i.appendChild(f);});}catch(e){}}
var q=window.adsbygoogle;if(V!=='slot'){try{if(q)q.loaded=true;}catch(e){}if(V!=='flag'&&(!q||q.loaded!==true)){try{window.adsbygoogle={loaded:true,push:function(){fill();}};}catch(e){}}}
if(V==='1'||V==='slot'){fill();var n=0,t=setInterval(function(){fill();if(++n>20)clearInterval(t);},500);}})();
`;
// FAKE_IMA (default on; =0 off): the video ad SDK (ima3.js). Players wait for its events before they enable playback, so the
// fake says "no ads": requestAds -> adsManagerLoaded, start() -> contentResumeRequested + allAdsCompleted. No request leaves.
const IMA_FAKE = process.env.FAKE_IMA === '0' ? '' : `(function(){try{var g=window.google;if(!g||g.__atrFake){try{g=window.google={}}catch(e){return}}if(g.ima&&!g.ima.__atrFake)return;
var soft=function(o){return new Proxy(o,{get:function(t,k){if(k in t||typeof k==='symbol'||k==='then')return t[k];return function(){return undefined}}})};
var types=function(){return new Proxy({},{get:function(t,k){if(typeof k==='symbol')return undefined;k=String(k).toLowerCase().replace(/_([a-z])/g,function(m,c){return c.toUpperCase()});return k}})};
function ET(){this._l={}}
ET.prototype.addEventListener=function(t,f){var s=this;(Array.isArray(t)?t:[t]).forEach(function(x){(s._l[x]=s._l[x]||[]).push(f)})};
ET.prototype.removeEventListener=function(t,f){var s=this;(Array.isArray(t)?t:[t]).forEach(function(x){s._l[x]=(s._l[x]||[]).filter(function(y){return y!==f})})};
ET.prototype._fire=function(e){(this._l[e.type]||[]).slice().forEach(function(f){try{f(e)}catch(x){}})};
function Ev(type,extra){this.type=type;for(var k in extra||{})this[k]=extra[k]}
Ev.prototype.getAd=function(){return null};Ev.prototype.getAdData=function(){return {}};Ev.prototype.getUserRequestContext=function(){return this._ctx};
function Mgr(){ET.call(this)}Mgr.prototype=Object.create(ET.prototype);
Mgr.prototype.start=function(){var s=this;setTimeout(function(){s._fire(soft(new Ev('contentResumeRequested')));s._fire(soft(new Ev('allAdsCompleted')))},0)};
Mgr.prototype.getCuePoints=function(){return []};Mgr.prototype.getRemainingTime=function(){return 0};Mgr.prototype.getVolume=function(){return 1};Mgr.prototype.isCustomPlaybackUsed=function(){return false};
function Loader(){ET.call(this);this._s=soft({})}Loader.prototype=Object.create(ET.prototype);
Loader.prototype.getSettings=function(){return this._s};
Loader.prototype.requestAds=function(rq,ctx){var s=this;setTimeout(function(){var m=soft(new Mgr());var e=new Ev('adsManagerLoaded',{_ctx:ctx});e.getAdsManager=function(){return m};s._fire(soft(e))},0)};
var C=function(F){return new Proxy(function(){return soft(F?new F():{})},{get:function(t,k){if(k in t||typeof k==='symbol')return t[k];return types()}})};
var ima={__atrFake:true,VERSION:'3.0.0',AdsLoader:C(Loader),AdsManager:C(Mgr),AdDisplayContainer:C(),AdsRequest:C(),AdsRenderingSettings:C(),ImaSdkSettings:C(),CompanionAdSelectionSettings:C(),UiElements:types(),ViewMode:{NORMAL:'normal',FULLSCREEN:'fullscreen'},
AdEvent:{Type:types()},AdErrorEvent:{Type:{AD_ERROR:'adError'}},AdsManagerLoadedEvent:{Type:{ADS_MANAGER_LOADED:'adsManagerLoaded'}},AdError:{Type:types(),ErrorCode:types()},OmidAccessMode:types(),OmidVerificationVendor:types(),settings:soft({})};
ima.AdEvent.Type=new Proxy({STARTED:'start',SKIPPED:'skip',IMPRESSION:'impression'},{get:function(t,k){return k in t?t[k]:types()[k]}});
g.ima=ima}catch(e){}})();\n`;
// FAKE_MOD (default on; =0 off): a faked script that is imported as a module must export the imported names, or the whole
// importing module never runs. The names come from the module scripts already parsed on the page (static imports only).
const MOD_ON = process.env.FAKE_MOD !== '0';
const IMPORT_RE = /import\s+(?:([A-Za-z_$][\w$]*)\s*,?\s*)?(?:\{([^}]*)\}\s*)?from\s*(["'])([^"']+)\3/g;
async function moduleExports(r, rec) {
  // only a request that carries Origin can be a cross-origin module import (a plain <script src> sends none)
  if (!MOD_ON || !r.headers().origin) return '';
  const url = r.url(); const names = new Set(); const bare = url.split('#')[0];
  let fr = null; try { fr = r.frame(); } catch (e) { return ''; }
  // the importing code is read from the inline module scripts of the requesting frame (an imported module is not compiled
  // until its imports arrive, so the debugger has not seen it yet). Importers that are external files are not covered.
  let srcs = []; try { srcs = await Promise.race([fr.evaluate(() => [...document.querySelectorAll('script[type=module]:not([src])')].map((x) => x.textContent).filter((t) => t.indexOf('import') >= 0 && t.length < 2e6).slice(0, 20)), new Promise((res) => setTimeout(() => res([]), 1500))]); } catch (e) { srcs = []; }
  let base; try { base = fr.url(); } catch (e) { base = undefined; }
  for (const src of srcs) {
    IMPORT_RE.lastIndex = 0; let x;
    while ((x = IMPORT_RE.exec(src))) {
      let abs = null; try { abs = new URL(x[4], base).href; } catch (e) { continue; }
      if (abs.split('#')[0] !== bare) continue;
      if (x[1]) names.add('default');
      for (const part of (x[2] || '').split(',')) { const n = part.trim().split(/\s+as\s+/)[0].trim(); if (/^[A-Za-z_$][\w$]*$/.test(n)) names.add(n); }
    }
  }
  if (!names.size) return '';
  (rec.mod_exports ||= []).push({ url: url.slice(0, 300), names: [...names] });
  return 'const __atrF=new Proxy(function(){},{get:function(t,k){return k===\'then\'||typeof k===\'symbol\'?undefined:__atrF},apply:function(){return __atrF},construct:function(){return __atrF}});\n' +
    [...names].map((n) => (n === 'default' ? 'export default __atrF;' : `const __atr_${n}=__atrF;export{__atr_${n} as ${n}};`)).join('\n') + '\n';
}
function fakeBodyV2(type, r, extra) {
  const url = r.url(); const b = fakeBody(type, url); const h = r.headers();
  const isJs = /\.js(\?|$)/.test(url.split('#')[0]);
  if (type === 'script' || ((type === 'fetch' || type === 'xhr' || type === 'other') && isJs && !VAST_URL.test(url))) { b.status = 200; b.contentType = 'application/javascript'; b.body = JS_PAD + (ADS_FAKE && /\/adsbygoogle\.js/.test(url) ? ADS_FAKE : '') + (IMA_FAKE && /imasdk\.googleapis\.com\/js\/sdkloader\/ima3/.test(url) ? IMA_FAKE : '') + (extra || ''); }
  b.headers = { 'access-control-allow-origin': h.origin || '*', ...(h.origin ? { 'access-control-allow-credentials': 'true' } : {}), 'cache-control': 'max-age=3600', 'timing-allow-origin': '*' };
  if (b.contentType) { b.headers['content-type'] = b.contentType; }
  return b;
}

async function visitCdp(env, site, opt, engines, mode) {
  // P3 (LEAK_IN): continue a profile from an earlier visit's storage state (same user, second visit)
  const stIn = process.env.LEAK_IN && path.join(process.env.LEAK_IN, mode, `${site}.json`);
  const ctx = await env.browser.newContext(stIn && fs.existsSync(stIn) ? { ...UA_VIEWPORT, storageState: stIn } : UA_VIEWPORT);
  await ctx.addInitScript(`window.__ATS_GLOBALS__ = ${JSON.stringify(ATS_GLOBALS)};\n${process.env.STUB_NAMES ? 'window.__ATS_STUB_NAMES__=' + JSON.stringify(process.env.STUB_NAMES.split(',')) + ';' : process.env.STUB_EXTRA ? 'window.__ATS_STUB_NAMES__=' + JSON.stringify([...ATS_GLOBALS, ...process.env.STUB_EXTRA.split(',')]) + ';' : ''}${process.env.FAKE_V2 ? 'window.__ATS_STUB_V2__=1;' : ''}${process.env.FAKE_READY !== '0' ? 'window.__ATS_READY__=1;' : ''}${process.env.FAKE_ID !== '0' ? 'window.__ATS_ID__=1;' : ''}${process.env.PATCH_INPUT ? 'window.__ATS_WHO__=1;' : ''}${(mode === 'stub' && !process.env.NO_STUBS) || (mode === 'block' && process.env.BLOCK_STUBS) ? STUBS : ''}${mode === 'rtf' ? RTF : ''}\n${HOOKS}`);
  const tk = opt.targetMap && opt.targetMap[site];
  const sn = opt.snapMap && opt.snapMap[site];
  if (tk && tk.length) await ctx.addInitScript(`window.__ATR_KEYS__ = ${JSON.stringify(tk)};\nwindow.__ATR_SNAP__ = ${JSON.stringify(sn || null)};\n${DOMLOG}`);
  // patch mode: neutralized load (as shadow) plus candidate patches injected at document start
  for (const p of (mode === 'patch' && opt.patchMap && opt.patchMap[site]) || []) if (p.inject === 'start') await ctx.addInitScript(`try{${p.code}\n}catch(e){(window.__atrPatchErr=window.__atrPatchErr||[]).push(${JSON.stringify(p.id)}+': '+e)}`);
  if (mode === 'pre') await ctx.addInitScript(collapseScript(site));
  // kids (loader test): ATS blocked as in block mode; the benign children that the loader would have
  // requested (KIDS_MAP, from an earlier shadow visit) are loaded directly, in recorded order
  if (mode === 'kids') {
    if (!KIDS.m) KIDS.m = process.env.KIDS_MAP ? JSON.parse(fs.readFileSync(process.env.KIDS_MAP, 'utf8')) : {};
    const k = KIDS.m[site] || [];
    if (k.length) await ctx.addInitScript(`(()=>{if(window.top!==window)return;const K=${JSON.stringify(k)};const go=()=>{for(const k of K){try{if(k.type==='Stylesheet'){const l=document.createElement('link');l.rel='stylesheet';l.href=k.url;document.head.appendChild(l);}else{const s=document.createElement('script');s.src=k.url;s.async=false;(document.head||document.documentElement).appendChild(s);}}catch(e){}}};if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',go);else go();})()`);
  }
  // LISTS8: element hiding + scriptlets of the 8 lists, in block (no exceptions) and fixed (as published)
  const cosEng = engines.cosmetic ? (engines.cosmetic[mode] || ((mode === 'stub' || mode === 'shadow') ? engines.cosmetic.block : null)) : null;  // stub8 / shadow8 share block8's rules
  const cosRec = cosEng ? { base_css: 0, scriptlets: 0, extended_skipped: 0, dom_rounds: 0, dom_css: 0 } : null;
  if (cosEng) {
    const dom = etld1(`https://${site}/`) || site;
    const c = cosEng.getCosmeticsFilters({ url: `https://${site}/`, hostname: site, domain: dom, getBaseRules: true, getInjectionRules: true, getExtendedRules: true, getRulesFromHostname: true, getRulesFromDOM: false });
    cosRec.base_css = (c.styles || '').length; cosRec.scriptlets = (c.scripts || []).length; cosRec.extended_skipped = (c.extended || []).length;
    // at document start in the page world, top document and same-site frames only (what a content script does)
    await ctx.addInitScript(`(()=>{if(!(location.hostname===${JSON.stringify(dom)}||location.hostname.endsWith(${JSON.stringify('.' + dom)})))return;
${(c.scripts || []).map((x) => `try{${x}\n}catch(e){}`).join('\n')}
const s=document.createElement('style');s.id='__atr_cos';s.textContent=${JSON.stringify(c.styles || '')};
const put=()=>{const r=document.documentElement;if(!r)return false;(document.head||r).appendChild(s);return true;};
if(!put()){const o=new MutationObserver(()=>{if(put())o.disconnect();});o.observe(document,{childList:true,subtree:true});}})();`);
  }
  const page = await ctx.newPage();
  if (cosEng) {
    // generic hiding rules keyed by the classes / ids / hrefs present in the DOM: poll like a content
    // script's MutationObserver would (every 500 ms for the whole visit)
    const dom = etld1(`https://${site}/`) || site; let started = false;
    const mon = new DOMMonitor((u) => {
      if (u.type !== 'features') return;
      const r = cosEng.getCosmeticsFilters({ url: page.url(), hostname: site, domain: dom, ...u, getBaseRules: false, getInjectionRules: false, getExtendedRules: false, getRulesFromHostname: false, getRulesFromDOM: true });
      if (r.styles) { cosRec.dom_css += r.styles.length; page.mainFrame().addStyleTag({ content: r.styles }).catch(() => {}); }
    });
    page.on('framenavigated', async (f) => {
      if (f !== page.mainFrame() || started || !f.url().startsWith('http')) return;
      started = true;
      for (let i = 0; i < 120 && !page.isClosed(); i++) {
        try { mon.handleNewFeatures(await page.mainFrame().$$eval(':root', extractFeaturesFromDOM)); cosRec.dom_rounds += 1; } catch (e) { /* navigating */ }
        await new Promise((r) => setTimeout(r, 500));
      }
    });
  }
  const cdp = await ctx.newCDPSession(page);
  const rec = { net: [], scripts: [], exceptions: [], frames: [], lifecycle: [], blocked: [], console: [], fix_targets: [], fixed_allowed: [] };
  if (cosRec) rec.cosmetic = cosRec;
  const ctxFrame = new Map();
  cdp.on('Runtime.executionContextCreated', (e) => { const f = e.context.auxData && e.context.auxData.frameId; if (f) ctxFrame.set(e.context.id, f); });
  const T = (ts) => ts; // CDP monotonic seconds; converted using wallTime of first request below
  cdp.on('Network.requestWillBeSent', (e) => {
    try {
      const ft = fixTarget(engines.target, e.request.url, e.documentURL || `https://${site}/`, RTYPE[String(e.type || '').toLowerCase()] || 'other');
      if (ft && rec.fix_targets.length < 300) rec.fix_targets.push({ id: e.requestId, url: e.request.url.slice(0, 500), type: e.type, rule: ft.slice(0, 300) });
    } catch (err) { /* ignore */ }
  });
  // P3 (LEAK): what actually left the browser. ExtraInfo exists only for requests that went to the
  // network (not for fulfilled / aborted ones) and carries the real Cookie and Referer headers.
  const LEAK = !!process.env.LEAK;
  if (LEAK) {
    rec.xinfo = [];
    cdp.on('Network.requestWillBeSentExtraInfo', (e) => { const h = e.headers || {}; rec.xinfo.push({ id: e.requestId, cookie: (h.cookie || h.Cookie || '').slice(0, 3000) || undefined, ref: (h.referer || h.Referer || '').slice(0, 500) || undefined, sent: (e.associatedCookies || []).filter((c) => !(c.blockedReasons || []).length).map((c) => c.cookie.name).slice(0, 60) }); });
    rec.post = [];
    cdp.on('Network.requestWillBeSent', (e) => { if (e.request.postData && rec.post.length < 3000) rec.post.push({ id: e.requestId, body: e.request.postData.slice(0, 4000) }); });
  }
  cdp.on('Network.requestWillBeSent', (e) => rec.net.push({ ev: 'req', id: e.requestId, url: e.request.url.slice(0, LEAK ? 3000 : 500), method: e.request.method, type: e.type, frame: e.frameId, loader: e.loaderId, ts: T(e.timestamp), wall: e.wallTime, initiator: trimInitiator(e.initiator), redirect_from: e.redirectResponse ? e.redirectResponse.url.slice(0, 300) : undefined, prio: e.request.initialPriority }));
  cdp.on('Network.responseReceived', (e) => rec.net.push({ ev: 'resp', id: e.requestId, ts: T(e.timestamp), status: e.response.status, mime: e.response.mimeType, cached: e.response.fromDiskCache || undefined }));
  cdp.on('Network.loadingFinished', (e) => rec.net.push({ ev: 'done', id: e.requestId, ts: T(e.timestamp), bytes: e.encodedDataLength }));
  cdp.on('Network.loadingFailed', (e) => rec.net.push({ ev: 'fail', id: e.requestId, ts: T(e.timestamp), error: e.errorText, blocked: e.blockedReason }));
  cdp.on('Debugger.scriptParsed', (e) => rec.scripts.push({ id: e.scriptId, url: e.url.slice(0, 500), hash: e.hash, len: e.length, ctx: e.executionContextId, module: e.isModule || undefined, sl: e.startLine || undefined, src_url: e.hasSourceURL || undefined, lines: e.endLine, made_by: e.stackTrace ? stackUrls(e.stackTrace) : undefined, embedder: e.embedderName ? e.embedderName.slice(0, 300) : undefined, t: Date.now() }));
  cdp.on('Runtime.exceptionThrown', (e) => rec.exceptions.push({ t: Date.now(), frame: ctxFrame.get(e.exceptionDetails.executionContextId), text: (e.exceptionDetails.exception && e.exceptionDetails.exception.description || e.exceptionDetails.text || '').slice(0, 400), url: e.exceptionDetails.url, line: e.exceptionDetails.lineNumber, stack: e.exceptionDetails.stackTrace ? stackUrls(e.exceptionDetails.stackTrace) : undefined }));
  cdp.on('Page.frameAttached', (e) => rec.frames.push({ frame: e.frameId, parent: e.parentFrameId, made_by: e.stack ? stackUrls(e.stack) : undefined, t: Date.now() }));
  cdp.on('Page.lifecycleEvent', (e) => { if (['DOMContentLoaded', 'load', 'firstContentfulPaint', 'firstMeaningfulPaint', 'networkIdle'].includes(e.name)) rec.lifecycle.push({ name: e.name, frame: e.frameId, ts: e.timestamp }); });
  cdp.on('Runtime.consoleAPICalled', (e) => { if (e.type === 'error' && rec.console.length < 200) rec.console.push({ t: Date.now(), text: e.args.map((a) => a.value ?? a.description ?? '').join(' ').slice(0, 300), stack: e.stackTrace ? stackUrls(e.stackTrace) : undefined }); });
  await cdp.send('Network.enable');
  await cdp.send('Page.enable');
  await cdp.send('Page.setLifecycleEventsEnabled', { enabled: true });
  await cdp.send('Runtime.enable');
  await cdp.send('Debugger.enable');
  await cdp.send('Debugger.setAsyncCallStackDepth', { maxDepth: 16 });
  if (opt.coverage) {
    await cdp.send('Profiler.enable');
    await cdp.send('Profiler.startPreciseCoverage', { callCount: true, detailed: false, allowTriggeredUpdates: false });
  }
  if (SAMPLE && mode === 'cdp') await ctx.route('**/*', (route) => { const u = route.request().url(); (rec.sample_reqs ||= []).push({ url: u.slice(0, 300), type: route.request().resourceType(), ats: SAMPLE.isAts(u), sc: SAMPLE.scOf(u), outcome: 'out', load: 1 }); const a = SAMPLE.answer(u, sampleRead); return a ? route.fulfill(a) : route.abort(); });
  const late = { on: false, scripts: [] };
  const atsFrames = new Set(); // URLs of iframe documents classified as ATS
  if (mode === 'block' || mode === 'kids' || mode === 'rtf' || mode === 'fixed' || mode === 'shadow' || mode === 'pre' || mode === 'pre0' || mode === 'stub' || mode === 'late' || mode === 'swap' || (mode === 'patch' && !process.env.PATCH_VANILLA)) {
    await ctx.route('**/*', async (route) => {
      const r = route.request();
      if (SAMPLE) { // record what happens to each request and answer passed ones locally
        const u = r.url(); const sr = { url: u.slice(0, 300), type: r.resourceType(), ats: SAMPLE.isAts(u), sc: SAMPLE.scOf(u), outcome: 'out', load: (rec.sample_load ||= 0) };
        if (r.isNavigationRequest() && r.resourceType() === 'document' && u === `https://${site}/`) sr.load = rec.sample_load += 1;
        (rec.sample_reqs ||= []).push(sr);
        const ful = route.fulfill.bind(route); const ab = route.abort.bind(route);
        route.continue = () => { const a = SAMPLE.answer(u, sampleRead); if (!a) { sr.outcome = 'block'; return ab(); } return ful(a); };
        route.fulfill = (o) => { sr.outcome = 'fake'; return ful(o); };
        route.abort = (c) => { sr.outcome = 'block'; return ab(c); };
      }
      let fr = null; try { fr = r.frame(); } catch (e) { fr = null; }
      if (r.isNavigationRequest() && (fr === page.mainFrame() || (!fr && r.resourceType() === 'document' && r.url() === page.url()))) return route.continue();
      if (r.isNavigationRequest() && fr === null && !page.url().startsWith('http')) return route.continue();
      const src = fr ? safeFrameUrl(fr) || `https://${site}/` : `https://${site}/`;
      const ty = r.resourceType() === 'document' ? 'sub_frame' : (RTYPE[r.resourceType()] || 'other');
      if ((mode === 'late' || mode === 'swap') && !late.on) {
        const c = classifyUrl(engines.block, r.url(), src, ty);
        if (!c) return route.continue();
        rec.blocked.push({ url: r.url().slice(0, 500), type: r.resourceType(), category: c.category, filter: c.filter, action: 'abort_before' });
        if (r.resourceType() === 'script' && fr === page.mainFrame() && late.scripts.length < 60 && !late.scripts.includes(r.url())) late.scripts.push(r.url());
        return route.abort('blockedbyclient');
      }
      if (mode === 'block' || mode === 'rtf' || mode === 'kids') {
        const c = classifyUrl(engines.block, r.url(), src, ty);
        if (!c) return route.continue();
        rec.blocked.push({ url: r.url().slice(0, 500), type: r.resourceType(), category: c.category, filter: c.filter, ...(c.redirect ? { action: 'redirect' } : {}) });
        if (c.redirect) return route.fulfill(c.redirect.contentType.endsWith(';base64') ? { body: Buffer.from(c.redirect.body, 'base64'), contentType: c.redirect.contentType.slice(0, -7) } : { body: c.redirect.body, contentType: c.redirect.contentType });
        return route.abort('blockedbyclient');
      }
      if (mode === 'shadow' || mode === 'stub' || mode === 'late' || mode === 'swap' || mode === 'patch' || mode === 'pre' || mode === 'pre0') {
        let c = classifyUrl(engines.block, r.url(), src, ty);
        // pre / pre0 (P5): decision made before execution from the predictor map: services predicted
        // safe are blocked outright; every other ATS request gets the shadow treatment below
        if (c && (mode === 'pre' || mode === 'pre0') && PRE.block(site).has(regDomain(r.url()))) {
          if (rec.blocked.length < 1500) rec.blocked.push({ url: r.url().slice(0, 500), type: r.resourceType(), category: c.category, filter: c.filter, action: 'block' });
          return route.abort('blockedbyclient');
        }
        // frame lineage (2026-12-18): a request made inside an ATS iframe counts as ATS even if no rule
        // matches it ($third-party rules do not fire when the tracker frame is the source)
        if (!c && process.env.FRAME_LINEAGE) { for (let f = fr; f && f !== page.mainFrame(); f = f.parentFrame()) { const fu = f.url(); if (atsFrames.has(fu) || (fu.startsWith('http') && classifyUrl(engines.block, fu, `https://${site}/`, 'sub_frame'))) { c = { category: 'ats_frame', filter: '(frame lineage)' }; break; } } }
        if (c && r.resourceType() === 'document') atsFrames.add(r.url());
        if (!c) return route.continue();
        // FIX_ALLOW (2026-12-28): rule-table correction; a site's own essential files that a list rule matches are let through
        // STYLE_ALLOW (in-visit remedy): stylesheets, images and fonts of a host the page takes most of its stylesheets from are
        // let through without the Referer header; that host's scripts, frames and data requests keep getting fake responses
        if (STYLE_ALLOW[site] && /^(stylesheet|image|font)$/.test(r.resourceType())) { let hh = ''; try { hh = new URL(r.url()).hostname; } catch (e) { /* ignore */ } if (STYLE_ALLOW[site].includes(hh)) { (rec.fix_allowed ||= []).length < 500 && rec.fix_allowed.push({ url: r.url().slice(0, 300), type: r.resourceType(), why: 'style' }); const hd = { ...r.headers() }; delete hd.referer; return route.continue({ headers: hd }); } }
        // second step of the same remedy: scripts of that host that sit in the same directory as its stylesheets
        if (STYLE_JS[site] && r.resourceType() === 'script') { let u = null; try { u = new URL(r.url()); } catch (e) { /* ignore */ } const px = u && STYLE_JS[site][u.hostname]; if (px && u.pathname.startsWith(px)) { (rec.fix_allowed ||= []).length < 500 && rec.fix_allowed.push({ url: r.url().slice(0, 300), type: 'script', why: 'style' }); const hd = { ...r.headers() }; delete hd.referer; return route.continue({ headers: hd }); } }
        // PASS_STREAM=1 (2027-01-02): video streams delivered through the ad server (server-side ad insertion) are let through: the stream SDK and the stream manifest; without them the content video has no source
        if (process.env.PASS_STREAM && /^https:\/\/(imasdk\.googleapis\.com\/js\/sdkloader\/ima3_dai(_debug)?\.js|pubads\.g\.doubleclick\.net\/ssai\/|dai\.google\.com\/)/.test(r.url())) { (rec.stream_passed ||= []).length < 100 && rec.stream_passed.push({ url: r.url().slice(0, 300), type: r.resourceType() }); return route.continue(); }
        if (FIX_ALLOW[site]) { let hh = ''; try { hh = new URL(r.url()).hostname; } catch (e) { /* ignore */ } const dn = FIX_DENY[site] || []; if (FIX_ALLOW[site].some((a) => a === '*' || hh === a || hh.endsWith('.' + a)) && !dn.some((a) => (a.includes('/') ? r.url().includes(a) : hh === a || hh.endsWith('.' + a)))) { (rec.fix_allowed ||= []).length < 500 && rec.fix_allowed.push({ url: r.url().slice(0, 300), type: r.resourceType() }); return route.continue(); } }
        // FP_STATIC (2026-12-28): files served from the site's own registrable domain are let through (the request
        // reaches only the site the user is visiting); its fetch/XHR/beacons are still faked
        if (process.env.FP_STATIC && /^(stylesheet|image|font|media|script)$/.test(r.resourceType()) && regDomain(r.url()) === regDomain(`https://${site}/`)) { (rec.fix_allowed ||= []).length < 500 && rec.fix_allowed.push({ url: r.url().slice(0, 300), type: r.resourceType(), why: 'fp' }); return route.continue(); }
        const rt = r.resourceType();
        // SHADOW_BAIT: ad-block detectors fetch a known ad script as bait and inspect the body;
        // give them the real (cookie-less) file. Bait images get their declared size.
        const code = rt === 'script' || rt === 'stylesheet' || rt === 'document' || (!!process.env.SHADOW_BAIT && (rt === 'fetch' || rt === 'xhr' || rt === 'other') && /\.js(\?|$)/.test(r.url().split('#')[0]));
        const act = (mode === 'shadow' || mode === 'late' || mode === 'swap' || mode === 'patch' || mode === 'pre' || mode === 'pre0') && code ? 'run' : 'fake';
        if (rec.blocked.length < 1500) rec.blocked.push({ url: r.url().slice(0, 500), type: rt, category: c.category, filter: c.filter, action: act });
        if (rt === 'websocket') return route.abort('blockedbyclient');
        if (act === 'run') {
          const h = { ...r.headers() }; delete h.referer; delete h.cookie;
          // SHADOW_CLEAN (P3, 2026-12-25): route.continue() header overrides do not hold (the browser
          // re-attaches Referer and cookies), so the code is fetched outside the browser with an empty
          // cookie jar and no Referer, and handed back without Set-Cookie
          if (process.env.SHADOW_CLEAN && r.method() === 'GET') {
            let rq = null;
            try {
              rq = await pwRequest.newContext({ ignoreHTTPSErrors: true });
              const resp = await rq.fetch(r.url(), { headers: { 'user-agent': h['user-agent'] || '', accept: h.accept || '*/*', 'accept-language': h['accept-language'] || 'en-US,en;q=0.9' }, maxRedirects: 5, timeout: 15000 });
              const hh = {}; for (const [k, v] of Object.entries(resp.headers())) if (!/^(set-cookie|content-encoding|content-length|transfer-encoding)$/i.test(k)) hh[k] = v;
              const body = await resp.body();
              (rec.clean ||= []).length < 3000 && rec.clean.push({ url: r.url().slice(0, 3000), status: resp.status(), type: rt });
              return await route.fulfill({ status: resp.status(), headers: hh, body });
            } catch (e) { (rec.clean_err ||= []).length < 300 && rec.clean_err.push({ url: r.url().slice(0, 300), err: String(e).slice(0, 120) }); return route.abort('failed').catch(() => {}); }
            finally { if (rq) rq.dispose().catch(() => {}); }
          }
          return route.continue({ headers: h });
        }
        if (process.env.SHADOW_BAIT && rt === 'image') { const m = /(\d{2,4})x(\d{2,4})/.exec(r.url()); if (m) return route.fulfill({ status: 200, contentType: 'image/gif', body: sizedGif(+m[1], +m[2]) }); }
        return route.fulfill(process.env.FAKE_V2 ? fakeBodyV2(rt, r, rt === 'script' ? await moduleExports(r, rec) : '') : fakeBody(rt, r.url()));
      }
      const d = fixedDecision(engines.fixed, r.url(), src, ty);
      if (d.action === 'allow') {
        if (d.exception && rec.fixed_allowed.length < 300) rec.fixed_allowed.push({ url: r.url().slice(0, 500), type: r.resourceType(), category: d.category, exception: d.exception.slice(0, 300) });
        return route.continue();
      }
      rec.blocked.push({ url: r.url().slice(0, 500), type: r.resourceType(), category: d.category, filter: d.filter, action: d.action });
      if (d.action === 'redirect') return route.fulfill(noopBody(r.resourceType()));
      return route.abort('blockedbyclient');
    });
  }
  return { ctx, page, cdp, rec, late, close: () => ctx.close().catch(() => {}) };
}

function safeFrameUrl(f) { try { return f.url(); } catch (e) { return null; } }
function stackUrls(st) {
  const out = [];
  let s = st; let depth = 0;
  while (s && depth < 6) {
    for (const cf of s.callFrames || []) out.push({ url: cf.url ? cf.url.slice(0, 300) : '', fn: cf.functionName ? cf.functionName.slice(0, 60) : undefined, line: cf.lineNumber, col: cf.columnNumber, async: depth > 0 ? (s.description || 'async') : undefined });
    s = s.parent; depth += 1;
    if (out.length > 40) break;
  }
  return out;
}
function trimInitiator(i) {
  if (!i) return null;
  return { type: i.type, url: i.url ? i.url.slice(0, 300) : undefined, line: i.lineNumber, stack: i.stack ? stackUrls(i.stack) : undefined };
}

async function visitExt(env) {
  await env.sw.evaluate(() => { self.__atsNet = []; });
  // persistent profile: drop cookies/storage so every site starts clean, as in cdp mode
  await env.ctx.clearCookies().catch(() => {});
  const page = await env.ctx.newPage();
  return { page, rec: {}, close: () => page.close().catch(() => {}) };
}

// Interaction probe: activate elements with interaction handlers. The first mode of a site
// picks the elements; later modes probe the same element keys, so a lost handler shows up as
// "found but nothing ran".
async function probe(v, opt, keys, linkKey) {
  const page = v.page;
  const out = { picked: null, results: [], navigated: false };
  const mainUrl = page.url();
  let ks = keys;
  if (!ks) {
    const list = await page.evaluate(() => window.__atsTrace.interactives()).catch(() => []);
    const seen = new Set(); const perWho = new Map(); ks = [];
    for (const it of list) {
      const href = it.href || '';
      if (it.el.tag === 'a' && href && !/^(#|javascript:)/i.test(href)) continue; // would navigate
      const k = await page.evaluate((i) => window.__atsTrace.keyOf(i), it.i).catch(() => null);
      if (!k || seen.has(k)) continue;
      const w = it.who || ''; if ((perWho.get(w) || 0) >= 3) continue;
      seen.add(k); perWho.set(w, (perWho.get(w) || 0) + 1); ks.push(k);
      if (ks.length >= opt.probe) break;
    }
    out.picked = ks;
  }
  for (const k of ks) {
    const n0 = v.rec.net ? v.rec.net.length : 0;
    const r = await Promise.race([page.evaluate((key) => window.__atsTrace.probeKey(key), k), new Promise((res) => setTimeout(() => res({ key: k, timeout: true }), 3000))]).catch((e) => ({ key: k, error: String(e.message).slice(0, 120) }));
    if (v.rec.net) r.requests = v.rec.net.slice(n0).filter((x) => x.ev === 'req').length;
    out.results.push(r);
    if (page.url() !== mainUrl) { out.navigated = true; break; }
  }
  // navigation: click one same-site link (last, since it leaves the page)
  if (!out.navigated) {
    const link = linkKey || await page.evaluate(() => window.__atsTrace.pickLink()).catch(() => null);
    out.link = { picked: linkKey ? undefined : link };
    if (link) {
      const n0 = v.rec.net ? v.rec.net.length : 0;
      const t0 = Date.now();
      const r = await page.evaluate(([k, h]) => window.__atsTrace.clickLink(k, h), [link.key, link.href]).catch((e) => ({ error: String(e.message).slice(0, 100) }));
      out.link.found = r.found;
      if (r.found) {
        const navd = await page.waitForURL((u) => u.href !== mainUrl, { timeout: 5000, waitUntil: 'commit' }).then(() => true).catch(() => false);
        out.link.navigated = navd; out.link.nav_ms = navd ? Date.now() - t0 : null; out.link.to = page.url().slice(0, 300);
        if (v.rec.net) out.link.requests = v.rec.net.slice(n0).filter((x) => x.ev === 'req').length;
      }
    }
  }
  return out;
}

// modes block8 / fixed8: block / fixed with the 8 target lists (request rules + element hiding +
// scriptlets) instead of EasyList + EasyPrivacy request rules; same code path, other engines
async function runSite(env, s, opt, engines, modeName, probeKeys) {
  const m8 = /8$/.test(modeName); const mode = m8 ? modeName.slice(0, -1) : modeName; if (m8) engines = engines.e8;
  const url = `https://${s.site}/`;
  const t0 = Date.now();
  const v = mode === 'ext' ? await visitExt(env) : await visitCdp(env, s.site, opt, engines, mode === 'rtfs' ? 'rtf' : mode);
  // rtfs: a hidden shadow page of the same URL runs the ATS code (egress faked) in parallel;
  // its rendering is the source of the stand-ins (no earlier visit)
  const sv = mode === 'rtfs' ? await visitCdp(env, s.site, opt, engines, 'shadow') : null;
  const svLoad = sv ? sv.page.goto(url, { waitUntil: 'load', timeout: 30000 }).then(() => Date.now() - t0).catch(() => null) : null;
  const out = { site: s.site, url, mode: modeName, v: VER, started: t0, nav: null, error: null };
  try {
    try {
      const resp = await v.page.goto(url, { waitUntil: 'load', timeout: 30000 });
      out.nav = { status: resp ? resp.status() : null, final_url: v.page.url().slice(0, 500), load_ms: Date.now() - t0 };
    } catch (e) {
      out.nav = { error: String(e.message).split('\n')[0].slice(0, 200), final_url: safeUrl(v.page), load_ms: Date.now() - t0 };
    }
    out.state = {};
    const snap = async (tag) => { out.state[tag] = await Promise.race([v.page.evaluate(PAGE_STATE, {}), new Promise((r) => setTimeout(() => r({ timeout: true }), 6000))]).catch((e) => ({ err: String(e.message).slice(0, 150) })); out.state[tag].at_ms = Date.now() - t0; };
    if (out.nav && !out.nav.error) await snap('load');
    if (mode === 'late') {
      // what a real-time detector would trigger ~1 s after load: re-run the blocked scripts in place
      await v.page.waitForTimeout(1000);
      v.late.on = true;
      const urls = v.late.scripts.slice();
      out.late = { injected: urls.length, at_ms: Date.now() - t0 };
      if (urls.length) await v.page.evaluate((us) => { for (const u of us) { const e = document.createElement('script'); e.src = u; e.async = false; (document.head || document.documentElement).appendChild(e); } }, urls).catch((e) => { out.late.err = String(e.message).slice(0, 120); });
      await v.page.waitForTimeout(Math.max(0, opt.settle - 1000));
    } else if (mode === 'swap') {
      // facade pilot, simulated in one visit: signal at load+1 s -> facade from the last good
      // snapshot; user clicks at +2 s are held; "patch" (in-place re-run of the blocked
      // scripts, egress faked) at +2.x s; swap facade -> real element and replay the held click
      const page = v.page; const keys = (opt.targetMap && opt.targetMap[s.site]) || [];
      const ev = (fn, a, ms = 5000) => Promise.race([page.evaluate(fn, a), new Promise((r) => setTimeout(() => r({ timeout: true }), ms))]).catch((e) => ({ err: String(e.message).slice(0, 150) }));
      const sw = { keys };
      await page.waitForTimeout(1000);
      // E3: full-page shots just before and ~300 ms after the facade, same visit (FULLSHOT=1)
      const fshot = async (tag) => { if (!(process.env.FULLSHOT && opt.shots)) return; try { const d = path.join(opt.shots, tag); fs.mkdirSync(d, { recursive: true }); fs.writeFileSync(path.join(d, `${s.site}.jpg`), await page.screenshot({ type: 'jpeg', quality: 80, fullPage: true, timeout: 15000 })); } catch (e) { sw[tag + '_err'] = String(e.message).slice(0, 100); } };
      await fshot('swap_pre');
      sw.facade = await ev(() => (window.__atrFacade ? window.__atrFacade() : null));
      sw.facade_ms = Date.now() - t0;
      if (process.env.FULLSHOT) { await page.waitForTimeout(300); await fshot('swap_post'); sw.post_shot_ms = Date.now() - t0; }
      await ev(() => window.__atrHold && window.__atrHold(true));
      await page.waitForTimeout(1000);
      const url0 = page.url(); sw.click = {};
      for (const k of keys) {
        const tg = await ev((kk) => window.__atrTarget(kk), k);
        if (!tg || tg.err || tg.timeout) { sw.click[k] = { target: false }; continue; }
        await page.mouse.click(tg.x, tg.y).catch(() => {});
        sw.click[k] = { target: true, facade: tg.facade, covered: tg.covered };
        await page.waitForTimeout(150);
        if (page.url() !== url0) { sw.click[k].navigated = true; sw.navigated = true; break; }
      }
      if (!sw.navigated) {
        sw.held = await ev(() => window.__atrHold(true));
        v.late.on = true;
        const urls = v.late.scripts.slice();
        sw.patch = { injected: urls.length, at_ms: Date.now() - t0 };
        if (urls.length) await page.evaluate((us) => { for (const u of us) { const e = document.createElement('script'); e.src = u; e.async = false; (document.head || document.documentElement).appendChild(e); } }, urls).catch((e) => { sw.patch.err = String(e.message).slice(0, 120); });
        await page.waitForTimeout(3000);
        sw.swap = await ev(() => window.__atrSwap());
        sw.swap_ms = Date.now() - t0;
        sw.replay = {};
        for (const k of keys) if (sw.swap && sw.swap[k] && sw.swap[k].real && sw.swap[k].held) { sw.replay[k] = await ev((kk) => window.__atrReplay(kk), k, 3000); if (page.url() !== url0) { sw.replay[k].navigated = true; break; } }
      }
      out.swap = sw;
    } else if (mode === 'rtf' || mode === 'rtfs') {
      // real-time facade: at load+1 s, build stand-ins from this visit's own trace (blocked
      // requests, queued ATS calls, DOM links); no earlier visit
      await v.page.waitForTimeout(1000);
      const t1 = Date.now();
      out.rtf = await Promise.race([v.page.evaluate((b) => window.__atrRTF.run(b), process.env.RTF_V4 ? v.rec.blocked.map((x) => ({ url: x.url, category: x.category })) : v.rec.blocked.map((x) => x.url)), new Promise((r) => setTimeout(() => r({ timeout: true }), 5000))]).catch((e) => ({ err: String(e.message).slice(0, 150) }));
      out.rtf.at_ms = Date.now() - t0; out.rtf.wall_ms = Date.now() - t1;
      if (process.env.RTF_V4) {
        // benign tags of a blocked tag manager: read its container without cookies, inject only
        // the script / stylesheet URLs the filter list does not block (tracking tags stay blocked)
        const g = { containers: 0, found: 0, injected: [], ms: 0 }; const tg = Date.now();
        try {
          const gtm = [...new Set(v.rec.blocked.filter((x) => /googletagmanager\.com\/gtm\.js|googletagmanager\.com\/gtag\/js/.test(x.url)).map((x) => x.url))].slice(0, 3);
          const rq = gtm.length ? await pwRequest.newContext({ ignoreHTTPSErrors: true }) : null;
          for (const u of gtm) {
            const r = await rq.get(u, { timeout: 8000, headers: {} }).catch(() => null); if (!r || !r.ok()) continue; g.containers++;
            const raw = await r.text();
            // static Custom HTML tags only (templated ones need GTM macros); keep a tag only if
            // every URL in it passes the filter list and it calls no tracker API
            const TRK = /fbq|gtag\(|_gaq|\bga\(|ttq|_hsq|twq|snaptr|pintrk|_linkedin|uetq|clarity|hotjar|\bhj\(|dataLayer\.push|_paq|\bym\(|criteo|adroll|optimizely|document\.cookie|navigator\.sendBeacon|new Image\(|\.gif\?|pixel|track|analytics|conversion|remarketing|affiliate|utm_/i;
            for (const m of raw.matchAll(/"vtp_html":"((?:[^"\\]|\\.)*)"/g)) {
              let html = ''; try { html = JSON.parse('"' + m[1] + '"'); } catch (e) { continue; }
              g.found++;
              const urls = [...html.matchAll(/(?:https?:)?\/\/[\w.-]+\.[a-z]{2,}[^"'\s<>)]*/gi)].map((x) => (x[0].startsWith('//') ? 'https:' + x[0] : x[0]));
              if (urls.some((uu) => classifyUrl(engines.block, uu, `https://${s.site}/`, 'script'))) { g.skip_blocked = (g.skip_blocked || 0) + 1; continue; }
              if (TRK.test(html)) { g.skip_trk = (g.skip_trk || 0) + 1; continue; }
              if (g.injected.length < 12) g.injected.push(html.slice(0, 20000));
            }
          }
          if (rq) await rq.dispose();
          if (g.injected.length) await v.page.evaluate((hs) => { for (const h of hs) { const tp = document.createElement('template'); tp.innerHTML = h.replace(/type=["']text\/gtmscript["']/g, ''); for (const n of [...tp.content.childNodes]) { if (n.tagName === 'SCRIPT') { const e = document.createElement('script'); for (const at of n.attributes) e.setAttribute(at.name, at.value); e.textContent = n.textContent; document.body.appendChild(e); } else if (n.nodeType === 1) document.body.appendChild(n); } } }, g.injected);
          g.injected = g.injected.map((h) => h.slice(0, 160));
        } catch (e) { g.err = String(e.message).slice(0, 150); }
        g.ms = Date.now() - tg; out.rtf.gtm = g;
      }
      if (sv) {
        // wait for the shadow page (cap: user load + 8 s), give its scripts 1 s, then diff
        const sl = await Promise.race([svLoad, new Promise((r) => setTimeout(() => r(null), 7000))]);
        await sv.page.waitForTimeout(1000);
        const t2 = Date.now();
        const rs = { shadow_load_ms: sl, inserted: [], tried: 0 };
        try {
          const list = await Promise.race([sv.page.evaluate(SH_LIST, process.env.RTFS_V3 ? [...new Set(v.rec.blocked.map((x) => { try { return new URL(x.url).hostname; } catch (e) { return ''; } }))] : null), new Promise((r) => setTimeout(() => r([]), 8000))]);
          rs.shadow_els = list.length;
          const miss = await v.page.evaluate(US_MISSING, list);
          rs.missing = miss.n; rs.chosen = miss.pick.length;
          for (const m of miss.pick) {
            rs.tried++;
            const r = await sv.page.evaluate((k) => { const e = document.querySelector('[data-atr-k="' + k + '"]'); if (!e) return null; const b = e.getBoundingClientRect(); return { x: b.left + scrollX, y: b.top + scrollY, w: b.width, h: b.height }; }, m.k).catch(() => null);
            if (!r || r.w < 20 || r.h < 20) continue;
            const cap = await Promise.race([sv.cdp.send('Page.captureScreenshot', { format: 'jpeg', quality: 60, captureBeyondViewport: true, clip: { x: r.x, y: r.y, width: Math.min(r.w, 1366), height: Math.min(r.h, 2500), scale: 1 } }), new Promise((res) => setTimeout(() => res(null), 4000))]).catch(() => null);
            const buf = cap && cap.data ? Buffer.from(cap.data, 'base64') : null;
            if (!buf) continue;
            const ok = await v.page.evaluate(US_INSERT, { m, w: Math.min(r.w, 1366), h: Math.min(r.h, 2500), url: 'data:image/jpeg;base64,' + buf.toString('base64') }).catch(() => false);
            if (ok) rs.inserted.push({ sig: m.sig.slice(0, 120), how: ok, w: Math.round(r.w), h: Math.round(r.h) });
          }
        } catch (e) { rs.err = String(e.message).slice(0, 150); }
        rs.ms = Date.now() - t2; rs.at_ms = Date.now() - t0;
        out.rtfs = rs;
        sv.close();
      }
      await v.page.waitForTimeout(Math.max(0, opt.settle - 1000 - (Date.now() - t1)));
    } else if (mode === 'patch') {
      await v.page.waitForTimeout(1000);
      out.patch = { applied: [] };
      for (const p of (opt.patchMap && opt.patchMap[s.site]) || []) {
        if (p.inject !== 'load') { out.patch.applied.push({ id: p.id, at: 'start' }); continue; }
        const r = await v.page.evaluate((c) => { try { (0, eval)(c); return { ok: true }; } catch (e) { return { ok: false, err: String(e).slice(0, 200) }; } }, p.code).catch((e) => ({ ok: false, err: String(e.message).slice(0, 200) }));
        out.patch.applied.push({ id: p.id, at: 'load', ...r });
      }
      await v.page.waitForTimeout(Math.max(0, opt.settle - 1000));
    } else await v.page.waitForTimeout(opt.settle);
    await snap('settle');
    if (process.env.REMEDY && mode === 'stub' && out.nav && !out.nav.error) {
      // stage 3 fixed remedies, inside this visit: check -> remedy -> re-check (see lib/remedy.mjs)
      const ev = (fn, a, ms = 6000) => Promise.race([v.page.evaluate(fn, a), new Promise((r) => setTimeout(() => r({ timeout: true }), ms))]).catch((e) => ({ err: String(e.message).slice(0, 150) }));
      const shot = async (tag) => { if (!opt.shots) return; try { const d = path.join(opt.shots, tag); fs.mkdirSync(d, { recursive: true }); fs.writeFileSync(path.join(d, `${s.site}.jpg`), await v.page.screenshot({ type: 'jpeg', quality: 40, timeout: 8000 })); } catch (e) { /* ignore */ } };
      const R = out.remedy = { at_ms: Date.now() - t0, steps: [] };
      out.fake_log = await ev(() => (window.__atrFakeLog ? window.__atrFakeLog() : null)); // what the page did with the fake objects (lib/stubs.js)
      R.before = await ev(REM_CHECK, WALL_TXT); R.before.names = missingNames(v.rec.exceptions); R.before.exc = v.rec.exceptions.length;
      await shot('stub_pre');
      // measure only: page callbacks named like on…Ready that a blocked service would have called, and video elements that have a source
      R.before.cbn = await ev(() => Object.keys(window).filter((k) => /^on[A-Z]\w*(Ready|Loaded|Load|Init)$/.test(k) && typeof window[k] === 'function').slice(0, 10));
      R.before.vid = await ev(() => { const v = [...document.querySelectorAll('video')]; return { n: v.length, src: v.filter((x) => x.currentSrc).length, ready: v.filter((x) => x.readyState >= 1).length, play: v.filter((x) => !x.paused).length }; });
      // images still waiting for a lazy-loading script (a real address parked in a data attribute, nothing loaded), in the first two screens
      R.before.lazy = await ev(LAZY_CHECK);
      R.before.cx = await ev(CX_CHECK); R.signs_cx = v.rec.blocked.some((b) => /^https?:\/\/[a-z0-9.-]*cxense\.com\//.test(b.url));
      R.signs_gtm = v.rec.blocked.some((b) => /^https?:\/\/www\.googletagmanager\.com\//.test(b.url));
      { // breakage signs that need no comparison visit: blank screen, most stylesheets answered with a fake
        const nb = v.rec.blocked.length; const fc = v.rec.blocked.filter((b) => b.type === 'stylesheet').length;
        const tc = new Set(v.rec.net.filter((n) => n.ev === 'req' && n.type === 'Stylesheet').map((n) => n.url)).size;
        R.signs = { blank: !!R.before.blank && nb >= 1 && ((out.nav.status || 0) < 400), css: fc >= 2 && fc >= 0.5 * Math.max(tc, fc), css_n: [fc, tc], wall_text: (R.before.wall || []).some((w) => w.by === 'text') };
      }
      { // signs from the fake-object call log: a call result used as a promise, and a fake name the page replaced
        // with its own object that lacked the member it then called
        const fl = out.fake_log && out.fake_log.errs ? out.fake_log : { errs: [], replaced: [] };
        const rp = new Set(fl.replaced.filter((r) => r.now === 'object' || r.now === 'function').map((r) => r.name));
        R.signs.fake_then = fl.errs.some((e) => e.last && e.last.k === 'undef' && /\.then$/.test(e.last.p) && e.last.dt <= 5);
        const fill = new Set(); for (const e of fl.errs) { const m = /([A-Za-z_$][\w$]*)\.([A-Za-z_$][\w$]*) is not a function/.exec(e.msg || ''); if (m && rp.has(m[1])) fill.add(m[1]); }
        R.signs.fake_fill = [...fill];
      }
      let cur = R.before; const SEQ = !!process.env.REMEDY_SEQ; // REMEDY_SEQ=1: the older behaviour, one reload per remedy
      if (SEQ && process.env.REMEDY_FAKEFIX && process.env.REMEDY_FAKEFIX !== '0' && (R.signs.fake_then || R.signs.fake_fill.length)) {
        // repair the fake and reload once, still inside this visit (no user input has happened yet)
        const t1 = Date.now(); const nb = v.rec.blocked.length; const fix = { then: R.signs.fake_then, fill: R.signs.fake_fill };
        await ev((f) => { sessionStorage.setItem('__atr_fakefix', JSON.stringify(f)); return true; }, fix);
        let err = null; try { await v.page.reload({ waitUntil: 'load', timeout: 30000 }); } catch (e) { err = String(e.message).split('\n')[0].slice(0, 150); }
        await v.page.waitForTimeout(opt.settle);
        cur = await ev(REM_CHECK, WALL_TXT); cur.names = missingNames(v.rec.exceptions, t1); cur.exc = v.rec.exceptions.filter((e) => e.t >= t1).length;
        const fl2 = await ev(() => (window.__atrFakeLog ? window.__atrFakeLog() : null));
        R.steps.push({ what: 'fakefix+reload', fix, err, ms: Date.now() - t1, after: cur, faked_after: v.rec.blocked.length - nb, fake_log: fl2 });
        await shot('stub_fix');
      }
      if (SEQ && process.env.REMEDY_STYLE !== '0' && R.signs.css) {
        // most of the page's stylesheets got a fake response: let the stylesheets, images and fonts of the hosts that serve
        // two or more of them through (scripts stay faked) and reload once inside this visit. If text in the first screen is
        // then invisible (styles that wait for a script), also let that host's scripts in the stylesheets' directory through
        // and reload once more. REMEDY_STYLE_CTL: reload only. REMEDY_STYLE=1step: no second step.
        const hc = {}; const hp = {};
        for (const b of v.rec.blocked) if (b.type === 'stylesheet') { try { const u = new URL(b.url); hc[u.hostname] = (hc[u.hostname] || 0) + 1; (hp[u.hostname] ||= []).push(u.pathname.split('/').slice(0, -1)); } catch (e) { /* ignore */ } }
        const hosts = Object.keys(hc).filter((h) => hc[h] >= 2);
        const dirs = {}; for (const h of hosts) { const a = hp[h]; let k = 0; while (a.every((x) => x.length > k && x[k] === a[0][k])) k++; const px = a[0].slice(0, k).join('/') + '/'; if (px.replace(/\//g, '').length >= 3) dirs[h] = px; }
        const SM = () => { let hid = 0; const vh = innerHeight; for (const el of document.querySelectorAll('h1,h2,h3,h4,p,a,button,li,span,div')) { let own = 0; for (const n of el.childNodes) if (n.nodeType === 3) own += n.nodeValue.trim().length; if (own < 3) continue; const r = el.getBoundingClientRect(); if (r.width < 2 || r.height < 2 || r.bottom < 0 || r.top > vh) continue; try { if (el.checkVisibility() && !el.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true })) hid += own; } catch (e) { /* ignore */ } } return { txt: (document.body ? document.body.innerText : '').length, img: [...document.images].filter((i) => i.naturalWidth > 1).length, hidden_txt: hid, h: document.documentElement.scrollHeight }; };
        R.style_before = await ev(SM); R.style_hosts = hosts; R.style_dirs = dirs;
        for (const stepName of ['style-pass+reload', 'style+script-pass+reload']) {
          const t1 = Date.now(); const nb = v.rec.blocked.length; const na = (v.rec.fix_allowed || []).length;
          if (!process.env.REMEDY_STYLE_CTL) { STYLE_ALLOW[s.site] = hosts; if (stepName !== 'style-pass+reload') STYLE_JS[s.site] = dirs; }
          let err = null; try { await v.page.reload({ waitUntil: 'load', timeout: 30000 }); } catch (e) { err = String(e.message).split('\n')[0].slice(0, 150); }
          await v.page.waitForTimeout(opt.settle);
          cur = await ev(REM_CHECK, WALL_TXT); cur.names = missingNames(v.rec.exceptions, t1); cur.exc = v.rec.exceptions.filter((e) => e.t >= t1).length;
          const m = await ev(SM); const after = v.rec.blocked.slice(nb); const pas = (v.rec.fix_allowed || []).slice(na).filter((x) => x.why === 'style');
          const fcss = after.filter((b) => b.type === 'stylesheet').length; const pn = pas.reduce((o, x) => { o[x.type] = (o[x.type] || 0) + 1; return o; }, {});
          const ok = !process.env.REMEDY_STYLE_CTL && fcss < 2 && (pn.stylesheet || 0) >= 2 && m.hidden_txt < 20;
          R.steps.push({ what: process.env.REMEDY_STYLE_CTL ? 'reload-only' : stepName, err, ms: Date.now() - t1, after: cur, m, ok, faked_after: after.length, faked_css_after: fcss, faked_hosts_after: after.filter((b) => hosts.some((h) => b.url.includes('//' + h + '/'))).reduce((o, b) => { o[b.type] = (o[b.type] || 0) + 1; return o; }, {}), faked_types_after: after.reduce((o, b) => { o[b.type] = (o[b.type] || 0) + 1; return o; }, {}), passed_n: pn, passed: pas.map((x) => x.type + ' ' + x.url.slice(0, 120)).slice(0, 60) });
          await shot(stepName === 'style-pass+reload' ? 'stub_css' : 'stub_css2');
          if (ok) { R.style_fixed = stepName; break; }
          if (process.env.REMEDY_STYLE === '1step' || !Object.keys(dirs).length || !(m.hidden_txt >= 20)) break;
        }
      }
      if (SEQ && process.env.REMEDY_GTM && R.signs_gtm && R.before.lazy && R.before.lazy[process.env.REMEDY_GTM_V3 ? 'n3' : 'n'] >= +process.env.REMEDY_GTM) {
        // the tag manager got a fake response and images are still waiting for a loader: let the tag manager itself through
        // (what it then requests is still matched against the lists), drop its fake names, reload once inside this visit
        const t1 = Date.now(); const nb = v.rec.blocked.length; const na = (v.rec.fix_allowed || []).length;
        // REMEDY_GTM_CTL: reload only (control for what the reload alone changes)
        if (!process.env.REMEDY_GTM_CTL) (FIX_ALLOW[s.site] ||= []).push('www.googletagmanager.com');
        if (!process.env.REMEDY_GTM_CTL) await ev(() => { sessionStorage.setItem('__atr_drop', JSON.stringify(['google_tag_manager', 'google_tag_data', 'dataLayer', 'gtag'])); return true; });
        let err = null; try { await v.page.reload({ waitUntil: 'load', timeout: 30000 }); } catch (e) { err = String(e.message).split('\n')[0].slice(0, 150); }
        await v.page.waitForTimeout(opt.settle);
        cur = await ev(REM_CHECK, WALL_TXT); cur.names = missingNames(v.rec.exceptions, t1); cur.exc = v.rec.exceptions.filter((e) => e.t >= t1).length;
        cur.lazy = await ev(LAZY_CHECK);
        R.steps.push({ what: process.env.REMEDY_GTM_CTL ? 'reload-only' : 'gtm-pass+reload', err, ms: Date.now() - t1, after: cur, faked_after: v.rec.blocked.length - nb, passed: (v.rec.fix_allowed || []).slice(na).filter((x) => x.why !== 'fp').map((x) => x.url.slice(0, 120)) });
        await shot('stub_gtm');
      }
      { // recommendation lists drawn by a service whose script got a fake response (Cxense): list commands still queued and no
        // list slot already filled -> let the service through and reload inside this visit; if nothing was added, also let the
        // tag manager through (some sites start the list from it) and reload once more. On by default; REMEDY_CX=0 turns it off.
        const cx = R.before.cx || {}; const sl = (cx.slots || []).filter((x) => x.how === 'targetElementId');
        R.signs_list = !!R.signs_cx && (cx.cmds || []).some((c) => c.startsWith('CCE.')) && !sl.some((x) => x.found && !x.empty);
        if (SEQ && process.env.REMEDY_CX !== '0' && R.signs_list) {
          const ids = sl.filter((x) => x.empty).map((x) => x.id);
          const MEAS = (ids) => ({ txt: (document.body ? document.body.innerText : '').length, img: [...document.images].filter((i) => i.naturalWidth > 1).length, empty: ids.filter((id) => { const el = document.getElementById(id); return el && (el.innerText || '').trim().length < 20 && ![...el.querySelectorAll('img')].some((i) => i.naturalWidth > 1); }).length });
          let prev = await ev(MEAS, ids); R.cx_before = prev;
          for (const stepName of ['list-pass+reload', 'list+gtm-pass+reload']) {
            const t1 = Date.now(); const nb = v.rec.blocked.length; const na = (v.rec.fix_allowed || []).length;
            const add = stepName === 'list-pass+reload' ? ['cdn.cxense.com', 'scdn.cxense.com', 'api.cxense.com'] : ['www.googletagmanager.com'];
            if (!process.env.REMEDY_CX_CTL) { (FIX_ALLOW[s.site] ||= []).push(...add); await ev(() => { sessionStorage.setItem('__atr_drop', JSON.stringify(['google_tag_manager', 'google_tag_data', 'dataLayer', 'gtag'])); return true; }); }
            let err = null; try { await v.page.reload({ waitUntil: 'load', timeout: 30000 }); } catch (e) { err = String(e.message).split('\n')[0].slice(0, 150); }
            await v.page.waitForTimeout(opt.settle);
            cur = await ev(REM_CHECK, WALL_TXT); cur.names = missingNames(v.rec.exceptions, t1); cur.exc = v.rec.exceptions.filter((e) => e.t >= t1).length;
            const m = await ev(MEAS, ids); const better = (m.txt - prev.txt >= 300) || (m.img - prev.img >= 4);
            R.steps.push({ what: process.env.REMEDY_CX_CTL ? 'reload-only' : stepName, err, ms: Date.now() - t1, after: cur, m, better, faked_after: v.rec.blocked.length - nb, passed: (v.rec.fix_allowed || []).slice(na).filter((x) => x.why !== 'fp').map((x) => x.url.slice(0, 120)) });
            await shot(stepName === 'list-pass+reload' ? 'stub_cx1' : 'stub_cx2');
            if (better) { R.cx_fixed = stepName; break; } prev = { txt: Math.max(prev.txt, m.txt), img: Math.max(prev.img, m.img), empty: m.empty };
          }
          if (!R.cx_fixed && !process.env.REMEDY_CX_CTL) { // nothing was added: block the service again for the rest of the visit (no further reload)
            const t1 = Date.now(); const nb = v.rec.blocked.length; const na = (v.rec.fix_allowed || []).length;
            FIX_ALLOW[s.site] = (FIX_ALLOW[s.site] || []).filter((h) => !['cdn.cxense.com', 'scdn.cxense.com', 'api.cxense.com', 'www.googletagmanager.com'].includes(h));
            await ev(() => { sessionStorage.removeItem('__atr_drop'); return true; });
            await v.page.waitForTimeout(5000);
            R.steps.push({ what: 'reblock', ms: Date.now() - t1, faked_after: v.rec.blocked.length - nb, passed: (v.rec.fix_allowed || []).slice(na).filter((x) => x.why !== 'fp').map((x) => x.url.slice(0, 120)) });
          }
        }
      }
      if (!SEQ) {
        // All remedies whose signal fired are applied together and the page is reloaded once. A second reload happens only
        // when a remedy has a second step left (style: scripts in the stylesheets' directory; list: the tag manager; names:
        // new missing names). A list service that filled nothing is blocked again after the last reload, so no later reload
        // can wipe what an earlier remedy restored.
        const on = (k) => process.env[k] && process.env[k] !== '0';
        const P = { fake: on('REMEDY_FAKEFIX') && (R.signs.fake_then || R.signs.fake_fill.length > 0), style: process.env.REMEDY_STYLE !== '0' && !!R.signs.css, list: process.env.REMEDY_CX !== '0' && !!R.signs_list,
          names: on('REMEDY_NAMES') && !!(R.before.names && R.before.names.length), gtm: on('REMEDY_GTM') && !!R.signs_gtm && !!R.before.lazy && R.before.lazy[process.env.REMEDY_GTM_V3 ? 'n3' : 'n'] >= +process.env.REMEDY_GTM };
        if (Object.values(P).some(Boolean)) {
          const hc = {}; const hp = {};
          for (const b of v.rec.blocked) if (b.type === 'stylesheet') { try { const u = new URL(b.url); hc[u.hostname] = (hc[u.hostname] || 0) + 1; (hp[u.hostname] ||= []).push(u.pathname.split('/').slice(0, -1)); } catch (e) { /* ignore */ } }
          const hosts = Object.keys(hc).filter((h) => hc[h] >= 2);
          const dirs = {}; for (const h of hosts) { const a = hp[h]; let k = 0; while (a.every((x) => x.length > k && x[k] === a[0][k])) k++; const px = a[0].slice(0, k).join('/') + '/'; if (px.replace(/\//g, '').length >= 3) dirs[h] = px; }
          const sl = ((R.before.cx || {}).slots || []).filter((x) => x.how === 'targetElementId'); const ids = sl.filter((x) => x.empty).map((x) => x.id);
          const M = (ids) => { let hid = 0; const vh = innerHeight; for (const el of document.querySelectorAll('h1,h2,h3,h4,p,a,button,li,span,div')) { let own = 0; for (const n of el.childNodes) if (n.nodeType === 3) own += n.nodeValue.trim().length; if (own < 3) continue; const r = el.getBoundingClientRect(); if (r.width < 2 || r.height < 2 || r.bottom < 0 || r.top > vh) continue; try { if (el.checkVisibility() && !el.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true })) hid += own; } catch (e) { /* ignore */ } }
            return { txt: (document.body ? document.body.innerText : '').length, img: [...document.images].filter((i) => i.naturalWidth > 1).length, hidden_txt: hid, empty: ids.filter((id) => { const el = document.getElementById(id); return el && (el.innerText || '').trim().length < 20 && ![...el.querySelectorAll('img')].some((i) => i.naturalWidth > 1); }).length }; };
          let prev = await ev(M, ids); R.one_before = prev; R.one_plan = P; R.style_hosts = hosts; R.style_dirs = dirs;
          const CX_H = ['cdn.cxense.com', 'scdn.cxense.com', 'api.cxense.com']; const GTM_H = 'www.googletagmanager.com'; const DROP = ['google_tag_manager', 'google_tag_data', 'dataLayer', 'gtag'];
          let names = P.names ? [...R.before.names] : []; let listGtm = false;
          for (let round = 1; round <= 2; round++) {
            const t1 = Date.now(); const nb = v.rec.blocked.length; const na = (v.rec.fix_allowed || []).length; const parts = [];
            if (round === 1) {
              if (P.fake) { await ev((f) => { sessionStorage.setItem('__atr_fakefix', JSON.stringify(f)); return true; }, { then: R.signs.fake_then, fill: R.signs.fake_fill }); parts.push('fake'); }
              if (P.style) { STYLE_ALLOW[s.site] = hosts; parts.push('style'); }
              if (P.list) { (FIX_ALLOW[s.site] ||= []).push(...CX_H); parts.push('list'); }
              if (P.gtm) { (FIX_ALLOW[s.site] ||= []).push(GTM_H); parts.push('gtm'); }
              if (P.gtm) await ev((d) => { sessionStorage.setItem('__atr_drop', JSON.stringify(d)); return true; }, DROP); // the tag manager's fake names go only when the real one is let in
            } else {
              if (P.style && !R.style_fixed) { STYLE_JS[s.site] = dirs; parts.push('style-script'); }
              // the tag manager is let in only to get the list engine (cx.cce.js) loaded; if round 1 already loaded it, a second reload cannot help
              if (P.list && !R.cx_fixed && !R.list_r2_skipped) { (FIX_ALLOW[s.site] ||= []).push(GTM_H); listGtm = true; parts.push('list-gtm'); await ev((d) => { sessionStorage.setItem('__atr_drop', JSON.stringify(d)); return true; }, DROP); }
            }
            if (names.length) { await ev((n) => { sessionStorage.setItem('__atr_names', JSON.stringify(n)); return true; }, names); parts.push('names'); }
            let err = null; try { await v.page.reload({ waitUntil: 'load', timeout: 30000 }); } catch (e) { err = String(e.message).split('\n')[0].slice(0, 150); }
            await v.page.waitForTimeout(opt.settle);
            cur = await ev(REM_CHECK, WALL_TXT); cur.names = missingNames(v.rec.exceptions, t1); cur.exc = v.rec.exceptions.filter((e) => e.t >= t1).length; cur.lazy = await ev(LAZY_CHECK);
            const m = await ev(M, ids); const after = v.rec.blocked.slice(nb); const pas = (v.rec.fix_allowed || []).slice(na).filter((x) => x.why !== 'fp');
            const verdict = {};
            if (P.style) { const fcss = after.filter((b) => b.type === 'stylesheet').length; const ns = pas.filter((x) => x.why === 'style' && x.type === 'stylesheet').length; verdict.style = fcss < 2 && ns >= 2 && m.hidden_txt < 20; if (verdict.style && !R.style_fixed) R.style_fixed = round === 1 ? 'style-pass+reload' : 'style+script-pass+reload'; }
            if (P.list) { verdict.list = (m.txt - prev.txt >= 300) || (m.img - prev.img >= 4) || (prev.empty > 0 && m.empty < prev.empty); if (verdict.list && !R.cx_fixed) R.cx_fixed = listGtm ? 'list+gtm-pass+reload' : 'list-pass+reload'; }
            if (P.fake) { const fl2 = await ev(() => (window.__atrFakeLog ? window.__atrFakeLog() : null)); verdict.fake = !(fl2 && fl2.errs || []).some((e) => / is not a function/.test(e.msg || '') && R.signs.fake_fill.some((g) => (e.msg || '').includes(g + '.'))); }
            if (P.gtm) verdict.gtm = !!cur.lazy && cur.lazy[process.env.REMEDY_GTM_V3 ? 'n3' : 'n'] < R.before.lazy[process.env.REMEDY_GTM_V3 ? 'n3' : 'n'];
            R.steps.push({ what: 'one-reload r' + round, parts, err, ms: Date.now() - t1, after: cur, m, verdict, faked_after: after.length, passed_n: pas.reduce((o, x) => { o[x.type] = (o[x.type] || 0) + 1; return o; }, {}), passed: pas.map((x) => x.type + ' ' + x.url.slice(0, 120)).slice(0, 60) });
            await shot('stub_one' + round);
            prev = { ...m, txt: Math.max(prev.txt, m.txt), img: Math.max(prev.img, m.img) };
            const newNames = on('REMEDY_NAMES') ? (cur.names || []).filter((n) => !names.includes(n)) : [];
            const need2 = round === 1 && ((P.style && !R.style_fixed && Object.keys(dirs).length && m.hidden_txt >= 20) || (P.list && !R.cx_fixed && !(R.list_r2_skipped = (v.rec.fix_allowed || []).some((x) => /\/cx\.cce\.js/.test(x.url || '')))) || newNames.length > 0);
            names = [...names, ...newNames];
            if (!need2) break;
          }
          if (P.list && !R.cx_fixed) { // the list service filled nothing: block it again (no reload)
            const t1 = Date.now(); const nb = v.rec.blocked.length; const na = (v.rec.fix_allowed || []).length;
            FIX_ALLOW[s.site] = (FIX_ALLOW[s.site] || []).filter((h) => !CX_H.includes(h) && !(h === GTM_H && !P.gtm));
            if (!P.gtm) await ev(() => { sessionStorage.removeItem('__atr_drop'); return true; });
            await v.page.waitForTimeout(5000);
            R.steps.push({ what: 'reblock', ms: Date.now() - t1, faked_after: v.rec.blocked.length - nb, passed: (v.rec.fix_allowed || []).slice(na).filter((x) => x.why !== 'fp').map((x) => x.url.slice(0, 120)) });
          }
        }
      }
      if (SEQ && process.env.REMEDY_NAMES && cur.names && cur.names.length) { // off by default: 0 gain / 2 harm on 774 non-broken sites
        // define the missing names and reload once (no user input has happened yet)
        const t1 = Date.now(); const nb = v.rec.blocked.length;
        await ev((n) => { sessionStorage.setItem('__atr_names', JSON.stringify(n)); return true; }, cur.names);
        let err = null; try { await v.page.reload({ waitUntil: 'load', timeout: 30000 }); } catch (e) { err = String(e.message).split('\n')[0].slice(0, 150); }
        await v.page.waitForTimeout(opt.settle);
        cur = await ev(REM_CHECK, WALL_TXT); cur.names = missingNames(v.rec.exceptions, t1); cur.exc = v.rec.exceptions.filter((e) => e.t >= t1).length;
        R.steps.push({ what: 'names+reload', names: R.before.names, err, ms: Date.now() - t1, after: cur, faked_after: v.rec.blocked.length - nb });
      }
      { // the check keeps running (300 ms) so a wall that appears later in the visit is also caught
        const t1 = Date.now(); const acts = []; const w0 = cur.wall_n || 0;
        // kept running for the rest of the visit (300 ms): walls are often re-inserted or re-shown
        acts.push(await ev(REM_WALL));
        await v.page.evaluate(`(()=>{const C=${REM_CHECK};const Wl=${REM_WALL};const T=${JSON.stringify(WALL_TXT)};window.__atrRemN=0;setInterval(()=>{try{if(C(T).wall_n){const o=Wl();if(o.hidden)window.__atrRemN++;}}catch(e){}},300);})()`).catch(() => {});
        await v.page.waitForTimeout(3000);
        acts.push({ reapplied: await ev(() => window.__atrRemN) });
        cur = await ev(REM_CHECK, WALL_TXT); cur.names = missingNames(v.rec.exceptions, t1);
        const hid = await ev(() => [...document.querySelectorAll('[data-atr-hide]')].map((e) => (e.tagName + '.' + String(e.className).slice(0, 40) + ' :: ' + (e.innerText || '').trim().slice(0, 80))).slice(0, 6));
        if (w0 || (Array.isArray(hid) && hid.length)) R.steps.push({ what: 'wall', late: !w0, acts, hid, ms: Date.now() - t1, after: cur });
      }
      if (process.env.REM_DEBUG) R.debug = await ev(() => { const o = []; for (let e = document.elementFromPoint(innerWidth / 2, innerHeight / 2); e; e = e.parentElement || (e.getRootNode() && e.getRootNode().host)) { const c = getComputedStyle(e); o.push([e.tagName, String(e.className).slice(0, 30), c.position, c.zIndex, !!e.shadowRoot, (e.innerText || '').length, (e.innerText || '').slice(0, 40)]); } return o; });
      R.after = cur; R.done_ms = Date.now() - t0;
      // PATCH_INPUT=1: what would be handed to the patch writer for whatever is still wrong (built in the visit; nothing is sent)
      if (process.env.PATCH_INPUT) { const tp = Date.now(); try { out.patch_input = await buildPatchInput({ rec: v.rec, cur, cdp: v.cdp, ev, pageUrl: v.page.url() }); } catch (e) { out.patch_input_err = String(e.message).slice(0, 200); } R.patch_input_ms = Date.now() - tp; }
      // VID_PLAY=1 (measurement): click the largest visible video once and see whether it plays within 6 s
      if (process.env.VID_PLAY) {
        const VS = () => { const v = [...document.querySelectorAll('video')]; return { n: v.length, src: v.filter((x) => x.currentSrc).length, ready: v.filter((x) => x.readyState >= 2).length, moving: v.filter((x) => x.currentTime > 0.3 && !x.paused).length, t: v.map((x) => +x.currentTime.toFixed(1)).slice(0, 4) }; };
        const b0 = await ev(VS); let pt = null;
        if (b0 && b0.n > 0) pt = await ev(() => { let best = null; let ba = 0; for (const v of document.querySelectorAll('video')) { v.scrollIntoView({ block: 'center' }); const r = v.getBoundingClientRect(); const a = r.width * r.height; if (a > ba && r.width > 80 && r.height > 50) { ba = a; best = r; } } return best ? { x: best.left + best.width / 2, y: best.top + best.height / 2 } : null; });
        R.play = { before: b0, clicked: !!(pt && pt.x) };
        if (pt && pt.x) { try { await v.page.mouse.click(pt.x, pt.y); } catch (e) { R.play.err = String(e.message).slice(0, 80); } await v.page.waitForTimeout(6000); R.play.after = await ev(VS); }
      }
      await snap('remedy');
    }
    if (process.env.SLOTS) out.slots = await Promise.race([v.page.evaluate(SLOT_MEASURE), new Promise((r) => setTimeout(() => r({ timeout: true }), 5000))]).catch((e) => ({ err: String(e.message).slice(0, 150) }));
    if (process.env.ADJ) out.adj = await Promise.race([v.page.evaluate(() => ({
      text: (document.body ? document.body.innerText : '').slice(0, 40000),
      frames: [...document.querySelectorAll('iframe')].map((f) => { const b = f.getBoundingClientRect(); return { src: (f.src || '').slice(0, 200), w: Math.round(b.width), h: Math.round(b.height) }; }).slice(0, 60),
      broken_imgs: [...document.images].filter((i) => i.complete && !i.naturalWidth && i.getAttribute('src')).map((i) => (i.currentSrc || i.src).slice(0, 200)).slice(0, 40),
      overlays: [...document.querySelectorAll('body *')].filter((e) => { const c = getComputedStyle(e); if (c.position !== 'fixed' && c.position !== 'sticky') return false; const b = e.getBoundingClientRect(); return b.width * b.height > 0.2 * innerWidth * innerHeight; }).map((e) => (e.tagName + '#' + e.id + '.' + (typeof e.className === 'string' ? e.className : '')).slice(0, 120) + ' :: ' + (e.innerText || '').slice(0, 200)).slice(0, 10),
      doc: { h: document.documentElement.scrollHeight, overflow: getComputedStyle(document.body || document.documentElement).overflow, html_cls: document.documentElement.className.slice(0, 200) },
    })), new Promise((r) => setTimeout(() => r({ timeout: true }), 6000))]).catch((e) => ({ err: String(e.message).slice(0, 150) }));
    if (opt.shots) {
      try { const d = path.join(opt.shots, modeName); fs.mkdirSync(d, { recursive: true }); fs.writeFileSync(path.join(d, `${s.site}.jpg`), await v.page.screenshot(process.env.FULLSHOT ? { type: 'jpeg', quality: 80, fullPage: true, timeout: 15000 } : { type: 'jpeg', quality: 40, timeout: 8000 })); out.shot = true; } catch (e) { out.shot = false; }
    }
    await scrollAround(v.page);
    await snap('scrolled');
    if (mode === 'patch' && out.patch) {
      out.patch.start_errors = await v.page.evaluate(() => window.__atrPatchErr || []).catch(() => null);
      out.patch.expect = [];
      for (const p of (opt.patchMap && opt.patchMap[s.site]) || []) {
        const ex = p.expect || {}; const r = { id: p.id };
        if (ex.element_present) r.element_present = await v.page.evaluate((sel) => { try { const e = document.querySelector(sel); if (!e) return false; const b = e.getBoundingClientRect(); return b.width > 0 && b.height > 0; } catch (err) { return 'bad selector'; } }, ex.element_present).catch(() => null);
        if (ex.click_works) r.click = await Promise.race([v.page.evaluate((k) => window.__atsTrace.probeKey(k), ex.click_works), new Promise((res) => setTimeout(() => res({ timeout: true }), 3000))]).catch((e) => ({ err: String(e.message).slice(0, 100) }));
        if (ex.js) r.js = await v.page.evaluate((c) => { try { return (0, eval)(c); } catch (e) { return 'err: ' + String(e).slice(0, 100); } }, ex.js).catch((e) => 'err: ' + String(e.message).slice(0, 100));
        if (ex.no_error) r.error_seen = v.rec.exceptions.some((e) => (e.text || '').includes(ex.no_error)) || v.rec.console.some((e) => (e.text || '').includes(ex.no_error));
        out.patch.expect.push(r);
      }
      // link check last: it leaves the page
      const lp = ((opt.patchMap && opt.patchMap[s.site]) || []).find((p) => p.expect && p.expect.link_navigates);
      if (lp) {
        const u0 = v.page.url(); const t1 = Date.now();
        const c = await v.page.evaluate((h) => window.__atsTrace.clickLink('', h), lp.expect.link_navigates).catch((e) => ({ error: String(e.message).slice(0, 100) }));
        const navd = c && c.found ? await v.page.waitForURL((u) => u.href !== u0, { timeout: 5000, waitUntil: 'commit' }).then(() => true).catch(() => false) : false;
        out.patch.link = { id: lp.id, found: !!(c && c.found), navigated: navd, ms: navd ? Date.now() - t1 : null };
        if (!navd && lp.expect.js_after) out.patch.link.after = await v.page.evaluate((c2) => { try { return (0, eval)(c2); } catch (e) { return 'err: ' + String(e).slice(0, 100); } }, lp.expect.js_after).catch((e) => 'err: ' + String(e.message).slice(0, 100));
      }
    }
    if (opt.targetMap && opt.targetMap[s.site]) out.domlog = await Promise.race([v.page.evaluate(() => window.__atrDom && window.__atrDom()), new Promise((r) => setTimeout(() => r({ timeout: true }), 5000))]).catch((e) => ({ err: String(e.message).slice(0, 150) }));
    if (SAMPLE) { // the sample page judges itself: run its user actions, then read every card's verdict and request tally
      try {
        await v.page.evaluate(() => window.S && window.S.runActs()); await v.page.waitForTimeout(1500);
        const last = Math.max(...(v.rec.sample_reqs || []).map((x) => x.load), 0); const reqs = (v.rec.sample_reqs || []).filter((x) => x.load === last);
        if (opt.shots) { fs.mkdirSync(opt.shots, { recursive: true }); await v.page.screenshot({ path: path.join(opt.shots, `sample_${mode}_screen.png`) }); }
        const cards = await v.page.evaluate(([m, c]) => window.S.annotate(m, c), [SAMPLE_TALLY(reqs), process.env.SAMPLE_LABEL || mode]);
        if (opt.shots) await v.page.screenshot({ path: path.join(opt.shots, `sample_${mode}_cards.png`), fullPage: true });
        const res = { cond: mode, label: process.env.SAMPLE_LABEL || mode, cards, reqs, reloads: last - 1, earlier_out: (v.rec.sample_reqs || []).filter((x) => x.load < last && x.ats && x.outcome === 'out').length, exceptions: v.rec.exceptions.map((e) => (e.text || '').split('\n')[0].slice(0, 200)), remedy_steps: out.remedy ? out.remedy.steps.map((x) => x.what) : [] };
        fs.mkdirSync(opt.out, { recursive: true }); fs.writeFileSync(path.join(opt.out, `sample_${process.env.SAMPLE_NAME || mode}.json`), JSON.stringify(res, null, 1));
      } catch (e) { out.sample_err = String(e.message).slice(0, 200); }
    }
    out.hooks = await collectHooks(v.page);
    // SAVE_SRC=dir (cdp mode): keep the pre-execution inputs for the breakage predictor: the main
    // document's HTML as served and the source of every non-ATS script (deduplicated by hash)
    if (process.env.SAVE_SRC && mode === 'cdp') {
      const D = process.env.SAVE_SRC; const t0 = Date.now(); let n = 0;
      try {
        const doc = v.rec.net.find((x) => x.ev === 'req' && x.type === 'Document');
        if (doc) {
          const b = await v.cdp.send('Network.getResponseBody', { requestId: doc.id }).catch(() => null);
          if (b) { fs.mkdirSync(path.join(D, 'html'), { recursive: true }); fs.writeFileSync(path.join(D, 'html', `${s.site}.html.gz`), zlib.gzipSync(b.base64Encoded ? Buffer.from(b.body, 'base64') : b.body)); }
        }
        const seen = new Set();
        for (const sc of v.rec.scripts) {
          if (Date.now() - t0 > 8000 || n >= 200) break;
          if (!sc.hash || seen.has(sc.hash) || sc.len > 3e6) continue; seen.add(sc.hash);
          if (sc.url && sc.url.startsWith('http') && classifyUrl(engines.block, sc.url, `https://${s.site}/`, 'script')) continue;
          const f = path.join(D, 'src', sc.hash.slice(0, 2), `${sc.hash}.js.gz`);
          if (fs.existsSync(f)) { n += 1; continue; }
          const r = await v.cdp.send('Debugger.getScriptSource', { scriptId: sc.id }).catch(() => null);
          if (!r || typeof r.scriptSource !== 'string') continue;
          fs.mkdirSync(path.dirname(f), { recursive: true }); fs.writeFileSync(f, zlib.gzipSync(r.scriptSource)); n += 1;
        }
      } catch (e) { out.src_error = String(e.message).slice(0, 150); }
      out.src_saved = n;
    }
    if (v.rec && v.rec.cosmetic) out.cosmetic = v.rec.cosmetic;
    if (process.env.LEAK && v.ctx) {
      // stored identifiers before the probe touches the page; storage state saved for the second visit
      try {
        out.leak_store = { cookies: (await v.ctx.cookies()).map((c) => ({ n: c.name.slice(0, 100), d: c.domain, v: c.value.slice(0, 300), exp: Math.round(c.expires), ho: c.httpOnly || undefined })).slice(0, 400) };
        out.leak_store.ls = await v.page.evaluate(() => { const o = {}; try { for (let i = 0; i < localStorage.length && i < 200; i++) { const k = localStorage.key(i); o[k.slice(0, 100)] = (localStorage.getItem(k) || '').slice(0, 300); } } catch (e) { /* ignore */ } return o; }).catch(() => ({}));
        if (process.env.LEAK_STATE) { const f = path.join(process.env.LEAK_STATE, mode, `${s.site}.json`); fs.mkdirSync(path.dirname(f), { recursive: true }); fs.writeFileSync(f, JSON.stringify(await v.ctx.storageState())); }
      } catch (e) { out.leak_error = String(e.message).slice(0, 150); }
    }
    if (opt.probe > 0 && out.nav && !out.nav.error) out.probe = await probe(v, opt, probeKeys && probeKeys.keys, probeKeys && probeKeys.link);
    if (mode === 'ext') {
      out.webrequest = await env.sw.evaluate(() => self.__atsNet.splice(0));
    } else {
      if (opt.coverage) {
        try {
          const cov = await v.cdp.send('Profiler.takePreciseCoverage');
          out.coverage = cov.result.map((sc) => ({ id: sc.scriptId, url: sc.url.slice(0, 500), fns: sc.functions.length, called: sc.functions.filter((f) => f.ranges[0] && f.ranges[0].count > 0).length, top: sc.functions.filter((f) => f.ranges[0] && f.ranges[0].count > 0 && f.functionName).slice(0, 60).map((f) => [f.functionName.slice(0, 50), f.ranges[0].startOffset, f.ranges[0].count]) }));
        } catch (e) { out.coverage_error = String(e.message).slice(0, 200); }
      }
      Object.assign(out, v.rec);
    }
    if (opt.screenshot) {
      try { out.screenshot = (await v.page.screenshot({ type: 'jpeg', quality: 50, timeout: 8000 })).toString('base64'); } catch (e) { /* ignore */ }
    }
  } catch (e) {
    out.error = String(e.message).split('\n')[0].slice(0, 300);
  } finally {
    await v.close();
    if (sv) await sv.close();
  }
  out.elapsed_ms = Date.now() - t0;
  return out;
}
function safeUrl(p) { try { return p.url().slice(0, 500); } catch (e) { return null; } }

async function main() {
  const opt = parseArgs(process.argv.slice(2));
  if (opt.headful) HEADLESS = false;
  if (opt.targets) opt.targetMap = JSON.parse(fs.readFileSync(opt.targets, 'utf8'));
  if (opt.snaps) opt.snapMap = JSON.parse(fs.readFileSync(opt.snaps, 'utf8'));
  if (opt.patches) opt.patchMap = JSON.parse(fs.readFileSync(opt.patches, 'utf8'));
  const all = fs.readFileSync(opt.sites, 'utf8').split('\n').filter(Boolean).map((l) => JSON.parse(l));
  let sites = opt.only ? all.filter((s) => opt.only.has(s.site)) : all;
  sites = sites.slice(opt.offset, opt.offset + opt.limit);
  for (const m of opt.modes) fs.mkdirSync(path.join(opt.out, m), { recursive: true });
  const outFile = (m, s) => path.join(opt.out, m, `${s.site}.json.gz`);
  const todo = sites.filter((s) => opt.force || opt.modes.some((m) => !fs.existsSync(outFile(m, s))));
  const engines = {
    block: loadBlockingEngine(opt.lists),
    fixed: opt.modes.includes('fixed') ? loadFixedEngine(opt.lists, opt.sitesRules) : null,
    target: loadFixTargetEngine(opt.sitesRules),
  };
  if (opt.modes.some((m) => /8$/.test(m))) {
    const d8 = process.env.LISTS8 || '/home/user/atr_data/lists8';
    engines.e8 = { block: loadBlockingEngine(opt.lists, d8), fixed: opt.modes.includes('fixed8') ? loadFixedEngine(opt.lists, opt.sitesRules, d8) : null, target: engines.target,
      cosmetic: process.env.NO_COSMETIC ? null : { ...(opt.modes.some((m) => ['block8', 'stub8', 'shadow8'].includes(m)) ? { block: loadCosmeticEngine(d8, false) } : {}), ...(opt.modes.includes('fixed8') ? { fixed: loadCosmeticEngine(d8, true) } : {}) } };
  }
  console.error(`[${opt.modes.join(',')}] ${todo.length}/${sites.length} sites to visit, ${opt.workers} workers`);
  let done = 0;
  const started = Date.now();
  async function worker(wi) {
    const envs = {};
    const need = (m) => (m === 'ext' ? 'ext' : 'plain');
    const get = async (m) => { const k = need(m); if (!envs[k]) envs[k] = { env: await launch(k === 'ext' ? 'ext' : 'cdp'), n: 0 }; return envs[k]; };
    const reset = async (m) => { const k = need(m); if (envs[k]) await envs[k].env.close(); envs[k] = null; };
    while (todo.length) {
      const s = todo.shift();
      let keys = null;
      for (const m of opt.modes) {
        if (!opt.force && fs.existsSync(outFile(m, s))) {
          if (!keys) { try { const pr = JSON.parse(zlib.gunzipSync(fs.readFileSync(outFile(m, s)))).probe || {}; if (pr.picked) keys = { keys: pr.picked, link: pr.link && pr.link.picked }; } catch (e) { /* ignore */ } }
          continue;
        }
        const e = await get(m);
        let res;
        try {
          res = await Promise.race([
            runSite(e.env, s, opt, engines, m, keys),
            new Promise((_, rej) => setTimeout(() => rej(new Error('site timeout 90s')), 90000)),
          ]);
        } catch (err) {
          res = { site: s.site, mode: m, v: VER, error: String(err.message).slice(0, 300) };
          await reset(m);
        }
        if (!keys && res.probe && res.probe.picked) keys = { keys: res.probe.picked, link: res.probe.link && res.probe.link.picked };
        fs.writeFileSync(outFile(m, s), zlib.gzipSync(JSON.stringify(res)));
        const cur = envs[need(m)];
        if (cur) { cur.n += 1; if (cur.n >= 40) await reset(m); }
      }
      done += 1;
      if (done % 10 === 0 || done === todo.length + done) {
        const rate = (Date.now() - started) / done / 1000;
        console.error(`[crawl] w${wi} ${done} sites done, ${rate.toFixed(1)} s/site, eta ${Math.round(rate * todo.length / 60)} min`);
      }
    }
    for (const k of Object.keys(envs)) if (envs[k]) await envs[k].env.close();
  }
  await Promise.all(Array.from({ length: opt.workers }, (_, i) => worker(i)));
}

main().then(() => process.exit(0), (e) => { console.error(e); process.exit(1); });
