"""FIN06A diagnostic replay; only versioned public data and synthetic choices.

Run from repository root: python -m tools.audit_fin06a_financial_traceability
No Drive, cloud store, session, private quote or persisted TripPlan is accessed.
Output is a diagnostic, not another price catalogue or a budget provider.
"""
from copy import deepcopy
from decimal import Decimal
import json

from attractions_model import load_attractions, load_base_routes
from budget_composition_model import compose_budget, simulation_origins
from data_model import get_scenario, load_data
from financial_comparison_model import compare_route_estimates
from financial_dashboard_model import dashboard_projection
from housing_finance_model import monthly_stay_amount
from italy_honeymoon_model import (
    flexible_proposal_snapshot, italy_budget_preview, load_honeymoon, ticket_sample,
    AIRPORT_TICKET_IDS,
)
from official_budget_model import official_budget_for_plan, REFERENCE_EUR_BRL, REFERENCE_CHF_BRL
from rec08_economic_comparison_model import housing_window
from route_budget_model import current_itinerary_projection, route_budget_projection
from trip_plan_model import new_plan, validate_plan
from itinerary_flow_model import (add_undated_choices, upsert_choice, remove_choice,
                                  selected_rows, FRANCE_STAGE)
from destination_identity import outing_destination_id
from ux502_destination_interests_model import empty_interests, set_interest
from trip01_supplemental_discovery import build_trip_discovery
from unified_budget import resolve_french_budget, scenario_total


PUBLIC_DESTINATIONS = ("nancy", "strasbourg", "mulhouse", "basel", "interlaken")


def synthetic_plan():
    plan = new_plan(base="metz")
    plan["plan_id"] = "trip-fin06a-synthetic"
    return plan


def consumer_fixture(catalog):
    plan = add_undated_choices(synthetic_plan(), catalog, list(PUBLIC_DESTINATIONS),
                              FRANCE_STAGE)
    return upsert_choice(plan, catalog, "mulhouse", ["mulhouse_train"])


def audit():
    data = load_data()
    catalog, routes = load_attractions(), load_base_routes()
    plan = synthetic_plan()
    before = deepcopy((data, catalog, routes, plan))
    scenario = get_scenario(data, plan["budget_scenario"])
    budget = resolve_french_budget(scenario, False)
    reports = {}

    def changed(**updates):
        candidate = {**deepcopy(plan), **updates}
        validate_plan(candidate)
        return candidate

    def project(candidate, **kwargs):
        return current_itinerary_projection(data, False, candidate, catalog=catalog, **kwargs)

    def add(name, candidate, **kwargs):
        reports[name] = project(candidate, **kwargs)
        return reports[name]

    add("empty", plan)
    known = changed(packages={"nancy": []})
    add("known_destination", known)
    add("unknown_destination", changed(packages={"nancy": [], "interlaken": []}))
    add("removed_destination", plan)
    add("free_attraction", changed(packages={"nancy": ["nancy_stanislas"]}))
    add("unknown_attraction", changed(packages={"nancy": ["nancy_majorelle"]}))
    add("paid_attraction", changed(packages={"mulhouse": ["mulhouse_train"]}))
    add("removed_paid_attraction", changed(packages={"mulhouse": []}))
    public_five = changed(packages={k: [] for k in
                           ("nancy", "strasbourg", "mulhouse", "basel", "interlaken")})
    add("five_public_destinations", public_five)
    add("base_change", {**deepcopy(known), "base_city": "strasbourg"})
    add("europe_longer", changed(total_days=75))
    shorter = changed(italy_days=15)
    extended = changed(italy_days=15, total_days=75)
    add("italy_15_without_hypothesis", shorter)
    add("italy_15_extended_without_hypothesis", extended)
    add("higher_outing_fx", known, eur_fx=7.3)
    add("target_60k", known, target=60000)
    add("target_70k", known, target=70000)
    add("dated_visit", {**deepcopy(known), "assignments": {"2027-10-02": "nancy"}})
    add("two_destinations", changed(packages={"nancy": [], "strasbourg": []}))
    add("mandatory_preference_only", changed(mandatory_destinations=["nancy"]))

    # Same pure edit contracts used by planning_session, not persisted UI state.
    discovery = build_trip_discovery()
    wishes = set_interest(empty_interests(), "nancy", "interested", discovery)
    wishes_before = deepcopy(wishes)
    canonical = {}
    def record(name, candidate):
        validate_plan(candidate)
        add(name, candidate)
        canonical[name] = {
            "revision": candidate["revision"],
            "packages": deepcopy(candidate["packages"]),
            "flexible_visits": deepcopy(candidate["flexible_visits"]),
            "selected": selected_rows(candidate, catalog),
            "wish_ids": [outing_destination_id(x["destination_id"]) for x in wishes["items"]],
        }
        return candidate

    current = record("wish_only", plan)
    current = record("canonical_known", add_undated_choices(current, catalog, ["nancy"], FRANCE_STAGE))
    current = record("canonical_unknown", add_undated_choices(current, catalog, ["interlaken"], FRANCE_STAGE))
    current = record("canonical_mulhouse", add_undated_choices(current, catalog, ["mulhouse"], FRANCE_STAGE))
    current = record("canonical_paid", upsert_choice(current, catalog, "mulhouse", ["mulhouse_train"]))
    current = record("canonical_unpaid", upsert_choice(current, catalog, "mulhouse", []))
    for dest in ("mulhouse", "interlaken", "nancy"):
        current = record("canonical_remove_" + dest, remove_choice(current, catalog, dest))
    if wishes != wishes_before:
        raise AssertionError("Route editing mutated the separate wishlist")
    add("consumer_fixture", consumer_fixture(catalog))

    # Reuse the exact simulation/ledger contracts. All input values below
    # are invented fixtures to exercise behavior, not market estimates.
    def custom(name, candidate, *, terms=None, italy=None, **overrides):
        window = housing_window(candidate)
        args = dict(french_days=candidate["total_days"] - candidate["italy_days"],
                    lodging_nights=window["nights"], outings_weekly=0,
                    outing_couple_eur=0, use_budget_dining=True,
                    fx_brl_per_eur=REFERENCE_EUR_BRL, compare_historical_cap=False)
        args.update(overrides)
        result = scenario_total(scenario, budget, **args)
        origins = simulation_origins(budget, result, fx=args["fx_brl_per_eur"],
                                     chf_fx=REFERENCE_CHF_BRL, window=window,
                                     quoted_rent=overrides.get("rent_override_eur_month"),
                                     charged_months=overrides.get("rent_override_charge_months"))
        composition = compose_budget(scenario, budget, result, custom=True,
                                     origins=origins, window=window, terms=terms,
                                     italy_days=candidate["italy_days"], italy=italy)
        reports[name] = route_budget_projection(
            candidate, result, catalog=catalog, routes=routes,
            composition=composition, eur_fx=args["fx_brl_per_eur"])
        return result

    custom("housing_prorata", plan, rent_override_eur_month=650)
    custom("housing_two_months", plan, rent_override_eur_month=650,
           rent_override_charge_months=2)
    custom("housing_with_deposit", plan, rent_override_total_brl=10000,
           housing_fee_brl=300, terms={"refundable_deposit_brl": 2000})
    custom("reprice_inherited_euro", known, fx_brl_per_eur=7.3, reprice_euro_components=True)

    italy_data = load_honeymoon()
    values = dict(rome_hotel_night=150, coast_hotel_night=130, naples_hotel_night=90,
                  food_couple_per_day=75, extra_local_transport=150, additional_admissions=0)
    italy_cases = {}
    for name, rome, coast, naples, base in (
        ("ten_days", 4, 5, 0, "maiori"),
        ("fifteen_days", 5, 8, 1, "maiori"),
        ("other_coast", 5, 8, 1, "salerno"),
        ("redistributed_nights", 6, 7, 1, "maiori"),
        ("paid_italy_attraction", 5, 8, 1, "maiori"),
    ):
        snapshot = flexible_proposal_snapshot(italy_data, "balanced", rome_nights=rome,
                    coast_nights=coast, naples_nights=naples, coast_base=base,
                    reset_editorial=True)
        visits = ([{"destination_id": "italy_rome", "attractions": ["italy_rome__1"]}]
                  if name == "paid_italy_attraction" else [])
        sample = ticket_sample(italy_data, "balanced", snapshot=snapshot, visits=visits)
        allocations = {row["id"]: "italy" for row in sample["items"]
                       if row["id"] in AIRPORT_TICKET_IDS}
        preview = italy_budget_preview(italy_data, "balanced", values, REFERENCE_EUR_BRL,
                    italy_days=snapshot["days"], remaining_allowance_eur=100,
                    airport_allocations=allocations, snapshot=snapshot, visits=visits)
        italy_cases[name] = {k: preview[k] for k in (
            "eligible", "replacement_brl", "components_eur", "coverage_items",
            "missing_inputs", "window", "coast_base")}
        if name == "fifteen_days" and preview["eligible"]:
            custom("italy_15_with_hypothesis", shorter,
                   italy_override_brl=preview["replacement_brl"], italy=preview)
            custom("italy_15_extended_with_hypothesis", extended,
                   italy_override_brl=preview["replacement_brl"], italy=preview)

    if "italy_15_with_hypothesis" not in reports:
        raise AssertionError("Synthetic compatible Italy hypothesis was not eligible")

    def summary(report):
        dashboard = dashboard_projection(report)
        return {
            "subtotal_brl": report["partial_total_brl"],
            "known_outings_brl": report["known_outings_brl"],
            "reserve_brl": report["reserve_brl"], "deposit_brl": report["deposit_brl"],
            "base_days": report["base_days"], "italy_days": report["italy_days"],
            "italy_hypothesis_adopted": report["italy_hypothesis_adopted"],
            "italy_hypothesis_applied": report["italy_hypothesis_applied"],
            "italy_decision_origin": report["italy_decision_origin"],
            "pending": report["pending"], "other_pending": report["other_pending"],
            "conditional": report["conditional"], "free_visits": report["free_visits"],
            "breakdown": report["breakdown"], "destination_ids": report["destination_ids"],
            "groups": {g["key"]: {"amount_brl": g["amount_brl"], "states": g["states"],
                                  "rows": g["rows"]} for g in dashboard["groups"]},
            "reconciled": dashboard["total_brl"] == report["partial_total_brl"],
        }

    pairs = {
        "known_destination": "empty", "unknown_destination": "known_destination",
        "removed_destination": "known_destination", "free_attraction": "known_destination",
        "unknown_attraction": "known_destination", "paid_attraction": "removed_paid_attraction",
        "removed_paid_attraction": "paid_attraction", "base_change": "known_destination",
        "europe_longer": "empty", "italy_15_without_hypothesis": "empty",
        "italy_15_with_hypothesis": "italy_15_without_hypothesis",
        "housing_prorata": "empty", "housing_two_months": "housing_prorata",
        "housing_with_deposit": "empty", "higher_outing_fx": "known_destination",
        "reprice_inherited_euro": "known_destination", "target_70k": "target_60k",
        "dated_visit": "known_destination", "mandatory_preference_only": "empty",
        "wish_only": "empty", "canonical_known": "wish_only",
        "canonical_unknown": "canonical_known", "canonical_mulhouse": "canonical_unknown",
        "canonical_paid": "canonical_mulhouse", "canonical_unpaid": "canonical_paid",
        "canonical_remove_mulhouse": "canonical_unpaid",
        "canonical_remove_interlaken": "canonical_remove_mulhouse",
        "canonical_remove_nancy": "canonical_remove_interlaken",
        "italy_15_extended_without_hypothesis": "empty",
        "italy_15_extended_with_hypothesis": "italy_15_extended_without_hypothesis",
    }
    diagnostics = {}
    for after, initial in pairs.items():
        if after not in reports:
            continue
        a, b = reports[initial], reports[after]
        diagnostics[after] = {
            "before": initial, "before_brl": a["partial_total_brl"],
            "after_brl": b["partial_total_brl"],
            "delta_brl": b["partial_total_brl"] - a["partial_total_brl"],
            "pending_before": a["pending"], "pending_after": b["pending"],
            "other_pending_before": a["other_pending"], "other_pending_after": b["other_pending"],
        }
    official = official_budget_for_plan(data, False, public_five, catalog, routes)
    # Independent executions test model consistency only; UI parity is in AppTest.
    comparison = compare_route_estimates(reports["consumer_fixture"],
                                         project(consumer_fixture(catalog)))
    if (data, catalog, routes, plan) != before:
        raise AssertionError("Audit mutated input data")
    return {
        "source": {"kind": budget["source"], "snapshot_date": data["snapshot_date"],
                   "reference_fx_eur": budget["reference_fx_eur"],
                   "price_research_date": None, "sync_date": None,
                   "reference_components": scenario["components"],
                   "local_provisions": budget["amounts"]},
        "fixture": {"base": plan["base_city"], "total_days": plan["total_days"],
                    "italy_days": plan["italy_days"], "housing": housing_window(plan),
                    "five_destinations_are_synthetic": True},
        "scenarios": {name: summary(report) for name, report in reports.items()},
        "diagnostics": diagnostics,
        "canonical_edits": canonical,
        "italy_cases": italy_cases,
        "monthly_example_eur": {"prorata": monthly_stay_amount(650, 59),
                                 "two_months": monthly_stay_amount(650, 59, 2)},
        "consumer_comparison": {"historical_brl": official["total"],
                                "route_brl": reports["five_public_destinations"]["partial_total_brl"],
                                "same_scope_comparison_delta_brl": comparison["partial_delta_brl"]},
        "limitations": ["No live workbook or private plan accessed.",
                        "Grouped routes are not represented in the financial producer.",
                        "Manual values exercise mathematical substitution only; no functional adoption or 2027 quotes.",
                        "Consumer AppTest results are separate from this model replay."],
    }


def main():
    print(json.dumps(audit(), ensure_ascii=False, indent=2,
                     default=lambda value: str(value) if isinstance(value, Decimal) else _unsupported(value)))


def _unsupported(value):
    raise TypeError(type(value).__name__)


if __name__ == "__main__":
    main()
