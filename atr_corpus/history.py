"""Step 3: find the commits that introduced each candidate rule.

Two deterministic methods, both stored in rule_commit:

* blame      : `git blame --line-porcelain -w -M HEAD -- <file>` once per file;
               the commit that produced the current text of the rule's line.
* first_add  : one streaming `git log -p --reverse -U0` pass over the list paths;
               the oldest commit whose diff adds a line equal to the rule text.
               Equivalent to the first `git log -S<rule>` commit that adds the
               rule (see `pickaxe_first_add`, kept for spot checks), but reads
               history once instead of once per rule.
"""

from __future__ import annotations

import logging
import re
import subprocess
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Iterator

import psycopg

from . import gitutil
from .config import Settings

log = logging.getLogger(__name__)

_PORCELAIN_HEADER = re.compile(r"^([0-9a-f]{40}) \d+ (\d+)(?: \d+)?$")
_COMMIT_MARK = "\x00ATRCOMMIT "


def parse_blame_porcelain(text: str) -> dict[int, str]:
    """Map final line number -> commit sha from `git blame --line-porcelain` output."""
    out: dict[int, str] = {}
    for line in text.splitlines():
        if line.startswith("\t"):
            continue
        m = _PORCELAIN_HEADER.match(line)
        if m:
            out[int(m.group(2))] = m.group(1)
    return out


def blame_file(repo: Path, rev: str, path: str) -> dict[int, str]:
    return parse_blame_porcelain(gitutil.git(repo, "blame", "--line-porcelain", "-w", "-M", rev, "--", path))


def iter_added_lines(repo: Path, paths: list[str], rev: str = "HEAD") -> Iterator[tuple[str, str]]:
    """Yield (sha, stripped added line) oldest commit first."""
    cmd = [
        "git", "-C", str(repo), "log", rev, "--reverse", "-p", "-U0", "--no-renames",
        "--no-color", "--diff-filter=AM", "--format=%x00ATRCOMMIT %H", "--", *paths,
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    assert proc.stdout is not None
    sha = None
    for raw in proc.stdout:
        line = raw.decode("utf-8", errors="replace").rstrip("\n")
        if line.startswith(_COMMIT_MARK):
            sha = line[len(_COMMIT_MARK):].strip()
        elif sha and line.startswith("+") and not line.startswith("+++"):
            yield sha, line[1:].strip()
    if proc.wait() != 0:
        raise gitutil.GitError(f"git log -p failed in {repo}")


def first_add_commits(repo: Path, paths: list[str], texts: Iterable[str]) -> dict[str, str]:
    wanted = set(texts)
    found: dict[str, str] = {}
    for sha, text in iter_added_lines(repo, paths):
        if text in wanted and text not in found:
            found[text] = sha
            if len(found) == len(wanted):
                break
    return found


def pickaxe_first_add(repo: Path, paths: list[str], text: str) -> str | None:
    """Oldest commit changing the occurrence count of `text` (git log -S). For spot checks."""
    out = gitutil.git(repo, "log", "HEAD", "--reverse", "--format=%H", f"-S{text}", "--", *paths)
    lines = out.split()
    return lines[0] if lines else None


def load_commits(conn: psycopg.Connection, repo: Path, list_source: str, shas: Iterable[str]) -> int:
    existing = {
        r["sha"] for r in conn.execute("SELECT sha FROM git_commit WHERE list_source = %s", (list_source,))
    }
    todo = sorted(set(shas) - existing)
    if not todo:
        return 0
    out = gitutil.git(
        repo, "log", "--no-walk=unsorted", "--stdin", "--format=%H%x1f%an%x1f%at%x1f%ct%x1f%s%x1f%B%x1e",
        input="\n".join(todo) + "\n",
    )
    rows = []
    for rec in out.split("\x1e"):
        rec = rec.strip("\n")
        if not rec:
            continue
        sha, author, at, ct, subject, body = rec.split("\x1f", 5)
        rows.append((
            list_source, sha, author,
            datetime.fromtimestamp(int(at), tz=timezone.utc),
            datetime.fromtimestamp(int(ct), tz=timezone.utc),
            subject, body,
        ))
    with conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO git_commit (list_source, sha, author_name, author_time, committer_time, subject, message) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s) ON CONFLICT DO NOTHING",
            rows,
        )
    return len(rows)


def _rules(conn: psycopg.Connection, list_source: str, head: str) -> list[dict]:
    rules = list(conn.execute(
        "SELECT rule_id, file_path, line_no, rule_text, head_sha FROM filter_rule WHERE list_source = %s",
        (list_source,),
    ))
    stale = {r["head_sha"] for r in rules} - {head}
    if stale:
        raise gitutil.GitError(f"{list_source}: rules were parsed at {stale}, repo is at {head}; re-run `parse`")
    return rules


def _store(conn: psycopg.Connection, method: str, list_source: str, pairs: list[tuple[int, str]]) -> None:
    with conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO rule_commit (rule_id, method, list_source, sha) VALUES (%s, %s, %s, %s) "
            "ON CONFLICT (rule_id, method) DO UPDATE SET sha = EXCLUDED.sha",
            [(rid, method, list_source, sha) for rid, sha in pairs],
        )


def run_blame(conn: psycopg.Connection, settings: Settings, list_source: str) -> int:
    src = settings.source(list_source)
    repo = settings.repo_dir(src)
    head = gitutil.head_sha(repo)
    by_file: dict[str, list[dict]] = defaultdict(list)
    for r in _rules(conn, list_source, head):
        by_file[r["file_path"]].append(r)
    pairs: list[tuple[int, str]] = []
    for i, (path, rules) in enumerate(sorted(by_file.items()), 1):
        lines = blame_file(repo, head, path)
        for r in rules:
            sha = lines.get(r["line_no"])
            if sha:
                pairs.append((r["rule_id"], sha))
            else:
                log.warning("%s:%s:%d not in blame output", list_source, path, r["line_no"])
        log.info("%s: blamed %d/%d %s", list_source, i, len(by_file), path)
    with conn.transaction():
        load_commits(conn, repo, list_source, {s for _, s in pairs})
        _store(conn, "blame", list_source, pairs)
    return len(pairs)


def run_first_add(conn: psycopg.Connection, settings: Settings, list_source: str) -> int:
    src = settings.source(list_source)
    repo = settings.repo_dir(src)
    head = gitutil.head_sha(repo)
    rules = _rules(conn, list_source, head)
    found = first_add_commits(repo, src.history_paths, {r["rule_text"] for r in rules})
    pairs = [(r["rule_id"], found[r["rule_text"]]) for r in rules if r["rule_text"] in found]
    missing = len(rules) - len(pairs)
    if missing:
        log.warning("%s: %d rules without an adding commit in %s", list_source, missing, src.history_paths)
    with conn.transaction():
        load_commits(conn, repo, list_source, set(found.values()))
        _store(conn, "first_add", list_source, pairs)
    return len(pairs)
