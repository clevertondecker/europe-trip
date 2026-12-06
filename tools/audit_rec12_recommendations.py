"""REC12: reproduce a concrete regional basket using the production REC10 pipeline.

Run from repository root: python -m tools.audit_rec12_recommendations [--pairs]
Read-only diagnostic; never called by the app or used to change eligibility.
"""
import argparse
import json
from collections import Counter
from fractions import Fraction

from base_recommendation_model import recommend_bases
from base_research_expanded_model import load_research
from comparison_destinations_model import ComparisonDestinations
from rec06_base_research_model import current_projection_options
from rec10_recommendation_policy import (PROMISING_COVERAGE, RECOMMENDED_COVERAGE,
    FAVORABLE_SHARE, classify_signals)
from rec11_evidence_model import LEVELS, classify_evidence
from recommendation_scope_model import confirm_scope
from trip01_supplemental_discovery import build_exploration_discovery

# Anonymous reproducible example, no saved plan/account/credentials.
MUST = ("interlaken", "obernai", "strasbourg")
INTERESTED = ("amsterdam", "basel", "belfort", "colmar", "freiburg",
              "haut_koenigsbourg", "lauterbrunnen", "paris", "riquewihr", "vianden")
IN_PLAN = frozenset((*MUST, "basel", "colmar"))


def example_scope(discovery):
    priorities = {**dict.fromkeys(MUST, "must_visit"),
                  **dict.fromkeys(INTERESTED, "interested")}
    if not priorities.keys() <= {d["id"] for d in discovery["destinations"]}:
        raise ValueError("REC12 example IDs not in current discovery")
    entries = tuple((d, p, p, d in IN_PLAN) for d, p in sorted(priorities.items()))
    interests = ComparisonDestinations("rec12-example", 0, entries, ())
    return interests, confirm_scope(interests, list(priorities), discovery)


def share(view):
    return Fraction(view["numerator"], view["denominator"]) if view["denominator"] else Fraction(0)


def assessed_ids(q):
    return set(q["rail_ids"]) | set(q["local_ids"]) | set(q["integral_other_minutes"])


def gate_diagnostics(q):
    """Explain simultaneous REC10 gates; hypothetical removal of one gate only."""
    coverage = min(share(q["assessed"]), share(q["assessed_weighted"]))
    reasons = []
    if coverage < PROMISING_COVERAGE:
        reasons.append("coverage_below_promising")
    if coverage < RECOMMENDED_COVERAGE:
        reasons.append("coverage_below_recommended")
    if q["must_pending_ids"]:
        reasons.append("mandatory_evidence_pending")
    if not q["favorable_signal"]:
        reasons.append("insufficient_near_among_assessed")
    if share(q["proximity_scope"]) < FAVORABLE_SHARE:
        reasons.append("insufficient_near_in_scope")
    if q["unfavorable_signal"]:
        reasons.append("predominantly_long")
    return {
        "gates": reasons,
        "only_mandatory_gate_blocks_at_least_promising": (
            q["category"] == "insufficient" and bool(q["must_pending_ids"])
            and coverage >= PROMISING_COVERAGE and q["favorable_signal"]
            and not q["unfavorable_signal"]),
    }


def binary_category(q):
    """Counterfactual previous REC10 policy, same evidence and priorities."""
    coverage = min(share(q["assessed"]), share(q["assessed_weighted"]))
    near = q["near_scope"]["numerator"]
    assessed = q["assessed"]["numerator"]
    favorable = bool(assessed) and Fraction(near, assessed) >= FAVORABLE_SHARE
    return classify_signals(coverage, q["must_pending_ids"], favorable,
                            share(q["near_scope"]), q["unfavorable_signal"])[0]


def proximity_sensitivity(live, full_until=(120, 110, 100)):
    """Read-only sensitivity: keep every REC10 gate except full-credit floor.

    The 120-minute row must reproduce production; local remains a separate
    policy contribution, not zero travel minutes. No new formula in the app.
    """
    from rec10_recommendation_policy import SHORT_MAX_MIN, LONG_MIN_EXCLUSIVE
    scope_size = len(live["destinations"])
    if not scope_size or not full_until or full_until[0] != SHORT_MAX_MIN:
        raise ValueError("Sensitivity requires the existing production floor first")
    rows = []
    for c in live["candidates"]:
        q = c["qualification"]
        durations = [c["evidence"][d]["display_min"] for d in q["rail_ids"]]
        durations.extend(q["integral_other_minutes"].values())
        locals_count = len(q["local_ids"])
        assessed = q["assessed"]["numerator"]
        if len(durations)+locals_count != assessed:
            raise ValueError("Assessed duration partition mismatch")
        coverage = min(share(q["assessed"]), share(q["assessed_weighted"]))
        scenarios = {}
        for floor in full_until:
            width = LONG_MIN_EXCLUSIVE-floor
            if not 0 < width < LONG_MIN_EXCLUSIVE:
                raise ValueError("Invalid diagnostic floor")
            units = sum(max(0,min(width,LONG_MIN_EXCLUSIVE-m)) for m in durations)+width*locals_count
            proximity = Fraction(units,width*scope_size)
            favorable = bool(assessed) and Fraction(units,width*assessed) >= FAVORABLE_SHARE
            category = classify_signals(coverage,q["must_pending_ids"],favorable,
                                        proximity,q["unfavorable_signal"])[0]
            scenarios[str(floor)] = {"category":category,"proximity_scope":float(proximity)}
            if floor == SHORT_MAX_MIN and (category != q["category"]
                    or proximity != share(q["proximity_scope"])):
                raise ValueError("Diagnostic baseline differs from production")
        bands = {"up_to_60":sum(m<=60 for m in durations),
                 "61_to_120":sum(60<m<=120 for m in durations),
                 "121_to_180":sum(120<m<=180 for m in durations),
                 "over_180":sum(m>180 for m in durations),"local":locals_count}
        rows.append({"base_id":c["base_id"],"coverage":float(coverage),
                     "must_assessed":q["must_assessed"],"duration_bands":bands,
                     "scenarios":scenarios})
    baseline = str(SHORT_MAX_MIN)
    return {"rows":rows,"category_changes":{str(f):[
                r["base_id"] for r in rows if r["scenarios"][str(f)]["category"]
                    != r["scenarios"][baseline]["category"]] for f in full_until},
            "category_counts":{str(f):dict(Counter(r["scenarios"][str(f)]["category"]
                for r in rows)) for f in full_until},"policy_changed":False}


def audit_results(live, without_rec06, include_pairs=False):
    """Compare the same scope/universe with and without the REC06 overlay.

    Removing REC06 is an ablation on the current engine, NOT a historical baseline.
    Neither source attachment nor an indicative reference proves a 2027 journey.
    """
    destinations = {d["id"]: d for d in live["destinations"]}
    baseline = {c["base_id"]: c for c in without_rec06["candidates"]}
    live_ids = {c["base_id"] for c in live["candidates"]}
    if destinations != {d["id"]: d for d in without_rec06["destinations"]} or live_ids != baseline.keys():
        raise ValueError("REC12 scope/universe mismatch")
    rows, pairs = [], []
    by_destination = {d: Counter() for d in destinations}
    level_counts = Counter()
    reasons = Counter()
    for c in sorted(live["candidates"], key=lambda item: item["base_id"]):
        b, q = c["base_id"], c["qualification"]
        old = baseline[b]
        old_q = old["qualification"]
        assessed, old_assessed = assessed_ids(q), assessed_ids(old_q)
        if set(c["evidence"]) != destinations.keys() or set(old["evidence"]) != destinations.keys():
            raise ValueError("REC12 incomplete matrix")
        levels, attached_unassessed = Counter(), []
        near_boundary = []
        for d, cell in sorted(c["evidence"].items()):
            item = classify_evidence(cell, q, d)
            selected = item["selected"] or {}
            minutes = selected.get("minutes")
            # Diagnostic window only; never alters REC10 qualification.
            if d in assessed and type(minutes) is int and 120 < minutes <= 135:
                near_boundary.append({"destination_id": d, "minutes": minutes,
                                      "minutes_above_120": minutes - 120,
                                      "source_url": selected.get("source_url"),
                                      "family": selected.get("family")})
            level = item["level"]
            levels[level] += 1
            level_counts[level] += 1
            dc = by_destination[d]
            dc["assessed"] += int(d in assessed)
            dc["unassessed"] += int(d not in assessed)
            dc["must_pending"] += int(d in q["must_pending_ids"])
            dc["rec06_gain"] += int(d in assessed - old_assessed)
            dc["rec06_loss"] += int(d in old_assessed - assessed)
            attached = bool(cell.get("rec06_reference"))
            if attached and d not in assessed:
                attached_unassessed.append(d)
                dc["rec06_attached_unassessed"] += 1
            if d not in assessed:
                reasons.update(item["diagnostic_flags"])
            if include_pairs:
                pairs.append({"base_id": b, "destination_id": d,
                              "assessed": d in assessed, "assessed_without_rec06": d in old_assessed,
                              "priority": destinations[d]["priority"], "category": cell.get("category"),
                              "status": cell.get("status"), "display_basis": cell.get("display_basis"),
                              "rec06_attached": attached,
                              "rec06_source": (cell.get("rec06_reference") or {}).get("source_url"),
                              **item})
        rows.append({
            "base_id": b, "name": c["base_name"], "category": q["category"],
            "category_without_rec06": old_q["category"],
            "category_binary": binary_category(q),
            "proximity_scope": q["proximity_scope"],
            "proximity_assessed": q["proximity_assessed"],
            "assessed": q["assessed"], "assessed_weighted": q["assessed_weighted"],
            "documented": q["documented"], "mandatory": q["must_assessed"],
            "must_pending": q["must_pending_ids"], "near_scope": q["near_scope"],
            "near_ids": sorted(set(q["short_ids"]) | set(q["local_ids"])),
            "near_boundary_121_to_135": sorted(near_boundary, key=lambda r: (r["minutes"], r["destination_id"])),
            "long_ids": q["long_ids"], "unassessed": sorted(destinations.keys() - assessed),
            "rec06_gain_ids": sorted(assessed - old_assessed),
            "rec06_loss_ids": sorted(old_assessed - assessed),
            "rec06_attached_unassessed": attached_unassessed,
            "levels": {k: levels[k] for k in LEVELS}, **gate_diagnostics(q),
        })
    report = {
        "scope": [{"id": d, "priority": destinations[d]["priority"]} for d in sorted(destinations)],
        "base_count": len(rows), "pair_count": len(rows) * len(destinations),
        "sections": {k: len(v) for k, v in live["qualification_sections"].items()},
        "sections_without_rec06": {k: len(v) for k, v in without_rec06["qualification_sections"].items()},
        "sections_binary": dict(Counter(r["category_binary"] for r in rows)),
        "levels": {k: level_counts[k] for k in LEVELS},
        "assessed_pairs": sum(r["assessed"]["numerator"] for r in rows),
        "rec06_gains": sum(len(r["rec06_gain_ids"]) for r in rows),
        "rec06_losses": sum(len(r["rec06_loss_ids"]) for r in rows),
        "mandatory_gate_only": [r["base_id"] for r in rows if r["only_mandatory_gate_blocks_at_least_promising"]],
        "unassessed_flags": dict(sorted(reasons.items())),
        "destination_gaps": {d: dict(v) for d, v in sorted(by_destination.items())},
        "bases": rows, "official_plan_modified": False, "policy_changed": False,
    }
    if include_pairs:
        report["pairs"] = pairs
    return report


def build_audit(*, include_pairs=False):
    discovery = build_exploration_discovery()
    research = load_research(include_candidates=True)
    interests, scope = example_scope(discovery)
    kwargs = dict(discovery=discovery, research=research)
    live = recommend_bases(interests, scope, **kwargs,
                           projection_options=current_projection_options())
    without = recommend_bases(interests, scope, **kwargs, projection_options={})
    return audit_results(live, without, include_pairs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pairs", action="store_true", help="Include all pair-level sources and exclusions")
    args = parser.parse_args()
    print(json.dumps(build_audit(include_pairs=args.pairs), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
