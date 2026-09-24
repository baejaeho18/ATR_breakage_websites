"""Step 6: build seed_case rows and their priority score."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from functools import lru_cache

import psycopg
import tldextract
from psycopg.types.json import Jsonb

from .config import Settings

log = logging.getLogger(__name__)

# offline: use the public-suffix snapshot bundled with tldextract, never fetch it
_EXTRACT = tldextract.TLDExtract(suffix_list_urls=(), cache_dir=None)


@lru_cache(maxsize=100_000)
def registrable(host: str | None) -> str | None:
    if not host:
        return None
    host = host.strip(".").lower()
    if host.endswith(".*"):  # uBO/AdGuard entity, e.g. google.*
        return host
    ext = _EXTRACT(host)
    return ext.top_domain_under_public_suffix or host


def _domain_mentioned(domain: str, text: str) -> bool:
    d = domain.lower()
    if d.endswith(".*"):
        d = d[:-1]  # "example." matches example.com, example.de, ...
    return bool(d) and d in text


def pick_site(include_domains: list[str], issue_text: str, commit_message: str) -> tuple[str, str]:
    issue_text, commit_message = issue_text.lower(), commit_message.lower()
    # most specific first so that sub.example.com wins over example.com
    ordered = sorted(include_domains, key=len, reverse=True)
    for d in ordered:
        if _domain_mentioned(d, issue_text):
            return d, "issue_text"
    for d in ordered:
        if _domain_mentioned(d, commit_message):
            return d, "commit_message"
    if len(include_domains) == 1:
        return include_domains[0], "single_domain"
    return include_domains[0], "first_of_many"


def script_pattern(rule: dict) -> str | None:
    if rule["filter_class"] != "network":
        return None
    if rule["is_regex"]:
        return rule["pattern_filter"]
    host = f"||{rule['pattern_hostname']}" if rule["pattern_hostname"] else ""
    return (host + (rule["pattern_filter"] or "")) or None


def script_target_score(rule: dict) -> float:
    if rule["rule_kind"] == "exception":
        return 1.0 if rule["script_targeted"] else 0.7
    if rule["rule_kind"] == "redirect":
        return 0.9 if rule["matches_script"] else 0.5
    return 0.3  # scriptlet: no resource is targeted


def closed_score(issue: dict) -> float:
    if issue["is_pull_request"]:
        return 1.0 if issue["pr_merged_at"] else 0.3
    if issue["state"] == "closed":
        return 0.3 if issue["state_reason"] == "not_planned" else 1.0
    return 0.2


def repro_score(issue: dict, llm: dict | None) -> tuple[float, str]:
    if issue["det_has_repro_hdr"]:
        return 1.0, "deterministic_heading"
    if llm and llm.get("repro_steps") and llm.get("repro_steps_span_verified"):
        return 0.8, "llm_verified_span"
    if llm and llm.get("repro_steps"):
        return 0.3, "llm_unverified"
    return 0.0, "none"


def score(rule: dict, issue: dict, llm: dict | None, added_at: datetime | None, hops: int,
          settings: Settings, now: datetime) -> tuple[float, dict]:
    w = settings.priority_weights
    if added_at:
        age_years = max((now - added_at).total_seconds(), 0) / (365.25 * 86400)
        recency = 0.5 ** (age_years / settings.recency_half_life_years)
    else:
        age_years, recency = None, 0.0
    repro, repro_source = repro_score(issue, llm)
    comps = {
        "recency": round(recency, 4),
        "repro": repro,
        "script_target": script_target_score(rule),
        "closed": closed_score(issue),
    }
    base = sum(w[k] * comps[k] for k in comps)
    link_factor = (0.9 if hops == 2 else 1.0) * (0.9 if issue["is_pull_request"] else 1.0)
    return round(base * link_factor, 4), {
        **comps, "weights": w, "link_factor": link_factor, "repro_source": repro_source,
        "age_years": None if age_years is None else round(age_years, 2), "scored_at": now.isoformat(),
    }


_SELECT = """
SELECT DISTINCT ON (ri.rule_id, ri.issue_id)
  ri.rule_id, ri.issue_id, ri.sha, ri.hops, ri.commit_method,
  c.committer_time AS added_at, c.message AS commit_message,
  to_jsonb(r) AS rule, to_jsonb(i) AS issue, to_jsonb(e) AS llm
FROM rule_issue ri
JOIN filter_rule r ON r.rule_id = ri.rule_id
JOIN issue i ON i.issue_id = ri.issue_id
JOIN git_commit c ON c.list_source = r.list_source AND c.sha = ri.sha
LEFT JOIN LATERAL (
  SELECT * FROM llm_issue_extraction e WHERE e.issue_id = i.issue_id AND e.status = 'ok'
  ORDER BY e.created_at DESC LIMIT 1
) e ON true
WHERE r.is_site_specific
ORDER BY ri.rule_id, ri.issue_id, ri.hops, c.committer_time
"""


def build(conn: psycopg.Connection, settings: Settings, now: datetime | None = None) -> int:
    now = now or datetime.now(timezone.utc)
    rows = []
    for rec in conn.execute(_SELECT):
        rule, issue, llm = rec["rule"], rec["issue"], rec["llm"]
        text = f"{issue.get('title') or ''}\n{issue.get('body') or ''}"
        site, how = pick_site(rule["include_domains"], text, rec["commit_message"])
        pattern = script_pattern(rule)
        sdom = registrable(rule["pattern_hostname"])
        site_reg = registrable(site)
        prio, comps = score(rule, issue, llm, rec["added_at"], rec["hops"], settings, now)
        issue_url = issue["html_url"] or f"https://github.com/{issue['owner']}/{issue['repo']}/issues/{issue['number']}"
        spans_ok = None
        if llm:
            flags = [llm.get(f"{f}_span_verified") for f in ("broken_function", "repro_steps")]
            flags = [f for f in flags if f is not None]
            spans_ok = all(flags) if flags else None
        rows.append((
            rec["rule_id"], rec["issue_id"], site, how, pattern, sdom,
            None if not (sdom and site_reg) else sdom != site_reg,
            rule["rule_text"], rule["rule_kind"], rule["list_source"], issue_url, issue["state"],
            rec["added_at"], rec["sha"], rec["hops"],
            llm["extraction_id"] if llm else None,
            llm.get("broken_function") if llm else None,
            llm.get("repro_steps") if llm else None,
            spans_ok, prio, Jsonb(comps),
        ))
    with conn.transaction():
        conn.execute("DELETE FROM seed_case")
        with conn.cursor() as cur:
            cur.executemany(
                """
                INSERT INTO seed_case (rule_id, issue_id, site, site_match, script_pattern, script_domain,
                  script_is_third_party, rule_text, rule_kind, list_source, issue_url, issue_state, added_at,
                  link_sha, link_hops, llm_extraction_id, llm_broken_function, llm_repro_steps,
                  llm_spans_verified, priority, priority_components)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                rows,
            )
    log.info("built %d seed cases", len(rows))
    return len(rows)
