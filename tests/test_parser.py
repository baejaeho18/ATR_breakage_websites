import json
import subprocess
from pathlib import Path

FIXTURE = Path(__file__).parent / "fixtures" / "rules.txt"


def run(node_parser):
    out = subprocess.run(["node", str(node_parser), "--source", "t", "--root", str(FIXTURE.parent), str(FIXTURE)],
                         check=True, capture_output=True, text=True).stdout
    recs = [json.loads(l) for l in out.splitlines()]
    return ({r["line_no"]: r for r in recs if r["type"] == "rule"},
            {r["line_no"]: r for r in recs if r["type"] == "unparsed"},
            [r for r in recs if r["type"] == "stats"][0]["counts"])


def test_classification(node_parser):
    rules, unparsed, counts = run(node_parser)
    # site-specific exceptions: script-typed, or no type option
    assert rules[3]["rule_kind"] == "exception" and rules[3]["script_targeted"]
    assert rules[3]["include_domains"] == ["example.com"] and rules[3]["exclude_domains"] == ["foo.example.com"]
    assert rules[3]["pattern_hostname"] == "googletagmanager.com"
    assert rules[4]["rule_kind"] == "exception" and rules[4]["type_unspecified"]
    assert rules[21]["first_party_only"]
    # excluded: image-only, badfilter, generic, $document, $generichide, cosmetic exceptions, dup
    for line in (5, 6, 7, 8, 9, 16, 17, 19, 22):
        assert line not in rules
    # redirects and scriptlets carry their own flags
    assert rules[11]["rule_kind"] == "redirect" and rules[11]["preprocessor"] == "env_mobile"
    assert rules[11]["redirect_resource"] == "googletagmanager_gtm.js"
    assert rules[13]["redirect_is_rule"] and rules[13]["include_domains"] == ["b.com"]
    assert rules[14]["rule_kind"] == "redirect" and not rules[14]["is_site_specific"]
    assert rules[15]["scriptlet_name"] == "set-constant" and rules[15]["scriptlet_args"] == ["foo", "true"]
    assert rules[18]["parser"] == "adg-scriptlet-adapter" and rules[18]["scriptlet_name"] == "set-constant"
    # ghostery cannot parse uBO's valueless redirect-rule exception: kept, not guessed
    assert 23 in unparsed
    assert counts["excluded_badfilter"] == 1 and counts["duplicate_in_file"] == 1
    assert counts["candidate_exception"] == 3
