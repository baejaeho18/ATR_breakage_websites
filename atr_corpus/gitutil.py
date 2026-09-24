"""Thin wrappers over the git CLI (full-history clones only)."""

from __future__ import annotations

import subprocess
from pathlib import Path


class GitError(RuntimeError):
    pass


def git(repo: Path, *args: str, input: str | None = None, check: bool = True) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        input=input,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="surrogateescape",
    )
    if check and proc.returncode != 0:
        raise GitError(f"git {' '.join(args[:3])}... failed: {proc.stderr.strip()[:500]}")
    return proc.stdout


def is_shallow(repo: Path) -> bool:
    return git(repo, "rev-parse", "--is-shallow-repository").strip() == "true"


def head_sha(repo: Path) -> str:
    return git(repo, "rev-parse", "HEAD").strip()


def require_full_history(repo: Path) -> None:
    if is_shallow(repo):
        raise GitError(f"{repo} is a shallow clone; run `git fetch --unshallow` (history is required)")


def require_clean(repo: Path, paths: list[str]) -> None:
    dirty = git(repo, "status", "--porcelain", "--", *paths).strip()
    if dirty:
        raise GitError(f"{repo} has local changes under {paths}; parsing must match HEAD")


def clone_or_update(url: str, dest: Path) -> None:
    if (dest / ".git").exists():
        if is_shallow(dest):
            git(dest, "fetch", "--unshallow", "--tags", "origin")
        git(dest, "fetch", "--tags", "origin")
        git(dest, "merge", "--ff-only", "@{upstream}")
    else:
        dest.parent.mkdir(parents=True, exist_ok=True)
        proc = subprocess.run(["git", "clone", url, str(dest)], capture_output=True, text=True)
        if proc.returncode != 0:
            raise GitError(f"clone {url} failed: {proc.stderr.strip()[:500]}")
    require_full_history(dest)
