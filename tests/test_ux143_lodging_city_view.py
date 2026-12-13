"""UX143: lodging scenarios are a read-only explanation of canonical room costs."""
from copy import deepcopy
from decimal import Decimal
import unittest

from italy_expense_distribution_ui import lodging_city_view, lodging_city_markup, italy_distribution
from tests.test_ux141_italy_expense_distribution import row, view


def offer(ident, lo=None, hi=None):
    result = {"id": ident}
    if lo is not None:
        result["planning_range"] = {"economy_eur": lo, "conservative_eur": hi,
                                    "reason": "Referência histórica", "sources": ["https://example.com/"]}
    return result


def entry(ident, nights, daily, value, fx=6):
    return {"reference_id": ident, "quantity": nights, "unit_amount": daily,
            "fx": fx, "amount_brl": value, "currency": "EUR", "unit": "couple_night"}


class LodgingCityTests(unittest.TestCase):
    def setUp(self):
        self.catalog = {"properties": [
            {"city": "rome", "name": "Hotel Roma", "offers": [offer("r", 80, 120), offer("r2", 90, 130)]},
            {"city": "maiori", "name": "Hotel Costa", "offers": [offer("m", 100, 180)]},
        ]}
        self.report = {"italy_days": 6, "italy_decision_origin": "automatic"}
        self.entries = [entry("r", 2, 100, 1200), entry("r2", 1, 110, 660),
                        entry("m", 2, 140, 1680)]

    def item(self, total="3540.00", entries=None):
        r = row("italy_lodging", total, provenance=self.entries if entries is None else entries)
        return italy_distribution(view([r]))["expenses"][0]

    def test_reconciled_multi_segment_range_and_no_mutation(self):
        item = self.item()
        before = deepcopy((item, self.report, self.catalog))
        result = lodging_city_view(item, self.report, self.catalog)
        self.assertTrue(result["complete"])
        self.assertEqual(result["total"], Decimal("3540.00"))
        self.assertEqual(result["low"], Decimal("2700.00"))
        self.assertEqual(result["high"], Decimal("4380.00"))
        self.assertEqual(result["cities"][0]["nights"], 3)
        self.assertEqual(result["cities"][0]["value"], Decimal("1860.00"))
        self.assertEqual((item, self.report, self.catalog), before)
        markup = lodging_city_markup(result)
        self.assertIn("Roma", markup)
        self.assertIn("Maiori", markup)
        self.assertIn("R$ 840,00", markup)
        self.assertIn("Faixa indicativa", markup)
        self.assertIn("ux143-evidence", markup)

    def test_partial_range_is_not_total_range(self):
        del self.catalog["properties"][1]["offers"][0]["planning_range"]
        result = lodging_city_view(self.item(), self.report, self.catalog)
        self.assertFalse(result["complete"])
        self.assertIsNone(result["low"])
        self.assertIsNone(result["cities"][1]["high"])
        self.assertIn("Faixa total incompleta", lodging_city_markup(result))

    def test_missing_nights_or_manual_never_invents_complete_range(self):
        self.report["italy_days"] = 7
        self.assertFalse(lodging_city_view(self.item(), self.report, self.catalog)["complete"])
        self.report["italy_decision_origin"] = "manual"
        self.assertIsNone(lodging_city_view(self.item(), self.report, self.catalog))

    def test_invalid_provenance_does_not_split(self):
        self.assertIsNone(lodging_city_view(self.item("3540.01"), self.report, self.catalog))
        self.entries[0]["reference_id"] = "unknown"
        self.assertIsNone(lodging_city_view(self.item(), self.report, self.catalog))

    def test_rounding_matches_canonical_parcel(self):
        self.report["italy_days"] = 2
        result = lodging_city_view(self.item("100.01", [entry("r", 1, 100.005, 100.01, 1)]),
                                   self.report, self.catalog)
        self.assertIsNotNone(result)
        self.assertEqual(result["total"], Decimal("100.01"))

    def test_documentary_range_may_exclude_applied_price(self):
        self.report["italy_days"] = 2
        for value, daily, label in ((900, 150, "acima"), (300, 50, "abaixo")):
            with self.subTest(value=value):
                result = lodging_city_view(self.item(str(value), [entry("r", 1, daily, value)]),
                                           self.report, self.catalog)
                self.assertEqual(result["low"], Decimal("480.00"))
                self.assertEqual(result["high"], Decimal("720.00"))
                self.assertEqual(result["total"], Decimal(value))
                self.assertIn("Valor considerado "+label, lodging_city_markup(result))
                self.assertIn("não cenários econômico/conservador", lodging_city_markup(result))

    def test_adopted_row_never_reconstructed(self):
        item = self.item()
        item["row"]["decision_origin"] = "adopted"
        self.assertIsNone(lodging_city_view(item, self.report, self.catalog))

    def test_real_ledger_with_known_lodging_and_separate_tax(self):
        from data_model import load_data
        from financial_dashboard_model import dashboard_projection, planning_reserve_summary
        from route_budget_model import grounded_itinerary_projection
        from italy_housing_model import load_italy_housing
        from tests.test_fin08_reserve_replay import fixture
        plan = fixture()
        report = grounded_itinerary_projection(load_data(), False, plan, eur_fx=6.3, chf_fx=7.1)
        before = deepcopy(report)
        projection = dashboard_projection(report)
        item = next(i for i in italy_distribution(projection)["expenses"] if i["key"] == "italy_lodging")
        result = lodging_city_view(item, report, load_italy_housing())
        self.assertIsNotNone(result)
        self.assertEqual(result["nights"], plan["italy_days"] - 1)
        self.assertEqual(result["total"], item["value"])
        self.assertEqual({c["city"] for c in result["cities"]}, {"rome", "maiori", "naples"})
        reserve = planning_reserve_summary(report, plan)
        self.assertIsNotNone(reserve["italy"])
        self.assertEqual(report, before)

    def test_reference_comparison_uses_actual_checkin_and_historical_flags(self):
        from italy_housing_ui import comparison_stay_window, reference_context, reference_price_label, BREAKFAST_LABELS
        from italy_housing_model import load_italy_housing, stay_reference
        plan = {"departure_date": "2027-09-09"}
        distribution = {"rome_nights": 4, "coast_nights": 8, "naples_nights": 1,
                        "coast_base_proposed": "maiori"}
        self.assertEqual(comparison_stay_window(plan, distribution, "rome"), (4, "2027-09-09"))
        self.assertEqual(comparison_stay_window(plan, distribution, "maiori"), (8, "2027-09-13"))
        self.assertEqual(comparison_stay_window(plan, distribution, "naples"), (1, "2027-09-21"))
        self.assertEqual(comparison_stay_window(plan, distribution, "minori"), (8, None))
        distribution["rome_nights"] = 5
        self.assertEqual(comparison_stay_window(plan, distribution, "maiori"), (8, "2027-09-14"))
        props = {p["id"]: p for p in load_italy_housing()["properties"]}
        prop = props["prima_prati"]
        offer = prop["offers"][0]
        ref = stay_reference(prop, offer, 4, checkin="2027-09-09")
        self.assertTrue(ref["extrapolated"])
        label = reference_context(prop, offer, ref, "2027-09-09")
        self.assertIn("Extrapolada", label)
        self.assertIn("Histórica", label)
        prop = props["medea_naples"]
        offer = prop["offers"][0]
        ref = stay_reference(prop, offer, 8, checkin="2027-10-26")
        self.assertIn("Datas incompatíveis", reference_context(prop, offer, ref, "2027-10-26"))
        prop = props["nanninella"]
        offer = prop["offers"][0]
        ref = stay_reference(prop, offer, 8)
        self.assertIn("Sem preço", reference_context(prop, offer, ref, None))
        self.assertEqual(reference_price_label(None, None), "Sem preço")
        self.assertEqual(BREAKFAST_LABELS["unknown"], "Não confirmado")
