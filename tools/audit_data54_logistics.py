"""DATA54 read-only baseline: discovery and comparison gaps, exact directed pairs.

Run from repository root: python -m tools.audit_data54_logistics [--scope-json FILE]
Public REC12 by default. Explicit local input is never persisted or inferred.
"""
import argparse
from collections import Counter
import json
from pathlib import Path

from base_recommendation_model import recommend_bases
from base_research_expanded_model import load_research
from practical_trip_comparison_model import project_selected_logistics
from rec06_base_research_model import current_projection_options
from rec13a_discovery_model import project_discovery, GROUPS
from tools.audit_data51a_decision_readiness import public_scope
from tools.audit_rec13a_discovery import explicit_scope
from trip01_supplemental_discovery import build_exploration_discovery

FINALISTS = ("strasbourg", "mulhouse", "colmar", "metz", "selestat")
PRIORITY_GROUPS = ("recommended", "strong", "promising")
BASELINE_BASES = ("baden_baden", "belfort", "colmar", "dijon", "haguenau", "karlsruhe", "kehl", "metz", "mulhouse", "offenburg", "saint_louis", "saverne", "selestat", "strasbourg", "thionville")


def inventory(discovery, comparison_rows):
    """Keep occurrence denominators separate from deduplicated research pairs."""
    tasks = {}
    by_base = {}
    for base, row in discovery["by_base"].items():
        by_base[base] = {
            "group": row["group"], "outbound_total": row["scope_count"],
            "outbound_usable": row["assessed_count"],
            "outbound_mandatory_pending": row["mandatory_gap_count"],
        }

    def add(origin, destination, base, role, reason, mandatory, consumer):
        if origin == destination:
            raise ValueError("Local destination cannot be a directed research gap")
        key = (origin, destination)
        task = tasks.setdefault(key, {"origin_id": origin, "destination_id": destination,
                                      "occurrences": []})
        occurrence = {"base_id": base, "role": role, "reason": reason,
                      "mandatory": mandatory, "consumer": consumer}
        if occurrence not in task["occurrences"]:
            task["occurrences"].append(occurrence)

    for group in GROUPS:
        for base in discovery["groups"][group]:
            for gap in discovery["by_base"][base]["research_gaps"]:
                add(base, gap["destination_id"], base, "outbound", gap["reason"],
                    gap["mandatory"], "discovery")
    for row in comparison_rows:
        base = row["base_id"]
        cells = [c for c in row["destinations"] if c["state"] != "local"]
        if base not in by_base or "comparison_nonlocal" in by_base[base]:
            raise ValueError("Unexpected or duplicate comparison base")
        by_base[base].update({
            "comparison_nonlocal": len(cells),
            "inbound_classified": sum(c["inbound"]["state"] == "classified" for c in cells),
            "inbound_mandatory_total": sum(c["mandatory"] for c in cells),
            "inbound_mandatory_classified": sum(c["mandatory"] and c["inbound"]["state"] == "classified" for c in cells),
            "outbound_classified": sum(c["outbound"]["state"] == "classified" for c in cells),
            "bilateral_approximate": sum(c["state"] == "bilateral_approximate" for c in cells),
        })
        for c in cells:
            dest = c["destination_id"]
            for role, origin, target in (("outbound", base, dest), ("inbound", dest, base)):
                direction = c[role]
                divergent = "material_context_divergence" in direction["alerts"]
                if direction["state"] != "classified" or divergent:
                    add(origin, target, base, role,
                        "material_context_divergence" if divergent else direction["state"],
                        c["mandatory"], "comparison")
    def priority(task):
        occ = task["occurrences"]
        critical = any(o["mandatory"] for o in occ)
        finalist = any(o["base_id"] in FINALISTS for o in occ)
        promising = any(by_base[o["base_id"]]["group"] in PRIORITY_GROUPS for o in occ)
        return (not critical, not finalist, not promising, -len(occ),
                task["origin_id"], task["destination_id"])
    queue = sorted(tasks.values(), key=priority)
    for task in queue:
        task["occurrences"].sort(key=lambda o: (o["base_id"], o["role"], o["consumer"], o["reason"]))
    return {"by_base": by_base, "directed_pair_count": len(queue),
            "gap_occurrences_by_consumer": dict(Counter(
                o["consumer"] for task in queue for o in task["occurrences"])),
            "outbound_discovery_total": sum(r["outbound_total"] for r in by_base.values()),
            "outbound_discovery_usable": sum(r["outbound_usable"] for r in by_base.values()),
            "comparison_inbound_total": sum(r.get("comparison_nonlocal", 0) for r in by_base.values()),
            "comparison_inbound_classified": sum(r.get("inbound_classified", 0) for r in by_base.values()),
            "research_queue": queue, "valid_for_2027": False}


def run(items=None, *, fixed_bases=False, expanded=False):
    discovery = build_exploration_discovery()
    interests, scope = public_scope(discovery) if items is None else explicit_scope(items, discovery)
    if expanded:
        if items is not None:
            raise ValueError("Expanded public fixture and explicit scope are mutually exclusive")
        priorities = dict(scope["snapshot"]["items"])
        priorities.update({"wengen": "must_visit", "lauterbrunnen": "must_visit",
                           "oeschinen": "interested", "bruges_be": "interested"})
        interests, scope = explicit_scope([{"destination_id": k, "priority": v}
                                          for k,v in sorted(priorities.items())], discovery)
    recommendation = recommend_bases(interests, scope, discovery=discovery,
        research=load_research(include_candidates=True),
        projection_options=current_projection_options())
    projected = project_discovery(recommendation)
    candidates = projected["by_base"]
    selected = sorted(set(FINALISTS).intersection(candidates) |
                      {b for group in PRIORITY_GROUPS for b in projected["groups"][group]})
    if fixed_bases:
        if not set(BASELINE_BASES) <= set(candidates):
            raise ValueError("Fixed cohort no longer present")
        selected = list(BASELINE_BASES)
    rows = []
    # Real comparison projection accepts 2–5 bases. Include one already
    # measured base for a final singleton, but never count it twice.
    if len(selected) == 1:
        selected += [b for b in sorted(candidates) if b not in selected][:1]
    for i in range(0, len(selected), 5):
        batch = selected[i:i+5]
        if len(batch) == 1:
            batch = [selected[0], *batch]
        result = project_selected_logistics(recommendation, recommendation["scope"],
                                             batch, recommendation["destinations"])
        rows.extend(r for r in result["rows"] if r["base_id"] not in {x["base_id"] for x in rows})
    return {"scope": "expanded_public_16" if expanded else ("anonymous_public_REC12" if items is None else "explicit_local"),
            "priorities": dict(scope["snapshot"]["items"]),
            "comparison_bases": selected, **inventory(projected, rows)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scope-json", type=Path)
    parser.add_argument("--fixed-bases", action="store_true")
    parser.add_argument("--expanded", action="store_true")
    args = parser.parse_args()
    items = json.loads(args.scope_json.read_text(encoding="utf-8")) if args.scope_json else None
    print(json.dumps(run(items, fixed_bases=args.fixed_bases, expanded=args.expanded), ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
