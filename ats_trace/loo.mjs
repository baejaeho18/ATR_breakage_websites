#!/usr/bin/env node
// Leave-one-out causal test (alternative to instrumentation-based attribution).
//
// For a site that loses non-ATS visible content when ATS is blocked, re-run the
// blocked condition while allowing one blocked ATS host at a time. The host
// whose release restores the lost content (or removes the new errors) is the
// causal culprit. No stack or instrumentation is needed: only DOM snapshots.
//
//   node loo.mjs --facts site_facts.jsonl --runs runs_sample --out runs_sample/loo [--max-hosts 6] [--min-area 0.02]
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

const o = { facts: null, runs: null, out: null, maxHosts: 6, minArea: 0.02, lists: '/home/user/atr_data/lists', workers: 3 };
const av = process.argv.slice(2);
for (let i = 0; i < av.length; i += 1) {
  if (av[i] === '--facts') o.facts = av[++i];
  else if (av[i] === '--runs') o.runs = av[++i];
  else if (av[i] === '--out') o.out = av[++i];
  else if (av[i] === '--max-hosts') o.maxHosts = +av[++i];
  else if (av[i] === '--min-area') o.minArea = +av[++i];
  else if (av[i] === '--workers') o.workers = +av[++i];
}
const engine = loadBlockingEngine(o.lists);
const RTYPE = { document: 'sub_frame', stylesheet: 'stylesheet', image: 'image', media: 'media', font: 'font', script: 'script', xhr: 'xhr', fetch: 'xhr', ping: 'ping', websocket: 'websocket' };
const elKey = (e) => `${e.tag}|${e.eid || ''}|${(e.cls || '').split(/\s+/)[0] || ''}|${e.text || ''}`;
const read = (f) => JSON.parse(zlib.gunzipSync(fs.readFileSync(f)));

async function visit(browser, site, allowHost) {
  const ctx = await browser.newContext({ viewport: { width: 1366, height: 900 }, serviceWorkers: 'block', ignoreHTTPSErrors: true });
  await ctx.addInitScript(`window.__ATS_GLOBALS__ = ${JSON.stringify(ATS_GLOBALS)};\n${HOOKS}`);
  await ctx.route('**/*', (route) => {
    const r = route.request();
    if (r.isNavigationRequest() && r.frame() === r.frame().page().mainFrame()) return route.continue();
    const host = (() => { try { return new URL(r.url()).hostname; } catch (e) { return ''; } })();
    if (allowHost && host === allowHost) return route.continue();
    const c = classifyUrl(engine, r.url(), `https://${site}/`, RTYPE[r.resourceType()] || 'other');
    return c ? route.abort('blockedbyclient') : route.continue();
  });
  const page = await ctx.newPage();
  const errs = [];
  page.on('pageerror', (e) => errs.push(String(e.message).slice(0, 160)));
  try {
    await page.goto(`https://${site}/`, { waitUntil: 'load', timeout: 30000 }).catch(() => {});
    await page.waitForTimeout(6000);
    for (const y of [0.33, 0.66, 1.0]) { await page.evaluate((r) => window.scrollTo(0, document.documentElement.scrollHeight * r), y).catch(() => {}); await page.waitForTimeout(700); }
    await page.evaluate(() => window.scrollTo(0, 0)).catch(() => {});
    await page.waitForTimeout(800);
    const snap = await page.evaluate(() => window.__atsTrace.snapshot()).catch(() => null);
    return { elements: snap ? snap.elements : [], errors: errs };
  } finally { await ctx.close().catch(() => {}); }
}

async function main() {
  const facts = fs.readFileSync(o.facts, 'utf8').split('\n').filter(Boolean).map((l) => JSON.parse(l));
  const targets = facts.filter((f) => f.block && f.block.status === 'ok' && (f.block.collateral_area_frac >= o.minArea || f.block.n_new_errors > 0));
  fs.mkdirSync(o.out, { recursive: true });
  console.error(`loo: ${targets.length} sites`);
  const queue = targets.filter((f) => !fs.existsSync(path.join(o.out, `${f.site}.json`)));
  async function worker() {
    const browser = await chromium.launch({ headless: true });
    while (queue.length) {
      const f = queue.shift();
      const vanilla = read(path.join(o.runs, 'cdp', `${f.site}.json.gz`));
      const blockRun = read(path.join(o.runs, 'block', `${f.site}.json.gz`));
      const vTop = vanilla.hooks.find((h) => h.snap && h.snap.meta && h.snap.meta.is_top);
      const vEls = vTop ? vTop.snap.elements : [];
      const totalArea = vEls.reduce((s, e) => s + e.box[2] * e.box[3], 0) || 1;
      // hosts ranked by number of blocked requests
      const hostCount = new Map();
      for (const b of blockRun.blocked || []) {
        try { const h = new URL(b.url).hostname; hostCount.set(h, (hostCount.get(h) || 0) + 1); } catch (e) { /* ignore */ }
      }
      const hosts = [...hostCount.entries()].sort((a, b) => b[1] - a[1]).slice(0, o.maxHosts).map((x) => x[0]);
      const score = (els) => {
        const have = new Set(els.map(elKey));
        const lost = vEls.filter((e) => !have.has(elKey(e)));
        return { lost_n: lost.length, lost_area_frac: +(lost.reduce((s, e) => s + e.box[2] * e.box[3], 0) / totalArea).toFixed(4) };
      };
      const res = { site: f.site, hosts_tested: hosts, runs: [] };
      try {
        const base = await visit(browser, f.site, null); // re-measure block baseline (nondeterminism)
        res.baseline = { ...score(base.elements), errors: base.errors.length };
        for (const h of hosts) {
          const r = await visit(browser, f.site, h);
          res.runs.push({ allow: h, ...score(r.elements), errors: r.errors.length });
        }
        const best = res.runs.slice().sort((a, b) => a.lost_area_frac - b.lost_area_frac)[0];
        res.culprit = best && res.baseline.lost_area_frac - best.lost_area_frac >= 0.02 ? best.allow : null;
        res.restored_area = best ? +(res.baseline.lost_area_frac - best.lost_area_frac).toFixed(4) : 0;
        res.error_culprit = (res.runs.find((r) => r.errors < res.baseline.errors) || {}).allow || null;
      } catch (e) { res.error = String(e.message).slice(0, 200); }
      fs.writeFileSync(path.join(o.out, `${f.site}.json`), JSON.stringify(res));
      console.error(`loo ${f.site}: culprit=${res.culprit} restored=${res.restored_area}`);
    }
    await browser.close();
  }
  await Promise.all(Array.from({ length: o.workers }, worker));
}
main().then(() => process.exit(0), (e) => { console.error(e); process.exit(1); });
