"""Step 2: classify rules with the ghostery-based Node parser and load them."""

from __future__ import annotations

import json
import logging
import shutil
import subprocess
from pathlib import Path
from typing import Iterator

import psycopg
from psycopg.types.json import Jsonb

from . import gitutil
from .config import PARSER_SCRIPT, ConfigError, Settings, Source

log = logging.getLogger(__name__)

RULE_COLUMNS = [
    "list_source", "file_path", "line_no", "head_sha", "rule_text", "rule_kind", "filter_class",
    "parser", "parser_version", "is_exception", "is_site_specific", "include_domains",
    "exclude_domains", "preprocessor", "pattern_hostname", "pattern_filter", "is_regex",
    "is_important", "first_party_only", "third_party_only", "type_unspecified", "script_targeted",
    "matches_script", "redirect_resource", "redirect_is_rule", "scriptlet_name", "scriptlet_args",
]


def list_files(repo: Path, src: Source) -> list[str]:
    specs = [f":(glob){g}" for g in src.list_globs]
    out = gitutil.git(repo, "ls-files", "-z", "--", *specs)
    return sorted(p for p in out.split("\0") if p)


def run_parser(repo: Path, list_source: str, files: list[str], batch: int = 200) -> Iterator[dict]:
    node = shutil.which("node")
    if not node:
        raise ConfigError("node is required (see parser/README in the top-level README)")
    if not (PARSER_SCRIPT.parent / "node_modules").exists():
        raise ConfigError("run `npm ci` in parser/ first")
    for i in range(0, len(files), batch):
        chunk = [str(repo / f) for f in files[i : i + batch]]
        proc = subprocess.run(
            [node, str(PARSER_SCRIPT), "--source", list_source, "--root", str(repo), *chunk],
            capture_output=True, text=True, check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"parser failed: {proc.stderr[:1000]}")
        for line in proc.stdout.splitlines():
            if line:
                yield json.loads(line)


def _row(rec: dict, head: str) -> tuple:
    rec = {**rec, "head_sha": head}
    rec["scriptlet_args"] = Jsonb(rec["scriptlet_args"]) if rec.get("scriptlet_args") is not None else None
    return tuple(rec.get(c) for c in RULE_COLUMNS)


def parse_source(conn: psycopg.Connection, settings: Settings, list_source: str) -> dict[str, int]:
    src = settings.source(list_source)
    repo = settings.repo_dir(src)
    gitutil.require_full_history(repo)
    files = list_files(repo, src)
    gitutil.require_clean(repo, files)
    head = gitutil.head_sha(repo)
    log.info("%s: parsing %d files at %s", list_source, len(files), head[:12])

    cols = ", ".join(RULE_COLUMNS)
    placeholders = ", ".join(["%s"] * len(RULE_COLUMNS))
    updates = ", ".join(f"{c} = EXCLUDED.{c}" for c in RULE_COLUMNS if c not in ("list_source", "file_path", "rule_text"))
    upsert = (
        f"INSERT INTO filter_rule ({cols}) VALUES ({placeholders}) "
        f"ON CONFLICT (list_source, file_path, rule_md5) DO UPDATE SET {updates}, parsed_at = now()"
    )
    totals: dict[str, int] = {}
    rows: list[tuple] = []
    with conn.transaction():
        conn.execute("DELETE FROM parse_stats WHERE list_source = %s", (list_source,))
        conn.execute("DELETE FROM unparsed_rule WHERE list_source = %s", (list_source,))
        with conn.cursor() as cur:
            for rec in run_parser(repo, list_source, files):
                if rec["type"] == "rule":
                    rows.append(_row(rec, head))
                    if len(rows) >= 2000:
                        cur.executemany(upsert, rows)
                        rows.clear()
                elif rec["type"] == "unparsed":
                    cur.execute(
                        "INSERT INTO unparsed_rule (list_source, file_path, line_no, head_sha, filter_class, rule_text) "
                        "VALUES (%s, %s, %s, %s, %s, %s)",
                        (list_source, rec["file_path"], rec["line_no"], head, rec["filter_class"], rec["rule_text"]),
                    )
                else:
                    cur.execute(
                        "INSERT INTO parse_stats (list_source, file_path, head_sha, counts) VALUES (%s, %s, %s, %s)",
                        (list_source, rec["file_path"], head, Jsonb(rec["counts"])),
                    )
                    for k, v in rec["counts"].items():
                        totals[k] = totals.get(k, 0) + v
            if rows:
                cur.executemany(upsert, rows)
        # rules that disappeared from the lists since the previous parse
        conn.execute("DELETE FROM filter_rule WHERE list_source = %s AND head_sha <> %s", (list_source, head))
    log.info("%s: %s", list_source, json.dumps(totals, sort_keys=True))
    return totals
