"""End-to-end on a synthetic filter repo + fake GitHub, against a real Postgres (ATR_TEST_PG_DSN)."""

import csv
import json
from datetime import datetime, timezone

import pytest

from atr_corpus import history, issues, parse, refs, report, repos, seed
from atr_corpus.config import Settings, Source
from atr_corpus.github import GitHubClient

from .conftest import git


class FakeStore:
    def __init__(self):
        self.objects = {}

    def put_bytes(self, key, data, content_type="application/json"):
        self.objects[key] = data

    def put_json(self, key, obj):
        self.put_bytes(key, json.dumps(obj).encode())

    def get_bytes(self, key):
        return self.objects.get(key)


class FakeResp:
    def __init__(self, status, body=None, headers=None):
        self.status_code = status
        self.content = json.dumps(body).encode() if body is not None else b""
        self.text = self.content.decode()
        self.headers = {"X-RateLimit-Remaining": "4000", **(headers or {})}


class FakeSession:
    def __init__(self, routes):
        self.routes = routes  # path -> list of responses (popped in order; last one repeats)
        self.headers = {}
        self.log = []

    def get(self, url, headers=None, timeout=None):
        path = url.replace("https://api.github.com", "")
        self.log.append((path, dict(headers or {})))
        seq = self.routes.get(path)
        if not seq:
            return FakeResp(404, {"message": "Not Found"})
        return seq.pop(0) if len(seq) > 1 else seq[0]


def issue_json(n, title, body, state="closed", pr=False):
    d = {"number": n, "title": title, "body": body, "state": state, "state_reason": "completed",
         "html_url": f"https://github.com/o/lists/issues/{n}", "labels": [{"name": "breakage"}],
         "user": {"login": "u"}, "created_at": "2025-01-01T00:00:00Z", "closed_at": "2025-01-02T00:00:00Z",
         "updated_at": "2025-01-02T00:00:00Z", "comments": 1}
    if pr:
        d["pull_request"] = {"merged_at": "2025-01-02T00:00:00Z"}
    return d


@pytest.fixture
def setup(tmp_path):
    data = tmp_path / "data"
    repo = data / "repos" / "lists"
    repo.mkdir(parents=True)
    git(repo, "init", "-q", "-b", "main")
    f = repo / "filters" / "unbreak.txt"
    f.parent.mkdir()

    def commit(content, msg):
        f.write_text(content)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", msg)

    commit("@@||googletagmanager.com/gtm.js$script,domain=shop.example.com\n", "#10 shop.example.com")
    commit(f.read_text() + "shop2.example.org##+js(set-constant, dataLayer, {})\n", "Fix via #11")
    commit(f.read_text() + "@@||cdn.tracker.net^$domain=nolink.com\n", "misc")
    src = Source("lists", "o/lists", ["filters/*.txt"], ["filters"], "o/lists")
    settings = Settings([src], {"recency": 0.3, "repro": 0.25, "script_target": 0.3, "closed": 0.15}, 3.0, data)
    return settings, repo


def test_end_to_end(pg, setup, tmp_path):
    settings, repo = setup
    repos.register(pg, settings, "lists")
    totals = parse.parse_source(pg, settings, "lists")
    assert totals["candidate_exception"] == 2 and totals["candidate_scriptlet"] == 1

    history.run_blame(pg, settings, "lists")
    history.run_first_add(pg, settings, "lists")
    assert pg.execute("SELECT count(*) AS n FROM rule_commit").fetchone()["n"] == 6
    refs.store_commit_refs(pg, "lists", "o/lists")

    routes = {
        "/repos/o/lists/issues/10": [FakeResp(200, issue_json(
            10, "GTM exception broke checkout on shop.example.com",
            "### Steps to reproduce\n1. open https://shop.example.com\n![s](x.png)"), {"ETag": '"e10"'})],
        # #11 is a PR whose body points at the real issue #12
        "/repos/o/lists/issues/11": [FakeResp(200, issue_json(11, "Fix shop2", "Fixes #12", pr=True))],
        "/repos/o/lists/issues/12": [FakeResp(200, issue_json(12, "shop2.example.org menu broken", "menu", "open"))],
    }
    store = FakeStore()
    gh = GitHubClient(pg, store, "t", session=FakeSession(routes), sleep=lambda s: None)
    assert issues.fetch_issues(pg, gh) == 3
    links = issues.link_rules(pg)
    assert links >= 3
    hop2 = pg.execute("SELECT * FROM rule_issue WHERE hops = 2").fetchall()
    assert len(hop2) == 2 and all(not r["target_is_pr"] for r in hop2)

    # ETag: a second request for the same URL is conditional and served from the raw store on 304
    routes["/repos/o/lists/issues/10"] = [FakeResp(304)]
    status, body, key = gh.get_json("/repos/o/lists/issues/10")
    assert status == 200 and body["number"] == 10 and key in store.objects
    assert gh.session.log[-1][1]["If-None-Match"] == '"e10"'

    n = seed.build(pg, settings, now=datetime(2026, 1, 1, tzinfo=timezone.utc))
    assert n == 3  # rule1->#10, scriptlet->PR #11, scriptlet->#12 (via PR)
    s = pg.execute("SELECT * FROM seed_case WHERE rule_kind = 'exception'").fetchone()
    assert s["site"] == "shop.example.com" and s["site_match"] == "issue_text"
    assert s["script_pattern"] == "||googletagmanager.com/gtm.js"
    assert s["script_domain"] == "googletagmanager.com" and s["script_is_third_party"]
    assert s["priority_components"]["repro_source"] == "deterministic_heading"
    assert s["llm_broken_function"] is None

    paths = report.write(pg, tmp_path / "out", 50)
    rows = list(csv.DictReader(paths["csv"].open()))
    assert len(rows) == 2  # one per site
    assert rows[0]["site"] == "shop.example.com"
    md = paths["markdown"].read_text()
    assert "Issue linkage" in md and "googletagmanager.com" in md


def test_rate_limit_waits_for_reset(pg):
    slept = []
    routes = {"/x": [FakeResp(403, {"message": "API rate limit exceeded"},
                              {"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": "0"}),
                     FakeResp(502), FakeResp(200, {"ok": 1}, {"ETag": '"a"'})]}
    gh = GitHubClient(pg, FakeStore(), "t", session=FakeSession(routes), sleep=slept.append)
    status, body, _ = gh.get_json("/x")
    assert status == 200 and body == {"ok": 1}
    assert len(slept) == 2  # reset wait + one 5xx backoff
