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
            add(x.get("source_url"), "housing_price_reference", "documentary")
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
    The DATA46B global gate is unchanged.
    """
    rows = {r["base_id"]: r for r in report["bases"]}
    baseline = report["minimum_screening"]["research_tasks"]
    ready = report["selective_deepening_allowed"]
    if ready != all(r["minimum_screening"]["ready_for_deeper_comparison"]
                    for r in rows.values()):
        raise ValueError("Inconsistent DATA46B baseline gate")

    baseline_keys = {(t["base_id"], t["kind"], t.get("destination_id")) for t in baseline}
    counts = Counter()
    batches = defaultdict(list)
    blockers = defaultdict(lambda: defaultdict(set))

    def research(base, kind, topic, gap, *, mandatory=False, priority="P2", action=None):
        if not mandatory and not ready:
            counts["deferred_research"] += 1
            return
        counts["research_now"] += 1
        # Separate route actions: reconciling a conflict is not discovering a route.
        batches[(priority, kind, topic, action or "investigate")].append({
            "base_id": base, **gap,
        })

    for base, row in sorted(rows.items()):
        economic = row["economics_and_stay"]
        context = economic.get("decision_research_context", {})
        for gap in sorted(row["gaps"], key=lambda g: g["destination_id"]):
            dest = gap["destination_id"]
            mandatory = (base, "core_route", dest) in baseline_keys
            decisive = gap["must_visit"] or row["sensitivity"]["could_change_recommended_proximity_or_coverage"]
            action = {"disputed": "resolve_conflict", "partial": "complete_documentation",
                      "inconclusive": "complete_documentation", "unknown": "discover_evidence"}.get(
                          gap["outcome"], "review_evidence")
            research(base, "route", dest, {**gap, "baseline": mandatory},
                     mandatory=mandatory, priority="P1" if decisive else "P2" if mandatory else "P3",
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
            reasons = []
            if component not in ("housing", "intercity"):
                # A supplied snapshot is not proof of a production feed. Keep
                # record gaps distinct from the missing input in production.
                status = context.get("full_window_record_status", {}).get(component, "input_not_configured")
                reasons.append({
                    "input_not_configured": "full_window_producer_not_configured",
                    "no_records": "full_window_input_empty",
                    "component_without_records": "full_window_component_without_records",
                    "city_without_records": "full_window_city_without_records",
                    "basket_incompatible": "full_window_basket_incompatible",
                    "matching_record": "full_window_record_not_reflected",
                }[status])
            if component in ("intercity", "extra_hotel") and context.get("unresolved_nonlocal_visit_ids"):
                reasons.append("visit_dates_or_grouping")
            if reasons:
                counts["blocked_documentary"] += 1
                for reason in reasons:
                    blockers[reason][base].add(component)
            else:
                research(base, "stay" if component == "housing" else "cost", base,
                         {"kind": "cost_component", "component": component, "baseline": False},
                         priority="P1" if component in ("housing", "intercity") else "P2")

        if economic["work_ready_expense_range_brl"] is None:
            research(base, "stay", base, {"kind": "work_ready_housing_cost", "baseline": False},
                     priority="P1")
        # These flags are already visible on the canonical city row.
        counts["future_confirmation"] += int(not economic["two_person_remote_work_verified"])
        counts["future_confirmation"] += int(not economic["booking_confirmed"])

    research_batches = []
    for (priority, kind, topic, action), items in sorted(batches.items()):
        # One stay investigation per city; one route batch per destination/action.
        # Attach each source once per city inside its batch, retaining provenance.
        base_ids = sorted({item["base_id"] for item in items})
        research_batches.append({
            "kind": kind, "topic_id": topic, "priority": priority, "action": action,
            "items": sorted(items, key=lambda i: (i["base_id"], i.get("kind", ""), i.get("component", ""))),
            "sources_by_base": {
                base: _leads(rows[base]["economics_and_stay"], kind, topic if kind == "route" else None)
                for base in base_ids
            },
        })
    # Prefer mandatory destinations within a priority, then group work by topic.
    research_batches.sort(key=lambda b: (
        b["priority"], not any(i.get("must_visit") for i in b["items"]),
        -len(b["items"]), b["kind"], b["topic_id"], b["action"]))

    return {
        "gap_counts": {k: counts[k] for k in ("research_now", "deferred_research",
                                               "blocked_documentary", "future_confirmation")},
        "research_batches": research_batches,
        "shared_blockers": [
            {"reason": reason, "affected_components_by_base": {
                base: sorted(components) for base, components in sorted(affected.items())}}
            for reason, affected in sorted(blockers.items())
        ],
        "limitations": [
            "Gap counts are not research effort; a batch can address multiple gaps.",
            "Shared blockers can overlap; count blocked gaps only once.",
            "City evidence, cost gaps and operational flags remain in the canonical report.",
            "DATA46B gate is unchanged; no ranking or finalist selection.",
            "Editorial priorities and collective bounds are not marginal decision impacts.",
        ],
    }
