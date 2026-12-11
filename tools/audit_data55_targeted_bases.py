"""Read-only DATA55 focused inventory, using unchanged DATA54 fixture projections."""
import argparse
import json
from pathlib import Path

from tools.audit_data54_logistics import run
from rec06_base_research_model import load_rec06
from data26a_housing_evidence_model import project_housing_evidence
from city_research_round2 import load_round2, coworking_references

BASES = ("selestat", "saverne")


def focused(report, rec06, coworking, housing):
    if not set(BASES) <= set(report["comparison_bases"]):
        raise ValueError("Both DATA55 bases must be included in comparison")
    rows = {}
    for base in BASES:
        row = report["by_base"][base]
        queue = []
        for task in report["research_queue"]:
            occurrences = [o for o in task["occurrences"] if o["base_id"] == base]
            if occurrences:
                queue.append({**task, "occurrences": occurrences})
        monthly = housing["monthly_offers"]["records_by_base"].get(base, [])
        rows[base] = {
            "coverage": row,
            "directed_gaps": len(queue),
            "research_queue": queue,
            "rec06_housing_count": sum(r["base_id"] == base for r in rec06["housing"]),
            "rec06_urban_count": sum(r["base_id"] == base for r in rec06["urban"]),
            "coworking_reference": coworking.get(base),
            "housing_candidates": len(housing["candidates"]["by_base"].get(base, [])),
            "monthly_qualified": sum(r["evidence_state"] == "qualified" for r in monthly),
            "monthly_preliminary": sum(r["evidence_state"] == "preliminary" for r in monthly),
        }
    return {"scope": report["scope"], "priorities": report["priorities"],
            "comparison_bases": report["comparison_bases"],
            "valid_for_2027": False, "bases": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--expanded", action="store_true")
    scope.add_argument("--scope-json", type=Path)
    args = parser.parse_args()
    items = json.loads(args.scope_json.read_text(encoding="utf-8")) if args.scope_json else None
    report = run(items, fixed_bases=True, expanded=args.expanded)
    print(json.dumps(focused(report, load_rec06(), coworking_references(load_round2()),
                             project_housing_evidence()),
                     ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
