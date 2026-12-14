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


    def test_paid_month_is_explicit_fallback_not_short_contract(self):
        from housing_finance_model import paid_month_housing_reference
        research = load_research(include_candidates=True)
        evidence = project_housing_evidence(research=research)
        rec06 = load_rec06()
        plan = {**fixture(), "base_city": "metz", "total_days": 45}
        window = housing_window(plan)
        rows = housing_finance_options(window, research, evidence, rec06)
        original = deepcopy((plan, window, rows, evidence))
        selected = paid_month_housing_reference("metz", window, rows, evidence, **FX)
        self.assertIsNotNone(selected)
        self.assertEqual(window["nights"], 29)
        self.assertEqual(selected["paid_month_window"]["nights"], 30)
        self.assertEqual(selected["paid_month_window"]["checkout"], "2027-10-23")
        self.assertEqual(selected["group"]["billing_months"], 1)
        self.assertEqual(selected["group"]["unit"], "month")
        self.assertFalse(selected["group"]["adoptable"])
        self.assertIsNone(selected["group"]["confirmed_total_eur"])
        ref = housing_planning_summary("metz", window, rows, evidence, **FX)
        self.assertIn("mês completo", ref["basis"])
        self.assertIn("2027-10-23", ref["limitations"])
        self.assertIn("2027-10-22", ref["limitations"])
        self.assertIsNotNone(ref["band_brl"])
        report = grounded_itinerary_projection(load_data(), False, plan, **FX)
        rent = next(r for r in report["rows"] if r["key"] == "rent")
        self.assertEqual(ref["amount_brl"], rent["amount_brl"])
        self.assertEqual((plan, window, rows, evidence), original)
        longer = housing_window({**plan, "total_days": 50})
        self.assertIsNone(paid_month_housing_reference("metz", longer, rows, evidence, **FX))
        shorter = housing_window({**plan, "total_days": 40})
        self.assertIsNone(paid_month_housing_reference("metz", shorter, rows, evidence, **FX))
        empty = {"monthly_offers": {"records_by_base": {}}}
        self.assertIsNone(paid_month_housing_reference("metz", window, rows, empty, **FX))
        # The same dates in Colmar have an exact displayed monthly observation:
        # the existing stronger source must still win.
        colmar = housing_planning_summary("colmar", window, rows, evidence, **FX)
        self.assertEqual(colmar["expense_brl"], D("9882.35"))
        self.assertIsNone(colmar["band_brl"])
        self.assertEqual(colmar["comparison_scope"],"partial")
        for base in ("colmar","strasbourg"):
            ref=housing_planning_summary(base,window,rows,evidence,**FX)
            alt=ref["paid_month_alternative"]
            self.assertIsNotNone(alt,base)
            self.assertFalse(alt["adoptable"])
            self.assertEqual(alt["paid_checkout"],"2027-10-23")
            self.assertIsNone(ref["band_brl"])
            p={**plan,"base_city":base}
            report=grounded_itinerary_projection(load_data(),False,p,**FX)
            reserve=planning_reserve_summary(report,p)
            self.assertEqual(reserve["paid_month_alternative"],alt)
            self.assertIsNone(reserve["housing"])

    def test_tradeoff_rejects_incompatible_housing_coverage(self):
        from fin08_base_tradeoff_model import load_rent_transport_comparison
        from rec08_economic_comparison_model import project_economics
        from tests.test_fin08_reserve_replay import DESTS
        research=load_research(include_candidates=True)
        plan={**fixture(),"total_days":45,"vacation_days":30}
        result=load_rent_transport_comparison(project_economics(
            BASES,DESTS,research=research,plan=plan))
        pairs={frozenset(p["base_ids"]):p for p in result["pairs"]}
        for pair in (("colmar","metz"),("strasbourg","mulhouse")):
            p=pairs[frozenset(pair)]
            self.assertEqual(p["housing_comparison_issue"],"incompatible_coverage")
            for k in ("rent_difference_brl","housing_difference_brl","lower_rent_base",
                      "break_even_extra_transport_brl","partial_difference_brl","housing_difference_range_brl"):
                self.assertIsNone(p[k],k)
            self.assertTrue(all(result["cities"][b]["rent"] for b in pair))
        control=pairs[frozenset(("metz","mulhouse"))]
        self.assertIsNone(control["housing_comparison_issue"])
        self.assertIsNotNone(control["break_even_extra_transport_brl"])
        self.assertIsNotNone(control["housing_difference_range_brl"])
        self.assertFalse(result["official_plan_modified"])

    def test_benchmark_public_short_stay(self):
        from time import perf_counter
        from statistics import median
        from fin08_base_tradeoff_model import load_rent_transport_comparison
        from rec08_economic_comparison_model import project_economics
        from tests.test_fin08_reserve_replay import DESTS
        plan={**fixture(),"base_city":"metz","total_days":45,"vacation_days":30}
        data=load_data()
        projection=project_economics(BASES,DESTS,research=load_research(include_candidates=True),plan=plan)
        def reserve():
            report=grounded_itinerary_projection(data,False,plan,**FX)
            return planning_reserve_summary(report,plan)
        for name,fn in (("projection_reserve",reserve),
                        ("five_base_tradeoff",lambda:load_rent_transport_comparison(projection))):
            fn()
            times=[]
            for _ in range(7):
                start=perf_counter()
                result=fn()
                times.append((perf_counter()-start)*1000)
                self.assertIsNotNone(result)
            print("FIN13_BENCHMARK",json.dumps({"case":name,"median_ms":round(median(times),3),
                                                "min_ms":round(min(times),3),"max_ms":round(max(times),3)}))

    def test_rechecked_charge_evidence(self):
        from pathlib import Path
        from housing_finance_model import _replacement_housing_context
        root = Path(__file__).resolve().parents[1]
        catalog = json.loads((root / "data/housing_quote_observations_2027.json").read_text())
        row = next(r for r in catalog["monthly_offers"] if r["listing_id"] == "33536")
        self.assertEqual(row["source_status"], "individual_rechecked")
        self.assertEqual(row["utilities"], {"water": True, "electricity": False,
                                            "heating": False, "internet": True})
        replacements = _replacement_housing_context("colmar", housing_window(fixture()))
        schwendi = [r for r in replacements if r["id"] in {"bas-schwendi", "haut-schwendi"}]
        self.assertEqual(len(schwendi), 2)
        for r in schwendi:
            self.assertEqual(r["cleaning_eur"], 0)
            self.assertIsNone(r["tax_person_night_eur"])
            self.assertIsNone(r["deposit_eur"])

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
