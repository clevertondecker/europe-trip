"""DATA40A: read-only catalog-wide REC10 and documentary coverage measurement."""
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


def measure():
    discovery = build_exploration_discovery()
    research = load_research(include_candidates=True)
    names = {d["id"]: d["name"] for d in discovery["destinations"]}
    countries = {d["id"]: d["country"] for d in discovery["destinations"]}
    base_names = {b["id"]: b["name"] for b in research["cities"]}
    ids = list(names)
    priority = read("data39a_documentary_recovery_2026_11.json")["scope"]
    assert set(priority) <= set(ids)
    options = current_projection_options()

    def project(scope_ids):
        wishes = empty_interests()
        for d in scope_ids:
            wishes = set_interest(wishes, d, "interested", discovery)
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
    return {"global":full,"priority_destinations":prioritized,"other_destinations":rest,
            "five_research_bases":priority_bases,"rail_documentary_live":rail_live,
            "rail_documentary_without_rec06":rail_default,
            "base_count":len(cities),"destination_count":len(ids),
            "bases":by_base,"destinations":by_destination,"pairs":rows}


def priority_gap_inventory(report):
    """Research worklist from the measured REC10/REC11 selection, not REC06 absence.

    Documented but unusable pairs remain visible for reconciliation. The queue
    is advisory, not a new recommendation or automatic admission policy.
    """
    priority = {d["id"] for d in report["destinations"] if d["priority"]}
    bases = {b["id"]: b for b in report["bases"]}
    rows = [r for r in report["pairs"] if r["destination_id"] in priority]
    total = len(rows)
    if total != len(bases) * len(priority) or len({
        (r["base_id"], r["destination_id"]) for r in rows
    }) != total or { (r["base_id"], r["destination_id"]) for r in rows } != {
        (b, d) for b in bases for d in priority
    }:
        raise ValueError("incomplete priority inventory")
    usable = sum(r["usable"] for r in rows)
    if (total, usable) != (report["priority_destinations"]["total"],
                           report["priority_destinations"]["usable"]):
        raise ValueError("priority coverage mismatch")
    gaps = sorted((r for r in rows if not r["usable"]),
                  key=lambda r: (r["documented"], bases[r["base_id"]]["priority_usable"],
                                 r["base_id"], r["destination_id"]))
    goal = (4 * total + 4) // 5
    return {"total": total, "usable": usable, "missing": len(gaps),
            "goal_80_percent": goal, "remaining_to_goal": max(0, goal - usable),
            "by_outcome": dict(Counter(r["outcome"] for r in gaps)),
            "gaps": gaps}


if __name__ == "__main__":
    report = measure()
    Path("data40a-catalog-coverage.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("DATA44C_PRIORITY_GAPS", json.dumps(priority_gap_inventory(report), ensure_ascii=False))
    print("DATA40A_GLOBAL",json.dumps({k:v for k,v in report.items() if k not in ("bases","destinations","pairs")},ensure_ascii=False))
    for b in report["bases"]:
        print("DATA40A_BASE",json.dumps(b,ensure_ascii=False))
    for d in report["destinations"]:
        print("DATA40A_DESTINATION",json.dumps(d,ensure_ascii=False))
