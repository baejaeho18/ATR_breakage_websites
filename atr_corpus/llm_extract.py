"""Step 5: structure issue text with the websec3 vLLM server (OpenAI-compatible API).

Environment (no endpoint is hard-coded):
  ATR_VLLM_BASE_URL   e.g. http://<websec3-host>:<port>/v1   (required)
  ATR_VLLM_MODEL      served model name                       (required)
  ATR_VLLM_API_KEY    bearer token, if the server wants one
  ATR_VLLM_CONCURRENCY (default 8), ATR_LLM_MAX_CHARS (default 12000)

LLM output is a hypothesis. Every field comes with a verbatim quote; the quote
is located in the exact input text deterministically and the span plus a
`*_span_verified` flag are stored next to it, so a person can check it.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
from concurrent.futures import ThreadPoolExecutor

import psycopg
import requests
from psycopg.types.json import Jsonb
from psycopg.types.range import Range

from .config import env
from .storage import RawStore

log = logging.getLogger(__name__)

PROMPT_VERSION = "issue-extract-v1"
FIELDS = ("broken_function", "repro_steps", "browser", "extensions", "has_screenshot")

SYSTEM_PROMPT = """You read GitHub issues filed against ad/tracker-blocking filter lists.
Most report a website that breaks when a content blocker is enabled.
Extract the fields below from the issue text ONLY. Do not guess.

Fields:
- broken_function: what feature of the site is broken or missing (short English phrase).
- repro_steps: steps a person would follow to reproduce the breakage (short, numbered if the issue lists steps).
- browser: browser name and version, if stated.
- extensions: content blockers / extensions (with versions) the reporter used, if stated.
- has_screenshot: true if the issue includes a screenshot or screen recording, else false.

For every field return {"value": ..., "quote": ...}. "quote" must be copied
character-for-character from the issue text (a contiguous substring, at most
300 characters) and must support the value. If the issue does not state the
field, return {"value": null, "quote": null}. Output JSON only."""

_FIELD_SCHEMA = {
    "type": "object",
    "properties": {"value": {"type": ["string", "null"]}, "quote": {"type": ["string", "null"]}},
    "required": ["value", "quote"],
}
RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        **{f: _FIELD_SCHEMA for f in FIELDS if f != "has_screenshot"},
        "has_screenshot": {
            "type": "object",
            "properties": {"value": {"type": ["boolean", "null"]}, "quote": {"type": ["string", "null"]}},
            "required": ["value", "quote"],
        },
    },
    "required": list(FIELDS),
}


def issue_text(issue: dict, max_chars: int) -> str:
    """The exact text given to the model; spans index into this string."""
    text = f"TITLE: {issue.get('title') or ''}\n\nBODY:\n{issue.get('body') or ''}"
    return text[:max_chars]


def locate_quote(text: str, quote: str | None) -> tuple[int, int] | None:
    """Find `quote` in `text`: exact first, then whitespace-insensitive. Returns (start, end) in `text`."""
    if not quote:
        return None
    i = text.find(quote)
    if i >= 0:
        return i, i + len(quote)
    words = quote.split()
    if not words:
        return None
    pattern = r"\s+".join(re.escape(w) for w in words)
    m = re.search(pattern, text)
    return (m.start(), m.end()) if m else None


def _call(base_url: str, model: str, api_key: str | None, text: str) -> dict:
    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    payload = {
        "model": model,
        "temperature": 0,
        "max_tokens": 1024,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": text},
        ],
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "issue_extraction", "schema": RESPONSE_SCHEMA},
        },
    }
    resp = requests.post(f"{base_url.rstrip('/')}/chat/completions", json=payload, headers=headers, timeout=180)
    if resp.status_code == 400:  # server without structured-output support
        payload.pop("response_format")
        resp = requests.post(f"{base_url.rstrip('/')}/chat/completions", json=payload, headers=headers, timeout=180)
    resp.raise_for_status()
    return {"request": payload, "response": resp.json()}


def parse_response(raw: dict) -> dict | None:
    try:
        content = raw["response"]["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        return None
    content = content.strip()
    if content.startswith("```"):
        content = content.strip("`")
        content = content[content.find("{"):]
    try:
        obj = json.loads(content[content.find("{"): content.rfind("}") + 1])
    except ValueError:
        return None
    return obj if isinstance(obj, dict) else None


def build_row(issue_id: int, model: str, text: str, raw: dict, raw_key: str | None) -> dict:
    parsed = parse_response(raw)
    row: dict = {
        "issue_id": issue_id, "model": model, "prompt_version": PROMPT_VERSION,
        "input_sha256": hashlib.sha256(text.encode()).hexdigest(),
        "status": "ok" if parsed is not None else "invalid_json",
        "raw_response": Jsonb(raw["response"]), "raw_key": raw_key,
    }
    for f in FIELDS:
        item = (parsed or {}).get(f) or {}
        value = item.get("value") if isinstance(item, dict) else None
        quote = item.get("quote") if isinstance(item, dict) else None
        span = locate_quote(text, quote)
        if f != "has_screenshot" and value is not None:
            value = str(value)
        row[f] = value
        row[f"{f}_quote"] = quote
        row[f"{f}_span"] = Range(span[0], span[1], "[)") if span else None
        row[f"{f}_span_verified"] = (span is not None) if quote else None
    return row


def run(conn: psycopg.Connection, store: RawStore, limit: int | None = None) -> int:
    base_url = env("ATR_VLLM_BASE_URL", required=True)
    model = env("ATR_VLLM_MODEL", required=True)
    api_key = env("ATR_VLLM_API_KEY")
    workers = int(env("ATR_VLLM_CONCURRENCY", "8") or 8)
    max_chars = int(env("ATR_LLM_MAX_CHARS", "12000") or 12000)

    issues = conn.execute(
        """
        SELECT DISTINCT i.issue_id, i.title, i.body FROM issue i
        JOIN rule_issue ri ON ri.issue_id = i.issue_id
        WHERE i.fetch_status = 200 AND NOT EXISTS (
          SELECT 1 FROM llm_issue_extraction e
          WHERE e.issue_id = i.issue_id AND e.model = %s AND e.prompt_version = %s AND e.status = 'ok')
        ORDER BY i.issue_id
        """ + (" LIMIT %s" if limit else ""),
        (model, PROMPT_VERSION, limit) if limit else (model, PROMPT_VERSION),
    ).fetchall()
    log.info("LLM extraction for %d issues with %s", len(issues), model)

    def work(issue: dict):
        text = issue_text(issue, max_chars)
        try:
            return issue, text, _call(base_url, model, api_key, text), None
        except requests.RequestException as e:
            return issue, text, None, str(e)

    cols = ["issue_id", "model", "prompt_version", "input_sha256", "status", "raw_response", "raw_key"]
    for f in FIELDS:
        cols += [f, f"{f}_quote", f"{f}_span", f"{f}_span_verified"]
    sql = (
        f"INSERT INTO llm_issue_extraction ({', '.join(cols)}) VALUES ({', '.join(['%s'] * len(cols))}) "
        "ON CONFLICT (issue_id, model, prompt_version, input_sha256) DO UPDATE SET "
        + ", ".join(f"{c} = EXCLUDED.{c}" for c in cols[4:]) + ", created_at = now()"
    )
    done = 0
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for issue, text, raw, err in pool.map(work, issues):
            if raw is None:
                log.warning("issue %s: LLM call failed: %s", issue["issue_id"], err)
                continue
            digest = hashlib.sha256(text.encode()).hexdigest()
            key = f"llm/{PROMPT_VERSION}/{model.replace('/', '_')}/{issue['issue_id']}-{digest[:16]}.json"
            store.put_json(key, {"input_text": text, **raw})
            row = build_row(issue["issue_id"], model, text, raw, key)
            conn.execute(sql, [row[c] for c in cols])
            done += 1
    return done
