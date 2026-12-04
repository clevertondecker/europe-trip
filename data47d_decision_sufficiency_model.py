"""DATA47D: explain decision sufficiency from the canonical DATA46B report.

No new qualification policy, prices, scores, or persistence.
"""
from collections import Counter, defaultdict
from copy import deepcopy


# Editorial order of research, not REC10 qualification or a city score.
_PHASE_ORDER = {"baseline": 0, "deeper_comparison": 1, "operational_confirmation": 2}
_COST_PRIORITIES = {
    "housing": ("P1", "decision_critical_cost"),
    "intercity": ("P1", "decision_critical_cost"),
    "groceries": ("P2", "everyday_cost"),
    "dining": ("P2", "everyday_cost"),
    "urban_transport": ("P3", "complementary_cost"),
    "last_mile": ("P3", "complementary_cost"),
    "extra_hotel": ("P3", "complementary_cost"),
    "attractions": ("P3", "complementary_cost"),
}


def _priority(task, sensitivity):
    if task["phase"] == "operational_confirmation":
        return "P4", "operational_confirmation"
    if task["destination_id"] is not None:
        if task["evidence"].get("must_visit"):
            return "P1", "mandatory_destination"
        if sensitivity["could_change_recommended_proximity_or_coverage"]:
            return "P1", "collective_qualification_bound"
        if task["phase"] == "baseline":
            return "P2", "uniform_core_route"
        return "P3", "other_unresolved_route"
    if task["kind"] in ("housing_price_reference", "remote_work_context",
                        "work_ready_housing_cost"):
        return "P1", "decision_critical_stay"
    if task["kind"] == "city_specific_daily_cost_reference":
        return "P2", "everyday_cost"
    if task["kind"] == "cost_component":
        # Unknown future components require explicit editorial review.
        return _COST_PRIORITIES.get(task["component"], ("P2", "unclassified_cost"))
    raise ValueError("Unclassified DATA47D task")


def _source_hints(task, economic):
    """Traceable leads, including negative and preliminary evidence."""
    from evidence_validation import is_https_url
    kind, component = task["kind"], task["component"]
    context = economic.get("decision_research_context", {})
    leads = []

    def add(url, origin, status):
        if is_https_url(url):
            leads.append((url, origin, status))

    def include(items):
        for item in items:
            add(item["source_url"], item["origin"], item["status"])

    if task["destination_id"] is not None:
        include(context.get("route_leads", {}).get(task["destination_id"], []))
    if (kind in ("housing_price_reference", "work_ready_housing_cost", "verify_booking",
                 "remote_work_context", "verify_remote_work") or component == "housing"):
        include(context.get("housing_leads", []))
        for x in economic.get("housing_price_reference_examples", []):
            add(x.get("source_url"), "housing_price_reference", "documentary")
    if kind in ("remote_work_context", "verify_remote_work", "work_ready_housing_cost"):
        for url in economic.get("remote_work_context_sources", []):
            add(url, "remote_work_context", "documentary")
        for x in economic.get("remote_work_negative_or_unresolved", []):
            add(x.get("source_url"), "remote_work_context", "negative_or_unresolved")
        x = economic.get("coworking_reference") or {}
        add(x.get("source_url"), "coworking_reference", "unverified")
    if kind == "city_specific_daily_cost_reference" or component == "dining":
        reference = economic.get("dining_reference") or {}
        add(reference.get("source_url"), "dining_reference", "documentary_context")
        for x in reference.get("direct_dinner_menus", []):
            add(x.get("source_url"), "dinner_menu", "documentary_context")
    return [{"source_url": url, "origin": origin, "status": status}
            for url, origin, status in sorted(set(leads))]


def _research_action(task, economic):
    """Separate research from structural and planning prerequisites."""
    context = economic.get("decision_research_context", {})
    if task["phase"] == "operational_confirmation":
        return "operational_confirmation", []
    if task["destination_id"] is not None:
        outcome = task["evidence"]["outcome"]
        return ({"unknown": "discover_evidence", "partial": "complete_documentation",
                 "inconclusive": "complete_documentation", "disputed": "resolve_conflict"}
                .get(outcome, "review_evidence")), []
    if task["kind"] == "cost_component":
        component = task["component"]
        blockers = []
        if component not in ("housing", "intercity"):
            if not context.get("full_window_component_feed_supplied", False):
                blockers.append("full_window_component_feed_missing")
        if component in ("intercity", "extra_hotel") and context.get("unresolved_nonlocal_visit_ids"):
            blockers.append("nonlocal_visit_dates_or_grouping_unresolved")
        if blockers:
            return "resolve_prerequisites", blockers
    return "complete_documentation" if task["source_hints"] else "discover_evidence", []


def _stay_investigation_links(queue):
    """Non-additive same-city links; never release a future task by association."""
    grouped = defaultdict(list)
    for task in queue:
        if (task["kind"] in ("housing_price_reference", "remote_work_context",
                             "work_ready_housing_cost", "verify_remote_work", "verify_booking")
                or task["component"] == "housing"):
            grouped[task["base_id"]].append(task)
    return [
        {"base_id": base, "topic": "housing_and_remote_work",
         "tasks": [{**_task_ref(t), "phase": t["phase"],
                    "available_for_current_research": t["available_for_current_research"]}
                   for t in members],
         "shared_investigation_only": True}
        for base, members in sorted(grouped.items()) if len(members) > 1
    ]


def _task_ref(task):
    return {k: task[k] for k in ("base_id", "kind", "destination_id", "component")}


def _research_groups(queue):
    """Batch within phase/priority, with a separate non-additive source index."""
    grouped = defaultdict(list)
    by_source = defaultdict(list)
    for task in queue:
        topic = ("destination", task["destination_id"]) if task["destination_id"] else (
            ("cost_component", task["component"]) if task["component"] else ("subject", task["kind"]))
        key = (task["phase"], task["priority"], task["research_action"],
               task["available_for_current_research"], *topic)
        grouped[key].append(task)
        for url in task["source_hints"]:
            by_source[(task["phase"], task["priority"], task["available_for_current_research"], url)].append(task)
    groups = []
    for (phase, priority, action, available, topic_type, topic_id), members in grouped.items():
        groups.append({
            "phase": phase, "priority": priority, "topic_type": topic_type, "topic_id": topic_id,
            "research_action": action,
            "task_count": len(members),
            "base_ids": sorted({t["base_id"] for t in members}),
            "tasks": [_task_ref(t) for t in members],
            "available_for_current_research": available,
        })
    groups.sort(key=lambda g: (_PHASE_ORDER[g["phase"]], g["priority"],
                               -g["task_count"], g["topic_type"], g["topic_id"], g["research_action"],
                               not g["available_for_current_research"]))
    shared_sources = []
    for (phase, priority, available, url), members in by_source.items():
        if len(members) > 1:
            shared_sources.append({"phase": phase, "priority": priority, "source_url": url,
                                   "tasks": [_task_ref(t) for t in members],
                                   "task_count": len(members),
                                   "available_for_current_research": available})
    shared_sources.sort(key=lambda g: (_PHASE_ORDER[g["phase"]], g["priority"],
                                      -g["task_count"], g["source_url"], not g["available_for_current_research"]))
    return groups, shared_sources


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
    by_base = {row["base_id"]: row for row in rows}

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
        task = tasks[key]
        row = by_base[base]
        priority, priority_reason = _priority(task, row["sensitivity"])
        task.update({
            "priority": priority, "priority_reason": priority_reason,
            "purpose": ("operational_confirmation" if phase == "operational_confirmation"
                        else "base_decision" if priority in ("P1", "P2") else "complementary_planning"),
            "required_for_uniform_baseline": phase == "baseline",
            "source_hint_details": _source_hints(task, row["economics_and_stay"]),
        })
        task["source_hints"] = sorted({x["source_url"] for x in task["source_hint_details"]})
        action, blockers = _research_action(task, row["economics_and_stay"])
        task.update({"research_action": action, "prerequisite_blockers": blockers})
        task["available_for_current_research"] = (
            task["available_for_current_research"] and not blockers)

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

    queue = sorted(tasks.values(), key=lambda t: (
        _PHASE_ORDER[t["phase"]], t["priority"],
        t["priority_reason"] != "mandatory_destination",
        t["destination_id"] or "", t["kind"], t["component"] or "", t["base_id"]))
    groups, shared_sources = _research_groups(queue)
    return {
        "scope": sorted(scope),
        "economic_basket": deepcopy(report["economic_basket"]),
        "base_count": len(city_rows),
        "selective_deepening_allowed": ready,
        "research_phase": report["research_phase"],
        "cities": city_rows,
        "research_queue": queue,
        "task_counts_by_phase": dict(Counter(t["phase"] for t in queue)),
        "task_counts_by_priority": dict(Counter(t["priority"] for t in queue)),
        "task_counts_by_purpose": dict(Counter(t["purpose"] for t in queue)),
        "research_groups": groups,
        "shared_source_groups": shared_sources,
        "stay_investigation_links": _stay_investigation_links(queue),
        "task_counts_by_action": dict(Counter(t["research_action"] for t in queue)),
        "task_counts_by_blocker": dict(Counter(b for t in queue for b in t["prerequisite_blockers"])),
        "global_ranking": False,
        "finalists_selected": False,
        "official_plan_modified": False,
        "limitations": [
            "Research queue only; phase and editorial priority do not rank cities.",
            "All baseline tasks remain mandatory; priorities only order work within a phase.",
            "Grouped tasks require independent validation; shared source index and stay links are non-additive.",
            "Prerequisite blockers are not executable research tasks; documentary gaps remain counted.",
            "The qualification bound is collective, not an individual route impact.",
            "Documented ranges retain REC08 scope; no monthly price is promoted to a total.",
            "No operational confirmation follows from documentary screening.",
        ],
    }
