-- ATR breakage corpus, stage 1: seeds from filter-list exception rules linked to breakage issues.
--
-- Provenance convention (enforced by table/column naming):
--   * Every table WITHOUT the `llm_` prefix holds deterministic data only:
--     parser output, git history, regex-free link extraction, GitHub API payloads.
--   * LLM output lives only in `llm_issue_extraction` and in `seed_case` columns
--     prefixed `llm_`. LLM values are hypotheses: each carries the verbatim
--     evidence quote, its character offsets in the source text, and a
--     deterministic `*_span_verified` flag (quote found in the source text).
--
-- Apply with: psql "$ATR_PG_DSN" -f schema.sql   (idempotent)

SET client_min_messages = warning;

BEGIN;

DO $$ BEGIN
  CREATE TYPE rule_kind AS ENUM ('exception', 'redirect', 'scriptlet');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
  CREATE TYPE commit_method AS ENUM ('blame', 'first_add');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
  CREATE TYPE ref_origin AS ENUM ('commit_message', 'commit_pulls_api', 'pr_body');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
  CREATE TYPE ref_kind AS ENUM (
    'github_issue_url', 'github_pull_url', 'owner_repo_hash', 'hash_number', 'external_url');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

-- ---------------------------------------------------------------- sources
CREATE TABLE IF NOT EXISTS source_repo (
  list_source     text PRIMARY KEY,            -- 'uassets' | 'adguardfilters' | 'easylist'
  repo_full_name  text NOT NULL,               -- e.g. 'uBlockOrigin/uAssets'
  clone_path      text NOT NULL,
  head_sha        text,
  is_shallow      boolean,
  commit_count    integer,
  verified_at     timestamptz
);

-- ---------------------------------------------------------------- rules (deterministic)
CREATE TABLE IF NOT EXISTS filter_rule (
  rule_id           bigserial PRIMARY KEY,
  list_source       text NOT NULL REFERENCES source_repo(list_source),
  file_path         text NOT NULL,
  line_no           integer NOT NULL,            -- at head_sha
  head_sha          text NOT NULL,
  rule_text         text NOT NULL,
  rule_md5          text GENERATED ALWAYS AS (md5(rule_text)) STORED,
  rule_kind         rule_kind NOT NULL,
  filter_class      text NOT NULL CHECK (filter_class IN ('network', 'cosmetic')),
  parser            text NOT NULL,               -- 'ghostery' | 'adg-scriptlet-adapter'
  parser_version    text NOT NULL,
  is_exception      boolean NOT NULL,
  is_site_specific  boolean NOT NULL,
  include_domains   text[] NOT NULL DEFAULT '{}',
  exclude_domains   text[] NOT NULL DEFAULT '{}',
  preprocessor      text,                        -- enclosing `!#if` condition(s)
  -- network rules
  pattern_hostname  text,
  pattern_filter    text,
  is_regex          boolean,
  is_important      boolean,
  first_party_only  boolean,
  third_party_only  boolean,
  type_unspecified  boolean,                     -- no content-type option
  script_targeted   boolean,                     -- restricted type list that includes script
  matches_script    boolean,
  redirect_resource text,
  redirect_is_rule  boolean,                     -- uBO redirect-rule=
  -- scriptlet rules
  scriptlet_name    text,
  scriptlet_args    jsonb,
  parsed_at         timestamptz NOT NULL DEFAULT now(),
  UNIQUE (list_source, file_path, rule_md5)   -- some rules exceed the btree row limit
);
CREATE INDEX IF NOT EXISTS filter_rule_kind_idx ON filter_rule (list_source, rule_kind);
CREATE INDEX IF NOT EXISTS filter_rule_host_idx ON filter_rule (pattern_hostname);

-- Per-file counts of every parser decision (candidates and exclusion reasons).
CREATE TABLE IF NOT EXISTS parse_stats (
  list_source  text NOT NULL REFERENCES source_repo(list_source),
  file_path    text NOT NULL,
  head_sha     text NOT NULL,
  counts       jsonb NOT NULL,
  parsed_at    timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (list_source, file_path)
);

-- Rule lines ghostery could not parse (unsupported options such as uBO's valueless
-- `redirect-rule` exception, `to=`, `method=`, `urlskip=`). Not classified, never
-- seeded; kept so their volume is visible in the report and can be handled later.
CREATE TABLE IF NOT EXISTS unparsed_rule (
  list_source  text NOT NULL REFERENCES source_repo(list_source),
  file_path    text NOT NULL,
  line_no      integer NOT NULL,
  head_sha     text NOT NULL,
  filter_class text NOT NULL,
  rule_text    text NOT NULL,
  PRIMARY KEY (list_source, file_path, line_no)
);

-- ---------------------------------------------------------------- git history (deterministic)
CREATE TABLE IF NOT EXISTS git_commit (
  list_source     text NOT NULL REFERENCES source_repo(list_source),
  sha             text NOT NULL,
  author_name     text,
  author_time     timestamptz,
  committer_time  timestamptz,
  subject         text,
  message         text NOT NULL,
  PRIMARY KEY (list_source, sha)
);

-- blame  = commit that introduced the current text of the line (git blame -w -M)
-- first_add = oldest commit whose diff adds a line equal to the rule text,
--             found in one streaming `git log -p --reverse` pass (same answer as
--             the first `git log -S<rule>` hit that adds it, but O(history) once)
CREATE TABLE IF NOT EXISTS rule_commit (
  rule_id      bigint NOT NULL REFERENCES filter_rule(rule_id) ON DELETE CASCADE,
  method       commit_method NOT NULL,
  list_source  text NOT NULL,
  sha          text NOT NULL,
  PRIMARY KEY (rule_id, method),
  FOREIGN KEY (list_source, sha) REFERENCES git_commit(list_source, sha)
);
CREATE INDEX IF NOT EXISTS rule_commit_sha_idx ON rule_commit (list_source, sha);

-- ---------------------------------------------------------------- GitHub (deterministic)
-- Conditional-request cache. Raw bodies live in MinIO (raw_key); 304s reuse them.
CREATE TABLE IF NOT EXISTS gh_http_cache (
  url            text PRIMARY KEY,
  etag           text,
  last_modified  text,
  status         integer NOT NULL,
  raw_key        text,                            -- MinIO object key of the raw JSON
  body_sha256    text,
  fetched_at     timestamptz NOT NULL DEFAULT now()
);

-- Issues and pull requests (GitHub's issues endpoint returns both).
CREATE TABLE IF NOT EXISTS issue (
  issue_id          bigserial PRIMARY KEY,
  owner             text NOT NULL,
  repo              text NOT NULL,
  number            integer NOT NULL,
  fetch_status      integer NOT NULL,             -- HTTP status (404/410 kept as tombstones)
  is_pull_request   boolean,
  html_url          text,
  title             text,
  body              text,
  state             text,
  state_reason      text,
  labels            text[] NOT NULL DEFAULT '{}',
  author            text,
  created_at        timestamptz,
  closed_at         timestamptz,
  updated_at        timestamptz,
  comments_count    integer,
  pr_merged_at      timestamptz,
  raw_key           text,                         -- MinIO key of the raw issue JSON
  fetched_at        timestamptz NOT NULL DEFAULT now(),
  -- deterministic text features (no LLM)
  det_has_image       boolean,                    -- markdown/HTML image or GitHub attachment link
  det_has_repro_hdr   boolean,                    -- "steps to reproduce"-style heading/label
  UNIQUE (owner, repo, number)
);

-- Links found in text. Exactly one of (from_sha, from_issue_id) is set.
CREATE TABLE IF NOT EXISTS issue_ref (
  ref_id         bigserial PRIMARY KEY,
  origin         ref_origin NOT NULL,
  list_source    text,
  from_sha       text,
  from_issue_id  bigint REFERENCES issue(issue_id) ON DELETE CASCADE,
  ref_kind       ref_kind NOT NULL,
  ref_text       text NOT NULL,                   -- matched text, verbatim
  span_start     integer,                         -- offsets in the source text
  span_end       integer,
  owner          text,                            -- resolved target (NULL for external_url)
  repo           text,
  number         integer,
  url            text NOT NULL,
  issue_id       bigint REFERENCES issue(issue_id), -- set once fetched
  CHECK ((from_sha IS NULL) <> (from_issue_id IS NULL)),
  FOREIGN KEY (list_source, from_sha) REFERENCES git_commit(list_source, sha)
);
CREATE UNIQUE INDEX IF NOT EXISTS issue_ref_commit_uq
  ON issue_ref (list_source, from_sha, origin, url) WHERE from_sha IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS issue_ref_issue_uq
  ON issue_ref (from_issue_id, url) WHERE from_issue_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS issue_ref_target_idx ON issue_ref (owner, repo, number);

-- Commits whose PR lookup (/commits/{sha}/pulls) has been done, hit or miss.
CREATE TABLE IF NOT EXISTS commit_pr_lookup (
  list_source  text NOT NULL,
  sha          text NOT NULL,
  pr_count     integer NOT NULL,
  looked_up_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (list_source, sha)
);

-- Materialised rule -> issue links (deterministic join of the tables above).
-- hops = 1: commit message / commit's PR points at the issue directly
-- hops = 2: commit points at a PR whose body references the issue
CREATE TABLE IF NOT EXISTS rule_issue (
  rule_id        bigint NOT NULL REFERENCES filter_rule(rule_id) ON DELETE CASCADE,
  issue_id       bigint NOT NULL REFERENCES issue(issue_id),
  commit_method  commit_method NOT NULL,
  sha            text NOT NULL,
  hops           smallint NOT NULL,
  via_pr_id      bigint REFERENCES issue(issue_id),
  target_is_pr   boolean NOT NULL,
  PRIMARY KEY (rule_id, issue_id, commit_method)
);

-- ---------------------------------------------------------------- LLM (hypotheses)
CREATE TABLE IF NOT EXISTS llm_issue_extraction (
  extraction_id     bigserial PRIMARY KEY,
  issue_id          bigint NOT NULL REFERENCES issue(issue_id) ON DELETE CASCADE,
  model             text NOT NULL,
  prompt_version    text NOT NULL,
  input_sha256      text NOT NULL,                -- hash of the exact text sent
  status            text NOT NULL,                -- 'ok' | 'invalid_json' | 'error'
  broken_function            text,
  broken_function_quote      text,
  broken_function_span       int4range,
  broken_function_span_verified boolean,
  repro_steps                text,
  repro_steps_quote          text,
  repro_steps_span           int4range,
  repro_steps_span_verified  boolean,
  browser                    text,
  browser_quote              text,
  browser_span               int4range,
  browser_span_verified      boolean,
  extensions                 text,
  extensions_quote           text,
  extensions_span            int4range,
  extensions_span_verified   boolean,
  has_screenshot             boolean,
  has_screenshot_quote       text,
  has_screenshot_span        int4range,
  has_screenshot_span_verified boolean,
  raw_response      jsonb,
  raw_key           text,                         -- MinIO key of request+response
  created_at        timestamptz NOT NULL DEFAULT now(),
  UNIQUE (issue_id, model, prompt_version, input_sha256)
);

-- ---------------------------------------------------------------- seeds
CREATE TABLE IF NOT EXISTS seed_case (
  seed_id            bigserial PRIMARY KEY,
  rule_id            bigint NOT NULL REFERENCES filter_rule(rule_id) ON DELETE CASCADE,
  issue_id           bigint NOT NULL REFERENCES issue(issue_id),
  -- deterministic
  site               text NOT NULL,
  site_match         text NOT NULL,               -- how `site` was picked among include_domains
  script_pattern     text,                        -- ||host/path from the parsed rule (network rules)
  script_domain      text,                        -- registrable domain of the pattern host
  script_is_third_party boolean,
  rule_text          text NOT NULL,
  rule_kind          rule_kind NOT NULL,
  list_source        text NOT NULL,
  issue_url          text NOT NULL,
  issue_state        text,
  added_at           timestamptz,                 -- commit time of the linking commit
  link_sha           text NOT NULL,
  link_hops          smallint NOT NULL,
  -- LLM hypotheses (see llm_issue_extraction for quotes/spans)
  llm_extraction_id  bigint REFERENCES llm_issue_extraction(extraction_id),
  llm_broken_function text,
  llm_repro_steps    text,
  llm_spans_verified boolean,
  -- score (inputs recorded; LLM-derived input marked in priority_components)
  priority           double precision NOT NULL,
  priority_components jsonb NOT NULL,
  built_at           timestamptz NOT NULL DEFAULT now(),
  UNIQUE (rule_id, issue_id)
);
CREATE INDEX IF NOT EXISTS seed_case_priority_idx ON seed_case (priority DESC);

COMMENT ON TABLE llm_issue_extraction IS
  'LLM output. Hypotheses only; verify against *_quote / *_span before use.';
COMMENT ON COLUMN seed_case.llm_broken_function IS 'LLM hypothesis (llm_issue_extraction)';
COMMENT ON COLUMN seed_case.llm_repro_steps IS 'LLM hypothesis (llm_issue_extraction)';

COMMIT;
