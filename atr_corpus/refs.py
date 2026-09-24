"""Deterministic extraction of issue / PR references from commit messages and PR bodies.

This is link extraction over free text (commit messages, PR bodies), not filter
syntax parsing, so regular expressions are appropriate here. Every match keeps
its verbatim text and character span.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

import psycopg

_GH_URL = re.compile(
    r"https?://(?:www\.)?github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)/(issues|pull)/(\d+)"
)
_OWNER_REPO_HASH = re.compile(r"(?<![\w/.-])([A-Za-z0-9_-][A-Za-z0-9_.-]*)/([A-Za-z0-9_.-]+)#(\d+)\b")
# bare #123: not part of an HTML entity (&#123;), a cosmetic separator (##, #@#) or a URL fragment
_HASH = re.compile(r"(?<![\w&#/@])#(\d{1,7})\b(?![#@?$%])")
_URL = re.compile(r"https?://[^\s<>\"'`]+")
_TRAILING = ".,;:!?)]}>'\""


@dataclass(frozen=True)
class Ref:
    ref_kind: str
    ref_text: str
    span_start: int
    span_end: int
    url: str
    owner: str | None = None
    repo: str | None = None
    number: int | None = None


def _overlaps(spans: list[tuple[int, int]], s: int, e: int) -> bool:
    return any(s < oe and os_ < e for os_, oe in spans)


def extract_refs(text: str, default_repo: str) -> list[Ref]:
    """Return references in `text`; bare `#N` resolves against `default_repo` ("owner/repo")."""
    refs: list[Ref] = []
    taken: list[tuple[int, int]] = []

    for m in _GH_URL.finditer(text):
        owner, repo, kind, num = m.group(1), m.group(2), m.group(3), int(m.group(4))
        refs.append(Ref(
            "github_issue_url" if kind == "issues" else "github_pull_url",
            m.group(0), m.start(), m.end(),
            f"https://github.com/{owner}/{repo}/issues/{num}", owner, repo, num,
        ))
        taken.append((m.start(), m.end()))

    for m in _URL.finditer(text):
        end = m.end()
        while end > m.start() and text[end - 1] in _TRAILING:
            end -= 1
        if _overlaps(taken, m.start(), end):
            continue
        url = text[m.start():end]
        refs.append(Ref("external_url", url, m.start(), end, url))
        taken.append((m.start(), end))

    for m in _OWNER_REPO_HASH.finditer(text):
        if _overlaps(taken, m.start(), m.end()):
            continue
        owner, repo, num = m.group(1), m.group(2), int(m.group(3))
        refs.append(Ref(
            "owner_repo_hash", m.group(0), m.start(), m.end(),
            f"https://github.com/{owner}/{repo}/issues/{num}", owner, repo, num,
        ))
        taken.append((m.start(), m.end()))

    d_owner, d_repo = default_repo.split("/")
    for m in _HASH.finditer(text):
        if _overlaps(taken, m.start(), m.end()):
            continue
        num = int(m.group(1))
        refs.append(Ref(
            "hash_number", m.group(0), m.start(), m.end(),
            f"https://github.com/{d_owner}/{d_repo}/issues/{num}", d_owner, d_repo, num,
        ))

    # the same target mentioned twice is one reference
    seen: set[str] = set()
    uniq = []
    for r in sorted(refs, key=lambda r: r.span_start):
        if r.url not in seen:
            seen.add(r.url)
            uniq.append(r)
    return uniq


_INSERT = """
INSERT INTO issue_ref (origin, list_source, from_sha, from_issue_id, ref_kind, ref_text,
                       span_start, span_end, owner, repo, number, url)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
ON CONFLICT DO NOTHING
"""


def store_commit_refs(conn: psycopg.Connection, list_source: str, default_repo: str) -> int:
    """Extract refs from every commit message of `list_source` that has none recorded yet."""
    commits = conn.execute(
        """
        SELECT c.sha, c.message FROM git_commit c
        WHERE c.list_source = %s AND NOT EXISTS (
          SELECT 1 FROM issue_ref r WHERE r.list_source = c.list_source AND r.from_sha = c.sha
                                     AND r.origin = 'commit_message')
        """,
        (list_source,),
    ).fetchall()
    rows = []
    for c in commits:
        for r in extract_refs(c["message"], default_repo):
            rows.append(("commit_message", list_source, c["sha"], None, r.ref_kind, r.ref_text,
                         r.span_start, r.span_end, r.owner, r.repo, r.number, r.url))
    with conn.cursor() as cur:
        cur.executemany(_INSERT, rows)
    return len(rows)


def store_pr_body_refs(conn: psycopg.Connection, pr: dict) -> int:
    """Refs in a PR's title + body (second hop). `pr` is an `issue` row with is_pull_request."""
    text = f"{pr.get('title') or ''}\n\n{pr.get('body') or ''}"
    rows = []
    for r in extract_refs(text, f"{pr['owner']}/{pr['repo']}"):
        if r.owner == pr["owner"] and r.repo == pr["repo"] and r.number == pr["number"]:
            continue  # self-reference
        rows.append(("pr_body", None, None, pr["issue_id"], r.ref_kind, r.ref_text,
                     r.span_start, r.span_end, r.owner, r.repo, r.number, r.url))
    with conn.cursor() as cur:
        cur.executemany(_INSERT, rows)
    return len(rows)
