"""GitHub REST client with ETag caching, rate-limit handling and raw archival to MinIO.

Token: ATR_GITHUB_TOKEN (falls back to GITHUB_TOKEN). Required.
"""

from __future__ import annotations

import hashlib
import json
import logging
import random
import time
from typing import Any, Callable

import psycopg
import requests

from .config import env
from .storage import RawStore

log = logging.getLogger(__name__)

API = "https://api.github.com"


class GitHubError(RuntimeError):
    pass


class GitHubClient:
    def __init__(
        self,
        conn: psycopg.Connection,
        store: RawStore,
        token: str | None = None,
        *,
        session: requests.Session | None = None,
        sleep: Callable[[float], None] = time.sleep,
        max_retries: int = 6,
        min_remaining: int = 20,
    ):
        token = token or env("ATR_GITHUB_TOKEN") or env("GITHUB_TOKEN")
        if not token:
            raise GitHubError("ATR_GITHUB_TOKEN (or GITHUB_TOKEN) is required")
        self.conn = conn
        self.store = store
        self.session = session or requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "atr-breakage-corpus",
        })
        self.sleep = sleep
        self.max_retries = max_retries
        self.min_remaining = min_remaining
        self.calls = 0
        self.not_modified = 0

    # -- rate limiting -------------------------------------------------------
    def _wait_for_reset(self, resp: requests.Response) -> None:
        reset = int(resp.headers.get("X-RateLimit-Reset", "0") or 0)
        delay = max(reset - time.time(), 0) + 5
        log.warning("rate limit exhausted, sleeping %.0fs", delay)
        self.sleep(delay)

    def _throttle(self, resp: requests.Response) -> None:
        remaining = resp.headers.get("X-RateLimit-Remaining")
        if remaining is not None and int(remaining) < self.min_remaining:
            self._wait_for_reset(resp)

    def _backoff(self, attempt: int, base: float = 2.0) -> None:
        self.sleep(base * (2 ** attempt) + random.uniform(0, 1))

    # -- cache ----------------------------------------------------------------
    def _cached(self, url: str) -> dict | None:
        return self.conn.execute("SELECT * FROM gh_http_cache WHERE url = %s", (url,)).fetchone()

    def _remember(self, url: str, resp: requests.Response, raw_key: str | None, digest: str | None) -> None:
        self.conn.execute(
            """
            INSERT INTO gh_http_cache (url, etag, last_modified, status, raw_key, body_sha256, fetched_at)
            VALUES (%s, %s, %s, %s, %s, %s, now())
            ON CONFLICT (url) DO UPDATE SET etag = EXCLUDED.etag, last_modified = EXCLUDED.last_modified,
              status = EXCLUDED.status, raw_key = EXCLUDED.raw_key, body_sha256 = EXCLUDED.body_sha256,
              fetched_at = now()
            """,
            (url, resp.headers.get("ETag"), resp.headers.get("Last-Modified"), resp.status_code, raw_key, digest),
        )

    # -- requests -------------------------------------------------------------
    def get_json(self, path: str) -> tuple[int, Any, str | None]:
        """GET `path`. Returns (status, parsed JSON or None, MinIO key of the raw body)."""
        url = f"{API}{path}"
        cached = self._cached(url)
        headers = {}
        if cached and cached["raw_key"]:
            if cached["etag"]:
                headers["If-None-Match"] = cached["etag"]
            elif cached["last_modified"]:
                headers["If-Modified-Since"] = cached["last_modified"]

        attempt = 0
        while True:
            try:
                resp = self.session.get(url, headers=headers, timeout=30)
            except requests.RequestException as e:
                if attempt >= self.max_retries:
                    raise GitHubError(f"{url}: {e}") from e
                self._backoff(attempt)
                attempt += 1
                continue
            self.calls += 1

            if resp.status_code == 304 and cached:
                self.not_modified += 1
                body = self.store.get_bytes(cached["raw_key"])
                if body is not None:
                    self.conn.execute("UPDATE gh_http_cache SET fetched_at = now() WHERE url = %s", (url,))
                    return cached["status"], json.loads(body), cached["raw_key"]
                headers = {}  # raw object vanished: refetch unconditionally
                continue

            if resp.status_code == 200:
                data = resp.content
                digest = hashlib.sha256(data).hexdigest()
                key = f"github{path.split('?')[0]}/{digest}.json"
                self.store.put_bytes(key, data)
                self._remember(url, resp, key, digest)
                self._throttle(resp)
                return 200, json.loads(data), key

            if resp.status_code in (404, 410, 451):
                self._remember(url, resp, None, None)
                return resp.status_code, None, None

            if resp.status_code in (403, 429):
                if resp.headers.get("X-RateLimit-Remaining") == "0":
                    self._wait_for_reset(resp)
                    continue
                retry_after = resp.headers.get("Retry-After")
                if retry_after:  # secondary rate limit
                    self.sleep(int(retry_after) + 1)
                    attempt += 1
                    if attempt > self.max_retries:
                        raise GitHubError(f"{url}: still rate limited after {attempt} tries")
                    continue
                if resp.status_code == 429 or "rate limit" in resp.text.lower():
                    if attempt >= self.max_retries:
                        raise GitHubError(f"{url}: secondary rate limit persists")
                    self._backoff(attempt, base=30.0)
                    attempt += 1
                    continue
                raise GitHubError(f"{url}: 403 {resp.text[:300]}")

            if resp.status_code >= 500 and attempt < self.max_retries:
                self._backoff(attempt)
                attempt += 1
                continue
            raise GitHubError(f"{url}: HTTP {resp.status_code} {resp.text[:300]}")
