"""Read-only gap inventory using the exact coverage page projection."""
import argparse
import json
from ux132_research_coverage_model import build_coverage_view
from ux133a_coverage_model import scope_rail, rail_pending_state
from rec06_base_research_model import current_projection_options
from rec10_recommendation_policy import usable_time, select_integral_option, time_evidence_disputed
from tools.audit_rec12_recommendations import MUST, INTERESTED

BASES = ("esch", "namur", "arlon", "liege", "trier")

def report(view, destinations):
    ids = tuple(destinations)
    if not ids or len(ids) != len(set(ids)):
        raise ValueError("Provide distinct destination IDs")
    if not set(ids) <= {r["id"] for r in view["destinations"]}:
        raise ValueError("Unknown destination ID")
    if not set(BASES) <= {r["id"] for r in view["bases"]}:
        raise ValueError("Missing target base")
    scoped = scope_rail(view, BASES, ids)
    expected = {(base, dest) for base in BASES for dest in ids}
    if set(scoped["pairs"]) != expected:
        raise ValueError("Incomplete directed matrix")
    result = []
    for row in scoped["bases"]:
        cells = []
        for (base, dest), pair in sorted(scoped["pairs"].items()):
            if base != row["id"]:
                continue
            cell = pair["cell"]
            extra = cell.get("rec06_reference") or {}
            usable = usable_time(cell)
            integral = select_integral_option(cell)
            cells.append({"destination_id": dest, "category": cell["category"],
                          "usable_rail": usable,
                          "integral_option": integral is not None,
                          "integral_source_url": integral[1].get("source_url") if integral else None,
                          "disputed": time_evidence_disputed(cell),
                          "pending_state": rail_pending_state(cell),
                          "display_min": cell.get("display_min"),
                          "display_basis": cell.get("display_basis"),
                          "selected_source_url": cell.get("source_url"),
                          "attached_rec06_source_url": extra.get("source_url"),
                          "attached_rec06_status": (extra.get("source_crosscheck") or {}).get("status"),
                          "attached_rec06_kind": extra.get("kind"),
                          "attached_rec06": bool(extra),
                          "status": cell.get("status")})
        # 8/14 target generalized to 4/7 of the actual eligible denominator.
        target = (4 * row["eligible"] + 6) // 7 if row["eligible"] else None
        result.append({**row, "target_timed": target,
                       "additional_needed": max(0, target - row["timed"]) if target is not None else None,
                       "disputed_timed_count": sum(c["category"] in ("historical", "reference_only") and c["disputed"] for c in cells),
                       "integral_option_count": sum(c["integral_option"] for c in cells),
                       "usable_rail_count": sum(c["usable_rail"] for c in cells),
                       "cells": cells})
    return {"destination_ids": sorted(ids), "global": scoped["global"],
            "bases": result, "read_only": True}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--destinations", nargs="+", help="Exact public catalog IDs for the selected scope")
    args = parser.parse_args()
    view = build_coverage_view(projection_options=current_projection_options())
    scopes = {"catalog": [r["id"] for r in view["destinations"]],
              "rec12_example": [*MUST, *INTERESTED]}
    if args.destinations is not None:
        # Explicit scope is local-only; do not add it to public CI logs.
        scopes = {"explicit": args.destinations}
    for name, ids in scopes.items():
        print("DATA50B2", name, json.dumps(report(view, ids), ensure_ascii=False))

if __name__ == "__main__":
    main()
