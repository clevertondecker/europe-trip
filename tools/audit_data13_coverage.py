"""DATA 13 matrix coverage: report only displayable, sourced one-way minima.

Usage: python tools/audit_data13_coverage.py [--json]
The audit does not fetch network content or change datasets or TripPlan.
"""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dq32_macro_opportunities_model import opportunity_overview
from base_scenario_model import base_options
from rail_evidence_unified_model import load_rail_evidence
from tools.historical_catalog_snapshot import historical_audit_inputs

BASELINE_RESEARCHED = 227


def audit_coverage(*, catalog, legacy, include_regional=False):
    """Audit explicitly supplied snapshot inputs, never select production data implicitly."""
    if include_regional is not False:
        raise ValueError("DATA13 requires the historical 30×46 scope")
    rows = []
    origins = base_options()
    if not origins:
        raise AssertionError('No canonical bases found')
    destination_count = None
    rail = load_rail_evidence(legacy=legacy)
    for base in origins:
        v = opportunity_overview(base["id"], catalog=catalog, rail=rail)
        if destination_count is None:
            destination_count = v["registry_destinations"]
        assert v["registry_destinations"] == destination_count, "registry mismatch"
        data13_rows = [
            x for x in v["destinations"]
            if x.get("indicative_source_dataset") == "data13_directed_connectivity_2026_11"
        ]
        data25_rows = [
            x for x in v["destinations"]
            if x.get("indicative_source_dataset") == "data25_priority_rail_2026_11"
        ]
        data26c_rows = [
            x for x in v["destinations"]
            if x.get("indicative_source_dataset") == "data26c_priority_rail_2026_11"
        ]
        historical = v["rail_time_documented_count"]
        indicative = v["indicative_rail_reference_count"]
        local = len(v["local_destinations"])
        missing = v["unresearched_count"]
        assert historical + indicative + local + missing == destination_count
        assert local == 1
        rows.append({
            "base_id": base["id"], "base_name": base["name"],
            "historical": historical, "indicative": indicative,
            "new_data13_displayed": len(data13_rows),
            "new_data25_displayed": len(data25_rows),
            "new_data26c_displayed": len(data26c_rows),
            "unknown": missing, "local": local,
            "researched": historical + indicative,
            "coverage_pct": round(100*(historical+indicative)/(destination_count-local), 2),
        })
    assert len(rows) == len(origins)
    eligible_pairs = sum(destination_count - x['local'] for x in rows)
    target_researched = (eligible_pairs + 1) // 2
    researched = sum(x["researched"] for x in rows)
    new = sum(x["new_data13_displayed"] for x in rows)
    data25 = sum(x["new_data25_displayed"] for x in rows)
    data26c = sum(x["new_data26c_displayed"] for x in rows)
    unknown = sum(x["unknown"] for x in rows)
    assert researched + unknown == eligible_pairs
    assert researched - new - data25 - data26c == BASELINE_RESEARCHED, (
        "Historical coverage changed unexpectedly; investigate precedence")
    return {
        "scope": "historical_30_by_46_directed_pairs_oneway_2026_no_2027_guarantee",
        "base_count": len(rows),
        "destination_count": destination_count,
        "eligible_pairs": eligible_pairs,
        "historical_plus_indicative": researched,
        "new_displayed_data13": new,
        "new_displayed_data25": data25,
        "new_displayed_data26c": data26c,
        "previous_coverage": BASELINE_RESEARCHED,
        "unresearched": unknown,
        "coverage_pct": round(researched*100/eligible_pairs,2),
        "target_50pct": target_researched,
        "still_needed_for_50pct": max(0,target_researched-researched),
        "per_base": sorted(rows,key=lambda x:(-x["researched"],x["base_name"])),
        "coverage_is_not_accessibility_or_return_guarantee": True,
    }


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--json",action="store_true")
    args=parser.parse_args()
    report=audit_coverage(**historical_audit_inputs())
    if args.json:
        print(json.dumps(report,ensure_ascii=False,indent=2))
    else:
        print("DATA13_COVERAGE_AUDIT="+json.dumps(report,ensure_ascii=False))
