import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="session")
def node_parser():
    if not shutil.which("node") or not (ROOT / "parser" / "node_modules").exists():
        pytest.skip("node + `npm ci` in parser/ required")
    return ROOT / "parser" / "parse_rules.mjs"


@pytest.fixture
def pg():
    """Fresh schema in the database named by ATR_TEST_PG_DSN (skipped when unset)."""
    dsn = os.environ.get("ATR_TEST_PG_DSN")
    if not dsn:
        pytest.skip("ATR_TEST_PG_DSN not set")
    from atr_corpus import db

    conn = db.connect(dsn)
    conn.autocommit = True
    conn.execute("DROP SCHEMA IF EXISTS atr_test CASCADE")
    conn.execute("CREATE SCHEMA atr_test")
    conn.execute("SET search_path TO atr_test")
    db.apply_schema(conn)
    yield conn
    conn.execute("DROP SCHEMA atr_test CASCADE")
    conn.close()


def git(repo, *args, env=None):
    base = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
            "GIT_COMMITTER_EMAIL": "t@t", "PATH": os.environ["PATH"], "HOME": str(repo)}
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True,
                          env={**base, **(env or {})}).stdout
