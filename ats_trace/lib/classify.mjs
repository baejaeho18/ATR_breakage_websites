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

export function loadBlockingEngine(listsDir) {
  return {
    ads: FiltersEngine.parse(blockingText(path.join(listsDir, 'easylist_easylist.txt')), { loadCosmeticFilters: false, debug: true }),
    tracking: FiltersEngine.parse(blockingText(path.join(listsDir, 'easylist_easyprivacy.txt')), { loadCosmeticFilters: false, debug: true }),
  };
}

const cache = new Map();
// -> {category, filter} or null
export function classifyUrl(engine, url, sourceUrl, type = 'script') {
  if (!/^https?:/.test(url)) return null;
  const key = `${type}|${sourceUrl ? etld1(sourceUrl) : ''}|${url}`;
  if (cache.has(key)) return cache.get(key);
  let out = null;
  const req = Request.fromRawDetails({ url, sourceUrl, type });
  for (const cat of ['tracking', 'ads']) {
    const m = engine[cat].match(req);
    if (m.match) { out = { category: cat, filter: m.filter ? m.filter.toString() : null }; break; }
  }
  if (cache.size > 200000) cache.clear();
  cache.set(key, out);
  return out;
}

export function etld1(url) {
  try { return tldParse(url).domain || new URL(url).hostname; } catch (e) { return null; }
}
