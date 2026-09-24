"""Command line entry point: `python -m atr_corpus <step>`."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from . import db, history, issues, llm_extract, parse, refs, report, repos, seed
from .config import assert_compute_host, load_settings

log = logging.getLogger("atr_corpus")

STEPS = ["init-db", "clone", "parse", "history", "refs", "fetch-issues", "extract", "seed", "report"]


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="atr_corpus", description=__doc__)
    ap.add_argument("step", choices=STEPS + ["all"])
    ap.add_argument("--source", action="append", help="limit to these list_source values (repeatable)")
    ap.add_argument("--no-update", action="store_true", help="clone: do not fetch if a clone exists")
    ap.add_argument("--method", choices=["blame", "first_add", "both"], default="both")
    ap.add_argument("--limit", type=int, help="fetch-issues / extract: max items this run")
    ap.add_argument("--out", type=Path, default=Path("reports"), help="report output dir")
    ap.add_argument("--top", type=int, default=50)
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args(argv)

    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    assert_compute_host()
    settings = load_settings()
    names = args.source or [s.list_source for s in settings.sources]
    steps = STEPS if args.step == "all" else [args.step]

    conn = db.connect()
    conn.autocommit = True
    try:
        for step in steps:
            log.info("== %s", step)
            if step == "init-db":
                db.apply_schema(conn)
            elif step == "clone":
                settings.sources = [settings.source(n) for n in names]
                repos.clone_all(conn, settings, update=not args.no_update)
            elif step == "parse":
                for n in names:
                    repos.register(conn, settings, n)
                    parse.parse_source(conn, settings, n)
            elif step == "history":
                for n in names:
                    if args.method in ("blame", "both"):
                        history.run_blame(conn, settings, n)
                    if args.method in ("first_add", "both"):
                        history.run_first_add(conn, settings, n)
            elif step == "refs":
                for n in names:
                    added = refs.store_commit_refs(conn, n, settings.source(n).hash_ref_repo)
                    log.info("%s: %d refs from commit messages", n, added)
            elif step == "fetch-issues":
                from .github import GitHubClient
                from .storage import raw_store

                gh = GitHubClient(conn, raw_store())
                issues.resolve_commit_prs(conn, gh, settings, args.limit)
                issues.fetch_issues(conn, gh, args.limit)
                log.info("rule-issue links: %d (%d API calls)", issues.link_rules(conn), gh.calls)
            elif step == "extract":
                from .storage import raw_store

                log.info("extracted %d issues", llm_extract.run(conn, raw_store(), args.limit))
            elif step == "seed":
                seed.build(conn, settings)
            elif step == "report":
                for kind, path in report.write(conn, args.out, args.top).items():
                    log.info("%s: %s", kind, path)
    finally:
        conn.close()
