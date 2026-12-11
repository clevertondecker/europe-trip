"""FIN04A: actual itinerary, no inherited outing floor and explicit unknowns."""
from copy import deepcopy
from decimal import Decimal
import unittest
from unittest.mock import patch

from attractions_model import load_attractions, load_base_routes
from data_model import load_data, get_scenario
from official_budget_model import official_budget_for_plan
from route_budget_model import itinerary_cost_basis, route_budget_projection
from trip_plan_model import new_plan


class RouteBudgetTests(unittest.TestCase):
    def setUp(self):
        self.data = load_data()
        self.plan = new_plan()
        self.catalog = load_attractions()
        self.routes = load_base_routes()
        self.basis = itinerary_cost_basis(self.data, False, self.plan)

    def estimate(self, plan=None, **kwargs):
        return route_budget_projection(self.plan if plan is None else plan, self.basis,
                                       catalog=self.catalog, routes=self.routes, **kwargs)

    def test_target_does_not_change_projection_and_small_fare_increases_subtotal(self):
        empty = self.estimate()
        plan = {**self.plan, "packages": {"colmar": []}}
        a = self.estimate(plan, target=60000)
        b = self.estimate(plan, target=70000)
        self.assertEqual(a["partial_total_brl"], b["partial_total_brl"])
        self.assertGreater(a["known_outings_brl"], 0)
        self.assertLess(a["known_outings_brl"], a["removed_outing_amount_brl"])
        self.assertEqual(a["partial_total_brl"] - empty["partial_total_brl"], a["known_outings_brl"])
        self.assertEqual(a["partial_difference_to_target_brl"] - b["partial_difference_to_target_brl"], 10000)
        self.assertEqual(a["partial_total_brl"], a["other_provisions_with_reserve_brl"] + a["known_outings_brl"])
        self.assertFalse(a["complete"] or a["confirmed_2027"])
        self.assertTrue(a["conditional"])

    def test_unknown_destinations_remain_pending_and_range_is_explicit(self):
        plan = {**self.plan, "packages": {"colmar": [], "interlaken": []}}
        before = deepcopy((plan, self.basis))
        a = self.estimate(plan)
        self.assertIn("interlaken", a["destination_ids"])
        self.assertTrue(any("interlaken" in p.lower() for p in a["pending"]))
        self.assertTrue(any("Pernoite" in p for p in a["pending"]))
        self.assertIsNone(a["conditional_range_brl"])
        b = self.estimate(plan, pending_range=(1000, 15000), target=70000)
        self.assertEqual(b["partial_total_brl"], a["partial_total_brl"])
        self.assertEqual(b["conditional_range_brl"], (a["partial_total_brl"] + 1000, a["partial_total_brl"] + 15000))
        self.assertGreater(b["conditional_range_brl"][1], 70000)
        self.assertEqual((plan, self.basis), before)
        for invalid in ((10, 5), (-1, 100), (None, 100)):
            with self.assertRaises(ValueError):
                self.estimate(plan, pending_range=invalid)

    def test_two_destinations_change_price_and_same_destination_not_double_charged(self):
        one = {**self.plan, "packages": {"colmar": []}}
        two = {**self.plan, "packages": {"colmar": [], "basel": []}}
        a, b = self.estimate(one), self.estimate(two)
        self.assertGreater(b["partial_total_brl"], a["partial_total_brl"])
        self.assertEqual(len([r for r in b["breakdown"] if r["item"].startswith("Transporte")]), 2)
        ids = [r["id"] for r in self.catalog["attractions"] if r["destination_id"] == "colmar"][:2]
        c = self.estimate({**self.plan, "packages": {"colmar": ids}})
        self.assertEqual(len([r for r in c["breakdown"] if r["item"].startswith("Transporte")]), 1)

    def test_duration_actual_basis_and_italy_provision_not_silently_repriced(self):
        long = {**self.plan, "total_days": 75}
        short_base = {**self.plan, "italy_days": 15}
        longer = itinerary_cost_basis(self.data, False, long)
        shorter = itinerary_cost_basis(self.data, False, short_base)
        self.assertEqual(longer["days"], 65)
        self.assertEqual(shorter["days"], 55)
        self.assertGreater(longer["new_components"]["rent"], self.basis["new_components"]["rent"])
        self.assertLess(shorter["new_components"]["groceries"], self.basis["new_components"]["groceries"])
        self.assertFalse(route_budget_projection(short_base, shorter)["italy_hypothesis_adopted"])
        self.assertEqual(shorter["reserve_already_in_total"], self.basis["reserve_already_in_total"])

    def test_unavailable_legacy_selection_no_partial_total(self):
        plan = {**self.plan, "packages": {"removed-city": []}}
        a = self.estimate(plan)
        self.assertFalse(a["available"])
        self.assertIsNone(a["partial_total_brl"])
        self.assertIsNone(a["known_outings_brl"])
        self.assertIsNone(a["conditional_range_brl"])

    def test_reference_not_mutated_and_fx_is_explicit(self):
        plan = {**self.plan, "packages": {"colmar": []}}
        before = deepcopy((self.data, plan))
        ref = official_budget_for_plan(self.data, False, plan)
        a = self.estimate(plan, eur_fx=6)
        b = self.estimate(plan, eur_fx=8)
        self.assertGreater(b["known_outings_brl"], a["known_outings_brl"])
        self.assertEqual(ref, official_budget_for_plan(self.data, False, plan))
        self.assertEqual((self.data, plan), before)

    def test_manual_adjustments_are_removed_and_ledger_matches(self):
        from route_budget_model import itinerary_cost_composition
        from unified_budget import resolve_french_budget, scenario_total
        from budget_composition_model import compose_budget, simulation_origins
        scenario = get_scenario(self.data, "70k")
        budget = resolve_french_budget(scenario, False)
        plan = {**self.plan, "packages": {"colmar": []}}
        basis = scenario_total(scenario, budget, french_days=60, outings_weekly=0,
                               outing_couple_eur=0, fx_brl_per_eur=6.3, use_budget_dining=True,
                               excursions_delta_brl=2500, reserve_override_brl=6000,
                               rent_override_total_brl=15000, compare_historical_cap=False)
        ledger = compose_budget(scenario, budget, basis, custom=True,
                                origins=simulation_origins(budget, basis, fx=6.3, chf_fx=7.1,
                                                           excursions_delta=2000, reserve_override=6000),
                                catalog_extra=500)
        report = route_budget_projection(plan, basis, catalog=self.catalog, routes=self.routes,
                                         composition=ledger, manual_outing_delta=2000, catalog_excess=500)
        self.assertEqual(report["removed_outing_amount_brl"], report["inherited_outing_provision_brl"] + 2500)
        self.assertEqual(report["removed_manual_outing_delta_brl"], 2000)
        self.assertEqual(report["removed_catalog_excess_brl"], 500)
        self.assertEqual(sum(r["amount_brl"] for r in report["rows"]), report["partial_total_brl"])
        self.assertEqual(next(r["amount_brl"] for r in report["rows"] if r["key"] == "rent"), 15000)
        self.assertEqual(next(r["amount_brl"] for r in report["rows"] if r["key"] == "reserve"), 6000)
        baseline = itinerary_cost_composition(self.data, False, self.plan, self.basis)
        self.assertTrue(baseline["composition_reconciled"])
        broken = {**ledger, "composition_reconciled": False}
        with self.assertRaises(ValueError):
            route_budget_projection(plan, basis, composition=broken)

    def test_semantic_scope_and_privacy(self):
        from route_budget_model import outing_hypothesis_scope
        from rec03a_session import sync_identity, clear_recommendation_context
        plan = {**self.plan, "packages": {"colmar": []}}
        report = self.estimate(plan)
        scope = outing_hypothesis_scope("account-a", plan, report)
        self.assertEqual(scope, outing_hypothesis_scope("account-a",
                         {**plan, "revision": 99, "budget_scenario": "60k", "notes": "edit"},
                         self.estimate(plan, target=80000)))
        self.assertNotEqual(scope, outing_hypothesis_scope("account-b", plan, report))
        self.assertNotEqual(scope, outing_hypothesis_scope("account-a", plan, self.estimate(plan, eur_fx=8)))
        self.assertNotEqual(scope, outing_hypothesis_scope("account-a",
                            {**plan, "assignments": {"2027-10-03": "colmar"}}, report))
        self.assertNotEqual(scope, outing_hypothesis_scope("account-a", {**plan, "base_city": "metz"}, report))
        self.assertNotEqual(scope, outing_hypothesis_scope("account-a", {**plan, "total_days": 75}, report))
        self.assertNotEqual(scope, outing_hypothesis_scope("account-a", plan,
                            self.estimate({**plan, "packages": {"basel": []}})))
        state = {"rec03a_identity": "account-a", "fin04a_scope": scope, "fin04a_low_" + scope: 1000}
        sync_identity(state, "account-b")
        self.assertFalse(any(k.startswith("fin04a_") for k in state))
        state["fin04a_scope"] = scope
        clear_recommendation_context(state, clear_finance=True)
        self.assertNotIn("fin04a_scope", state)

    def test_unknown_empty_and_free_public_visit(self):
        self.assertEqual(self.estimate()["price_state"], "empty")
        unknown = self.estimate({**self.plan, "packages": {"interlaken": []}})
        self.assertEqual(unknown["price_state"], "unknown")
        self.assertEqual(unknown["destination_names"], ("Interlaken",))
        self.assertEqual(unknown["known_outings_brl"], 0)
        free = next(a for a in self.catalog["attractions"]
                    if a["ticket"]["status"] == "not_applicable")
        report = self.estimate({**self.plan, "packages": {free["destination_id"]: [free["id"]]}})
        self.assertIn(free["name"], report["free_visits"])
        self.assertFalse(report["complete"])

    def test_hypothetical_origin_reprices_route_and_preserves_provisions(self):
        plan = {**self.plan, "packages": {"colmar": []}}
        original = self.estimate(plan)
        local = self.estimate({**plan, "base_city": "colmar"})
        self.assertGreater(original["known_outings_brl"], 0)
        self.assertEqual(local["known_outings_brl"], 0)
        self.assertTrue(any("Transporte urbano" in p for p in local["pending"]))
        self.assertEqual(original["other_provisions_with_reserve_brl"], local["other_provisions_with_reserve_brl"])

    def test_fin03b_replacement_and_reference_changes(self):
        from italy_honeymoon_model import load_honeymoon, italy_budget_preview
        from unified_budget import resolve_french_budget, scenario_total
        from budget_composition_model import compose_budget
        values = dict(rome_hotel_night=150, coast_hotel_night=130,
                      food_couple_per_day=75, extra_local_transport=150,
                      additional_admissions=0)
        preview = italy_budget_preview(load_honeymoon(), "balanced", values, 7.1,
                                      airport_allocations={"fco_termini": "italy"},
                                      italy_days=10, remaining_allowance_eur=200)
        plan = {**self.plan, "packages": {"colmar": []}}
        scenario = get_scenario(self.data, "70k")
        budget = resolve_french_budget(scenario, False)
        result = scenario_total(scenario, budget, french_days=60, outings_weekly=0,
                                outing_couple_eur=0, fx_brl_per_eur=7.1, use_budget_dining=True,
                                italy_override_brl=preview["replacement_brl"], compare_historical_cap=False)
        ledger = compose_budget(scenario, budget, result, custom=True, italy=preview)
        report = route_budget_projection(plan, result, composition=ledger)
        italy = [r for r in report["rows"] if r["label"].startswith("Itália")]
        self.assertEqual(len(italy), 1)
        self.assertEqual(italy[0]["amount_brl"], Decimal(str(preview["replacement_brl"])))
        self.assertFalse(report["italy_hypothesis_adopted"])
        self.assertTrue(report["italy_hypothesis_applied"])
        self.assertEqual(report["italy_decision_origin"],"manual")
        other = {**plan, "budget_scenario": "60k"}
        from route_budget_model import itinerary_cost_composition
        basis = itinerary_cost_basis(self.data, False, other)
        comparison = route_budget_projection(other, basis, composition=itinerary_cost_composition(
            self.data, False, other, basis))
        self.assertEqual(comparison["known_outings_brl"], report["known_outings_brl"])
        self.assertNotEqual(comparison["reference_label"], report["reference_label"])

    def test_reference_italy_duration_comes_from_reconciled_scenario(self):
        from route_budget_model import itinerary_cost_composition
        data = deepcopy(self.data)
        plan = {**self.plan, "italy_days": 15, "total_days": 75}
        scenario = get_scenario(data, plan["budget_scenario"])
        scenario["reference_italy_days"] = 12
        basis = itinerary_cost_basis(data, False, plan)
        ledger = itinerary_cost_composition(data, False, plan, basis)
        report = route_budget_projection(plan, basis, composition=ledger)
        self.assertTrue(ledger["composition_reconciled"])
        self.assertEqual(ledger["reference_italy_days"], 12)
        self.assertEqual(report["italy_reference_days"], 12)
        self.assertEqual(report["italy_days"], 15)
        italy = [r for r in report["rows"] if r["label"].startswith("Itália")]
        self.assertEqual(len(italy), 1)
        self.assertEqual(italy[0]["label"], "Itália (~12 dias)")
        self.assertTrue(any("Duração da Itália diverge" in x for x in ledger["pending"]))
        self.assertEqual(report["partial_total_brl"],
                         sum(r["amount_brl"] for r in report["rows"]))
        scenario.pop("reference_italy_days")
        fallback = itinerary_cost_composition(data, False, plan, basis)
        self.assertEqual(fallback["reference_italy_days"], 10)
