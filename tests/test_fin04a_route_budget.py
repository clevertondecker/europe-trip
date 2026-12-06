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
        self.assertLess(a["known_outings_brl"], a["historical_outing_provision_brl"])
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
