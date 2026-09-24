import json

from atr_corpus.llm_extract import build_row, issue_text, locate_quote


def test_locate_quote_exact_and_whitespace():
    text = "TITLE: x\n\nBODY:\nThe video player   does\nnot load."
    assert locate_quote(text, "does\nnot load") == (text.index("does"), text.index("load") + 4)
    s, e = locate_quote(text, "player does not load")
    assert text[s:e] == "player   does\nnot load"
    assert locate_quote(text, "made up") is None
    assert locate_quote(text, None) is None


def test_build_row_marks_unverified_quotes():
    issue = {"title": "Video broken on example.com", "body": "Steps:\n1. open page\n2. click play"}
    text = issue_text(issue, 10_000)
    content = {
        "broken_function": {"value": "video playback", "quote": "Video broken on example.com"},
        "repro_steps": {"value": "open page, click play", "quote": "1. open page\n2. click play"},
        "browser": {"value": "Firefox 130", "quote": "Firefox 130"},  # not in the text
        "extensions": {"value": None, "quote": None},
        "has_screenshot": {"value": False, "quote": None},
    }
    raw = {"request": {}, "response": {"choices": [{"message": {"content": json.dumps(content)}}]}}
    row = build_row(1, "m", text, raw, None)
    assert row["status"] == "ok"
    assert row["broken_function_span_verified"] is True
    assert row["repro_steps_span_verified"] is True
    assert row["browser_span_verified"] is False and row["browser_span"] is None
    assert row["extensions_span_verified"] is None
    assert row["has_screenshot"] is False


def test_build_row_invalid_json():
    raw = {"request": {}, "response": {"choices": [{"message": {"content": "sorry"}}]}}
    assert build_row(1, "m", "t", raw, None)["status"] == "invalid_json"
