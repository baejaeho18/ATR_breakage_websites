#!/usr/bin/env node
// Select ATS-related breakage sites from the stage-1 parser output.
//
// A candidate rule (exception / redirect / scriptlet, site-specific) is kept as
// "ATS breakage" when:
//   exception, redirect : the resource it excepts or replaces would be blocked by
//                         EasyList (ads) or EasyPrivacy (tracking) blocking rules.
//   scriptlet           : one of its arguments names a known ATS global
//                         (ga, gtag, fbq, googletag, ...), i.e. the fix stubs an
//                         ATS API that page code depends on.
//
// Usage: node select_sites.mjs --lists <dir> --out sites.jsonl parsed/*.jsonl
// Output: one JSON object per site, with the rules that made it a candidate.

import fs from 'node:fs';
import path from 'node:path';
import { FiltersEngine, Request } from '@ghostery/adblocker';
import { ATS_GLOBALS } from './lib/ats_globals.mjs';

function parseArgs(argv) {
  const out = { lists: null, out: 'sites.jsonl', inputs: [] };
  for (let i = 0; i < argv.length; i += 1) {
    if (argv[i] === '--lists') out.lists = argv[++i];
    else if (argv[i] === '--out') out.out = argv[++i];
    else out.inputs.push(argv[i]);
  }
  if (!out.lists) throw new Error('--lists is required');
  return out;
}

// Blocking-only engines: exceptions are dropped so a rule that a list later
// excepted still counts as "would be blocked".
function blockingEngine(file) {
  const text = fs.readFileSync(file, 'utf8')
    .split(/\r?\n/)
    .filter((l) => l && !l.startsWith('@@') && !l.startsWith('!'))
    .join('\n');
  return FiltersEngine.parse(text, { loadCosmeticFilters: false, debug: true });
}

// A concrete URL standing for a network pattern, good enough to test whether
// the blocking lists cover the same resource.
function urlForPattern(rec, site) {
  const host = rec.pattern_hostname || site;
  let p = (rec.pattern_filter || '/').replace(/\*/g, 'x').replace(/\^/g, '/').replace(/\|/g, '');
  if (!p.startsWith('/')) p = `/${p}`;
  return `https://${host}${p}`;
}

const ATS_RE = new RegExp(`(^|[^\\w$])(${ATS_GLOBALS.map((g) => g.replace(/[$.]/g, '\\$&')).join('|')})([^\\w$]|$)`);

function usableDomain(d) {
  // Entity (example.*), regex and IP-like entries cannot be visited as-is.
  return d && !d.endsWith('.*') && !d.startsWith('/') && d.includes('.') && !/[*\\]/.test(d);
}

const args = parseArgs(process.argv.slice(2));
const engines = {
  ads: blockingEngine(path.join(args.lists, 'easylist_easylist.txt')),
  tracking: blockingEngine(path.join(args.lists, 'easylist_easyprivacy.txt')),
};

const sites = new Map();
const counts = {};
const bump = (k) => { counts[k] = (counts[k] || 0) + 1; };

for (const input of args.inputs) {
  for (const line of fs.readFileSync(input, 'utf8').split('\n')) {
    if (!line) continue;
    const r = JSON.parse(line);
    if (r.type !== 'rule' || !r.is_site_specific) continue;
    const domains = r.include_domains.filter(usableDomain);
    if (!domains.length) { bump(`${r.rule_kind}:no_usable_domain`); continue; }

    let hit = null;
    if (r.rule_kind === 'exception' || r.rule_kind === 'redirect') {
      // ghostery flags any wildcard pattern as regex; only true /regex/ rules are skipped.
      if (/^@@?\//.test(r.rule_text) || /^\//.test(r.rule_text) || /[()[\]\\{}]/.test(r.pattern_filter || '')) {
        bump(`${r.rule_kind}:regex_pattern`); continue;
      }
      const url = urlForPattern(r, domains[0]);
      const req = Request.fromRawDetails({ url, sourceUrl: `https://${domains[0]}/`, type: 'script' });
      for (const [category, eng] of Object.entries(engines)) {
        const m = eng.match(req);
        if (m.match) { hit = { category, test_url: url, blocked_by: m.filter?.toString() ?? null }; break; }
      }
    } else if (r.rule_kind === 'scriptlet') {
      const argText = JSON.stringify(r.scriptlet_args ?? []);
      const m = argText.match(ATS_RE);
      if (m) hit = { category: 'ats_global_stub', global: m[2] };
    }
    if (!hit) { bump(`${r.rule_kind}:not_ats`); continue; }
    bump(`${r.rule_kind}:ats:${hit.category}`);

    for (const d of domains) {
      const site = d.replace(/^www\./, '');
      if (!sites.has(site)) sites.set(site, { site, rules: [] });
      sites.get(site).rules.push({
        list_source: r.list_source, file_path: r.file_path, line_no: r.line_no,
        rule_kind: r.rule_kind, rule_text: r.rule_text, ...hit,
      });
    }
  }
}

const out = fs.createWriteStream(args.out);
for (const s of [...sites.values()].sort((a, b) => b.rules.length - a.rules.length || a.site.localeCompare(b.site))) {
  out.write(`${JSON.stringify(s)}\n`);
}
out.end();
console.error(JSON.stringify({ sites: sites.size, counts }, null, 1));
