# ats_trace: where and when ATS resources attach to breakage-dataset pages

Stage 2 measurement. For every site that has an ATS-related breakage fix
(exception, redirect or scriptlet) in uAssets, AdGuard or EasyList, it records
when ATS scripts are requested, who loads them, what they attach to (DOM, listeners,
globals, network sinks) and which page code depends on them. It then compares an
instrumented browser (CDP) with an MV3 extension and with a blocked run.

```
parsed rules ─► select_sites ─► crawl (cdp | ext | block) ─► analyze ─► report
 (stage 1       EasyList/       same page hooks in every     per-site     summary.md
  parser)       EasyPrivacy     mode (extension/hooks.js)    facts, CSV
                + ATS globals                                     │
                                                    loo (leave-one-out causal test)
```

| file | role |
|---|---|
| `select_sites.mjs` | keeps site-specific fix rules whose resource would be blocked by EasyList/EasyPrivacy (exceptions with the lists' own exceptions removed), or whose scriptlet stubs an ATS global |
| `extension/hooks.js` | page-world hooks: DOM insertion and `src` setters (element → inserting script), network sinks, cookie/storage/FP counters, `addEventListener`, accessors on ATS globals (defined / read / called by whom), errors, paint milestones, visible-element snapshot with owners |
| `extension/` | MV3 extension: the same hooks as a MAIN-world `document_start` content script, plus `webRequest` / `webNavigation` observation in the service worker |
| `crawl.mjs` | `cdp`: hooks + CDP network initiator stacks (async parents), `scriptParsed`, exceptions, frame-creation stacks, optional precise coverage. `ext`: extension only. `block`: cdp + EasyList/EasyPrivacy blocking with their exceptions removed |
| `analyze.mjs` | per-site facts, `ats_scripts.csv` (one row per ATS script/frame load), `dependency_edges.csv` |
| `loo.mjs` | for sites that lose non-ATS content when blocked, unblock one ATS host at a time to find the causal culprit |
| `report.py` | `summary.md` / `summary.json` |

```bash
cd ats_trace && npm ci && node build_extension.mjs
node select_sites.mjs --lists $LISTS --out sites.jsonl parsed/*.jsonl
node crawl.mjs --mode cdp   --sites sample.jsonl --out runs --coverage --screenshot
node crawl.mjs --mode ext   --sites sample.jsonl --out runs
node crawl.mjs --mode block --sites sample.jsonl --out runs --screenshot
node analyze.mjs --runs runs --out an && node loo.mjs --facts an/site_facts.jsonl --runs runs --out runs/loo
python3 report.py --an an --loo runs/loo
```

Patch-strategy comparison and patch reuse:

```
# sites.txt: one site per line; groups.json: {"broken": [...], "control": [...]}
node strategies.mjs --sites sites.txt --out runs/strategies --workers 2      # 11 visits per site
python3 strat_report.py --runs runs/strategies --groups groups.json --out strategies.md
python3 reuse.py --an an --out an/reuse.json                                   # cache keys, time budget
```

`strategies.mjs` visits each site under vanilla (twice), block (abort), block + interface stubs
(`extension/stubs.js`), noop (empty 200 instead of abort), sink guard (scripts allowed, beacons
blocked) and hold (ATS scripts delayed 1 s / 3 s). Content lost is measured against elements seen
in both vanilla visits, excluding ATS-owned and ad/CMP containers.

`$LISTS` holds `easylist_easylist.txt` and `easylist_easyprivacy.txt` (https://easylist.to).

## Limits

- Only the landing page `https://<site>/` is visited. Many breakages are on a specific page or
  after an interaction (login, play, checkout); stage 1's issue text has the reproduction URL.
- The crawler uses the stock headless Chromium. Sites with bot protection answer 403/429 or a
  challenge page; these are counted as `http_403_429` and left out of the attachment statistics.
- The hooks see only JS-initiated work. Parser-inserted resources are attributed through CDP
  initiators (cdp mode) and are invisible to the hooks in ext mode.
- Hook frames are dropped from stacks, but a stack loses its caller across async boundaries;
  CDP initiator stacks keep up to 16 async parents and hooks do not.
- Function declarations at the top level replace the accessor on a watched global, so later reads
  of that global are not seen.
- Missing-element comparison between two visits is noisy (rotating content, ads). `loo.mjs`
  re-measures its blocked baseline for that reason.
