"""FIN22 documentary sensitivity; never a scenario adoption or ranking."""
from datetime import date
from decimal import Decimal

from rec08_economic_comparison_model import comparison_basket
from stay_financial_projection import housing_planning_summary

BASE_IDS = ("colmar", "selestat", "strasbourg", "mulhouse", "metz",
            "saverne", "saint_louis", "benfeld", "brumath", "rouffach",
            "barr", "chatenois", "haguenau", "thionville", "belfort")


def housing_sensitivity(destination_ids, *, month, nights, research, evidence,
                        rec06, eur_fx, chf_fx):
    """One reproducible window; missing housing stays unknown."""
    from housing_finance_model import housing_finance_options
    basket = comparison_basket(destination_ids,
                               sensitivity_window=(date(2027, month, 1), nights))
    rows = housing_finance_options(basket, research, evidence, rec06)
    cities = {}
    for base in BASE_IDS:
        cities[base] = housing_planning_summary(base, basket, rows, evidence,
                                                eur_fx, chf_fx)
    return {"basket": basket, "cities": cities,
            "official_plan_modified": False, "applied_to_official_budget": False}


def documentary_inventory(evidence, basket):
    """Keep candidate evidence visible without making it a priced stay."""
    inventory = {}
    for base in BASE_IDS:
        candidates = evidence["candidates"]["by_base"].get(base, [])
        matched = [c for c in candidates if any(
            o["checkin"] == basket["checkin"] and o["checkout"] == basket["checkout"]
            for o in c.get("planning_observations", []))]
        inventory[base] = {"candidate_count": len(candidates),
                           "exact_window_candidate_count": len(matched),
                           "candidates": candidates}
    return inventory


def partial_expense(row):
    """Subtotal of known components, excluding refundable deposit and outings."""
    components = {"moradia": (row["housing"] or {}).get("expense_brl"),
                  "supermercado": row["groceries"].get("amount_brl"),
                  "restaurantes": row["dining"].get("amount_brl"),
                  "transporte urbano": row["urban_transport"].get("amount_brl")}
    known = [Decimal(str(value)) for value in components.values() if value is not None]
    missing = [name for name, value in components.items() if value is None]
    return {"amount_brl": sum(known, Decimal(0)) if known else None,
            "missing": missing + ["passeios intermunicipais", "pernoites e última milha"]}


def routine_sensitivity(report, *, vacation_days, eur_fx):
    """Reuse FIN09A consumption and urban producers on an isolated calendar.

    Checkout is a consumption day, consistent with the existing stay model.
    No dated outings are inferred; intercity and extra hotels remain pending.
    """
    from stay_financial_projection import _food, _transport, food_period_counts
    basket = report["basket"]
    days = basket["nights"] + 1
    if type(vacation_days) is not int or not 0 <= vacation_days <= days:
        raise ValueError("Dias de férias inválidos")
    cities = {}
    for base, housing in report["cities"].items():
        plan = {"base_city": base, "departure_date": basket["checkin"],
                "italy_days": 0, "total_days": days, "vacation_days": vacation_days}
        scope = {"window": basket, "days": days}
        groceries, dining = _food(plan, scope, eur_fx)
        urban = _transport(plan, scope, eur_fx)
        cities[base] = {"housing": housing, "groceries": groceries,
                        "dining": dining, "urban_transport": urban,
                        "intercity": None, "extra_hotel": None,
                        "complete_cost_brl": None}
    return {**report, "cities": cities, "food_periods": food_period_counts(plan),
            "vacation_days": vacation_days}


def fare_sensitivity(report, *, rows, evidence, sources, eur_fx, chf_fx,
                     local_by_base=None):
    """FIN08 pairwise tradeoffs over the same hypothetical visits.

    Historical fare references are not confirmed trips or complete costs.
    """
    from rec08_economic_comparison_model import _rail
    from destination_identity import outing_destination_id
    from fin08_base_tradeoff_model import compare_rent_transport
    basket = report["basket"]
    local_by_base = local_by_base or {}
    cities = {}
    for base in report["cities"]:
        local = {outing_destination_id(base)}
        local.update(outing_destination_id(d) for d in local_by_base.get(base, ()))
        cities[base] = {"intercity": _rail(base, basket, local, sources)}
    projection = {"basket": basket, "base_ids": list(cities), "cities": cities,
                  "regional_products": sources["fares"].get("regional_products", [])}
    return compare_rent_transport(projection, rows, evidence,
                                  eur_fx=eur_fx, chf_fx=chf_fx)


def connectivity_sensitivity(recommendation, *, projection_options=None):
    """Paris documentary screen; not a new eligibility or ranking rule."""
    from practical_trip_comparison_model import project_destination_time_limit
    if "paris" not in recommendation["scope"]["destination_ids"]:
        return None
    available = {row["base_id"] for row in recommendation["candidates"]}
    eligible = [base for base in BASE_IDS if base in available]
    rows = project_destination_time_limit(
        recommendation, eligible, "paris", 180,
        include_return=True, projection_options=projection_options) if eligible else {}
    return {base: rows.get(base, {"status": "indeterminate", "local": False,
                                  "outbound": None, "inbound": None})
            for base in BASE_IDS}


def destination_coverage(recommendation, *, projection_options=None, limit=180):
    """Count documentary bilateral time screens, never operational feasibility."""
    from practical_trip_comparison_model import project_destination_time_limit
    available = {row["base_id"] for row in recommendation["candidates"]}
    eligible = [base for base in BASE_IDS if base in available]
    destinations = recommendation["scope"]["destination_ids"]
    result = {base: {"within": 0, "above": 0, "unknown": 0, "local": 0}
              for base in BASE_IDS}
    from practical_trip_comparison_model import read_internal_evidence
    from rec06_base_research_model import current_projection_options
    options = current_projection_options() if projection_options is None else projection_options
    evidence = read_internal_evidence(options.get("rec06_overlay")) if eligible else None
    for dest in destinations:
        rows = project_destination_time_limit(recommendation, eligible, dest, limit,
                    include_return=True, projection_options=options, evidence=evidence) if eligible else {}
        for base in BASE_IDS:
            row = rows.get(base, {})
            key = "local" if row.get("local") else {
                "met": "within", "not_met": "above"}.get(row.get("status"), "unknown")
            result[base][key] += 1
    return result


def documentary_frontier(report, coverage):
    """Two-objective frontier, only complete time coverage and documented housing.

    Excludes unknowns from the calculation, not from the displayed inventory.
    No total-cost or operational recommendation is implied.
    """
    eligible = {}
    for base, row in report["cities"].items():
        h = row["housing"] or {}
        cov = coverage.get(base)
        if (h.get("comparison_scope") != "documented" or
                h.get("expense_brl") is None or not cov or cov["unknown"]):
            continue
        eligible[base] = (h["expense_brl"], cov["within"] + cov["local"])
    frontier = [base for base, (cost, access) in eligible.items()
                if not any(other != base and c <= cost and a >= access and
                           (c < cost or a > access)
                           for other, (c, a) in eligible.items())]
    return {"eligible": list(eligible), "frontier": frontier if len(eligible) >= 2 else [],
            "insufficient": len(eligible) < 2}
