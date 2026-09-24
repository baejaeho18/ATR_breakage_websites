from datetime import datetime, timedelta, timezone

from atr_corpus.config import load_settings
from atr_corpus.seed import pick_site, registrable, score, script_pattern


def test_pick_site():
    assert pick_site(["a.com", "shop.b.com", "b.com"], "Broken checkout on shop.b.com", "") == ("shop.b.com", "issue_text")
    assert pick_site(["a.com", "b.com"], "nothing", "#1 b.com") == ("b.com", "commit_message")
    assert pick_site(["a.com"], "", "") == ("a.com", "single_domain")
    assert pick_site(["a.com", "b.com"], "", "") == ("a.com", "first_of_many")
    assert pick_site(["google.*"], "google.de maps broken", "") == ("google.*", "issue_text")


def test_registrable_and_pattern():
    assert registrable("www.googletagmanager.com") == "googletagmanager.com"
    assert registrable("a.b.example.co.uk") == "example.co.uk"
    rule = {"filter_class": "network", "is_regex": False, "pattern_hostname": "googletagmanager.com",
            "pattern_filter": "/gtm.js"}
    assert script_pattern(rule) == "||googletagmanager.com/gtm.js"


def test_score_orders_as_intended():
    settings = load_settings()
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    rule = {"rule_kind": "exception", "script_targeted": True, "type_unspecified": False, "matches_script": True}
    closed = {"is_pull_request": False, "pr_merged_at": None, "state": "closed", "state_reason": "completed",
              "det_has_repro_hdr": True}
    recent, comps = score(rule, closed, None, now - timedelta(days=30), 1, settings, now)
    old, _ = score(rule, closed, None, now - timedelta(days=3650), 1, settings, now)
    open_issue, _ = score(rule, {**closed, "state": "open"}, None, now - timedelta(days=30), 1, settings, now)
    scriptlet, _ = score({**rule, "rule_kind": "scriptlet"}, closed, None, now - timedelta(days=30), 1, settings, now)
    assert recent > old and recent > open_issue and recent > scriptlet
    assert comps["repro_source"] == "deterministic_heading"
    assert 0 < recent <= 1
    llm = {"repro_steps": "1. x", "repro_steps_span_verified": True}
    _, c2 = score(rule, {**closed, "det_has_repro_hdr": False}, llm, now, 1, settings, now)
    assert c2["repro"] == 0.8 and c2["repro_source"] == "llm_verified_span"
