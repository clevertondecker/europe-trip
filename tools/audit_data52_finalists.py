"""DATA52: read-only public REC12 fixture; no external calls or plan edits."""
import argparse
from collections import defaultdict
import json
import subprocess

from base_research_expanded_model import load_research
from city_research_round2 import load_round2, coworking_alternatives
from rec08_economic_comparison_model import project_economics, load_economic_sources
from log01d_fare_planning_model import project_fare_planning, common_fare_scope
from practical_trip_comparison_model import common_baskets, read_internal_evidence
from tools.audit_data51a_decision_readiness import run_audit, encode
from tools.audit_data51c1_directed_logistics import (
    ROOT, DEFAULT_LEDGER, bilateral_report, pair, qualified, ledger_state,
    admission_catalog, admission_path,
)
from tools.audit_data51c2a_practical_trip_readiness import audit
from data52_research_manifest import load_manifest, count_status

BASES = ("strasbourg", "mulhouse")
# Anonymous synthetic stay matching the dates shown in the requested comparison.
# This is NOT the private TripPlan or its 15 selected destinations.
STAY = {"departure_date": "2027-09-19", "italy_days": 0, "total_days": 60}


def pending_pairs(rows, ledger, catalog, data52_attempts=()):
    """One directed research candidate per canonical pair, never an admission."""
    ledger_state(ledger)
    history = defaultdict(list)
    for attempt in ledger["attempts"]:
        history[pair(attempt["origin_id"], attempt["destination_id"])].append(attempt)
    for attempt in data52_attempts:
        history[pair(attempt["origin_id"], attempt["destination_id"])].append(attempt)
    pending = {}
    for row in rows:
        for cell in row["destinations"]:
            if cell["local"]:
                continue
            for role in ("outbound", "inbound"):
                ref = cell[role]
                if qualified(ref):
                    continue
                key = pair(ref["origin_id"], ref["destination_id"])
                previous = history[key]
                entry = pending.setdefault(key, {
                    "origin_id": key[0], "destination_id": key[1],
                    "occurrences": [], "prior_attempts": previous,
                    "admission": admission_path(key, catalog),
                    "requires_new_strategy": bool(previous),
                })
                entry["occurrences"].append({
                    "base_id": row["base_id"], "destination_id": cell["destination_id"],
                    "role": role, "mandatory": cell["mandatory"],
                })
    return sorted(pending.values(), key=lambda x: (
        not any(o["mandatory"] for o in x["occurrences"]),
        -len(x["occurrences"]),
        not any(o["role"] == "inbound" for o in x["occurrences"]),
        bool(x["prior_attempts"]), x["origin_id"], x["destination_id"],
    ))


def run(*, revision, paris_mandatory=False):
    source = run_audit(revision=revision, paris_mandatory=paris_mandatory)
    ledger = json.loads(DEFAULT_LEDGER.read_text(encoding="utf-8"))
    manifest = load_manifest()
    selected, contexts = read_internal_evidence()
    documentary = [r for r in bilateral_report(source) if r["base_id"] in BASES]
    practical = audit(source, selected=selected, contexts=contexts, ledger=ledger)
    practical_rows = [r for r in practical["rows"] if r["base_id"] in BASES]
    research = load_research(include_candidates=True)
    sources = load_economic_sources(research)
    priorities = source["scope"]["priorities"]
    economic = project_economics(BASES, sorted(priorities), research=research,
                                plan=STAY, sources=sources)
    fare = project_fare_planning(economic)
    screening = {r["base_id"]: r["economics_and_stay"]
                 for r in source["screening"]["bases"]}
    cities = {}
    round2 = load_round2()
    for row in documentary:
        base = row["base_id"]
        practical_row = next(r for r in practical_rows if r["base_id"] == base)
        e = economic["cities"][base]
        f = fare["cities"][base]
        housing = e["housing"]
        cities[base] = {
            "documentary": {k: row[k] for k in (
                "nonlocal", "local", "outbound_qualified", "inbound_qualified",
                "bilateral_qualified", "mandatory_nonlocal", "mandatory_bilateral",
                "semantic_review_candidates")},
            "practical": practical_row["coverage"],
            "logistics_details": practical_row["destinations"],
            "fare_status": {d: v["status"] for d, v in f["visits"].items()},
            "fare_details": f["visits"],
            "housing": {
                "monthly_applicable_records": [r for r in housing["monthly_references"]
                                               if r["stay_terms"]["applicable"]],
                "monthly_reference_groups": housing["monthly_reference_groups"],
                "rec06_applicable_records": [r for r in housing["rec06_listings"]
                                              if r["housing_monthly_terms"]["applicable"]],
                "same_window_observations": housing["same_window_observations"],
                "screening_reference_count_separate_window": screening[base]["housing_price_reference_count"],
            },
            "routine": {"coworking_reference": e["coworking_reference"],
                        "coworking_alternatives": coworking_alternatives(round2, base),
                        "dining_reference": e["dining_reference"], "urban": e["urban"],
                        "groceries_hypothesis": e["groceries_hypothesis"]},
            "documented_ranges_brl": e["documented_ranges_brl"],
            "missing_components": e["missing_components"],
        }
    return {"revision": revision, "scope": "anonymous_public_REC12",
            "paris_mandatory": paris_mandatory, "priorities": priorities,
            "stay": economic["basket"], "cities": cities,
            "common_logistics": common_baskets(practical_rows),
            "common_fares": common_fare_scope(fare["cities"]),
            "pending_documentary_pairs": pending_pairs(documentary, ledger, admission_catalog(), manifest["logistics_attempts"]),
            "research_accounting": count_status(),
            "research_inventory_complete": manifest["complete_attempt_inventory"],
            "official_plan_modified": False, "valid_for_2027": False,
            "limitations": [
                "Public REC12 fixture differs from the 15-destination private screenshot.",
                "Housing inventories overlap across producers; do not add their counts.",
                "Screening count uses the DATA51A window, not the synthetic DATA52 window.",
                "Practical effort is not a confirmed weekend itinerary.",
                "Indicative bilateral fares are not complete trip expenses or quotes.",
                "Queue is editorial; historical failed strategies must not be repeated."
            ]}


def summary(report):
    return {**{k: report[k] for k in ("revision", "scope", "paris_mandatory",
                                     "priorities", "stay", "limitations")},
            "cities": {b: {
                "documentary": c["documentary"], "practical": c["practical"],
                "fare_status": c["fare_status"],
                "housing_monthly_applicable_records": len(c["housing"]["monthly_applicable_records"]),
                "housing_rec06_applicable_records": len(c["housing"]["rec06_applicable_records"]),
                "housing_same_window_observations": len(c["housing"]["same_window_observations"]),
                "screening_reference_count_separate_window": c["housing"]["screening_reference_count_separate_window"],
                "missing_components": c["missing_components"],
                "coworking_late_alternatives": sum(r["late_work_compatible"] for r in c["routine"]["coworking_alternatives"]),
                } for b,c in report["cities"].items()},
            "common_fares": report["common_fares"],
            "pending_documentary_pairs": report["pending_documentary_pairs"],
            "research_accounting": report["research_accounting"],
            "research_inventory_complete": report["research_inventory_complete"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--format", choices=("summary", "json"), default="summary")
    parser.add_argument("--paris-mandatory", action="store_true")
    args = parser.parse_args()
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    report = run(revision=revision, paris_mandatory=args.paris_mandatory)
    print(encode(summary(report) if args.format == "summary" else report))


if __name__ == "__main__":
    main()
