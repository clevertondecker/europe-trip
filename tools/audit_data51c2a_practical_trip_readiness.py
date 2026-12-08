"""DATA51C2A: offline editorial effort, not an operational travel planner."""
import argparse
from collections import Counter, defaultdict
from datetime import date
from itertools import combinations
import json
from pathlib import Path
import subprocess

from rec06_base_research_model import load_rec06
from rec06_composed_rail import STATION_BINDINGS
from tools.audit_data51a_decision_readiness import run_audit, encode
from tools.audit_data51c1_directed_logistics import (
    bilateral_report, pair, qualified, ROOT, DEFAULT_LEDGER, ledger_state,
)

# Re-export the shared API to preserve offline callers and regression tests.
from practical_trip_comparison_model import (
    LIMITS,
    CLASSES,
    MINIMUM_KINDS,
    SAMPLE_KINDS,
    LEGACY_MINIMUM_KINDS,
    OPTION_KINDS,
    RAIL_SCOPES,
    INTEGRAL_SCOPE,
    CONTEXT_MANIFESTS,
    effort,
    semantics,
    station_id,
    scope_family,
    read_internal_evidence,
    compact_observation,
    direction,
    endpoint_compatible,
    compatible_directions,
    sum_label,
    outing,
    has_direction,
    counts,
    comparison_level,
    comparable,
    comparison,
    comparison_summary,
    advantage_keys,
    stability,
)


def decision_gate(rows, comparisons, stability_rows, gaps):
    """Editorial sufficiency for comparison, never a winning-base rule.

    Each recommended base needs a recommended peer sharing two comparable
    mandatory destinations, including one quantitative reference.
    """
    recommended = {r["base_id"] for r in rows if r["group"] == "A"}
    peers = {key: [] for key in sorted(recommended)}
    stable = {(x["left"],x["right"]): x for x in stability_rows}
    for c in comparisons:
        a,b = c["left"],c["right"]
        if a not in recommended or b not in recommended:
            continue
        if len(c["mandatory_comparable_ids"]) >= 2 and c["mandatory_quantitative_ids"]:
            data = {"mandatory_common": c["mandatory_comparable_ids"],
                    "mandatory_quantitative": c["mandatory_quantitative_ids"],
                    "stable_duration_advantages": stable[(a,b)]["stable_duration_advantages"]}
            peers[a].append({"peer": b, **data})
            peers[b].append({"peer": a, **data})
    unready = [key for key, values in peers.items() if not values]
    candidates = [g for g in gaps if g.get("new_strategy_verified") is True and g.get("decision_effect_supported") is True][:12]
    ready = bool(recommended) and not unready
    status = "go_comparison" if ready else "go_conditioned_c2b" if candidates else "inconclusive"
    return {"status": status, "shortlist": None,
            "retained_focused_bases": [r["base_id"] for r in rows if r["group"] in ("A","B")],
            "recommended_peer_support": peers, "recommended_without_peer_support": unready,
            "research_candidates": [] if ready else candidates,
            "unresolved_mandatory_directions": gaps,
            "reason": ("Each A base has a peer with at least two common mandatory destinations and at least one quantitative direction; comparison can proceed without new research, not a final choice."
                       if ready else "Some recommended bases lack sufficient common mandatory comparison evidence; retain them, no automatic exclusion or research authorization."),
            "pilot_authorized": False}


def audit(source, *, selected, contexts, ledger, limits=LIMITS):
    ledger_state(ledger)
    rows = []
    for row in bilateral_report(source):
        cells = [outing(c, selected, contexts, limits) for c in row["destinations"]]
        rows.append({"base_id": row["base_id"], "group": row["group"], "category": row["category"],
                     "destinations": cells, "coverage": counts(cells)})
    all_cells = [c for row in rows for c in row["destinations"]]
    groups = {g: counts([c for row in rows if row["group"] == g for c in row["destinations"]])
              for g in ("A", "B", "C", "uniform", "A+B") if g != "A+B"}
    groups["A+B"] = counts([c for row in rows if row["group"] in ("A","B") for c in row["destinations"]])
    # Compare each focused base against others, including non-prioritized bases.
    # This is pairwise common evidence, not a global ranking.
    pairs = [(a,b) for a,b in combinations(rows, 2) if "A" in (a["group"], b["group"])
             or a["group"] == b["group"] == "B"]
    comparisons = [comparison_summary(comparison(a,b,limits=limits)) for a,b in pairs]
    scenarios = {}
    for label, opts in (("lower_thresholds", {"limits": tuple(x-30 for x in limits)}),
                        ("higher_thresholds", {"limits": tuple(x+30 for x in limits)}),
                        ("bilateral_only", {"bilateral_only": True, "limits": limits}),
                        ("without_samples", {"exclude_samples": True, "limits": limits})):
        variants = [comparison_summary(comparison(a,b,**opts)) for a,b in pairs]
        scenarios[label] = [{"left": v["left"], "right": v["right"],
                             "common_directions": v["common_directions"],
                             "left_advantages": v["left_advantages"], "right_advantages": v["right_advantages"],
                             "qualitative_contrasts": v["qualitative_contrasts"]}
                            for v in variants]
    # No search is authorized here. Expose concrete comparison limitations,
    # but do not pretend a new feasible research strategy has been verified.
    prior = defaultdict(list)
    for attempt in ledger["attempts"]:
        prior[pair(attempt["origin_id"],attempt["destination_id"])].append(
            {"strategy": attempt["strategy"], "outcome": attempt["outcome"]})
    gaps = {}
    focused = [r for r in rows if r["group"] in ("A","B")]
    for row in focused:
        for cell in row["destinations"]:
            if not cell["mandatory"] or cell["state"] == "local":
                continue
            for role in ("outbound","inbound"):
                d = cell[role]
                if d["state"] == "classified":
                    continue
                ref = d["reference"]
                key = pair(ref["origin_id"], ref["destination_id"])
                item = gaps.setdefault(key, {"origin_id": key[0], "destination_id": key[1],
                    "occurrences": [], "prior_attempts": prior[key], "status": "not_authorized_no_new_strategy_verified",
                    "reason": "mandatory destination missing directional effort; inspect possible effect before any pilot"})
                item["occurrences"].append({"base_id": row["base_id"], "destination_id": cell["destination_id"],
                                           "role": role})
    # Peer durations are not estimates for an unknown direction.
    for item in gaps.values():
        contrasts = []
        for occurrence in item["occurrences"]:
            for peer in focused:
                if peer["base_id"] == occurrence["base_id"]:
                    continue
                target = next(c for c in peer["destinations"] if c["destination_id"] == occurrence["destination_id"])
                d = target.get(occurrence["role"])
                if d and d["state"] == "classified":
                    contrasts.append({"affected_base": occurrence["base_id"],
                        "peer": peer["base_id"], "destination_id": target["destination_id"],
                        "role": occurrence["role"], "peer_minutes": d["minutes"],
                        "peer_effort": d["effort"], "peer_semantics": d["semantics"],
                        "peer_source": d["reference"]["source_url"]})
        item["peer_references"] = contrasts
        item["decision_effect_supported"] = False
        item["new_strategy_verified"] = False
        item["budget_status"] = "two_strategies_used" if len(item["prior_attempts"]) >= 2 else "no_new_strategy_verified"
        item["reason"] = ("Return or access uncertainty could affect comparison with listed peers, but no plausible duration for the missing direction or new strategy has been established."
                          if contrasts else "No comparable peer evidence supporting a decision effect.")
    ordered_gaps = sorted(gaps.values(), key=lambda g: (-len({x["affected_base"] for x in g["peer_references"]}),
        -len(g["peer_references"]),g["origin_id"],g["destination_id"]))
    stable_rows = stability(comparisons, scenarios)
    # Record outsiders with concrete advantages, not a promotion.
    by_id = {r["base_id"]: r for r in rows}
    outsiders = []
    for c in comparisons:
        for side in ("left","right"):
            city = c[side]
            if by_id[city]["group"] not in ("A","B") and c[side+"_advantages"]:
                outsiders.append({"base_id": city, "compared_with": c["right" if side=="left" else "left"],
                                  "advantages": c[side+"_advantages"]})
    targets = {}
    for key, group, numerator, denominator, pct in (
            ("A", "A", "classifiable", "nonlocal", 85),
            ("A+B", "A+B", "classifiable", "nonlocal", 80),
            ("A_mandatory", "A", "mandatory_classifiable", "mandatory_nonlocal", 90)):
        n,d = groups[group][numerator],groups[group][denominator]
        target = (d*pct+99)//100
        targets[key] = {"actual": n, "denominator": d, "target": target, "met": n>=target}
    return {"revision": source["revision"], "priorities": source["scope"]["priorities"],
            "coverage": counts(all_cells), "groups": groups, "rows": rows, "targets": targets,
            "comparisons": comparisons, "sensitivity": scenarios, "stability": stable_rows, "outsider_advantages": outsiders,
            "contextual_regressions": [{"origin_id": k[0],"destination_id": k[1],
                "observations": [{"observation": compact_observation(x["record"]),
                    "original": compact_observation(x["original"]) if x["original"] else None,
                    "manifest": x["manifest"], "reason": x["reason"]} for x in items]}
                for k,items in sorted(contexts.items())],
            "decision": decision_gate(rows, comparisons, stable_rows, ordered_gaps),
            "limitations": ["Effort references, not typical durations or weekend schedules.",
                "No symmetry assumption, guaranteed return, or 2027 validity.",
                "No productive ranking, budget or itinerary changes.",
                "No external research; no independently verified new research strategy."]}


def summary(report):
    decision = dict(report["decision"])
    decision["recommended_peer_support"] = {k: [{"peer": v["peer"], "mandatory_common": v["mandatory_common"],
        "mandatory_quantitative": v["mandatory_quantitative"]} for v in values]
        for k, values in decision["recommended_peer_support"].items()}
    decision["unresolved_mandatory_directions"] = [{**g, "peer_references": len(g["peer_references"])}
        for g in decision["unresolved_mandatory_directions"]]
    return {k: report[k] for k in ("revision","coverage","groups","targets")} | {"decision": decision,
        "cities": [{k: r[k] for k in ("base_id","group","category","coverage")} for r in report["rows"]],
        "comparison_pairs": len(report["comparisons"]),
        "comparisons_with_common_directions": sum(c["common_directions"]>0 for c in report["comparisons"]),
        "comparison_directions": {k: sum(c[k] for c in report["comparisons"])
            for k in ("quantitative_directions","qualitative_directions","descriptive_directions")},
        "stable_duration_advantages": sum(len(x["stable_duration_advantages"]) for x in report["stability"]),
        "advantages_by_base": {r["base_id"]: sum(len(c[side+"_advantages"]) for c in report["comparisons"]
            for side in ("left","right") if c[side] == r["base_id"]) for r in report["rows"]},
        "outsiders_with_advantages": sorted({v["base_id"] for v in report["outsider_advantages"]}),
        "sensitivity": {k: {"common_directions": sum(x["common_directions"] for x in v),
                            "material_advantages": sum(len(x["left_advantages"])+len(x["right_advantages"]) for x in v)}
                        for k,v in report["sensitivity"].items()}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--format", choices=("summary","json"), default="summary")
    parser.add_argument("--original-scope", action="store_true")
    args=parser.parse_args(argv)
    revision=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    selected, contexts = read_internal_evidence()
    ledger=json.loads(DEFAULT_LEDGER.read_text(encoding="utf-8"))
    report=audit(run_audit(revision=revision,paris_mandatory=not args.original_scope),
                 selected=selected,contexts=contexts,ledger=ledger)
    print(encode(summary(report) if args.format=="summary" else report))


if __name__ == "__main__":
    main()
