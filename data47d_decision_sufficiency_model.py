"""DATA47D: explain decision sufficiency from the canonical DATA46B report.

No new qualification policy, prices, scores, or persistence.
"""
from collections import Counter
from copy import deepcopy


def project_decision_sufficiency(report):
    """Return a deterministic research queue, not a ranking or finalist list.

    Route sensitivity is a city-wide bound, never a prediction about one pair.
    Baseline tasks remain mandatory even for cities with documented drawbacks.
    """
    rows = sorted(report["bases"], key=lambda row: row["base_id"])
    bases = [row["base_id"] for row in rows]
    scope = set(report["scope"])
    screening = report["minimum_screening"]
    if (not bases or len(set(bases)) != len(bases)
            or report["base_count"] != len(bases) or not scope):
        raise ValueError("Invalid DATA47D audit scope")
    ready = report["selective_deepening_allowed"]
    if ready != all(row["minimum_screening"]["ready_for_deeper_comparison"] for row in rows):
        raise ValueError("Inconsistent DATA46B baseline gate")

    tasks = {}
    city_rows = []

    def add(base, kind, phase, reason, *, destination=None, component=None, evidence=None):
        key = (base, kind, destination, component)
        if key in tasks:
            raise ValueError("Duplicate DATA47D task")
        tasks[key] = {
            "base_id": base, "kind": kind, "phase": phase, "reason": reason,
            "destination_id": destination, "component": component,
            "evidence": deepcopy(evidence),
            "available_for_current_research": phase == "baseline" or (
                phase == "deeper_comparison" and ready),
        }

    # The canonical baseline determines mandatory work; do not reconstruct it.
    baseline_routes = set()
    for task in screening["research_tasks"]:
        base, kind = task["base_id"], task["kind"]
        dest = task.get("destination_id")
        if base not in bases or (dest is not None and dest not in scope):
            raise ValueError("Baseline task outside audit scope")
        if kind == "core_route":
            if dest is None:
                raise ValueError("Core route without destination")
            baseline_routes.add((base, dest))
        add(base, kind, "baseline",
            "mandatory_destination" if task.get("must_visit") else "uniform_documentary_baseline",
            destination=dest, evidence=task)

    for row in rows:
        base = row["base_id"]
        economic = row["economics_and_stay"]
        sensitivity = row["sensitivity"]
        gaps = row["gaps"]
        if (len({g["destination_id"] for g in gaps}) != len(gaps)
                or any(g["destination_id"] not in scope for g in gaps)):
            raise ValueError("Invalid DATA46B route gaps")
        if not {d for b, d in baseline_routes if b == base} <= {g["destination_id"] for g in gaps}:
            raise ValueError("Baseline route is not an unresolved route")
        for gap in gaps:
            dest = gap["destination_id"]
            if (base, dest) in baseline_routes:
                continue
            reason = ("mandatory_destination" if gap["must_visit"]
                      else "collective_qualification_bound"
                      if sensitivity["could_change_recommended_proximity_or_coverage"]
                      else "other_unresolved_route")
            add(base, "route", "deeper_comparison", reason,
                destination=dest, evidence=gap)

        for component in economic["missing_components"]:
            add(base, "cost_component", "deeper_comparison",
                "full_window_documentary_cost_missing", component=component)
        # A documented lodging amount is not necessarily work-ready.
        if economic["work_ready_expense_range_brl"] is None:
            add(base, "work_ready_housing_cost", "deeper_comparison",
                "comparable_work_ready_housing_cost_missing")
        if not economic["two_person_remote_work_verified"]:
            add(base, "verify_remote_work", "operational_confirmation",
                "two_person_remote_work_not_verified")
        if not economic["booking_confirmed"]:
            add(base, "verify_booking", "operational_confirmation",
                "booking_not_confirmed")

        city_rows.append({
            "base_id": base,
            "name": row["name"],
            "minimum_screening": deepcopy(row["minimum_screening"]),
            "rec10_category": row["rec10_category"],
            "observed_logistics_signal": row["observed_logistics_signal"],
            "editorial_signal": row["editorial_signal"],
            "sensitivity": deepcopy(sensitivity),
            "mandatory_pending_ids": sorted(row["must_pending_ids"]),
            "documented_ranges_brl": deepcopy(economic["documented_ranges_brl"]),
            "complete_cost_range_brl": deepcopy(economic["complete_cost_range_brl"]),
            "work_ready_expense_range_brl": deepcopy(economic["work_ready_expense_range_brl"]),
            "missing_cost_components": list(economic["missing_components"]),
            "housing_price_reference_count": economic["housing_price_reference_count"],
            "remote_work_context_available": economic["remote_work_context_available"],
            "two_person_remote_work_verified": economic["two_person_remote_work_verified"],
            "booking_confirmed": economic["booking_confirmed"],
        })

    phase_order = {"baseline": 0, "deeper_comparison": 1, "operational_confirmation": 2}
    reason_order = {"mandatory_destination": 0, "uniform_documentary_baseline": 1,
                    "collective_qualification_bound": 2}
    queue = sorted(tasks.values(), key=lambda t: (
        phase_order[t["phase"]], reason_order.get(t["reason"], 3),
        t["base_id"], t["kind"], t["destination_id"] or "", t["component"] or ""))
    return {
        "scope": sorted(scope),
        "economic_basket": deepcopy(report["economic_basket"]),
        "base_count": len(city_rows),
        "selective_deepening_allowed": ready,
        "research_phase": report["research_phase"],
        "cities": city_rows,
        "research_queue": queue,
        "task_counts_by_phase": dict(Counter(t["phase"] for t in queue)),
        "global_ranking": False,
        "finalists_selected": False,
        "official_plan_modified": False,
        "limitations": [
            "Research queue only; phase order does not rank cities.",
            "The qualification bound is collective, not an individual route impact.",
            "Documented ranges retain REC08 scope; no monthly price is promoted to a total.",
            "No operational confirmation follows from documentary screening.",
        ],
    }
