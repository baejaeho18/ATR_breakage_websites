"""Step 4: fetch linked issues / PRs from GitHub and materialise rule -> issue links."""

from __future__ import annotations

import logging
import re

import psycopg

from . import refs
from .config import Settings
from .github import GitHubClient

log = logging.getLogger(__name__)

# Deterministic text features (no LLM).
_IMAGE = re.compile(
    r"!\[[^\]]*\]\(|<img\s|user-images\.githubusercontent\.com|github\.com/user-attachments/"
    r"|\.(?:png|jpe?g|gif|webp)\b",
    re.I,
)
_REPRO_HDR = re.compile(
    r"steps?\s+to\s+reproduce|how\s+to\s+reproduce|reproduction\s+steps|repro(?:duction)?\s*steps?\s*:",
    re.I,
)


def text_features(body: str | None) -> tuple[bool, bool]:
    body = body or ""
    return bool(_IMAGE.search(body)), bool(_REPRO_HDR.search(body))


def upsert_issue(conn: psycopg.Connection, owner: str, repo: str, number: int,
                 status: int, data: dict | None, raw_key: str | None) -> dict:
    owner, repo = owner.lower(), repo.lower()
    if data is None:
        return conn.execute(
            """
            INSERT INTO issue (owner, repo, number, fetch_status) VALUES (%s, %s, %s, %s)
            ON CONFLICT (owner, repo, number) DO UPDATE SET fetch_status = EXCLUDED.fetch_status, fetched_at = now()
            RETURNING *
            """,
            (owner, repo, number, status),
        ).fetchone()
    has_img, has_repro = text_features(data.get("body"))
    pr = data.get("pull_request") or {}
    return conn.execute(
        """
        INSERT INTO issue (owner, repo, number, fetch_status, is_pull_request, html_url, title, body, state,
                           state_reason, labels, author, created_at, closed_at, updated_at, comments_count,
                           pr_merged_at, raw_key, det_has_image, det_has_repro_hdr)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (owner, repo, number) DO UPDATE SET
          fetch_status = EXCLUDED.fetch_status, is_pull_request = EXCLUDED.is_pull_request,
          html_url = EXCLUDED.html_url, title = EXCLUDED.title, body = EXCLUDED.body, state = EXCLUDED.state,
          state_reason = EXCLUDED.state_reason, labels = EXCLUDED.labels, author = EXCLUDED.author,
          created_at = EXCLUDED.created_at, closed_at = EXCLUDED.closed_at, updated_at = EXCLUDED.updated_at,
          comments_count = EXCLUDED.comments_count, pr_merged_at = EXCLUDED.pr_merged_at,
          raw_key = EXCLUDED.raw_key, det_has_image = EXCLUDED.det_has_image,
          det_has_repro_hdr = EXCLUDED.det_has_repro_hdr, fetched_at = now()
        RETURNING *
        """,
        (
            owner, repo, number, status, bool(data.get("pull_request")), data.get("html_url"),
            data.get("title"), data.get("body"), data.get("state"), data.get("state_reason"),
            [lbl["name"] for lbl in data.get("labels", []) if isinstance(lbl, dict)],
            (data.get("user") or {}).get("login"), data.get("created_at"), data.get("closed_at"),
            data.get("updated_at"), data.get("comments"), pr.get("merged_at"), raw_key, has_img, has_repro,
        ),
    ).fetchone()


def resolve_commit_prs(conn: psycopg.Connection, gh: GitHubClient, settings: Settings, limit: int | None) -> int:
    """For sources with resolve_commit_prs, ask GitHub which PR each rule commit came from."""
    n = 0
    for src in settings.sources:
        if not src.resolve_commit_prs:
            continue
        todo = conn.execute(
            """
            SELECT DISTINCT c.sha, c.committer_time FROM rule_commit rc
            JOIN git_commit c ON c.list_source = rc.list_source AND c.sha = rc.sha
            WHERE rc.list_source = %s
              AND NOT EXISTS (SELECT 1 FROM commit_pr_lookup l WHERE l.list_source = c.list_source AND l.sha = c.sha)
              AND NOT EXISTS (SELECT 1 FROM issue_ref r WHERE r.list_source = c.list_source AND r.from_sha = c.sha
                              AND r.ref_kind <> 'external_url')
            ORDER BY c.committer_time DESC
            """ + (" LIMIT %s" if limit else ""),
            (src.list_source, limit) if limit else (src.list_source,),
        ).fetchall()
        for row in todo:
            status, pulls, _ = gh.get_json(f"/repos/{src.owner}/{src.repo}/commits/{row['sha']}/pulls")
            pulls = pulls or []
            with conn.transaction():
                for p in pulls:
                    base = p["base"]["repo"]["full_name"].split("/")
                    conn.execute(
                        """
                        INSERT INTO issue_ref (origin, list_source, from_sha, ref_kind, ref_text, owner, repo, number, url)
                        VALUES ('commit_pulls_api', %s, %s, 'github_pull_url', %s, %s, %s, %s, %s) ON CONFLICT DO NOTHING
                        """,
                        (src.list_source, row["sha"], p["html_url"], base[0], base[1], p["number"],
                         f"https://github.com/{base[0]}/{base[1]}/issues/{p['number']}"),
                    )
                conn.execute(
                    "INSERT INTO commit_pr_lookup (list_source, sha, pr_count) VALUES (%s, %s, %s) ON CONFLICT DO NOTHING",
                    (src.list_source, row["sha"], len(pulls)),
                )
            n += 1
    return n


def _pending_targets(conn: psycopg.Connection, limit: int | None) -> list[dict]:
    """Referenced GitHub issues/PRs not fetched yet. Hop-1 targets (from rule commits) first,
    most recent commit first, then hop-2 targets (from PR bodies)."""
    sql = """
    WITH wanted AS (
      SELECT lower(r.owner) AS owner, lower(r.repo) AS repo, r.number, max(c.committer_time) AS t, 1 AS hop
      FROM issue_ref r
      JOIN git_commit c ON c.list_source = r.list_source AND c.sha = r.from_sha
      WHERE r.owner IS NOT NULL
        AND EXISTS (SELECT 1 FROM rule_commit rc WHERE rc.list_source = r.list_source AND rc.sha = r.from_sha)
      GROUP BY 1, 2, 3
      UNION ALL
      SELECT lower(r.owner), lower(r.repo), r.number, max(p.created_at), 2
      FROM issue_ref r JOIN issue p ON p.issue_id = r.from_issue_id
      WHERE r.owner IS NOT NULL
      GROUP BY 1, 2, 3
    )
    SELECT owner, repo, number, min(hop) AS hop, max(t) AS t FROM wanted w
    WHERE NOT EXISTS (SELECT 1 FROM issue i WHERE i.owner = w.owner AND i.repo = w.repo AND i.number = w.number)
    GROUP BY owner, repo, number
    ORDER BY min(hop), max(t) DESC NULLS LAST
    """
    if limit:
        sql += " LIMIT %s"
        return conn.execute(sql, (limit,)).fetchall()
    return conn.execute(sql).fetchall()


def fetch_issues(conn: psycopg.Connection, gh: GitHubClient, limit: int | None = None) -> int:
    fetched = 0
    # two rounds: hop-1 targets, then refs found in the bodies of hop-1 PRs
    for _ in range(2):
        remaining = None if limit is None else limit - fetched
        if remaining is not None and remaining <= 0:
            break
        targets = _pending_targets(conn, remaining)
        if not targets:
            break
        for t in targets:
            status, data, key = gh.get_json(f"/repos/{t['owner']}/{t['repo']}/issues/{t['number']}")
            with conn.transaction():
                row = upsert_issue(conn, t["owner"], t["repo"], t["number"], status, data, key)
                if row["is_pull_request"]:
                    refs.store_pr_body_refs(conn, row)
            fetched += 1
            if fetched % 100 == 0:
                log.info("fetched %d issues (%d API calls, %d not modified)", fetched, gh.calls, gh.not_modified)
    resolve_ref_targets(conn)
    return fetched


def resolve_ref_targets(conn: psycopg.Connection) -> None:
    conn.execute(
        """
        UPDATE issue_ref r SET issue_id = i.issue_id FROM issue i
        WHERE r.issue_id IS NULL AND i.owner = lower(r.owner) AND i.repo = lower(r.repo) AND i.number = r.number
        """
    )


def link_rules(conn: psycopg.Connection) -> int:
    resolve_ref_targets(conn)
    with conn.transaction():
        conn.execute("DELETE FROM rule_issue")
        conn.execute(
            """
            INSERT INTO rule_issue (rule_id, issue_id, commit_method, sha, hops, via_pr_id, target_is_pr)
            SELECT rc.rule_id, i.issue_id, rc.method, rc.sha, 1, NULL, i.is_pull_request
            FROM rule_commit rc
            JOIN issue_ref r ON r.list_source = rc.list_source AND r.from_sha = rc.sha
            JOIN issue i ON i.issue_id = r.issue_id AND i.fetch_status = 200
            ON CONFLICT DO NOTHING
            """
        )
        conn.execute(
            """
            INSERT INTO rule_issue (rule_id, issue_id, commit_method, sha, hops, via_pr_id, target_is_pr)
            SELECT rc.rule_id, i2.issue_id, rc.method, rc.sha, 2, i.issue_id, false
            FROM rule_commit rc
            JOIN issue_ref r ON r.list_source = rc.list_source AND r.from_sha = rc.sha
            JOIN issue i ON i.issue_id = r.issue_id AND i.is_pull_request
            JOIN issue_ref r2 ON r2.from_issue_id = i.issue_id
            JOIN issue i2 ON i2.issue_id = r2.issue_id AND i2.fetch_status = 200 AND NOT i2.is_pull_request
            ON CONFLICT DO NOTHING
            """
        )
        return conn.execute("SELECT count(*) AS n FROM rule_issue").fetchone()["n"]
