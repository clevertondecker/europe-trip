import unittest
from unittest.mock import patch

from fin22_sensitivity_model import BASE_IDS, housing_sensitivity


class HousingSensitivityTests(unittest.TestCase):
    def test_all_bases_use_same_window_and_preserve_unknown(self):
        with patch("housing_finance_model.housing_finance_options", return_value=[]) as options:
            with patch("fin22_sensitivity_model.housing_planning_summary",
                       side_effect=lambda base, *args: {"amount_brl": 100} if base == "colmar" else None) as summary:
                result = housing_sensitivity(["paris"], month=12, nights=50,
                    research={}, evidence={}, rec06={}, eur_fx=6, chf_fx=7)
        self.assertEqual(len(BASE_IDS), 15)
        self.assertEqual(len(set(BASE_IDS)), 15)
        self.assertEqual(tuple(result["cities"]), BASE_IDS)
        self.assertEqual(result["basket"]["checkout"], "2028-01-20")
        self.assertEqual(result["cities"]["colmar"]["amount_brl"], 100)
        self.assertIsNone(result["cities"]["barr"])
        self.assertFalse(result["official_plan_modified"])
        self.assertFalse(result["applied_to_official_budget"])
        options.assert_called_once()
        self.assertEqual(summary.call_count, 15)
        for call in summary.call_args_list:
            self.assertEqual(call.args[1], result["basket"])


    def test_routine_uses_same_consumption_calendar(self):
        from fin22_sensitivity_model import routine_sensitivity
        report = {"basket": {"checkin": "2027-12-01", "checkout": "2028-01-20", "nights": 50},
                  "cities": {"colmar": None, "barr": None}}
        with patch("stay_financial_projection._food", return_value=({}, {})) as food:
            with patch("stay_financial_projection._transport", return_value={}):
                result = routine_sensitivity(report, vacation_days=15, eur_fx=6)
        self.assertEqual(sum(result["food_periods"].values()), 51)
        self.assertEqual(result["food_periods"]["vacation"], 15)
        self.assertEqual(food.call_count, 2)
        for call in food.call_args_list:
            self.assertEqual(call.args[1]["days"], 51)
        for row in result["cities"].values():
            self.assertIsNone(row["complete_cost_brl"])
            self.assertIsNone(row["extra_hotel"])
        self.assertIsNone(report["cities"]["colmar"])
        with self.assertRaises(ValueError):
            routine_sensitivity(report, vacation_days=52, eur_fx=6)

    def test_fares_keep_same_basket_without_adoption(self):
        from fin22_sensitivity_model import fare_sensitivity
        report = {"basket": {"destination_ids": ["paris"]}, "cities": {"colmar": None, "barr": None}}
        with patch("rec08_economic_comparison_model._rail", return_value={"visits": []}) as rail:
            with patch("fin08_base_tradeoff_model.compare_rent_transport", return_value={}) as compare:
                fare_sensitivity(report, rows=[], evidence={}, sources={"fares": {}}, eur_fx=6, chf_fx=7)
        self.assertEqual(rail.call_count, 2)
        projection = compare.call_args.args[0]
        self.assertEqual(projection["basket"], report["basket"])
        self.assertEqual(projection["base_ids"], ["colmar", "barr"])


    def test_real_documentary_replay(self):
        from base_research_expanded_model import load_research
        from data26a_housing_evidence_model import project_housing_evidence
        from rec06_base_research_model import load_rec06
        from official_budget_model import REFERENCE_EUR_BRL, REFERENCE_CHF_BRL
        from fin22_sensitivity_model import routine_sensitivity, fare_sensitivity, documentary_inventory
        from base04d_evaluation_model import evaluation_catalog
        from housing_finance_model import housing_finance_options
        from rec08_economic_comparison_model import load_economic_sources
        research = evaluation_catalog(load_research(include_candidates=True))
        evidence = project_housing_evidence(research=research)
        rec06 = load_rec06()
        fx = REFERENCE_EUR_BRL
        chf = REFERENCE_CHF_BRL
        sources = load_economic_sources(research)
        for month, nights in ((m, n) for m in (10, 11, 12) for n in (30, 40, 50)):
            report = housing_sensitivity(["paris", "basel"], month=month, nights=nights,
                research=research, evidence=evidence, rec06=rec06, eur_fx=fx, chf_fx=chf)
            self.assertEqual(set(report["cities"]), set(BASE_IDS))
            inventory = documentary_inventory(evidence, report["basket"])
            for base in ("benfeld", "brumath", "rouffach", "barr", "chatenois"):
                self.assertGreater(inventory[base]["candidate_count"], 0)
                self.assertLessEqual(inventory[base]["exact_window_candidate_count"],
                                     inventory[base]["candidate_count"])
            self.assertTrue(any(row is not None for row in report["cities"].values()))
            routine = routine_sensitivity(report, vacation_days=15, eur_fx=fx)
            self.assertTrue(all(row["complete_cost_brl"] is None for row in routine["cities"].values()))
            rows = housing_finance_options(report["basket"], research, evidence, rec06)
            tradeoff = fare_sensitivity(report, rows=rows, evidence=evidence, sources=sources,
                                        eur_fx=fx, chf_fx=chf)
            self.assertEqual(len(tradeoff["pairs"]), 105)
            self.assertFalse(tradeoff["valid_for_2027"])
            self.assertTrue(all(p["winner"] is None for p in tradeoff["pairs"]))


    def test_partial_expense_excludes_deposit_and_missing(self):
        from decimal import Decimal
        from fin22_sensitivity_model import partial_expense
        row = {"housing": {"expense_brl": Decimal("100.10"), "deposit_brl": 900},
               "groceries": {"amount_brl": 10.15}, "dining": {"amount_brl": None},
               "urban_transport": {"amount_brl": 0}}
        result = partial_expense(row)
        self.assertEqual(result["amount_brl"], Decimal("110.25"))
        self.assertEqual(result["missing"], ["restaurantes", "passeios intermunicipais",
                                             "pernoites e última milha"])
        row.update(housing=None, groceries={}, dining={}, urban_transport={})
        self.assertIsNone(partial_expense(row)["amount_brl"])

    def test_panel_opt_in_replays_candidate_without_adoption(self):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_string("""
from copy import deepcopy
import streamlit as st
from base04d_evaluation_model import evaluation_catalog
from fin22_sensitivity_ui import render_sensitivity
plan = {"base_city": "colmar", "vacation_days": 30, "italy_days": 15}
before = deepcopy(plan)
render_sensitivity(["paris", "basel"], evaluation_catalog(), plan)
assert plan == before
""", default_timeout=30).run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.dataframe), 0)
        app.checkbox(key="fin22_enabled").check().run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.dataframe[0].value), 15)
        app.selectbox(key="fin22_detail_base").select("benfeld").run()
        self.assertFalse(app.exception)
        self.assertTrue(any("3 candidato(s)" in c.value for c in app.caption))
        app.selectbox(key="fin22_month").select(12)
        app.selectbox(key="fin22_nights").select(50).run()
        self.assertFalse(app.exception)
        self.assertTrue(any("2028-01-20" in c.value for c in app.caption))

    def test_frontier_preserves_ties_and_excludes_unknown(self):
        from fin22_sensitivity_model import documentary_frontier
        def row(cost):
            return {"housing": {"comparison_scope": "documented", "expense_brl": cost}}
        report = {"cities": {"a": row(100), "b": row(100), "c": row(200),
                             "d": row(300), "e": row(1)}}
        coverage = {base: {"within": access, "local": 0, "unknown": unknown}
                    for base, access, unknown in (("a", 2, 0), ("b", 2, 0),
                    ("c", 3, 0), ("d", 2, 0), ("e", 4, 1))}
        result = documentary_frontier(report, coverage)
        self.assertEqual(result["frontier"], ["a", "b", "c"])
        self.assertNotIn("e", result["eligible"])
        self.assertTrue(documentary_frontier(report, {"a": coverage["a"]})["insufficient"])
        self.assertEqual(len(report["cities"]), 5)
