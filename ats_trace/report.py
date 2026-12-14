#!/usr/bin/env python3
"""Aggregate analyze.mjs output (and loo.mjs results) into summary.json + summary.md.

    python3 report.py --an <analyze out dir> [--loo <loo dir>] --title "..."
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import statistics
from pathlib import Path


def q(vals, ps=(0.25, 0.5, 0.75, 0.9)):
    v = sorted(x for x in vals if x is not None)
    if not v:
        return {}
    return {f"p{int(p*100)}": v[min(len(v) - 1, int(p * len(v)))] for p in ps} | {"n": len(v)}


def pct(a, b):
    return round(100.0 * a / b, 1) if b else 0.0


def table(rows, header):
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    for r in rows:
        out.append("| " + " | ".join(str(x) for x in r) + " |")
    return "\n".join(out)


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--an", required=True)
    ap.add_argument("--loo")
    ap.add_argument("--title", default="ATS attachment survey")
    a = ap.parse_args()
    an = Path(a.an)
    facts = [json.loads(l) for l in open(an / "site_facts.jsonl")]
    rows = list(csv.DictReader(open(an / "ats_scripts.csv"))) if (an / "ats_scripts.csv").stat().st_size else []
    edges = list(csv.DictReader(open(an / "dependency_edges.csv"))) if (an / "dependency_edges.csv").stat().st_size else []
    S: dict = {"title": a.title}
    md: list[str] = [f"# {a.title}", ""]

    # --- T1 visit status
    st = collections.Counter(f["status"] for f in facts)
    ok = [f for f in facts if f["status"] == "ok"]
    okset = {f["site"] for f in ok}
    S["status"] = dict(st)
    md += ["## 1. Visits", "", table([(k, v, f"{pct(v, len(facts))}%") for k, v in st.most_common()], ["status", "sites", "share"]), ""]

    # --- T2 ATS volume
    with_ats = [f for f in ok if f["counts"]["ats_requests"] > 0]
    with_track_script = {r["site"] for r in rows if r["category"] == "tracking" and r["rtype"] == "Script"}
    S["ats_volume"] = {
        "ok_sites": len(ok), "sites_with_ats": len(with_ats), "sites_with_tracking_script": len(with_track_script & okset),
        "ats_requests_per_site": q([f["counts"]["ats_requests"] for f in ok]),
        "ats_scripts_per_site": q([f["counts"]["ats_scripts"] for f in ok]),
        "ats_share_1p_hosted": pct(sum(f["counts"]["ats_1p_hosted"] for f in ok), sum(f["counts"]["ats_requests"] for f in ok)),
    }
    hosts = collections.Counter()
    for r in rows:
        if r["rtype"] == "Script":
            hosts[(r["category"], r["host"])] += 1
    site_hosts = collections.Counter()
    for (site, host) in {(r["site"], r["host"]) for r in rows if r["rtype"] == "Script"}:
        site_hosts[host] += 1
    S["top_hosts_by_sites"] = site_hosts.most_common(25)
    md += ["## 2. ATS volume", "",
           f"- usable visits: {len(ok)}; with ≥1 ATS request: {len(with_ats)} ({pct(len(with_ats), len(ok))}%); with ≥1 tracking script: {len(with_track_script & okset)} ({pct(len(with_track_script & okset), len(ok))}%)",
           f"- ATS requests / page: {S['ats_volume']['ats_requests_per_site']}",
           f"- ATS scripts / page: {S['ats_volume']['ats_scripts_per_site']}",
           f"- ATS requests served from the site's own eTLD+1: {S['ats_volume']['ats_share_1p_hosted']}%", "",
           "Top ATS script hosts (sites loading them):", "",
           table([(h, n, f"{pct(n, len(ok))}%") for h, n in site_hosts.most_common(15)], ["host", "sites", "share of usable"]), ""]

    # --- T3 when
    def by(cat, key, rtype="Script", frame=None):
        c = collections.Counter(r[key] for r in rows if r["category"] == cat and r["rtype"] == rtype and (frame is None or r["frame"] == frame))
        return c
    md += ["## 3. When ATS scripts are requested (top frame + iframes, relative to the main document request)", ""]
    S["when"] = {}
    for cat in ("tracking", "ads"):
        c = by(cat, "phase")
        tot = sum(c.values())
        S["when"][cat] = {"phase": dict(c), "t_request_ms": q([num(r["t_request"]) for r in rows if r["category"] == cat and r["rtype"] == "Script"])}
        md += [f"**{cat}** ({tot} script loads): t_request ms {S['when'][cat]['t_request_ms']}", "",
               table([(k, v, f"{pct(v, tot)}%") for k, v in sorted(c.items(), key=lambda x: ["before_fcp", "before_dcl", "dcl_to_load", "load_to_+3s", "after_+3s", "no_load_event", "unknown"].index(x[0]) if x[0] in ["before_fcp", "before_dcl", "dcl_to_load", "load_to_+3s", "after_+3s", "no_load_event", "unknown"] else 9)], ["phase", "loads", "share"]), ""]
    # parser-blocking candidates: parser-inserted in top frame with high priority
    pb = [r for r in rows if r["rtype"] == "Script" and r["frame"] == "top" and r["loaded_by"] == "parser" and r["priority"] in ("High", "VeryHigh")]
    S["parser_blocking_like"] = {"loads": len(pb), "sites": len({r["site"] for r in pb}), "tracking_sites": len({r["site"] for r in pb if r["category"] == "tracking"})}
    md += [f"Parser-inserted, high-priority ATS scripts in the top frame (likely render-blocking): {len(pb)} loads on {S['parser_blocking_like']['sites']} sites ({S['parser_blocking_like']['tracking_sites']} sites for tracking).", ""]

    # --- T4 who loads
    md += ["## 4. Who loads them", ""]
    S["who"] = {}
    for cat in ("tracking", "ads"):
        c = by(cat, "loader_kind")
        tot = sum(c.values())
        S["who"][cat] = dict(c)
        md += [f"**{cat}**", "", table([(k, v, f"{pct(v, tot)}%") for k, v in c.most_common()], ["loader", "loads", "share"]), ""]
    depth = collections.Counter(r["chain_depth"] for r in rows if r["rtype"] == "Script" and r["frame"] == "top")
    S["chain_depth_top"] = dict(depth)
    md += ["Chain depth (top frame; 1 = referenced from the page itself, 2 = loaded by a script the page referenced, ...):", "",
           table(sorted(depth.items(), key=lambda x: int(x[0])), ["depth", "loads"]), ""]
    fr = collections.Counter((r["category"], r["frame"]) for r in rows if r["rtype"] == "Script")
    S["frame"] = {f"{k[0]}|{k[1]}": v for k, v in fr.items()}
    md += ["Frame: " + ", ".join(f"{k[0]}/{k[1]}={v}" for k, v in sorted(fr.items())), ""]

    # --- T5 what they attach to
    md += ["## 5. What ATS scripts attach to (top-frame + iframe hooks, per script load)", ""]
    S["attach"] = {}
    att_rows = []
    for cat in ("tracking", "ads"):
        rs = [r for r in rows if r["category"] == cat and r["rtype"] == "Script"]
        n = len(rs) or 1
        d = {
            "inserts_elements": pct(sum(1 for r in rs if int(r["inserted_elements"]) > 0), n),
            "inserts_resources": pct(sum(1 for r in rs if int(r["inserted_resources"]) > 0), n),
            "owns_visible_area": pct(sum(1 for r in rs if int(r["visible_area"]) > 0), n),
            "owns_above_fold": pct(sum(1 for r in rs if int(r["visible_above_fold"]) > 0), n),
            "adds_listeners": pct(sum(1 for r in rs if int(r["n_listener_kinds"]) > 0), n),
            "network_sinks": pct(sum(1 for r in rs if int(r["net_sinks"]) > 0), n),
            "sendBeacon": pct(sum(1 for r in rs if int(r["beacons"]) > 0), n),
            "sets_cookies": pct(sum(1 for r in rs if int(r["cookie_set"]) > 0), n),
            "uses_storage": pct(sum(1 for r in rs if int(r["storage"]) > 0), n),
            "fingerprint_apis": pct(sum(1 for r in rs if r["fp"]), n),
            "defines_watched_global": pct(sum(1 for r in rs if r["globals_written"]), n),
            "has_non_ats_consumer": pct(sum(1 for r in rs if r["consumers_non_ats"]), n),
        }
        S["attach"][cat] = d
        att_rows.append(d)
    keys = list(S["attach"]["tracking"].keys())
    md += [table([(k, f"{S['attach']['tracking'][k]}%", f"{S['attach']['ads'][k]}%") for k in keys], ["behaviour", "tracking scripts", "ads scripts"]), ""]
    lis = collections.Counter()
    for r in rows:
        if r["category"] == "tracking" and r["rtype"] == "Script":
            for x in r["listeners"].split():
                lis[x] += 1
    S["tracking_listener_kinds"] = lis.most_common(20)
    md += ["Most common listeners added by tracking scripts (event@target): " + ", ".join(f"`{k}` {v}" for k, v in lis.most_common(14)), ""]

    # --- T6 dependencies
    md += ["## 6. Who depends on ATS globals (dependency edges, probing scripts excluded)", ""]
    ne = [e for e in edges if e["probe"] == "0" and e["consumer_kind"] not in ("ats", "tag_manager")]
    sites_dep = {e["site"] for e in ne}
    S["deps"] = {"sites_with_non_ats_consumer": len(sites_dep & okset), "share": pct(len(sites_dep & okset), len(ok))}
    gk = collections.Counter((e["global"]) for e in {(e["site"], e["global"]): e for e in ne}.values())
    ck = collections.Counter(e["consumer_kind"] for e in ne)
    kinds = collections.Counter(e["kind"] for e in ne)
    before = sum(1 for e in ne if e["before_defined"].lower() == "true")
    S["deps"].update({"globals_by_sites": gk.most_common(20), "consumer_kind": dict(ck), "edge_kind": dict(kinds), "read_before_defined_share": pct(before, len(ne))})
    md += [f"- sites where a non-ATS script reads/calls an ATS global: {len(sites_dep & okset)} ({S['deps']['share']}% of usable)",
           f"- consumer kind: {dict(ck)}",
           f"- reads/calls before the ATS script defined the global (queue/stub pattern): {S['deps']['read_before_defined_share']}% of edges", "",
           table([(g, n) for g, n in gk.most_common(15)], ["global", "sites with non-ATS consumer"]), ""]
    ph = collections.Counter(e["phase"] for e in ne)
    S["deps"]["phase"] = dict(ph)
    md += ["When non-ATS code first touches an ATS global: " + ", ".join(f"{k}={v}" for k, v in ph.most_common()), ""]
    # slack between tracking script arrival and first non-ATS use of the globals it defines
    slack = []
    for r in rows:
        if r["category"] == "tracking" and r["rtype"] == "Script" and r["first_consumer_read"] not in ("", None):
            slack.append(num(r["first_consumer_read"]) - num(r["t_request"]))
    S["deps"]["slack_ms_first_consumer_minus_request"] = q(slack)
    md += [f"Slack = (first non-ATS use of a global the tracking script defines) − (tracking script request): {S['deps']['slack_ms_first_consumer_minus_request']} (negative: page code touches the API before the script is even requested)", ""]

    # --- T7 breakage under blocking
    bl = [f for f in ok if f.get("block", {}).get("status") == "ok"]
    if bl:
        coll = [f for f in bl if f["block"]["collateral_area_frac"] >= 0.02]
        errs = [f for f in bl if f["block"]["n_new_errors"] > 0]
        fk = collections.Counter(e["file_kind"] for f in bl for e in f["block"]["new_errors"])
        named = collections.Counter(e["names_ats_global"] for f in bl for e in f["block"]["new_errors"] if e["names_ats_global"])
        etype = collections.Counter(e.get("error_type") for f in bl for e in f["block"]["new_errors"])
        undef = collections.Counter(e.get("undefined_name") for f in bl for e in f["block"]["new_errors"] if e.get("undefined_name"))
        chains = [c for f in bl for c in f["block"].get("cause_chains", [])]
        S["block"] = {"sites": len(bl), "collateral_ge_2pct": len(coll), "new_errors": len(errs),
                      "collateral_area_frac": q([f["block"]["collateral_area_frac"] for f in bl]),
                      "error_file_kind": dict(fk), "error_type": dict(etype), "undefined_names": undef.most_common(30), "errors_naming_ats_global": dict(named),
                      "sites_with_cause_chain": len({f["site"] for f in bl if f["block"].get("cause_chains")}),
                      "cause_chain_writer_blocked": sum(1 for c in chains if c["writer_blocked"])}
        md += ["## 7. What breaks when ATS is blocked (blocking lists without their exceptions)", "",
               f"- sites compared: {len(bl)}; non-ATS visible area lost ≥2%: {len(coll)} ({pct(len(coll), len(bl))}%); new JS errors: {len(errs)} ({pct(len(errs), len(bl))}%)",
               f"- where new errors are thrown: {dict(fk)}",
               f"- errors whose message names an ATS global: {dict(named)}",
               f"- error types: {dict(etype)}",
               f"- most common missing names (`X is not defined` / reading 'X' / X is not a function): {undef.most_common(15)}",
               f"- sites where a lost element's owner script consumed an ATS global (instrumented cause chain): {S['block']['sites_with_cause_chain']}", ""]
        ex = []
        for f in sorted(bl, key=lambda f: -f["block"]["collateral_area_frac"])[:12]:
            c = (f["block"].get("cause_chains") or [{}])[0]
            e = (f["block"]["new_errors"] or [{}])[0]
            ex.append((f["site"], f["block"]["collateral_area_frac"], f["block"]["n_new_errors"], (e.get("msg") or "")[:60].replace("|", "/"), f"{c.get('owner','')[:40]} → {c.get('global','')}" if c else ""))
        md += [table(ex, ["site", "lost area", "new errors", "first new error", "cause chain"]), ""]

    # --- T8 extension vs CDP
    ex = [f for f in ok if f.get("ext", {}).get("status") == "ok" and "ats_scripts_cdp" in f["ext"]]
    if ex:
        s_cdp = sum(f["ext"]["ats_scripts_cdp"] for f in ex)
        s_ext = sum(f["ext"]["ats_scripts_ext"] for f in ex)
        s_both = sum(f["ext"]["ats_scripts_both"] for f in ex)
        loads = sum(f["ext"]["ats_script_loads"] for f in ex)
        hooks_loader = sum(f["ext"]["ats_loader_from_hooks"] for f in ex)
        cdp_loads = sum(f["attribution"]["ats_loads"] for f in ex)
        cdp_known = sum(f["attribution"]["cdp_initiator_known"] for f in ex)
        cdp_hooks = sum(f["attribution"]["hooks_insert_seen"] for f in ex)
        d_ext = sum(f["ext"]["dep_edges"] for f in ex); d_cdp = sum(f["ext"]["dep_edges_cdp"] for f in ex); d_both = sum(f["ext"]["dep_edges_both"] for f in ex)
        early_ext = sum(1 for f in ex if f["ext"]["hooks"] and f["ext"]["hooks"]["scripts_in_dom_at_install"] == 0)
        early_cdp = sum(1 for f in ex if f.get("hooks") and f["hooks"]["scripts_in_dom_at_install"] == 0)
        S["ext_vs_cdp"] = {"sites": len(ex), "ats_scripts_cdp": s_cdp, "ats_scripts_ext": s_ext, "ats_scripts_both": s_both,
                           "ext_loader_known_via_hooks": pct(hooks_loader, loads), "cdp_loader_known_via_initiator": pct(cdp_known, cdp_loads),
                           "cdp_run_hooks_insert_seen": pct(cdp_hooks, cdp_loads),
                           "dep_edges": {"ext": d_ext, "cdp": d_cdp, "both": d_both},
                           "hooks_before_first_script": {"ext": pct(early_ext, len(ex)), "cdp": pct(early_cdp, len(ex))}}
        md += ["## 8. Extension vs. instrumented browser (same hooks; separate visits)", "",
               table([
                   ("ATS script/frame URLs seen", s_cdp, s_ext, f"overlap {s_both}"),
                   ("loader script of an ATS load identified", f"{pct(cdp_known, cdp_loads)}% (initiator stack, async parents)", f"{pct(hooks_loader, loads)}% (hook saw the insert)", f"hooks alone in cdp run: {pct(cdp_hooks, cdp_loads)}%"),
                   ("dependency edges (global, consumer)", d_cdp, d_ext, f"overlap {d_both}"),
                   ("hooks installed before any page script", f"{pct(early_cdp, len(ex))}%", f"{pct(early_ext, len(ex))}%", ""),
               ], ["signal", "cdp", "extension", "note"]), ""]

    # --- T9 coverage
    cov = [(num(r["cov_called"]), num(r["cov_fns"])) for r in rows if r["rtype"] == "Script" and r["cov_fns"] not in ("", None) and num(r["cov_fns"])]
    if cov:
        fr_ = [c / f for c, f in cov if f]
        S["coverage_called_fraction"] = q(fr_)
        md += ["## 9. Function-level coverage of ATS scripts (CDP precise coverage)", "", f"fraction of an ATS script's functions that ran during the visit: {S['coverage_called_fraction']}", ""]

    # --- T10 LOO
    if a.loo and Path(a.loo).exists():
        L = [json.loads(p.read_text()) for p in Path(a.loo).glob("*.json")]
        L = [x for x in L if "baseline" in x]
        cul = [x for x in L if x.get("culprit")]
        bymap = {f["site"]: f for f in facts}
        agree = 0
        for x in cul:
            f = bymap.get(x["site"], {})
            ch = f.get("block", {}).get("cause_chains", [])
            if any(x["culprit"] in (c.get("writer") or "") for c in ch):
                agree += 1
        S["loo"] = {"sites": len(L), "culprit_found": len(cul), "single_host_restores": pct(len(cul), len(L)),
                    "culprit_matches_instrumented_chain": agree, "culprits": collections.Counter(x["culprit"] for x in cul).most_common(15)}
        md += ["## 10. Leave-one-out causal test", "",
               f"- sites tested: {len(L)}; one released host restores ≥2% area: {len(cul)} ({pct(len(cul), len(L))}%)",
               f"- culprit host is the writer in an instrumented cause chain: {agree}/{len(cul)}", "",
               table(S["loo"]["culprits"], ["culprit host", "sites"]), ""]

    (an / "summary.json").write_text(json.dumps(S, indent=1, ensure_ascii=False))
    (an / "summary.md").write_text("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
