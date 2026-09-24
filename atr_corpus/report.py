"""Summary report (Markdown + JSON) and the top-N candidate CSV for human review."""

from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path

import psycopg

CSV_COLUMNS = [
    "rank", "seed_id", "priority", "site", "site_match", "script_pattern", "script_domain",
    "script_is_third_party", "rule_kind", "rule_text", "list_source", "issue_url", "issue_title",
    "issue_state", "issue_labels", "added_at", "link_sha", "link_hops", "det_has_repro_hdr",
    "det_has_image", "llm_broken_function", "llm_repro_steps", "llm_spans_verified",
    "priority_components", "reviewer_verdict", "reviewer_notes",
]


def _q(conn: psycopg.Connection, sql: str, params=()) -> list[dict]:
    return conn.execute(sql, params).fetchall()


def collect(conn: psycopg.Connection) -> dict:
    out: dict = {"generated_at": datetime.now(timezone.utc).isoformat()}
    out["sources"] = _q(conn, "SELECT list_source, repo_full_name, head_sha, commit_count FROM source_repo ORDER BY 1")

    out["parse_counts"] = _q(conn, """
        SELECT list_source, key AS decision, sum(value::bigint) AS n
        FROM parse_stats, jsonb_each_text(counts) GROUP BY 1, 2 ORDER BY 1, 3 DESC""")

    # `position(...)` is a coarse text hint for the reader, not a classification
    out["unparsed"] = _q(conn, """
        SELECT list_source, filter_class, count(*) AS lines,
               count(*) FILTER (WHERE rule_text LIKE '@@%%') AS exception_lines,
               count(*) FILTER (WHERE rule_text LIKE '@@%%' AND (position('domain=' IN rule_text) > 0
                                                            OR position('from=' IN rule_text) > 0)) AS exception_lines_with_domain_text
        FROM unparsed_rule GROUP BY 1, 2 ORDER BY 1, 2""")

    out["rules_by_kind"] = _q(conn, """
        SELECT list_source, rule_kind, is_site_specific, count(*) AS rules,
               count(*) FILTER (WHERE script_targeted) AS script_targeted,
               count(*) FILTER (WHERE type_unspecified) AS type_unspecified
        FROM filter_rule GROUP BY 1, 2, 3 ORDER BY 1, 2, 3 DESC""")

    out["linkage"] = _q(conn, """
        WITH r AS (
          SELECT f.list_source, f.rule_kind, f.rule_id,
                 EXISTS (SELECT 1 FROM rule_commit rc WHERE rc.rule_id = f.rule_id) AS has_commit,
                 EXISTS (SELECT 1 FROM rule_commit rc JOIN issue_ref x
                           ON x.list_source = rc.list_source AND x.from_sha = rc.sha
                         WHERE rc.rule_id = f.rule_id AND x.ref_kind <> 'external_url') AS has_gh_ref,
                 EXISTS (SELECT 1 FROM rule_commit rc JOIN issue_ref x
                           ON x.list_source = rc.list_source AND x.from_sha = rc.sha
                         WHERE rc.rule_id = f.rule_id) AS has_any_ref,
                 EXISTS (SELECT 1 FROM rule_issue ri WHERE ri.rule_id = f.rule_id) AS linked,
                 EXISTS (SELECT 1 FROM rule_issue ri WHERE ri.rule_id = f.rule_id AND NOT ri.target_is_pr) AS linked_issue
          FROM filter_rule f WHERE f.is_site_specific)
        SELECT list_source, rule_kind, count(*) AS rules,
               count(*) FILTER (WHERE has_commit) AS with_commit,
               count(*) FILTER (WHERE has_any_ref) AS with_any_ref,
               count(*) FILTER (WHERE has_gh_ref) AS with_github_ref,
               count(*) FILTER (WHERE linked) AS linked,
               count(*) FILTER (WHERE linked_issue) AS linked_to_issue,
               round(100.0 * count(*) FILTER (WHERE linked) / nullif(count(*), 0), 1) AS link_rate_pct
        FROM r GROUP BY ROLLUP (list_source, rule_kind) ORDER BY 1 NULLS LAST, 2 NULLS LAST""")

    out["ref_kinds"] = _q(conn, """
        SELECT coalesce(list_source, '(pr_body)') AS list_source, origin, ref_kind, count(*) AS n
        FROM issue_ref GROUP BY 1, 2, 3 ORDER BY 1, 2, 4 DESC""")

    out["external_ref_hosts"] = _q(conn, """
        SELECT substring(url from '^https?://([^/]+)') AS host, count(*) AS n
        FROM issue_ref WHERE ref_kind = 'external_url' GROUP BY 1 ORDER BY 2 DESC LIMIT 15""")

    out["issue_fetch"] = _q(conn, """
        SELECT fetch_status, coalesce(is_pull_request, false) AS is_pr, count(*) AS n,
               count(*) FILTER (WHERE state = 'closed') AS closed,
               count(*) FILTER (WHERE det_has_repro_hdr) AS repro_hdr,
               count(*) FILTER (WHERE det_has_image) AS has_image
        FROM issue GROUP BY 1, 2 ORDER BY 1, 2""")

    out["year_distribution"] = _q(conn, """
        SELECT list_source, extract(year FROM added_at)::int AS year, count(*) AS seeds,
               count(DISTINCT rule_id) AS rules, count(DISTINCT issue_id) AS issues
        FROM seed_case GROUP BY 1, 2 ORDER BY 1, 2""")

    out["rule_year_distribution"] = _q(conn, """
        SELECT f.list_source, extract(year FROM c.committer_time)::int AS year, count(*) AS rules
        FROM filter_rule f
        JOIN rule_commit rc ON rc.rule_id = f.rule_id AND rc.method = 'first_add'
        JOIN git_commit c ON c.list_source = rc.list_source AND c.sha = rc.sha
        WHERE f.is_site_specific GROUP BY 1, 2 ORDER BY 1, 2""")

    out["top_script_domains"] = _q(conn, """
        SELECT script_domain, count(*) AS seeds, count(DISTINCT site) AS sites,
               count(DISTINCT list_source) AS sources,
               count(*) FILTER (WHERE script_is_third_party) AS third_party
        FROM seed_case WHERE script_domain IS NOT NULL
        GROUP BY 1 ORDER BY 2 DESC LIMIT 30""")

    out["top_rule_script_domains"] = _q(conn, """
        SELECT pattern_hostname AS host, count(*) AS rules
        FROM filter_rule WHERE is_site_specific AND rule_kind IN ('exception', 'redirect')
          AND pattern_hostname IS NOT NULL
        GROUP BY 1 ORDER BY 2 DESC LIMIT 30""")

    out["seeds"] = _q(conn, """
        SELECT list_source, rule_kind, count(*) AS seeds, count(DISTINCT site) AS sites,
               round(avg(priority)::numeric, 3) AS mean_priority,
               count(*) FILTER (WHERE llm_extraction_id IS NOT NULL) AS with_llm,
               count(*) FILTER (WHERE llm_spans_verified) AS llm_spans_verified
        FROM seed_case GROUP BY ROLLUP (list_source, rule_kind) ORDER BY 1 NULLS LAST, 2 NULLS LAST""")
    return out


def _md_table(rows: list[dict]) -> str:
    if not rows:
        return "_(no rows)_\n"
    cols = list(rows[0].keys())
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in rows:
        lines.append("| " + " | ".join("" if r[c] is None else str(r[c]).replace("|", "\\|") for c in cols) + " |")
    return "\n".join(lines) + "\n"


SECTIONS = [
    ("Sources", "sources", "Full clones; HEAD at parse time."),
    ("Parser decisions", "parse_counts", "Every rule line, by ghostery classification outcome."),
    ("Rules the parser could not handle", "unparsed",
     "Stored in `unparsed_rule`, not seeded. Mostly options ghostery lacks (uBO valueless `redirect-rule` "
     "exceptions, `to=`, `method=`, `urlskip=`); the domain column is a text hint only."),
    ("Candidate rules by kind", "rules_by_kind", "Stored in `filter_rule`. Generic redirect/scriptlet rules are kept but never seeded."),
    ("Issue linkage (site-specific rules)", "linkage",
     "`linked` = at least one fetched GitHub issue/PR via blame or first-add commit (1 or 2 hops)."),
    ("Reference kinds", "ref_kinds", None),
    ("Non-GitHub references (not fetched)", "external_ref_hosts", None),
    ("Fetched issues", "issue_fetch", None),
    ("Seed year distribution (linking commit)", "year_distribution", None),
    ("Rule year distribution (first addition, all site-specific rules)", "rule_year_distribution", None),
    ("Top script domains in seeds", "top_script_domains", None),
    ("Top pattern hosts among site-specific exception/redirect rules", "top_rule_script_domains", None),
    ("Seeds", "seeds", "LLM columns are hypotheses; `llm_spans_verified` = quotes found verbatim in the issue."),
]


def render_markdown(data: dict) -> str:
    parts = [
        "# ATR breakage corpus: stage 1 summary\n",
        f"Generated {data['generated_at']}. Everything here is deterministic except the `llm_*` counts.\n",
    ]
    for title, key, note in SECTIONS:
        parts.append(f"\n## {title}\n")
        if note:
            parts.append(f"{note}\n\n")
        parts.append(_md_table(data[key]))
    return "".join(parts)


def top_candidates(conn: psycopg.Connection, n: int = 50) -> list[dict]:
    """Best seed per site (then per issue), highest priority first."""
    return _q(conn, """
        WITH best_per_site AS (
          SELECT DISTINCT ON (s.site) s.*, i.title AS issue_title, i.labels AS issue_labels,
                 i.det_has_repro_hdr, i.det_has_image
          FROM seed_case s JOIN issue i ON i.issue_id = s.issue_id
          ORDER BY s.site, s.priority DESC, s.added_at DESC
        ), best_per_issue AS (
          SELECT DISTINCT ON (issue_id) * FROM best_per_site ORDER BY issue_id, priority DESC
        )
        SELECT row_number() OVER (ORDER BY priority DESC, added_at DESC) AS rank, *
        FROM best_per_issue ORDER BY priority DESC, added_at DESC LIMIT %s""", (n,))


def write(conn: psycopg.Connection, out_dir: Path, top_n: int = 50) -> dict[str, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    data = collect(conn)
    md = out_dir / "stage1_summary.md"
    js = out_dir / "stage1_summary.json"
    csv_path = out_dir / f"top{top_n}_candidates.csv"
    md.write_text(render_markdown(data))
    js.write_text(json.dumps(data, indent=2, default=str))
    with csv_path.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=CSV_COLUMNS, extrasaction="ignore")
        w.writeheader()
        for row in top_candidates(conn, top_n):
            row = dict(row)
            row["priority_components"] = json.dumps(row["priority_components"], sort_keys=True)
            row["issue_labels"] = ";".join(row["issue_labels"] or [])
            w.writerow(row)
    return {"markdown": md, "json": js, "csv": csv_path}
