"""FIN13: public evidence coverage and integrated range invariants."""
from copy import deepcopy
from decimal import Decimal as D
import json
import unittest
from unittest.mock import patch

from base_research_expanded_model import load_research
from data26a_housing_evidence_model import project_housing_evidence
from data_model import load_data
from financial_dashboard_model import planning_reserve_summary
from housing_finance_model import (housing_finance_options, planning_housing_groups,
    planning_housing_reference, planning_housing_band)
from rec06_base_research_model import load_rec06
from rec08_economic_comparison_model import housing_window
from route_budget_model import grounded_itinerary_projection
from stay_financial_projection import housing_planning_summary
from tests.test_fin08_reserve_replay import fixture, BASES

FX = dict(eur_fx=6.3, chf_fx=7.1)


class Fin13HousingRangeTests(unittest.TestCase):
    def test_small_samples_keep_observed_bounds_and_replacement_max(self):
        w = housing_window(fixture())
        samples = [{"id": str(i), "rent_eur": D(v), "cleaning_eur": 50,
                    "deposit_eur": 200} for i, v in enumerate((1000, 2000, 3000))]
        planning = {"kind": "monthly", "group": {
            "base_id": "colmar", "samples": samples, "central_eur": D(2000),
            "platform": "morningcroissant", "billing_months": 2,
            "utilities_included": ["water", "electricity", "heating", "internet"]}}
        with patch("housing_finance_model._replacement_housing_context", return_value=[]):
            band = planning_housing_band(planning, w)
        self.assertEqual([band["scenarios"][k]["rent_eur"] for k in
                          ("economy", "likely", "conservative")], [D(1000), D(2000), D(3000)])
        with patch("housing_finance_model._replacement_housing_context", return_value=[
                {"expense_eur": D(4000), "deposit_eur": None, "source_url": "https://example.org/a"},
                {"expense_eur": D(5000), "deposit_eur": 300, "source_url": "https://example.org/b"}]):
            stressed = planning_housing_band(planning, w)
        self.assertEqual(stressed["replacement"]["expense_eur"], D(5000))
        self.assertEqual(stressed["scenarios"]["likely"], band["scenarios"]["likely"])
        self.assertGreaterEqual(stressed["scenarios"]["conservative"]["expense_eur"], D(5000))
        self.assertFalse(stressed["confirmed"])

    def test_finalists_duration_matrix(self):
        research = load_research(include_candidates=True)
        evidence = project_housing_evidence(research=research)
        rec06 = load_rec06()
        data = load_data()
        original = fixture()
        for base in BASES:
            for days in (45, 50, 55, 60, 65):
                with self.subTest(base=base, days=days):
                    plan = {**deepcopy(original), "base_city": base, "total_days": days,
                            "vacation_days": 30}
                    before = deepcopy(plan)
                    window = housing_window(plan)
                    rows = housing_finance_options(window, research, evidence, rec06)
                    groups = planning_housing_groups([base], window, rows, evidence)
                    selected = planning_housing_reference(base, window, rows, evidence, **FX)
                    ref = housing_planning_summary(base, window, rows, evidence, **FX)
                    report = grounded_itinerary_projection(data, False, plan, **FX)
                    self.assertTrue(report["available"], report.get("pending"))
                    ledger = {r["key"]: r["amount_brl"] for r in report["rows"]}
                    reserve = planning_reserve_summary(report, plan)
                    self.assertEqual(sum(v for v in ledger.values() if v is not None),
                                     report["partial_total_brl"])
                    if ref and ref.get("band_brl"):
                        self.assertLessEqual(ref["band_brl"]["economy"], ref["band_brl"]["likely"])
                        self.assertLessEqual(ref["band_brl"]["likely"], ref["band_brl"]["conservative"])
                        self.assertEqual(ref["amount_brl"], ledger["rent"])
                    self.assertEqual(plan, before)
                    print("FIN13_RANGE_REPLAY", json.dumps({
                        "base": base, "days": days, "window": window,
                        "groups": [{"count": g["count"], "platform": g["platform"],
                                    "unit": g["unit"], "bedrooms": g["bedrooms"],
                                    "utilities": g["utilities_included"],
                                    "sample_ids": [s["id"] for s in g["samples"]]}
                                   for g in groups],
                        "selected_kind": selected["kind"] if selected else None,
                        "housing": ref, "ledger": ledger,
                        "recommended_brl": reserve["recommended_brl"],
                        "cash_with_known_deposit_brl": reserve["cash_with_known_deposit_brl"],
                        "housing_upside_brl": reserve["housing_upside_brl"],
                        "complete": reserve["complete"]
                    }, default=str, ensure_ascii=False, sort_keys=True))
