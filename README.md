# ATR breakage corpus: stage 1 (issue-linked exception-rule seeds)

Stage 1 collects seed cases for the ATR breakage corpus. A seed is a site-specific
filter-list rule (exception, redirect or scriptlet) whose adding commit links to
a GitHub issue about a broken site. There is no crawling in this stage. Stage 2
reproduces the top candidates live under three conditions (vanilla / filter /
filter+exception) with the C1 harness.

```
clone ─► parse ─► history ─► refs ─► fetch-issues ─► extract ─► seed ─► report
 git     ghostery  blame +    regex    GitHub REST     vLLM       score   md/json/csv
 full    (Node)    first_add  on text  ETag + MinIO    (hypothesis)
```

## Sources (priority order, `config/sources.yaml`)

| list_source | repo | files parsed | bare `#N` resolves to |
|---|---|---|---|
| uassets | uBlockOrigin/uAssets | `filters/*.txt` | uBlockOrigin/uAssets |
| adguardfilters | AdguardTeam/AdguardFilters | `**/sections/**/*.txt` | AdguardTeam/AdguardFilters |
| easylist | easylist/easylist | `easylist/*.txt`, `easyprivacy/*.txt` | easylist/easylist (+ `/commits/{sha}/pulls`) |

Third-party mirrors (for example uAssets `thirdparties/`) are not parsed, so no rule is counted twice.

## What counts as a candidate (`parser/parse_rules.mjs`)

Every rule is parsed with `@ghostery/adblocker` (pinned in `parser/package-lock.json`).

| decision | rule |
|---|---|
| `exception` | `@@` network rule with at least one positive `domain=`/`from=` entry that can match scripts (type `script` among its types, or no type option) |
| `redirect` (flag) | `redirect=` / `redirect-rule=`; generic ones stored with `is_site_specific=false` |
| `scriptlet` (flag) | `##+js(...)`; AdGuard `#%#//scriptlet(...)` goes through a small, labelled adapter (`parser='adg-scriptlet-adapter'`) because ghostery does not support it |
| excluded | generic `@@` (no domain), `$badfilter`, `#@#` / `#@%#` cosmetic exceptions, `$generichide`/`elemhide`/`specifichide`, `$csp`/`removeparam`/`replace` exceptions, `@@` whose types exclude script (for example `$image`, `$document`) |
| `unparsed_rule` | lines ghostery rejects (uBO valueless `redirect-rule` exceptions, `to=`, `method=`, `urlskip=`, ...). These are counted in the report and not guessed at. |

Every decision is counted per file in `parse_stats`.

## Deterministic vs. LLM data

- Tables without the `llm_` prefix are deterministic: parser output, git history, text-link extraction, and GitHub payloads.
- `llm_issue_extraction` and the `seed_case.llm_*` columns are LLM hypotheses. Each field stores the model's verbatim quote, its character span in the exact input text, and `*_span_verified`, which is set only when the quote is found in the input text.
- The priority score records its inputs in `priority_components`. `repro_source` says whether the repro signal came from a deterministic heading match (`deterministic_heading`) or from the LLM (`llm_verified_span` / `llm_unverified`).

## Commit identification

- `blame`: `git blame --line-porcelain -w -M` at HEAD, one run per file.
- `first_add`: one streaming `git log -p --reverse -U0` pass that finds the oldest commit adding a line equal to the rule. It gives the same answer as the first `git log -S<rule>` hit (checked by `tests/test_history.py`), but reads history once instead of once per rule. That matters for AdguardFilters.

Both are stored in `rule_commit`, and links through either become rows in `rule_issue`. Links are 1-hop (the commit or its PR references the issue) or 2-hop (the commit references a PR whose body references the issue).

## Priority (`config/sources.yaml` → `priority_weights`)

`priority = Σ w·component × link_factor`, with every component in [0, 1]:

- recency: `0.5^(age/3y)`
- repro: heading 1.0 / verified LLM span 0.8 / unverified LLM 0.3
- script target: script-typed exception 1.0, untyped 0.7, script redirect 0.9, scriptlet 0.3
- closed: closed-completed or merged PR 1.0, not_planned 0.3, open 0.2
- link_factor: 0.9 for 2-hop links and for PR targets

## Running on the websec hub

Compute and storage run on the websec hub only. The CLI refuses to start on hosts whose name contains
`ATR_FORBIDDEN_HOST_SUBSTR` (default `gitlab`). It can also require `ATR_REQUIRED_HOST_PREFIX`.

```bash
make setup                 # venv from requirements.lock (hash-checked) + npm ci in parser/
cp .env.example .env       # Postgres DSN, MinIO, GitHub token, vLLM endpoint; nothing is hard-coded
scripts/run_stage1.sh      # init-db, clone, parse, history, refs, fetch-issues, extract, seed, report
# or step by step:  python -m atr_corpus <step> [--source uassets] [--limit N]
```

- Clones are full, and `parse`/`history` refuse shallow repos. Budget roughly 2 GB (uAssets), 7 GB (easylist) and 10+ GB (AdguardFilters) under `ATR_DATA_DIR/repos`.
- `fetch-issues` is resumable. It fetches hop-1 targets first (newest commits first), then hop-2 targets. It waits out `X-RateLimit-Reset`, honours `Retry-After`, and backs off exponentially on 5xx. Every 200 response is stored raw in MinIO under `github/<path>/<sha256>.json`, and later requests use `If-None-Match`, so a 304 does not count against the limit. `--limit N` caps a run.
- `extract` sends `TITLE: …\n\nBODY:\n…` (truncated to `ATR_LLM_MAX_CHARS`) to the OpenAI-compatible endpoint `ATR_VLLM_BASE_URL`, with a JSON-schema response format. The request, response and input text are stored in MinIO under `llm/`.

## Outputs

- `schema.sql`: Postgres schema (idempotent)
- `reports/stage1_summary.md` / `.json`: rules per source and kind, parser exclusions, issue-link rate, year distribution, top script domains
- `reports/top50_candidates.csv`: best seed per site, then per issue, ranked by priority. It has empty `reviewer_verdict` / `reviewer_notes` columns for manual review.

## Tests

```bash
make test                                          # unit tests + synthetic git repo
ATR_TEST_PG_DSN=postgresql://... make test         # plus end-to-end against Postgres (fake GitHub)
```
