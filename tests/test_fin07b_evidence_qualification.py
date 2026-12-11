"""FIN07B: public evidence, reproducible coverage, and non-adoption."""
from copy import deepcopy
from datetime import date
from decimal import Decimal
import unittest

from data_model import load_data
from italy_financial_projection import researched_italy_estimate, select_lodging
from italy_housing_model import load_italy_housing, validate_italy_housing
from italy_honeymoon_model import load_honeymoon
from route_budget_model import grounded_itinerary_projection
from stay_financial_projection import researched_stay_estimate
from tests.test_fin07a_consumer_projection import fixture
from tests.test_fin07a_italy_projection import plan_for


class EvidenceQualificationTests(unittest.TestCase):
    def test_indicative_table_is_documented_but_not_automatically_selected(self):
        housing = load_italy_housing()
        prop = next(p for p in housing["properties"] if p["id"] == "quodlibet_rome")
        offer = next(o for o in prop["offers"] if o["id"].endswith("_high"))
        self.assertEqual(offer["nightly_eur_min"], 255)
        self.assertEqual(offer["period_start"], "2027-09-09")
        self.assertFalse(offer["availability_confirmed"])
        choice, reason = select_lodging(housing, "rome", date(2027, 9, 9), 4)
        self.assertEqual(choice[1]["id"], "eden_cusmano_double")
        self.assertIn(offer["id"], reason)
        choice, reason = select_lodging(housing, "rome", date(2027, 9, 15), 4)
        self.assertIsNone(choice)
        self.assertIn(offer["id"], reason)
        bad = deepcopy(housing)
        candidate = next(p for p in bad["properties"] if p["id"] == "quodlibet_rome")
        candidate["offers"][0]["period_end"] = None
        with self.assertRaises(ValueError):
            validate_italy_housing(bad)

    def test_only_unconditional_selected_admission_is_quantified(self):
        plan = plan_for(coast="minori")
        plan["flexible_visits"] = [
            {"destination_id": "italy_amalfi", "stage": "Itália",
             "attractions": ["italy_amalfi__4"], "period": "Durante a Costa Amalfitana"},
            {"destination_id": "italy_minori", "stage": "Itália",
             "attractions": ["italy_minori__3"], "period": "Durante a Costa Amalfitana"},
            {"destination_id": "italy_rome", "stage": "Itália",
             "attractions": ["italy_rome__7"], "period": "Durante Roma"},
        ]
        before = deepcopy(plan)
        result = researched_italy_estimate(plan, 6.3)["components"]["attractions"]
        self.assertEqual(Decimal(str(result["amount_brl"])), Decimal("56.70"))
        self.assertEqual(result["coverage"], "partial")
        self.assertEqual({r["reference_id"] for r in result["provenance"]}, {"italy_amalfi__4"})
        self.assertEqual(plan, before)
        self.assertFalse(any(x["valid_for_2027"] for x in load_honeymoon()["prices"]))

    def test_public_coverage_report_reconciles_and_is_target_independent(self):
        plan = fixture()
        data = load_data()
        before = deepcopy((plan, data))
        italy = researched_italy_estimate(plan, 6.3)
        stay = researched_stay_estimate(plan, 6.3, 7.1)
        report = grounded_itinerary_projection(data, False, plan, target=70000)
        self.assertTrue(report["available"], report["pending"])
        self.assertEqual(report["partial_total_brl"],
                         sum(r["amount_brl"] for r in report["rows"] if r["amount_brl"] is not None))
        self.assertEqual(report["partial_total_brl"],
                         grounded_itinerary_projection(data, False, plan, target=100000)["partial_total_brl"])
        self.assertIsNone(report["partial_difference_to_target_brl"])
        self.assertEqual((plan, data), before)
        def coverage(components):
            eligible = {k: v for k, v in components.items() if v["coverage"] != "not_applicable"}
            return {"applicable": len(eligible),
                    "quantified": sum(v["amount_brl"] is not None for v in eligible.values()),
                    "states": {k: v["coverage"] for k, v in components.items()}}
        print("FIN07B_PUBLIC_COVERAGE", {
            "base": plan["base_city"], "days": plan["total_days"],
            "subtotal_brl": str(report["partial_total_brl"]),
            "deposit_brl": str(report["deposit_brl"]),
            "italy": coverage(italy["components"]),
            "stay": coverage(stay["components"]),
            "outings": report["outing_estimate_coverage"],
            "unknown_rows": [r["key"] for r in report["rows"] if r["amount_brl"] is None],
        })
