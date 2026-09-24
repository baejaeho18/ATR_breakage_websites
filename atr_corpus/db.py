"""Postgres access (websec hub). DSN from ATR_PG_DSN."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

import psycopg
from psycopg.rows import dict_row

from .config import REPO_ROOT, env


def connect(dsn: str | None = None) -> psycopg.Connection:
    dsn = dsn or env("ATR_PG_DSN", required=True)
    return psycopg.connect(dsn, row_factory=dict_row)


@contextmanager
def transaction(dsn: str | None = None) -> Iterator[psycopg.Connection]:
    conn = connect(dsn)
    try:
        with conn.transaction():
            yield conn
    finally:
        conn.close()


def apply_schema(conn: psycopg.Connection) -> None:
    conn.execute((REPO_ROOT / "schema.sql").read_text())
