"""DATA40A: read-only catalog-wide REC10 and documentary coverage measurement."""
import argparse
import json
from collections import Counter
from pathlib import Path

from base_recommendation_model import recommend_bases
from base_research_expanded_model import load_research
from data24_coverage_model import rail_coverage
from data25_priority_rail_model import RESEARCH_BASE_IDS
from rec06_base_research_model import current_projection_options
from recommendation_scope_model import confirm_scope
from tools.audit_rec11_evidence import inventory, read
from trip01_supplemental_discovery import build_exploration_discovery
from ux502_destination_interests_model import empty_interests, set_interest


def measure(*, include_diagnostics=False, include_candidate_audit=False,
            audit_must_visit=(), audit_preferred_bases=()):
    discovery = build_exploration_discovery()
    research = load_research(include_candidates=True)
    names = {d["id"]: d["name"] for d in discovery["destinations"]}
    countries = {d["id"]: d["country"] for d in discovery["destinations"]}
    base_names = {b["id"]: b["name"] for b in research["cities"]}
    ids = list(names)
    priority = read("data39a_documentary_recovery_2026_11.json")["scope"]
    assert set(priority) <= set(ids)
    options = current_projection_options()

    def project(scope_ids, must_visit=()):
        wishes = empty_interests()
        for d in scope_ids:
            wishes = set_interest(wishes, d, "must_visit" if d in must_visit else "interested", discovery)
        result = recommend_bases(wishes, confirm_scope(wishes, scope_ids, discovery),
                                 discovery=discovery, research=research,
                                 projection_options=options)
        return {c["base_id"]: c for c in result["candidates"]}

    cities = project(ids)
    basket = project(priority)
    expected = {(b,d) for b in base_names for d in ids}
    assert set(cities) == set(basket) == set(base_names)
    rows = []
    for item in inventory(cities):
        b,d = item["base_id"], item["destination_id"]
        q = cities[b]["qualification"]
        cell = cities[b]["evidence"][d]
        row = {"base_id":b, "destination_id":d, "documented":d not in q["gap_ids"],
               "usable":d in q["rail_ids"] or d in q["local_ids"] or d in q["integral_other_minutes"],
               "outcome":item["legacy_outcome"],"level":item["level"],"rail_category":cell["category"],
               "near":d in q["short_ids"] or d in q["local_ids"],
               "minutes":(item["selected"] or {}).get("minutes")}
        if include_diagnostics:
            row["diagnostic_flags"] = item["diagnostic_flags"]
        assert row["usable"] == item["purposes"]["indicative_planning"]
        if d in priority:
            other = basket[b]["qualification"]
            assert cell == basket[b]["evidence"][d]
            assert row["documented"] == (d not in other["gap_ids"])
            assert row["usable"] == (d in other["rail_ids"] or d in other["local_ids"] or d in other["integral_other_minutes"])
        rows.append(row)
    assert len(rows) == len(expected) == len({(r["base_id"],r["destination_id"]) for r in rows})
    assert {(r["base_id"],r["destination_id"]) for r in rows} == expected

    def aggregate(items):
        outcomes = Counter(r["outcome"] for r in items)
        categories = Counter(r["rail_category"] for r in items)
        return {"total":len(items), "documented":sum(r["documented"] for r in items),
                "usable":sum(r["usable"] for r in items), "near":sum(r["near"] for r in items),
                "local":outcomes["local"], "nonrail":outcomes["nonrail"],
                "timed_rail":categories["historical"]+categories["reference_only"],
                "outcomes":dict(outcomes),
                "levels":dict(Counter(r["level"] for r in items))}
    full = aggregate(rows)
    prioritized = aggregate([r for r in rows if r["destination_id"] in priority])
    rest = aggregate([r for r in rows if r["destination_id"] not in priority])
    assert prioritized["total"] == len(base_names)*len(priority)
    for k in ("total","documented","usable","near","local","nonrail","timed_rail"):
        assert full[k] == prioritized[k]+rest[k]
    rail_live = rail_coverage(research=research,discovery=discovery,projection_options=options)["global"]
    rail_default = rail_coverage(research=research,discovery=discovery)["global"]
    assert rail_live["timed"] == full["timed_rail"]
    assert rail_live["local"] == full["local"]
    by_base = []
    for b in sorted(cities):
        subset = [r for r in rows if r["base_id"]==b]
        by_base.append({"id":b,"name":base_names[b],**aggregate(subset),
                        "priority_usable":basket[b]["qualification"]["assessed"]["numerator"],
                        "outside_priority_missing":[r["destination_id"] for r in subset if r["destination_id"] not in priority and not r["usable"]]})
    by_destination = []
    for d in sorted(ids):
        subset = [r for r in rows if r["destination_id"]==d]
        by_destination.append({"id":d,"name":names[d],"country":countries[d],"priority":d in priority,
                               **aggregate(subset),
                               "missing_bases":[r["base_id"] for r in subset if not r["usable"]]})
    priority_bases = aggregate([r for r in rows if r["base_id"] in RESEARCH_BASE_IDS])
    assert sum(b["usable"] for b in by_base) == sum(d["usable"] for d in by_destination) == full["usable"]
    report = {"global":full,"priority_destinations":prioritized,"other_destinations":rest,
            "five_research_bases":priority_bases,"rail_documentary_live":rail_live,
            "rail_documentary_without_rec06":rail_default,
            "base_count":len(cities),"destination_count":len(ids),
            "bases":by_base,"destinations":by_destination,"pairs":rows}
    if include_candidate_audit:
        from tools.candidate_coverage_audit import audit_candidates
        if (len(set(audit_must_visit)) != len(audit_must_visit)
                or not set(audit_must_visit) <= set(priority)):
            raise ValueError("Invalid DATA46B mandatory destinations")
        assessed = project(priority, audit_must_visit) if audit_must_visit else basket
        audit = audit_candidates(assessed, priority, research,
                                 preferred_bases=audit_preferred_bases,
                                 rec06_overlay=options.get("rec06_overlay"),
                                 must_visit_ids=audit_must_visit)
        audit["must_visit_ids"] = sorted(audit_must_visit)
        if audit["unresolved_pairs"] != prioritized["total"] - prioritized["usable"]:
            raise ValueError("DATA46B and DATA40A coverage mismatch")
        report["candidate_audit"] = audit
    return report


def priority_gap_inventory(report, *, preferred_bases=(), preferred_destinations=()):
    """Advisory worklist from measured REC10/REC11, never a recommendation rank.

    Explicit preferences order the queue without dropping other gaps.
    Diagnostics come from measure(include_diagnostics=True).
    """
    priority = {d["id"] for d in report["destinations"] if d["priority"]}
    bases = {b["id"]: b for b in report["bases"]}
    preferred_bases = tuple(preferred_bases)
    preferred_destinations = tuple(preferred_destinations)
    if (len(set(preferred_bases)) != len(preferred_bases)
            or len(set(preferred_destinations)) != len(preferred_destinations)
            or not set(preferred_bases) <= bases.keys()
            or not set(preferred_destinations) <= priority):
        raise ValueError("invalid research preferences")
    rows = [r for r in report["pairs"] if r["destination_id"] in priority]
    total = len(rows)
    actual = {(r["base_id"], r["destination_id"]) for r in rows}
    expected = {(b, d) for b in bases for d in priority}
    if len(actual) != total or actual != expected:
        raise ValueError("incomplete or duplicate priority inventory")
    usable = sum(r["usable"] for r in rows)
    if (total, usable) != (report["priority_destinations"]["total"],
                           report["priority_destinations"]["usable"]):
        raise ValueError("priority coverage mismatch")
    per_base = Counter(r["base_id"] for r in rows if r["usable"])
    if any(b["priority_usable"] != per_base[ident] for ident, b in bases.items()):
        raise ValueError("priority base coverage mismatch")
    base_order = {b: i for i, b in enumerate(preferred_bases)}
    destination_order = {d: i for i, d in enumerate(preferred_destinations)}
    gaps = sorted((r for r in rows if not r["usable"]),
                  key=lambda r: (base_order.get(r["base_id"], len(base_order)),
                                 destination_order.get(r["destination_id"], len(destination_order)),
                                 r["documented"], per_base[r["base_id"]],
                                 r["base_id"], r["destination_id"]))
    goal = (4 * total + 4) // 5
    return {"total": total, "usable": usable, "missing": len(gaps),
            "goal_80_percent": goal, "remaining_to_goal": max(0, goal - usable),
            "preferred_bases": list(preferred_bases),
            "preferred_destinations": list(preferred_destinations),
            "by_outcome": dict(Counter(r["outcome"] for r in gaps)),
            "gaps": gaps}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prefer-base", action="append", default=[])
    parser.add_argument("--prefer-destination", action="append", default=[])
    parser.add_argument("--research-opportunities", action="store_true",
                        help="include offline DATA45B research advice")
    parser.add_argument("--candidate-audit", action="store_true",
                        help="include DATA46B audit of all candidate bases")
    parser.add_argument("--audit-must-visit", action="append", default=[],
                        help="explicit mandatory destination within the priority basket")
    args = parser.parse_args(argv)
    if args.audit_must_visit and not args.candidate_audit:
        parser.error("--audit-must-visit requires --candidate-audit")
    if args.candidate_audit and args.research_opportunities:
        parser.error("Run DATA46B uniform screening separately from DATA45B selective research")
    report = (measure(include_diagnostics=True, include_candidate_audit=True,
                      audit_must_visit=args.audit_must_visit,
                      audit_preferred_bases=args.prefer_base)
              if args.candidate_audit else measure(include_diagnostics=True))
    audit = report.pop("candidate_audit", None)
    if audit is not None:
        Path("data46b-candidate-audit.json").write_text(
            json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("DATA46B_SUMMARY", json.dumps({k: v for k, v in audit.items() if k != "bases"},
                                           ensure_ascii=False))
        for row in audit["bases"]:
            print("DATA46B_BASE", json.dumps({k: v for k, v in row.items()
                                               if k != "comparisons"}, ensure_ascii=False))
    gaps = priority_gap_inventory(report, preferred_bases=args.prefer_base,
                                  preferred_destinations=args.prefer_destination)
    Path("data40a-catalog-coverage.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    if args.research_opportunities:
        from rec06_base_research_model import load_rec06
        from tools.research_opportunities import research_report
        priority = {d["id"] for d in report["destinations"] if d["priority"]}
        advice = research_report(gaps, load_rec06()["by_pair"],
                                 priority_pairs=[row for row in report["pairs"] if row["destination_id"] in priority])
        Path("data45b-research-opportunities.json").write_text(
            json.dumps(advice, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("DATA45B_RESEARCH", json.dumps(advice["summary"], ensure_ascii=False))
    print("DATA44C_PRIORITY_GAPS", json.dumps(gaps, ensure_ascii=False))
    print("DATA40A_GLOBAL",json.dumps({k:v for k,v in report.items() if k not in ("bases","destinations","pairs")},ensure_ascii=False))
    for b in report["bases"]:
        print("DATA40A_BASE",json.dumps(b,ensure_ascii=False))
    for d in report["destinations"]:
        print("DATA40A_DESTINATION",json.dumps(d,ensure_ascii=False))


if __name__ == "__main__":
    main()
