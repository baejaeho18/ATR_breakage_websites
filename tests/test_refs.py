from atr_corpus.refs import extract_refs


def kinds(text, repo="uBlockOrigin/uAssets"):
    return [(r.ref_kind, r.url) for r in extract_refs(text, repo)]


def test_github_urls():
    assert kinds("Fix https://github.com/uBlockOrigin/uAssets/issues/12345.") == [
        ("github_issue_url", "https://github.com/uBlockOrigin/uAssets/issues/12345")]
    assert kinds("see https://github.com/AdguardTeam/AdguardFilters/pull/9") == [
        ("github_pull_url", "https://github.com/AdguardTeam/AdguardFilters/issues/9")]


def test_hash_forms():
    assert kinds("#123456 example.com", "AdguardTeam/AdguardFilters") == [
        ("hash_number", "https://github.com/AdguardTeam/AdguardFilters/issues/123456")]
    assert kinds("fixes uBlockOrigin/uBlock-issues#77") == [
        ("owner_repo_hash", "https://github.com/uBlockOrigin/uBlock-issues/issues/77")]
    assert kinds("Merge pull request #19 from someone/branch", "easylist/easylist") == [
        ("hash_number", "https://github.com/easylist/easylist/issues/19")]


def test_not_refs():
    # cosmetic separators, html entities, colours and fragments are not issue numbers
    assert kinds("example.com##.ad and example.com#@#.x &#123; color #fff") == []
    assert kinds("https://example.com/page#12") == [("external_url", "https://example.com/page#12")]


def test_external_and_spans():
    text = "Fix https://www.reddit.com/r/uBlockOrigin/comments/abc/ (see #5)"
    refs = extract_refs(text, "uBlockOrigin/uAssets")
    assert [r.ref_kind for r in refs] == ["external_url", "hash_number"]
    for r in refs:
        assert text[r.span_start:r.span_end] == r.ref_text
    assert refs[0].url.endswith("/abc/")


def test_dedup_same_target():
    text = "#5 and https://github.com/uBlockOrigin/uAssets/issues/5"
    assert len(extract_refs(text, "uBlockOrigin/uAssets")) == 1
