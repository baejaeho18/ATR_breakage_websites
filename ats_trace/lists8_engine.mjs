import { createRequire } from 'module'; import fs from 'fs';
const require = createRequire('/home/user/ATR_breakage_websites/ats_trace/');
const { FiltersEngine, parseFilters } = require('@ghostery/adblocker');
const D='/home/user/atr_data/lists8/';
for (const f of fs.readdirSync(D)) {
  const t = fs.readFileSync(D+f,'utf8');
  const { networkFilters, cosmeticFilters, notSupportedFilters } = parseFilters(t, { debug: true, loadCosmeticFilters: true });
  const sc = cosmeticFilters.filter(c => c.isScriptInject && c.isScriptInject()).length;
  const ext = cosmeticFilters.filter(c => c.isExtended && c.isExtended()).length;
  const html = cosmeticFilters.filter(c => c.isHtmlFiltering && c.isHtmlFiltering()).length;
  const why = {}; for (const n of (notSupportedFilters||[])) { const k = n.reason ?? 'x'; why[k]=(why[k]||0)+1; }
  console.log(f, 'net', networkFilters.length, 'cosmetic', cosmeticFilters.length, 'scriptlet', sc, 'extended', ext, 'html', html, 'unsupported', (notSupportedFilters||[]).length, JSON.stringify(why));
}
