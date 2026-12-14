#!/usr/bin/env node
// Compare patch strategies on the same site, against a vanilla reference visit.
//
//   vanilla, vanilla2 : no blocking (vanilla2 gives the visit-to-visit noise floor)
//   block             : every EasyList/EasyPrivacy match aborted (exceptions removed)
//   stub_named        : block + curated interface surrogates (extension/stubs.js, 'named')
//   stub_universal    : block + named + callable no-op proxy for every watched ATS global
//   stub_learned      : stub_universal + no-op proxy for globals named in block's new errors
//   noop              : every ATS match answered with an empty 200 (script/css/html/'' , 1x1 gif) instead of a
//                       network error, so load events fire onload rather than onerror (uBO "redirect=noop")
//   noop_stub         : noop + stub_universal
//   sink_guard        : ATS scripts/frames/styles allowed, ATS beacons/xhr/pixels/websockets aborted
//   hold_1s, hold_3s  : nothing blocked, but ATS script requests held until nav+1s / nav+3s
//                       (what the user sees while waiting for a patch that then allows them)
//
//   node strategies.mjs --sites sites.txt --ref-runs runs_sample --out runs_sample/strategies [--workers 2]
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { ATS_GLOBALS } from './lib/ats_globals.mjs';
import { loadBlockingEngine, classifyUrl, etld1 } from './lib/classify.mjs';

const require = createRequire(import.meta.url);
const { chromium } = require(require.resolve('playwright', { paths: [process.cwd(), '/opt/node-tools/node_modules'] }));
const HERE = path.dirname(fileURLToPath(import.meta.url));
const HOOKS = fs.readFileSync(path.join(HERE, 'extension/hooks.js'), 'utf8');
const STUBS = fs.readFileSync(path.join(HERE, 'extension/stubs.js'), 'utf8');

const o = { sites: null, out: null, workers: 2, lists: '/home/user/atr_data/lists', only: null };
const av = process.argv.slice(2);
for (let i = 0; i < av.length; i += 1) {
  if (av[i] === '--sites') o.sites = av[++i];
  else if (av[i] === '--out') o.out = av[++i];
  else if (av[i] === '--workers') o.workers = +av[++i];
  else if (av[i] === '--only') o.only = av[++i].split(',');
}
const engine = loadBlockingEngine(o.lists);
const RTYPE = { document: 'sub_frame', stylesheet: 'stylesheet', image: 'image', media: 'media', font: 'font', script: 'script', xhr: 'xhr', fetch: 'xhr', ping: 'ping', websocket: 'websocket' };
const SINK_TYPES = new Set(['xhr', 'fetch', 'ping', 'image', 'websocket', 'media', 'other', 'eventsource', 'beacon']);
const elKey = (e) => `${e.tag}|${e.eid || ''}|${(e.cls || '').split(/\s+/)[0] || ''}|${e.text || ''}`;
const STRATS = o.only || ['vanilla', 'vanilla2', 'block', 'stub_named', 'stub_universal', 'stub_learned', 'noop', 'noop_stub', 'sink_guard', 'hold_1s', 'hold_3s'];
const GIF = Buffer.from('R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7', 'base64');
function noopBody(type) {
  if (type === 'script') return { status: 200, contentType: 'application/javascript', body: '' };
  if (type === 'stylesheet') return { status: 200, contentType: 'text/css', body: '' };
  if (type === 'image') return { status: 200, contentType: 'image/gif', body: GIF };
  if (type === 'document') return { status: 200, contentType: 'text/html', body: '<!doctype html><html><body></body></html>' };
  if (type === 'ping') return { status: 204, body: '' };
  return { status: 200, contentType: 'text/plain', body: '' };
}

// ATS content itself (ads, recommendation widgets, CMP banners): its loss is intended, not collateral.
const AD_RE = /(^|[\s_-])(ad|ads|adv|advert\w*|dfp|gpt|banner-ad|sponsor\w*)([\s_-]|$)|google_ads|adsbygoogle|taboola|trc_|outbrain|OUTBRAIN|ob-widget|teads|criteo|onetrust|ot-sdk|ot-|didomi|cookiebot|CybotCookiebot|qc-cmp|sp_message|attentive|klaviyo|privacy-center/i;
function isAtsEl(e, site) {
  const ref = `https://${site}/`;
  if (e.owner && /^https?:/.test(e.owner) && classifyUrl(engine, e.owner, ref, 'script')) return true;
  if (e.src && /^https?:/.test(e.src) && classifyUrl(engine, e.src, ref, e.tag === 'iframe' ? 'sub_frame' : 'image')) return true;
  return AD_RE.test(`${e.eid || ''} ${e.cls || ''}`);
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function visit(browser, site, strat, extra) {
  const ctx = await browser.newContext({ viewport: { width: 1366, height: 900 }, serviceWorkers: 'block', ignoreHTTPSErrors: true });
  await ctx.addInitScript(`window.__ATS_GLOBALS__ = ${JSON.stringify(ATS_GLOBALS)};\n${HOOKS}`);
  if (strat.startsWith('stub_') || strat === 'noop_stub') {
    const mode = strat === 'stub_named' ? 'named' : 'universal';
    await ctx.addInitScript(`window.__STUB_MODE__ = ${JSON.stringify(mode)}; window.__STUB_EXTRA__ = ${JSON.stringify(strat === 'stub_learned' ? extra || [] : [])};\n${STUBS}`);
  }
  const stats = { ats_req: 0, ats_req_by_type: {}, aborted: 0, held: 0, tracking_sinks_sent: 0 };
  let navAt = 0;
  await ctx.route('**/*', async (route) => {
    const r = route.request();
    if (r.isNavigationRequest() && r.frame() === r.frame().page().mainFrame()) { navAt = Date.now(); return route.continue(); }
    const type = r.resourceType();
    const c = classifyUrl(engine, r.url(), `https://${site}/`, RTYPE[type] || 'other');
    if (!c) return route.continue();
    if (strat === 'noop' || strat === 'noop_stub') { stats.aborted += 1; return route.fulfill(noopBody(type)).catch(() => {}); }
    const isBlockStrat = strat === 'block' || strat.startsWith('stub_');
    if (isBlockStrat || (strat === 'sink_guard' && SINK_TYPES.has(type))) { stats.aborted += 1; return route.abort('blockedbyclient').catch(() => {}); }
    stats.ats_req += 1;
    stats.ats_req_by_type[type] = (stats.ats_req_by_type[type] || 0) + 1;
    if (c.category === 'tracking' && SINK_TYPES.has(type)) stats.tracking_sinks_sent += 1;
    if (strat.startsWith('hold_') && type === 'script') {
      const until = navAt + (strat === 'hold_1s' ? 1000 : 3000);
      if (Date.now() < until) { stats.held += 1; await sleep(until - Date.now()); }
    }
    return route.continue().catch(() => {});
  });
  const page = await ctx.newPage();
  const errs = [];
  page.on('pageerror', (e) => errs.push(String(e.message).slice(0, 200)));
  try {
    const resp = await page.goto(`https://${site}/`, { waitUntil: 'load', timeout: 30000 }).catch(() => null);
    const loadAt = Date.now() - navAt;
    await page.waitForTimeout(6000);
    const perf = await page.evaluate(() => new Promise((res) => {
      const out = {};
      const fcp = performance.getEntriesByName('first-contentful-paint')[0];
      out.fcp = fcp ? Math.round(fcp.startTime) : null;
      const nav = performance.getEntriesByType('navigation')[0];
      if (nav) { out.dcl = Math.round(nav.domContentLoadedEventStart); out.load = Math.round(nav.loadEventStart); }
      try {
        new PerformanceObserver((l) => { const e = l.getEntries().pop(); out.lcp = e ? Math.round(e.startTime) : null; res(out); }).observe({ type: 'largest-contentful-paint', buffered: true });
      } catch (e) { res(out); }
      setTimeout(() => res(out), 300);
    })).catch(() => ({}));
    for (const y of [0.33, 0.66, 1.0]) { await page.evaluate((r) => window.scrollTo(0, document.documentElement.scrollHeight * r), y).catch(() => {}); await page.waitForTimeout(700); }
    await page.evaluate(() => window.scrollTo(0, 0)).catch(() => {});
    await page.waitForTimeout(800);
    const snap = await page.evaluate(() => window.__atsTrace.snapshot()).catch(() => null);
    const stubsInstalled = await page.evaluate(() => window.__atsStubs || null).catch(() => null);
    const cookies = await ctx.cookies().catch(() => []);
    const siteE = etld1(site);
    return {
      status: resp ? resp.status() : null, load_wall: loadAt, perf, errors: errs, stubs: stubsInstalled,
      elements: snap ? snap.elements.map((e) => ({ k: elKey(e), a: e.box[2] * e.box[3], fold: e.box[1] < 900, ats: isAtsEl(e, site) || undefined })) : [],
      cookies_1p: cookies.filter((c) => etld1(c.domain.replace(/^\./, '')) === siteE).length,
      cookies_3p: cookies.filter((c) => etld1(c.domain.replace(/^\./, '')) !== siteE).length,
      ...stats,
    };
  } finally { await ctx.close().catch(() => {}); }
}

// global names that a run's new errors say are missing
function learnNames(errors, refErrors) {
  const ref = new Set(refErrors);
  const names = new Set();
  for (const m of errors) {
    if (ref.has(m)) continue;
    let x = m.match(/^([A-Za-z_$][\w$]*) is not defined/);
    if (x) names.add(x[1]);
    x = m.match(/^([A-Za-z_$][\w$]*)(\.[\w$]+)* is not a function/);
    if (x && x[2]) names.add(x[1]);
    x = m.match(/Cannot read propert(?:y|ies) of undefined \(reading '([\w$]+)'\)/);
    if (x && /^[A-Z_]|^__|^_/.test(x[1]) === false) { /* property names are not globals; skip */ }
  }
  return [...names].filter((n) => !['window', 'document', 'undefined'].includes(n));
}

async function main() {
  const sites = fs.readFileSync(o.sites, 'utf8').split('\n').map((s) => s.trim()).filter(Boolean);
  fs.mkdirSync(o.out, { recursive: true });
  const queue = sites.filter((s) => !fs.existsSync(path.join(o.out, `${s}.json`)));
  console.error(`strategies: ${queue.length}/${sites.length} sites, ${STRATS.length} visits each`);
  let done = 0;
  async function worker() {
    let browser = await chromium.launch({ headless: true });
    let n = 0;
    while (queue.length) {
      const site = queue.shift();
      const res = { site, v: 2, runs: {} };
      const t0 = Date.now();
      try {
        for (const s of STRATS) {
          const extra = s === 'stub_learned' ? learnNames((res.runs.block || {}).errors || [], (res.runs.vanilla || {}).errors || []) : null;
          if (s === 'stub_learned') { res.learned = extra; if (!extra.length) { res.runs[s] = { same_as: 'stub_universal' }; continue; } }
          res.runs[s] = await Promise.race([visit(browser, site, s, extra), sleep(80000).then(() => ({ timeout: true }))]);
        }
      } catch (e) { res.error = String(e.message).slice(0, 200); }
      fs.writeFileSync(path.join(o.out, `${site}.json`), JSON.stringify(res));
      done += 1;
      console.error(`[strat] ${done} ${site} ${Math.round((Date.now() - t0) / 1000)}s`);
      n += 1;
      if (n % 15 === 0) { await browser.close().catch(() => {}); browser = await chromium.launch({ headless: true }); }
    }
    await browser.close().catch(() => {});
  }
  await Promise.all(Array.from({ length: o.workers }, worker));
}
main().then(() => process.exit(0), (e) => { console.error(e); process.exit(1); });
