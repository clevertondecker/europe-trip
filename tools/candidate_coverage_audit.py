"""DATA46B: read-only screening of every candidate; no new recommendation policy."""
from collections import Counter
from fractions import Fraction

from rec08_economic_comparison_model import (load_economic_sources, project_economics,
                                           planning_references)
from rec10_recommendation_policy import (FAVORABLE_SHARE, LONG_SHARE, RECOMMENDED_COVERAGE,
    PROXIMITY_FULL_UNITS)
from evidence_validation import is_https_url
from city_research_round2 import dining_reference_usable, coworking_references


# Editorial common screening basket, chosen by trip geography and interests,
# not by which cities already have data. Mandatory IDs are added explicitly.
CORE_DESTINATIONS = ("paris", "strasbourg", "basel", "freiburg", "interlaken", "vianden")


def candidate_report(candidates, destinations, profiles, economics, *, preferred_bases=(),
                     core_destinations=CORE_DESTINATIONS, must_visit_ids=()):
    """Explain REC10 and REC02, including the limits imposed by missing evidence.

    Bounds count unresolved destinations, never impute minutes, costs or routes.
    Editorial flags do not replace REC10 or establish a travel recommendation.
    """
    ids = set(destinations)
    bases = set(candidates)
    preferred = set(preferred_bases)
    core = set(core_destinations) | set(must_visit_ids)
    if (not core_destinations or len(set(core_destinations)) != len(core_destinations)
            or len(set(must_visit_ids)) != len(must_visit_ids) or not core <= ids):
        raise ValueError("Minimum screening basket must be within audit scope")
    if (not ids or not bases or set(profiles) != bases or set(economics) != bases
            or len(preferred) != len(preferred_bases) or not preferred <= bases):
        raise ValueError("Invalid DATA46B scope")
    rows = []
    for base in sorted(bases):
        c, profile, economic = candidates[base], profiles[base], economics[base]
        q = c["qualification"]
        if set(c["evidence"]) != ids:
            raise ValueError("Incomplete candidate evidence")
        assessed = set(q["rail_ids"]) | set(q["local_ids"]) | set(q["integral_other_minutes"])
        near = set(q["short_ids"]) | set(q["local_ids"])
        long = set(q["long_ids"])
        missing = ids - assessed
        if (not near <= assessed <= ids or not long <= assessed or near & long
                or q["assessed"]["numerator"] != len(assessed)
                or q["assessed"]["denominator"] != len(ids)):
            raise ValueError("Inconsistent REC10 assessment")
        n = len(ids)
        full = PROXIMITY_FULL_UNITS
        units = q["proximity_scope"]["numerator"]
        if q["proximity_scope"]["denominator"] != full * n or not 0 <= units <= full * len(assessed):
            raise ValueError("Inconsistent REC12B proximity")
        required = Fraction(full * n) * FAVORABLE_SHARE
        missing_full_needed = max(0, -(-(required - units) // full))
        coverage_required = -(-n * RECOMMENDED_COVERAGE.numerator // RECOMMENDED_COVERAGE.denominator)
        # Even if every unresolved destination were short, known long
        # references remain long. This is a sensitivity bound, not evidence.
        could_meet_proximity = units + full * len(missing) >= required
        robust_long_majority = Fraction(len(long), n) > LONG_SHARE
        comparisons = []
        for pair in c["logistics"]["pairs"]:
            peer = pair["peer_id"]
            common = set(pair["destination_ids"])
            if (peer not in bases - {base} or not common <= ids
                    or not common <= set(c["minimum_comparable_destination_ids"])
                    or not common <= set(candidates[peer]["minimum_comparable_destination_ids"])):
                raise ValueError("Invalid REC02 comparison scope")
            comparisons.append({
                "peer_id": peer, "kind": pair["kind"], "outcome": pair["outcome"],
                "destination_ids": list(pair["destination_ids"]),
                "omitted_destination_ids": list(pair["omitted_destination_ids"]),
                "must_visit_omitted": list(pair["must_visit_omitted"]),
                "weighted_minimum": pair["weighted_minimum"],
                "peer_weighted_minimum": pair["peer_weighted_minimum"],
                "difference_min": pair["difference_min"],
                "broad_scope": Fraction(len(common), n) >= RECOMMENDED_COVERAGE,
                "rec10_usable_on_both": (common <= set(q["rail_ids"])
                    and common <= set(candidates[peer]["qualification"]["rail_ids"])),
            })
        if len({p["peer_id"] for p in comparisons}) != len(comparisons):
            raise ValueError("Duplicate REC02 peers")
        # A conditional win is context, not sufficient qualification by itself.
        broad_favorable = any(p["broad_scope"] and p["rec10_usable_on_both"]
                              and not p["must_visit_omitted"]
                              and p["outcome"] in ("win", "tie") for p in comparisons)
        if robust_long_majority:
            signal = "documented_logistics_disadvantage"
        elif q["category"] == "recommended":
            signal = "competitive_logistics"
        elif q["category"] == "promising":
            signal = "potentially_competitive"
        else:
            signal = "indeterminate"
        gap_rows = []
        for d in sorted(missing):
            kinds = [kind for kind, members in q["practical_bands"].items() if d in members]
            if len(kinds) != 1:
                raise ValueError("Missing pair without exclusive REC10 outcome")
            gap_rows.append({"destination_id": d, "outcome": kinds[0],
                             "must_visit": d in q["must_pending_ids"]})
        # Equal minimum research across every candidate. Historical references
        # establish a starting point only, never a confirmed 2027 stay.
        core_missing = sorted(core - assessed)
        dimension_pending = []
        if not economic["housing_price_reference_count"]:
            dimension_pending.append("housing_price_reference")
        if not dining_reference_usable(economic["dining_reference"]):
            dimension_pending.append("city_specific_daily_cost_reference")
        if not economic["remote_work_context_available"]:
            dimension_pending.append("remote_work_context")
        minimum_ready = not core_missing and not dimension_pending
        # Do not call a thinly researched city competitive. Preserve actual
        # REC10 logistics and bounds as separate diagnostics while research is pending.
        screening_signal = signal if minimum_ready else "indeterminate"
        # Preserve all gaps and all bases, including low-signal cities. Do not
        # turn a transport-only disadvantage into exclusion from the trip.
        rows.append({
            "base_id": base, "name": profile["name"], "country": profile["country"],
            "corridor": profile["corridor"], "previously_preferred": base in preferred,
            "rec10_category": q["category"], "rec10_reason": q["reason"],
            "editorial_signal": screening_signal, "observed_logistics_signal": signal,
            "broad_favorable_common_scope": broad_favorable, "excluded": False,
            "minimum_screening": {
                "status": "documentary_baseline_complete" if minimum_ready else "research_pending",
                "core_assessed": len(core & assessed),
                "core_total": len(core),
                "missing_core_destination_ids": core_missing,
                "missing_reference_dimensions": dimension_pending,
                "ready_for_deeper_comparison": minimum_ready,
                "operational_or_financial_decision_ready": False,
            },
            "assessed": q["assessed"], "assessed_weighted": q["assessed_weighted"],
            "near_ids": sorted(near), "long_ids": sorted(long),
            "must_pending_ids": q["must_pending_ids"],
            "sensitivity": {
                "scope_size": n, "unresolved_count": len(missing),
                "near_count_bounds": [len(near), len(near) + len(missing)],
                "long_count_bounds": [len(long), len(long) + len(missing)],
                "additional_near_needed": missing_full_needed,
                "proximity_scope_bounds": {
                    "lower_units": units, "upper_units": units + full * len(missing),
                    "denominator": full * n},
                "additional_assessed_needed_unweighted": max(0, coverage_required - len(assessed)),
                "proximity_threshold_possible": could_meet_proximity,
                "known_long_majority_even_if_all_gaps_short": robust_long_majority,
                "could_change_recommended_proximity_or_coverage": bool(missing and could_meet_proximity
                    and not robust_long_majority and q["category"] != "recommended"),
            },
            "comparisons": comparisons,
            "uncomparable_peer_ids": sorted(bases - {base} - {p["peer_id"] for p in comparisons}),
            "planning_only_destination_ids": c["planning_only_destination_ids"],
            "gaps": gap_rows,
            "economics_and_stay": economic,
            "operationally_confirmed": False,
        })
    all_screened = all(r["minimum_screening"]["ready_for_deeper_comparison"] for r in rows)
    return {
        "scope": sorted(ids), "base_count": len(rows), "previously_preferred": sorted(preferred),
        # Legacy names: these describe the uniform formal comparison gate.
        # DATA47D exploratory investigations are independent of this gate.
        "research_phase": "deeper_comparison" if all_screened else "uniform_baseline_research",
        "selective_deepening_allowed": all_screened,
        "minimum_screening": {
            "core_destination_ids": sorted(core),
            "core_pairs_total": len(core) * len(rows),
            "core_pairs_missing": sum(len(r["minimum_screening"]["missing_core_destination_ids"]) for r in rows),
            "baseline_complete_ids": [r["base_id"] for r in rows
                if r["minimum_screening"]["ready_for_deeper_comparison"]],
            "baseline_pending_ids": [r["base_id"] for r in rows
                if not r["minimum_screening"]["ready_for_deeper_comparison"]],
            "all_candidates_screened": all_screened,
            "research_tasks": [
                {"base_id": r["base_id"], "destination_id": g["destination_id"],
                 "kind": "core_route", "outcome": g["outcome"], "must_visit": g["must_visit"]}
                for r in rows for g in r["gaps"] if g["destination_id"] in core
            ] + [
                {"base_id": r["base_id"], "kind": kind}
                for r in rows for kind in r["minimum_screening"]["missing_reference_dimensions"]
            ],
        },
        "signals": dict(Counter(r["editorial_signal"] for r in rows)),
        "unresolved_pairs": sum(len(r["gaps"]) for r in rows),
        "alternative_ids_with_positive_signal": [r["base_id"] for r in rows
            if all_screened and not r["previously_preferred"] and r["editorial_signal"] in
            ("competitive_logistics", "potentially_competitive")],
        "research_groups": {
            "route_gaps_could_change_qualification": [r["base_id"] for r in rows
                if r["sensitivity"]["could_change_recommended_proximity_or_coverage"]],
            "mandatory_gaps": [r["base_id"] for r in rows if r["must_pending_ids"]],
            "other_route_gaps": [r["base_id"] for r in rows if r["gaps"]
                and not r["sensitivity"]["could_change_recommended_proximity_or_coverage"]],
            "cost_or_stay_pending": [r["base_id"] for r in rows
                if r["economics_and_stay"]["missing_components"]
                or not r["economics_and_stay"]["two_person_remote_work_verified"]],
        },
        "bases": rows, "global_ranking": False, "finalists_selected": False,
        "official_plan_modified": False,
        "limitations": [
            "Fixed audited basket; not a complete personalized wishlist.",
            "Minimum screening uses identical core destinations and reference dimensions for every city. Historical price and work context are not verified availability or work readiness.",
            "Do not select finalists while the common documentary baseline is incomplete; a completed baseline still does not demonstrate the best city.",
            "research_phase and selective_deepening_allowed refer to formal common screening, not permission for DATA47D exploratory research.",
            "REC02 minima compare only their explicit common destination set; indicative options are not minima.",
            "Near/long counts are factual bounds; graded proximity bounds assume full contribution of each unresolved destination at most. They are not predicted times or proof of REC10 qualification.",
            "REC08 documentary observations and historical context are not confirmed 2027 bookings, remote-work suitability or comparable total costs.",
            "No candidate is excluded. Return, frequency, exact station access and operation remain unconfirmed.",
        ],
    }


def stay_reference_context(row, basket, coworking):
    """Minimum actionable references; retain weaker/negative context separately.

    REC08 owns the stay terms and price calculation. Historical references
    do not prove availability, equivalent costs or suitability for two workers.
    """
    h = row["housing"]
    prices = planning_references(row, basket)
    # A catalogue snapshot without an individual source or confirmed
    # two-adult/short-stay conditions is useful context, not a minimum lead.
    individual_urls = {x["source_url"] for x in h["rec06_listings"]
                       if x["housing_monthly_terms"]["applicable"]}
    individual_urls.update(x["listing_url"] for x in h["historical_offers"]
                           if is_https_url(x.get("listing_url"))
                           and x.get("two_adults_confirmed") is True
                           and x.get("short_stay_56_to_60_nights_confirmed") is True)
    eligible = [x for x in prices if x["source_url"] in individual_urls]
    quotes = h["same_window_observations"]
    # Do not count the same listing twice, or use a less precise alias
    # to bypass a documented incompatible REC06 contract.
    from housing_finance_model import listing_key
    seen = {listing_key(x["source_url"]) for x in eligible + quotes}
    blocked = {listing_key(x["source_url"]) for x in h["rec06_listings"]
               if not x["housing_monthly_terms"]["applicable"]}
    monthly = []
    for x in h.get("monthly_references", []):
        key = listing_key(x["source_url"])
        if (x["evidence_state"] != "qualified" or not x["stay_terms"]["applicable"]
                or key in seen or key in blocked):
            continue
        seen.add(key)
        monthly.append(x)
    # Only affirmative advertised access counts as a plausible lead.
    work = [x["source_url"] for x in h["rec06_listings"]
            if x["housing_monthly_terms"]["applicable"]
            and x.get("advertised_internet") == "included"
            and x.get("remote_work_note")]
    work.extend(x["source_url"] for x in quotes
                if all(x["amenities"].get(k) is True for k in
                       ("internet_verified", "work_space_verified")))
    # A directory with unknown opening hours or explicitly incompatible hours
    # cannot complete this requirement. Preserve it in the report as context.
    coworking_lead = bool(coworking and coworking.get("schedule")
                         and coworking.get("late_work_compatible") is not False
                         and is_https_url(coworking.get("source_url")))
    if coworking_lead:
        work.append(coworking["source_url"])
    return {
        "housing_price_reference_count": len(eligible) + len(quotes) + len(monthly),
        "housing_price_reference_examples": [
            {"source_url": x["source_url"], "monthly_eur": x["monthly_eur"], "basis": x["basis"]}
            for x in eligible] + [
            {"source_url": x["source_url"], "expense_brl": x["expense_brl"],
             "checked_at": x["checked_at"], "basis": "same_window_documentary_observation"}
            for x in quotes] + [
            {"source_url": x["source_url"],
             ("average_eur_per_30_days" if x.get("price_basis") == "advertised_average_per_30_days"
              else "monthly_eur"): x["advertised_monthly"],
             "checked_at": x["checked_at"], "basis": x["stay_terms"]["basis"]}
            for x in monthly],
        "historical_price_context_count": len(prices),
        "remote_work_context_available": bool(work),
        "remote_work_context_sources": sorted(set(work)),
        "remote_work_negative_or_unresolved": [
            {"source_url": x["source_url"], "advertised_internet": x["advertised_internet"],
             "note": x["remote_work_note"]}
            for x in h["rec06_listings"] if x.get("advertised_internet") != "included"] + [
            {"source_url": x["source_url"], "advertised_internet": "included" if x["utilities"].get("internet") is True else "unknown",
             "note": "Sinal documental de infraestrutura; não verifica aptidão do imóvel ou da cidade.",
             "remote_work_signal": x["remote_work_signal"]}
            for x in h.get("monthly_references", []) if x.get("remote_work_signal")
            and (x["remote_work_signal"]["workspace_advertised"] is False
                 or x["remote_work_signal"]["upload_mbps"] is None)],
        "coworking_reference": coworking,
    }



def full_window_record_status(sources, base, component, basket):
    """Describe supplied records, not the existence of a working producer."""
    if "full_window_components" not in sources:
        return "input_not_configured"
    records = sources["full_window_components"]
    if not records:
        return "no_records"
    component_records = [r for r in records if r.get("component") == component]
    if not component_records:
        return "component_without_records"
    city_records = [r for r in component_records if r.get("base_id") == base]
    if not city_records:
        return "city_without_records"
    if not any(r.get("basket") == basket for r in city_records):
        return "basket_incompatible"
    # REC08, not this diagnostic, validates applicable records.
    return "matching_record"


def decision_research_context(row, candidate, sources, basket):
    """Read-only leads and prerequisites from the very same REC08/REC01 snapshot."""
    housing = row["housing"]
    leads = []
    def lead(url, origin, status):
        if is_https_url(url):
            leads.append({"source_url": url, "origin": origin, "status": status})

    for x in housing["monthly_references"]:
        terms = x["stay_terms"]
        # Applicability combines evidence quality, platform rules and duration.
        # Only an explicit failed bound supports a duration incompatibility.
        if terms["minimum_met"] is False or terms["maximum_met"] is False:
            status = "terms_incompatible"
        elif terms["minimum_met"] is None or terms["maximum_met"] is None:
            status = "terms_unknown"
        elif x["evidence_state"] != "qualified":
            status = x["evidence_state"]
        elif not terms["applicable"]:
            status = "terms_unknown"
        else:
            status = x["evidence_state"]
        lead(x["source_url"], "monthly_reference", status)
    for x in housing["documentary_candidates"]:
        lead(x["source_url"], "documentary_candidate", x["status"])
    for x in housing["historical_offers"]:
        lead(x.get("listing_url") or x.get("catalogue_url"), "historical_offer", "historical")
    for x in housing["rec06_listings"]:
        terms = x["housing_monthly_terms"]
        if terms["minimum_met"] is False or terms["maximum_met"] is False:
            status = "terms_incompatible"
        elif not terms["applicable"]:
            status = "terms_unknown"
        else:
            status = "planning_estimate"
        lead(x["source_url"], "rec06_listing", status)

    # Pair-specific evidence only. A historical or conflicting source is a lead,
    # not a usable route or a confirmation of operating hours.
    route_leads = {}
    for dest, cell in candidate["evidence"].items():
        route_leads[dest] = [
            {"source_url": cell[k], "origin": k, "status": cell.get("status") or "unknown"}
            for k in ("source_url", "reference_source_url", "historical_source_url")
            if is_https_url(cell.get(k))
        ]
    unresolved_visits = sorted(x["destination_id"] for x in row["intercity"]["visits"]
                               if not x["local"] and x["visit"]["kind"] not in ("dated_day", "dated_span"))
    return {
        "housing_leads": leads,
        "route_leads": route_leads,
        "unresolved_nonlocal_visit_ids": unresolved_visits,
        "full_window_record_status": {
            component: full_window_record_status(sources, row["base_id"], component, basket)
            for component in row["missing_components"] if component not in ("housing", "intercity")
        },
    }


def audit_candidates(candidates, destinations, research, *, preferred_bases=(), rec06_overlay=None,
                     must_visit_ids=(), sources=None, include_stay_details=False):
    """Reuse REC08 for every profile with one source snapshot and one basket.

    A single-city projection is supported by REC08. No cross-batch economic
    winner is invented; REC09 remains the selected-base decision workflow.
    """
    profiles = {c["id"]: c for c in research["cities"]}
    sources = load_economic_sources(research) if sources is None else sources
    if rec06_overlay is not None:
        sources = {**sources, "rec06": rec06_overlay}
    coworking = coworking_references(sources["round2"])
    economics = {}
    basket = None
    for base in sorted(candidates):
        projection = project_economics([base], list(destinations), research=research,
            local_by_base={base: candidates[base]["qualification"]["local_ids"]}, sources=sources)
        if basket is None:
            basket = projection["basket"]
        elif basket != projection["basket"]:
            raise ValueError("Different economic baskets")
        row = projection["cities"][base]
        h = row["housing"]
        economics[base] = {
            **stay_reference_context(row, projection["basket"], coworking.get(base)),
            "documented_ranges_brl": row["documented_ranges_brl"],
            "complete_cost_range_brl": row["complete_cost_range_brl"],
            "missing_components": row["missing_components"],
            "historical_housing_summary": h["historical_summary"],
            "historical_offer_count": len(h["historical_offers"]),
            "rec06_listing_count": len(h["rec06_listings"]),
            "documentary_candidate_count": len(h["documentary_candidates"]),
            "same_window_observation_count": len(h["same_window_observations"]),
            "work_ready_expense_range_brl": h["work_ready_expense_range_brl"],
            "dining_reference": row["dining_reference"],
            "two_person_remote_work_verified": False,
            "booking_confirmed": h["booking_confirmed"],
            "decision_research_context": decision_research_context(row, candidates[base], sources, projection["basket"]),
        }
        if include_stay_details:
            economics[base]["stay_details"] = {key: h[key] for key in (
                "rec06_listings", "monthly_references", "monthly_reference_groups",
                "same_window_observations", "documentary_candidates")}

    report = candidate_report(candidates, destinations, profiles, economics,
                              preferred_bases=preferred_bases,
                              must_visit_ids=must_visit_ids)
    report["economic_basket"] = basket
    from data47d_decision_sufficiency_model import project_decision_sufficiency
    report["decision_sufficiency"] = project_decision_sufficiency(report)
    return report
