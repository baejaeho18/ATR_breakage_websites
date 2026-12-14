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
//
// Usage:
//   node crawl.mjs --mode cdp --sites sites.jsonl --out runs/ [--limit N] [--offset N]
//                  [--workers 3] [--coverage] [--screenshot] [--only a.com,b.com]
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { ATS_GLOBALS } from './lib/ats_globals.mjs';
import { loadBlockingEngine, classifyUrl } from './lib/classify.mjs';

const require = createRequire(import.meta.url);
const { chromium } = require(require.resolve('playwright', { paths: [process.cwd(), '/opt/node-tools/node_modules'] }));
const HERE = path.dirname(fileURLToPath(import.meta.url));
const HOOKS = fs.readFileSync(path.join(HERE, 'extension/hooks.js'), 'utf8');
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
    else if (a === '--coverage') o.coverage = true;
    else if (a === '--screenshot') o.screenshot = true;
    else if (a === '--only') o.only = new Set(argv[++i].split(','));
    else if (a === '--lists') o.lists = argv[++i];
    else if (a === '--settle') o.settle = +argv[++i];
    else if (a === '--force') o.force = true;
    else throw new Error(`unknown arg ${a}`);
  }
  if (!['cdp', 'ext', 'block'].includes(o.mode)) throw new Error('--mode cdp|ext|block');
  return o;
}

const COMMON_ARGS = [
  // One renderer target per page, so the page's CDP session also sees
  // cross-site iframes. Applied in every mode so the modes stay comparable.
  '--disable-site-isolation-trials', '--disable-features=IsolateOrigins,site-per-process',
  '--autoplay-policy=no-user-gesture-required', '--no-first-run',
];
const UA_VIEWPORT = { viewport: { width: 1366, height: 900 }, locale: 'en-US', serviceWorkers: 'block', ignoreHTTPSErrors: true };

async function launch(mode) {
  if (mode === 'ext') {
    const userDir = fs.mkdtempSync('/tmp/claude-0/s/981676060249/scratchpad/extprof-');
    const ctx = await chromium.launchPersistentContext(userDir, {
      headless: true, channel: 'chromium', ...UA_VIEWPORT,
      args: [...COMMON_ARGS, `--disable-extensions-except=${EXT_DIR}`, `--load-extension=${EXT_DIR}`],
    });
    let sw = ctx.serviceWorkers()[0];
    if (!sw) sw = await ctx.waitForEvent('serviceworker', { timeout: 15000 });
    return { ctx, sw, persistent: true, close: () => ctx.close().catch(() => {}), userDir };
  }
  const browser = await chromium.launch({ headless: true, args: COMMON_ARGS });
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

async function visitCdp(env, site, opt, engine) {
  const ctx = await env.browser.newContext(UA_VIEWPORT);
  await ctx.addInitScript(`window.__ATS_GLOBALS__ = ${JSON.stringify(ATS_GLOBALS)};\n${HOOKS}`);
  const page = await ctx.newPage();
  const cdp = await ctx.newCDPSession(page);
  const rec = { net: [], scripts: [], exceptions: [], frames: [], lifecycle: [], blocked: [], console: [] };
  const T = (ts) => ts; // CDP monotonic seconds; converted using wallTime of first request below
  cdp.on('Network.requestWillBeSent', (e) => rec.net.push({ ev: 'req', id: e.requestId, url: e.request.url.slice(0, 500), method: e.request.method, type: e.type, frame: e.frameId, loader: e.loaderId, ts: T(e.timestamp), wall: e.wallTime, initiator: trimInitiator(e.initiator), redirect_from: e.redirectResponse ? e.redirectResponse.url.slice(0, 300) : undefined, prio: e.request.initialPriority }));
  cdp.on('Network.responseReceived', (e) => rec.net.push({ ev: 'resp', id: e.requestId, ts: T(e.timestamp), status: e.response.status, mime: e.response.mimeType, cached: e.response.fromDiskCache || undefined }));
  cdp.on('Network.loadingFinished', (e) => rec.net.push({ ev: 'done', id: e.requestId, ts: T(e.timestamp), bytes: e.encodedDataLength }));
  cdp.on('Network.loadingFailed', (e) => rec.net.push({ ev: 'fail', id: e.requestId, ts: T(e.timestamp), error: e.errorText, blocked: e.blockedReason }));
  cdp.on('Debugger.scriptParsed', (e) => rec.scripts.push({ id: e.scriptId, url: e.url.slice(0, 500), hash: e.hash, len: e.length, ctx: e.executionContextId, module: e.isModule || undefined, src_url: e.hasSourceURL || undefined, lines: e.endLine, made_by: e.stackTrace ? stackUrls(e.stackTrace) : undefined, embedder: e.embedderName ? e.embedderName.slice(0, 300) : undefined, t: Date.now() }));
  cdp.on('Runtime.exceptionThrown', (e) => rec.exceptions.push({ t: Date.now(), text: (e.exceptionDetails.exception && e.exceptionDetails.exception.description || e.exceptionDetails.text || '').slice(0, 400), url: e.exceptionDetails.url, line: e.exceptionDetails.lineNumber, stack: e.exceptionDetails.stackTrace ? stackUrls(e.exceptionDetails.stackTrace) : undefined }));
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
  if (opt.mode === 'block') {
    await ctx.route('**/*', (route) => {
      const r = route.request();
      const c = classifyUrl(engine, r.url(), r.frame() ? safeFrameUrl(r.frame()) || `https://${site}/` : `https://${site}/`, RTYPE[r.resourceType()] || 'other');
      if (c && r.resourceType() !== 'document') {
        rec.blocked.push({ url: r.url().slice(0, 500), type: r.resourceType(), category: c.category, filter: c.filter });
        return route.abort('blockedbyclient');
      }
      if (c && r.resourceType() === 'document' && r.frame() !== page.mainFrame()) {
        rec.blocked.push({ url: r.url().slice(0, 500), type: 'subdocument', category: c.category, filter: c.filter });
        return route.abort('blockedbyclient');
      }
      return route.continue();
    });
  }
  return { ctx, page, cdp, rec, close: () => ctx.close().catch(() => {}) };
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

async function runSite(env, s, opt, engine) {
  const url = `https://${s.site}/`;
  const t0 = Date.now();
  const v = opt.mode === 'ext' ? await visitExt(env) : await visitCdp(env, s.site, opt, engine);
  const out = { site: s.site, url, mode: opt.mode, started: t0, nav: null, error: null };
  try {
    try {
      const resp = await v.page.goto(url, { waitUntil: 'load', timeout: 30000 });
      out.nav = { status: resp ? resp.status() : null, final_url: v.page.url().slice(0, 500), load_ms: Date.now() - t0 };
    } catch (e) {
      out.nav = { error: String(e.message).split('\n')[0].slice(0, 200), final_url: safeUrl(v.page), load_ms: Date.now() - t0 };
    }
    await v.page.waitForTimeout(opt.settle);
    await scrollAround(v.page);
    out.hooks = await collectHooks(v.page);
    if (opt.mode === 'ext') {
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
  }
  out.elapsed_ms = Date.now() - t0;
  return out;
}
function safeUrl(p) { try { return p.url().slice(0, 500); } catch (e) { return null; } }

async function main() {
  const opt = parseArgs(process.argv.slice(2));
  const all = fs.readFileSync(opt.sites, 'utf8').split('\n').filter(Boolean).map((l) => JSON.parse(l));
  let sites = opt.only ? all.filter((s) => opt.only.has(s.site)) : all;
  sites = sites.slice(opt.offset, opt.offset + opt.limit);
  const dir = path.join(opt.out, opt.mode);
  fs.mkdirSync(dir, { recursive: true });
  const todo = sites.filter((s) => opt.force || !fs.existsSync(path.join(dir, `${s.site}.json.gz`)));
  const engine = opt.mode === 'block' ? loadBlockingEngine(opt.lists) : null;
  console.error(`[${opt.mode}] ${todo.length}/${sites.length} sites to visit, ${opt.workers} workers`);
  let done = 0;
  const started = Date.now();
  async function worker(wi) {
    let env = await launch(opt.mode);
    let n = 0;
    while (todo.length) {
      const s = todo.shift();
      let res;
      try {
        res = await Promise.race([
          runSite(env, s, opt, engine),
          new Promise((_, rej) => setTimeout(() => rej(new Error('site timeout 90s')), 90000)),
        ]);
      } catch (e) {
        res = { site: s.site, mode: opt.mode, error: String(e.message).slice(0, 300) };
        await env.close(); env = await launch(opt.mode); n = 0;
      }
      fs.writeFileSync(path.join(dir, `${s.site}.json.gz`), zlib.gzipSync(JSON.stringify(res)));
      done += 1; n += 1;
      if (done % 10 === 0 || done === sites.length) {
        const rate = (Date.now() - started) / done / 1000;
        console.error(`[${opt.mode}] w${wi} ${done} done, ${rate.toFixed(1)} s/site, eta ${Math.round(rate * todo.length / 60)} min`);
      }
      if (n >= 40) { await env.close(); env = await launch(opt.mode); n = 0; }
    }
    await env.close();
  }
  await Promise.all(Array.from({ length: opt.workers }, (_, i) => worker(i)));
}

main().then(() => process.exit(0), (e) => { console.error(e); process.exit(1); });
