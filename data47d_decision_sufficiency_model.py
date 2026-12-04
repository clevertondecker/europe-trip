"""DATA47D: documentary gaps are not a backlog of independent research jobs.

DATA46B/REC08 remain the source of city, coverage and economic evidence.
This read-only diagnostic only groups currently permitted investigations and
identifies shared prerequisites. No ranking, persistence or booking.
"""
from collections import Counter, defaultdict

from evidence_validation import is_https_url


def _leads(economic, kind, destination=None):
    context = economic.get("decision_research_context", {})
    items = []

    def add(url, origin, status):
        if is_https_url(url):
            items.append((url, origin, status))

    if kind == "route":
        for x in context.get("route_leads", {}).get(destination, []):
            add(x["source_url"], x["origin"], x["status"])
    elif kind == "stay":
        for x in context.get("housing_leads", []):
            add(x["source_url"], x["origin"], x["status"])
        for x in economic.get("housing_price_reference_examples", []):
            add(x.get("source_url"), "housing_price_reference", x["basis"])
        for url in economic.get("remote_work_context_sources", []):
            add(url, "remote_work_context", "documentary")
        for x in economic.get("remote_work_negative_or_unresolved", []):
            add(x.get("source_url"), "remote_work_context", "negative_or_unresolved")
        add((economic.get("coworking_reference") or {}).get("source_url"),
            "coworking_reference", "unverified")
    elif kind == "daily_cost":
        ref = economic.get("dining_reference") or {}
        add(ref.get("source_url"), "dining_reference", "documentary_context")
        for x in ref.get("direct_dinner_menus", []):
            add(x.get("source_url"), "dinner_menu", "documentary_context")
    return [{"source_url": url, "origin": origin, "status": status}
            for url, origin, status in sorted(set(items))]


def project_decision_sufficiency(report):
    """Count gaps separately from executable research batches.

    A batch can address several independent gaps but never closes them by
    association. Later research remains visible in the canonical city rows.
    The DATA46B selection gate is unchanged. Exploration is not selection.
    """
    rows = {r["base_id"]: r for r in report["bases"]}
    baseline = report["minimum_screening"]["research_tasks"]
    # Legacy DATA46B field gates formal comparison, not DATA47D exploration.
    formal_comparison_allowed = report["selective_deepening_allowed"]
    if formal_comparison_allowed != all(r["minimum_screening"]["ready_for_deeper_comparison"]
                    for r in rows.values()):
        raise ValueError("Inconsistent DATA46B baseline gate")

    baseline_keys = {(t["base_id"], t["kind"], t.get("destination_id")) for t in baseline}
    counts = Counter()
    batches = defaultdict(list)
    blockers = defaultdict(lambda: defaultdict(set))
    scenario = defaultdict(set)

    def research(base, kind, topic, gap, *, mandatory=False, exploratory=False,
                 priority="P2", action=None):
        if not mandatory and not exploratory:
            counts["deferred_research"] += 1
            return
        counts["research_now"] += 1
        # Separate route actions: reconciling a conflict is not discovering a route.
        batches[(priority, kind, topic, action or "investigate")].append({
            "base_id": base, **gap,
        })

    for base, row in sorted(rows.items()):
        economic = row["economics_and_stay"]
        context = economic["decision_research_context"]
        # B: a complete city baseline permits exploration independently.
        # C: use existing explicit preference and observed logistics signals.
        # The collective REC10 bound only permits route investigation, not
        # marginal priority or proof that a particular pair changes a decision.
        city_ready = row["minimum_screening"]["ready_for_deeper_comparison"]
        preferred = row["previously_preferred"]
        positive = row["observed_logistics_signal"] in (
            "competitive_logistics", "potentially_competitive")
        explore_cost = city_ready or preferred or positive
        explore_routes = (city_ready or preferred
                          or row["sensitivity"]["could_change_recommended_proximity_or_coverage"])
        for gap in sorted(row["gaps"], key=lambda g: g["destination_id"]):
            dest = gap["destination_id"]
            mandatory = (base, "core_route", dest) in baseline_keys
            # Collective sensitivity is not evidence of individual route impact.
            decisive = gap["must_visit"]
            action = {"disputed": "resolve_conflict", "partial": "complete_documentation",
                      "inconclusive": "complete_documentation", "unknown": "discover_evidence"}.get(
                          gap["outcome"], "review_evidence")
            research(base, "route", dest, {**gap, "baseline": mandatory},
                     mandatory=mandatory, exploratory=explore_routes or decisive,
                     priority="P1" if decisive else "P2" if mandatory else "P3",
                     action=action)

        for task in baseline:
            if task["base_id"] != base or task["kind"] == "core_route":
                continue
            kind = task["kind"]
            stay = kind in ("housing_price_reference", "remote_work_context")
            research(base, "stay" if stay else "daily_cost", base,
                     {"kind": kind, "baseline": True}, mandatory=True,
                     priority="P1" if stay else "P2")

        for component in economic["missing_components"]:
            reason = None
            if component not in ("housing", "intercity"):
                # A supplied snapshot is not proof of a production feed. Keep
                # record gaps distinct from the missing input in production.
                status = context["full_window_record_status"][component]
                reason = {
                    "input_not_configured": "full_window_producer_not_configured",
                    "no_records": "full_window_input_empty",
                    "component_without_records": "full_window_component_without_records",
                    "city_without_records": "full_window_city_without_records",
                    "basket_incompatible": "full_window_basket_incompatible",
                    "matching_record": "full_window_record_not_reflected",
                }[status]
            needs_scenario = (component in ("intercity", "extra_hotel")
                              and bool(context["unresolved_nonlocal_visit_ids"]))
            if needs_scenario:
                scenario[base].add(component)
            if reason:
                counts["data_input_blocked"] += 1
                blockers[reason][base].add(component)
            elif needs_scenario:
                counts["scenario_only_blocked"] += 1
            else:
                research(base, "stay" if component == "housing" else "cost", base,
                         {"kind": "cost_component", "component": component, "baseline": False},
                         exploratory=explore_cost,
                         priority="P1" if component in ("housing", "intercity") else "P2")

        if economic["work_ready_expense_range_brl"] is None:
            research(base, "stay", base, {"kind": "work_ready_housing_cost", "baseline": False},
                     exploratory=explore_cost, priority="P1")
        # These flags are already visible on the canonical city row.
        counts["future_confirmation"] += int(not economic["two_person_remote_work_verified"])
        counts["future_confirmation"] += int(not economic["booking_confirmed"])

    research_batches = []
    for (priority, kind, topic, action), items in sorted(batches.items()):
        # One stay investigation per city; one route batch per destination/action.
        # Deduplicate identical source/origin/status triples, retaining provenance.
        base_ids = sorted({item["base_id"] for item in items})
        research_batches.append({
            "kind": kind, "topic_id": topic, "priority": priority, "action": action,
            "items": sorted(items, key=lambda i: (i["base_id"], i.get("kind", ""), i.get("component", ""))),
            "sources_by_base": {
                base: _leads(rows[base]["economics_and_stay"], kind, topic if kind == "route" else None)
                for base in base_ids
            },
        })
    # Keep baseline work visible ahead of purely exploratory batches; mixed
    # stay investigations can address baseline and deeper gaps together.
    research_batches.sort(key=lambda b: (
        not any(i["baseline"] for i in b["items"]),
        b["priority"], not any(i.get("must_visit") for i in b["items"]),
        -len(b["items"]), b["kind"], b["topic_id"], b["action"]))

    return {
        "gap_counts": {k: counts[k] for k in ("research_now", "deferred_research",
                                               "data_input_blocked", "scenario_only_blocked",
                                               "future_confirmation")},
        "research_batches": research_batches,
        "shared_blockers": [
            {"reason": reason, "affected_components_by_base": {
                base: sorted(components) for base, components in sorted(affected.items())}}
            for reason, affected in sorted(blockers.items())
        ],
        # One scenario decision, possibly overlapping data-input gaps.
        "visit_scenario_affected_components": {
            base: sorted(components) for base, components in sorted(scenario.items())},
        "limitations": [
            "Gap counts are not research effort; a batch can address multiple gaps.",
            "Scenario dependencies can overlap data-input gaps; counts are disjoint.",
            "Only input_not_configured establishes a missing input; supplied records do not establish a working producer.",
            "City evidence, cost gaps and operational flags remain in the canonical report.",
            "DATA46B selection gate is unchanged; exploration can run in parallel with baseline.",
            "Exploration uses per-city baseline, explicit preference, observed logistics and collective route bounds; it is not selection.",
            "Editorial priorities and collective bounds are not marginal decision impacts.",
        ],
    }
