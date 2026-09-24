"""Step 1: full clones of the filter-list repositories."""

from __future__ import annotations

import logging

import psycopg

from . import gitutil
from .config import Settings

log = logging.getLogger(__name__)


def clone_all(conn: psycopg.Connection, settings: Settings, *, update: bool = True) -> None:
    for src in settings.sources:
        dest = settings.repo_dir(src)
        if update or not (dest / ".git").exists():
            log.info("clone/update %s -> %s", src.repo_full_name, dest)
            gitutil.clone_or_update(f"https://github.com/{src.repo_full_name}.git", dest)
        register(conn, settings, src.list_source)


def register(conn: psycopg.Connection, settings: Settings, list_source: str) -> str:
    src = settings.source(list_source)
    dest = settings.repo_dir(src)
    gitutil.require_full_history(dest)
    head = gitutil.head_sha(dest)
    count = int(gitutil.git(dest, "rev-list", "--count", "HEAD").strip())
    conn.execute(
        """
        INSERT INTO source_repo (list_source, repo_full_name, clone_path, head_sha, is_shallow, commit_count, verified_at)
        VALUES (%s, %s, %s, %s, false, %s, now())
        ON CONFLICT (list_source) DO UPDATE SET
          repo_full_name = EXCLUDED.repo_full_name, clone_path = EXCLUDED.clone_path,
          head_sha = EXCLUDED.head_sha, is_shallow = false,
          commit_count = EXCLUDED.commit_count, verified_at = now()
        """,
        (list_source, src.repo_full_name, str(dest), head, count),
    )
    log.info("%s: HEAD %s, %d commits", list_source, head[:12], count)
    return head
