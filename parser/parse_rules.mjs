#!/usr/bin/env node
// Deterministic rule classifier for the ATR breakage corpus (stage 1).
//
// Every rule is parsed with @ghostery/adblocker (debug mode, so raw domain
// strings are kept). No hand-written regex parsing of filter syntax is done,
// with one explicit, documented exception: AdGuard `#%#//scriptlet(...)`
// rules, which ghostery does not support, go through a minimal structural
// adapter (split on the `#%#` separator) and are tagged parser="adg-scriptlet-adapter".
//
// Usage:
//   node parse_rules.mjs --source <list_source> --root <repo_dir> <file> [<file> ...]
//
// Output (stdout, JSONL):
//   {"type":"rule", ...}   one per candidate rule (exception | redirect | scriptlet)
//   {"type":"unparsed", ...} one per rule ghostery could not parse (kept for review)
//   {"type":"stats", ...}  one per input file, with counts of every exclusion reason

import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import {
  NetworkFilter,
  CosmeticFilter,
  detectFilterType,
  FilterType,
} from '@ghostery/adblocker';

const require = createRequire(import.meta.url);
const GHOSTERY_VERSION = require('@ghostery/adblocker/package.json').version;

function parseArgs(argv) {
  const out = { source: null, root: '.', files: [] };
  for (let i = 0; i < argv.length; i += 1) {
    const a = argv[i];
    if (a === '--source') out.source = argv[++i];
    else if (a === '--root') out.root = argv[++i];
    else out.files.push(a);
  }
  if (!out.source) throw new Error('--source is required');
  return out;
}

// Ghostery keeps the raw `domain=`/`from=` value (network, '|' separated) or
// the hostname prefix (cosmetic, ',' separated) in `domains.parts` when
// parsing in debug mode.
function splitDomains(parts, sep) {
  const include = [];
  const exclude = [];
  if (!parts) return { include, exclude };
  for (const raw of parts.split(sep)) {
    const d = raw.trim().toLowerCase();
    if (!d) continue;
    if (d.startsWith('~')) exclude.push(d.slice(1));
    else include.push(d);
  }
  return { include, exclude };
}

function bump(stats, key) {
  stats[key] = (stats[key] || 0) + 1;
}

function classifyNetwork(line, stats) {
  const f = NetworkFilter.parse(line, true);
  if (f === null) {
    bump(stats, 'unparsed_network');
    return { unparsed: 'network' };
  }
  if (f.isBadFilter()) {
    bump(stats, 'excluded_badfilter');
    return null;
  }
  const { include, exclude } = splitDomains(f.domains?.parts, '|');
  const base = {
    parser: 'ghostery',
    filter_class: 'network',
    include_domains: include,
    exclude_domains: exclude,
    pattern_hostname: f.getHostname() || null,
    pattern_filter: f.getFilter() || null,
    is_regex: f.isRegex(),
    is_important: f.isImportant(),
    first_party_only: f.firstParty() && !f.thirdParty(),
    third_party_only: f.thirdParty() && !f.firstParty(),
    type_unspecified: f.fromAny(),
    script_targeted: f.fromScript() && !f.fromAny(),
    matches_script: f.fromScript(),
  };

  if (f.isException()) {
    if (f.isGenericHide() || f.isSpecificHide() || f.isElemHide()) {
      bump(stats, 'excluded_cosmetic_exception_option');
      return null;
    }
    if (f.isCSP() || f.isRemoveParam() || f.isReplace() || f.isHtmlFilteringRule()) {
      bump(stats, 'excluded_non_blocking_modifier_exception');
      return null;
    }
    if (include.length === 0) {
      bump(stats, 'excluded_generic_exception');
      return null;
    }
    if (!f.fromScript()) {
      bump(stats, 'excluded_non_script_type_exception');
      return null;
    }
    bump(stats, 'candidate_exception');
    return { ...base, rule_kind: 'exception', is_exception: true, is_site_specific: true };
  }

  if (f.isRedirect() || f.isRedirectRule()) {
    bump(stats, include.length ? 'candidate_redirect' : 'candidate_redirect_generic');
    return {
      ...base,
      rule_kind: 'redirect',
      is_exception: false,
      is_site_specific: include.length > 0,
      redirect_resource: f.getRedirect() || null,
      redirect_is_rule: f.isRedirectRule(),
    };
  }

  bump(stats, 'not_candidate_blocking');
  return null;
}

function scriptletRecord(domainsParts, sep, name, args, parser) {
  const { include, exclude } = splitDomains(domainsParts, sep);
  return {
    parser,
    filter_class: 'cosmetic',
    rule_kind: 'scriptlet',
    is_exception: false,
    is_site_specific: include.length > 0,
    include_domains: include,
    exclude_domains: exclude,
    scriptlet_name: name,
    scriptlet_args: args,
  };
}

function classifyCosmetic(line, stats) {
  const c = CosmeticFilter.parse(line, true);
  if (c === null) {
    bump(stats, 'unparsed_cosmetic');
    return { unparsed: 'cosmetic' };
  }
  if (c.isUnhide()) {
    bump(stats, 'excluded_cosmetic_exception');
    return null;
  }
  if (!c.isScriptInject()) {
    bump(stats, 'not_candidate_cosmetic');
    return null;
  }
  const parsed = c.parseScript();
  const rec = scriptletRecord(
    c.domains?.parts,
    ',',
    parsed ? parsed.name : null,
    parsed ? parsed.args : [],
    'ghostery',
  );
  bump(stats, rec.is_site_specific ? 'candidate_scriptlet' : 'candidate_scriptlet_generic');
  return rec;
}

// AdGuard scriptlet syntax (`domains#%#//scriptlet('name', 'arg')`) is not
// supported by ghostery. Only the domain prefix is split structurally; the
// scriptlet body is kept verbatim and the name is taken from the first
// quoted token. Anything else stays unparsed.
function classifyAdgScriptlet(line, stats) {
  const sepIdx = line.indexOf('#%#//scriptlet(');
  if (sepIdx < 0) return null;
  const body = line.slice(sepIdx + '#%#//scriptlet('.length, line.endsWith(')') ? -1 : undefined);
  const quote = body.trimStart()[0];
  let name = null;
  if (quote === '"' || quote === "'") {
    const start = body.indexOf(quote) + 1;
    const end = body.indexOf(quote, start);
    if (end > start) name = body.slice(start, end);
  }
  const rec = scriptletRecord(line.slice(0, sepIdx), ',', name, [body], 'adg-scriptlet-adapter');
  bump(stats, rec.is_site_specific ? 'candidate_scriptlet' : 'candidate_scriptlet_generic');
  return rec;
}

function isComment(line) {
  return line.startsWith('!') || line.startsWith('[') || line === '#' || line.startsWith('# ');
}

function processFile(source, root, file) {
  const rel = path.relative(root, file);
  const stats = {};
  const seen = new Set();
  const lines = fs.readFileSync(file, 'utf8').split(/\r?\n/);
  const ifStack = []; // uBO/AdGuard `!#if` preprocessor context
  for (let i = 0; i < lines.length; i += 1) {
    const line = lines[i].trim();
    if (!line) continue;
    if (line.startsWith('!#if ')) { ifStack.push(line.slice(5).trim()); continue; }
    if (line.startsWith('!#endif')) { ifStack.pop(); continue; }
    if (line.startsWith('!#else')) {
      if (ifStack.length) ifStack[ifStack.length - 1] = `!(${ifStack[ifStack.length - 1]})`;
      continue;
    }
    if (isComment(line)) { bump(stats, 'comment'); continue; }
    bump(stats, 'rules_total');
    if (seen.has(line)) { bump(stats, 'duplicate_in_file'); continue; }
    seen.add(line);

    let rec = null;
    if (line.includes('#@%#//scriptlet(')) {
      bump(stats, 'excluded_cosmetic_exception');
    } else if (line.includes('#%#//scriptlet(')) {
      rec = classifyAdgScriptlet(line, stats);
    } else {
      const t = detectFilterType(line, { extendedNonSupportedTypes: true });
      if (t === FilterType.NETWORK) rec = classifyNetwork(line, stats);
      else if (t === FilterType.COSMETIC) rec = classifyCosmetic(line, stats);
      else bump(stats, 'unsupported_syntax');
    }
    if (!rec) continue;
    if (rec.unparsed) {
      process.stdout.write(`${JSON.stringify({
        type: 'unparsed', list_source: source, file_path: rel, line_no: i + 1,
        rule_text: line, filter_class: rec.unparsed,
      })}\n`);
      continue;
    }
    process.stdout.write(`${JSON.stringify({
      type: 'rule',
      list_source: source,
      file_path: rel,
      line_no: i + 1,
      rule_text: line,
      preprocessor: ifStack.length ? ifStack.join(' && ') : null,
      parser_version: `@ghostery/adblocker@${GHOSTERY_VERSION}`,
      ...rec,
    })}\n`);
  }
  process.stdout.write(`${JSON.stringify({ type: 'stats', list_source: source, file_path: rel, counts: stats })}\n`);
}

const args = parseArgs(process.argv.slice(2));
for (const f of args.files) processFile(args.source, args.root, f);
