// ATS classification of request URLs with EasyList (ads) / EasyPrivacy (tracking)
// blocking rules only. Exceptions are removed on purpose: the breakage-fix rules
// exist because these resources would otherwise be blocked.
import fs from 'node:fs';
import path from 'node:path';
import { FiltersEngine, Request } from '@ghostery/adblocker';
import { parse as tldParse } from 'tldts-experimental';

function blockingText(file) {
  return fs.readFileSync(file, 'utf8').split(/\r?\n/)
    .filter((l) => l && !l.startsWith('@@') && !l.startsWith('!'))
    .join('\n');
}

// d=<dir> (crawler modes block8 / fixed8, LISTS8=<dir>): the 8 target lists (P0) instead of EasyList + EasyPrivacy. Categories keep the
// engine-per-category shape; the order of L8 is the match priority.
const L8 = { tracking: ['easyprivacy', 'peterlowe', 'ubo_privacy', 'adguard_tracking'], ads: ['easylist'], antiadblock: ['antiadblock'], social: ['fanboy_social'], annoyance: ['fanboy_annoyance'] };
// L8_EXTRA=<category>:<file name without .txt>[,...] adds lists found in the same directory (e.g. ubo:ubo_filters).
for (const kv of (process.env.L8_EXTRA || '').split(',').filter(Boolean)) { const [c, n] = kv.split(':'); (L8[c] = L8[c] || []).push(n); }
const l8 = (dir, names, keepExc) => names.map((n) => (keepExc ? fs.readFileSync(path.join(dir, `${n}.txt`), 'utf8') : blockingText(path.join(dir, `${n}.txt`)))).join('\n');
function withResources(e, dir) {
  const r = path.join(dir, 'resources.json');
  if (fs.existsSync(r)) { const t = fs.readFileSync(r, 'utf8'); e.updateResources(t, String(t.length)); }
  return e;
}
// Cosmetic part of the 8 lists (element hiding + scriptlets). block: exceptions (#@#) removed, like
// the request rules; fixed: the lists as published.
export function loadCosmeticEngine(dir, keepExc) {
  const txt = Object.values(L8).flat().map((n) => fs.readFileSync(path.join(dir, `${n}.txt`), 'utf8')).join('\n')
    .split(/\r?\n/).filter((l) => keepExc || !/#@[?$%]?#/.test(l)).join('\n');
  return withResources(FiltersEngine.parse(txt, { loadNetworkFilters: false, loadCosmeticFilters: true }), dir);
}

export function loadBlockingEngine(listsDir, d = null) {
  if (d) {
    return Object.fromEntries(Object.entries(L8).map(([c, names]) => [c, withResources(FiltersEngine.parse(l8(d, names, false), { loadCosmeticFilters: false, debug: true }), d)]));
  }
  return {
    ads: FiltersEngine.parse(blockingText(path.join(listsDir, 'easylist_easylist.txt')), { loadCosmeticFilters: false, debug: true }),
    tracking: FiltersEngine.parse(blockingText(path.join(listsDir, 'easylist_easyprivacy.txt')), { loadCosmeticFilters: false, debug: true }),
  };
}

const caches = new WeakMap();
// -> {category, filter} or null
export function classifyUrl(engine, url, sourceUrl, type = 'script') {
  if (!/^https?:/.test(url)) return null;
  const key = `${type}|${sourceUrl ? etld1(sourceUrl) : ''}|${url}`;
  let cache = caches.get(engine); if (!cache) { cache = new Map(); caches.set(engine, cache); }
  if (cache.has(key)) return cache.get(key);
  let out = null;
  const req = Request.fromRawDetails({ url, sourceUrl, type });
  for (const cat of Object.keys(engine)) {
    const m = engine[cat].match(req);
    if (m.match) { out = { category: cat, filter: m.filter ? m.filter.toString() : null }; if (m.redirect) out.redirect = m.redirect; break; }
  }
  if (cache.size > 200000) cache.clear();
  cache.set(key, out);
  return out;
}

export function etld1(url) {
  try { return tldParse(url).domain || new URL(url).hostname; } catch (e) { return null; }
}

// ---- fix rules (site-specific exception / redirect rules from uAssets, AdGuard, EasyList) ----
function fixRules(sitesFile) {
  const out = [];
  for (const l of fs.readFileSync(sitesFile, 'utf8').split('\n')) {
    if (!l) continue;
    for (const r of JSON.parse(l).rules) if (r.rule_kind === 'exception' || r.rule_kind === 'redirect') out.push(r.rule_text);
  }
  return [...new Set(out)];
}

// "fixed": what a current blocker does for this site. Full lists (blocking + their own
// exceptions) plus every site's fix rules (all but 11 are $domain-scoped, so they do not
// leak to other sites). -> {action: 'allow'|'block'|'redirect', category, filter}
export function loadFixedEngine(listsDir, sitesFile, d = null) {
  const full = (f) => fs.readFileSync(path.join(listsDir, f), 'utf8');
  const extra = fixRules(sitesFile).join('\n');
  const opts = { loadCosmeticFilters: false, debug: true };
  if (d) {
    return Object.fromEntries(Object.entries(L8).map(([c, names]) => [c, withResources(FiltersEngine.parse(`${l8(d, names, true)}\n${extra}`, opts), d)]));
  }
  return {
    ads: FiltersEngine.parse(`${full('easylist_easylist.txt')}\n${extra}`, opts),
    tracking: FiltersEngine.parse(`${full('easylist_easyprivacy.txt')}\n${extra}`, opts),
  };
}

export function fixedDecision(engine, url, sourceUrl, type = 'script') {
  if (!/^https?:/.test(url)) return { action: 'allow' };
  const req = Request.fromRawDetails({ url, sourceUrl, type });
  let allowedBy = null;
  for (const cat of Object.keys(engine)) {
    const m = engine[cat].match(req);
    const isRedirect = m.filter && typeof m.filter.isRedirect === 'function' && m.filter.isRedirect();
    if (m.match && (m.redirect || isRedirect)) return { action: 'redirect', category: cat, filter: m.filter ? m.filter.toString() : null };
    if (m.match) return { action: 'block', category: cat, filter: m.filter ? m.filter.toString() : null };
    if (m.exception) allowedBy = { action: 'allow', category: cat, exception: m.exception.toString() };
  }
  return allowedBy || { action: 'allow' };
}

// Which requests are targets of a site's fix rules: the rules with "@@" removed, as blocking
// rules, so a match means "a fix rule names this resource". -> rule text or null
export function loadFixTargetEngine(sitesFile) {
  const txt = fixRules(sitesFile).map((r) => (r.startsWith('@@') ? r.slice(2) : r)).join('\n');
  return FiltersEngine.parse(txt, { loadCosmeticFilters: false, debug: true });
}
const ftCache = new Map();
export function fixTarget(engine, url, sourceUrl, type = 'script') {
  if (!/^https?:/.test(url)) return null;
  const key = `${type}|${sourceUrl ? etld1(sourceUrl) : ''}|${url}`;
  if (ftCache.has(key)) return ftCache.get(key);
  const m = engine.match(Request.fromRawDetails({ url, sourceUrl, type }));
  const out = m.match && m.filter ? m.filter.toString() : null;
  if (ftCache.size > 200000) ftCache.clear();
  ftCache.set(key, out);
  return out;
}
