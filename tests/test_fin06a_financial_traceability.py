"""FIN06A: diagnostic replay stays read-only, reproducible and reconciled."""
import unittest
import json
import subprocess
import sys
from unittest.mock import patch
from decimal import Decimal

from tools.audit_fin06a_financial_traceability import audit, consumer_fixture
from attractions_model import load_attractions
from data_model import load_data, money_brl
from official_budget_model import official_budget_for_plan
from route_budget_model import current_itinerary_projection, grounded_itinerary_projection
from streamlit.testing.v1 import AppTest


class FinancialTraceabilityAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = audit()
        cls.scenarios = cls.report["scenarios"]

    def test_replay_and_reconciliation(self):
        self.assertEqual(audit(), self.report)
        self.assertEqual(self.report["source"]["kind"], "snapshot_2026")
        self.assertIsNone(self.report["source"]["price_research_date"])
        self.assertIsNone(self.report["source"]["sync_date"])
        self.assertEqual(self.report["fixture"]["housing"]["nights"], 59)
        for row in self.scenarios.values():
            self.assertTrue(row["reconciled"])
            self.assertEqual(sum(g["amount_brl"] for g in row["groups"].values()),
                             row["subtotal_brl"])
            self.assertEqual(row["groups"]["reserve"]["amount_brl"], row["reserve_brl"])

    def test_route_costs_and_unknowns(self):
        s = self.scenarios
        self.assertGreater(s["known_destination"]["subtotal_brl"], s["empty"]["subtotal_brl"])
        self.assertEqual(s["removed_destination"], s["empty"])
        self.assertEqual(s["unknown_destination"]["subtotal_brl"], s["known_destination"]["subtotal_brl"])
        self.assertTrue(any("interlaken" in item.lower() for item in s["unknown_destination"]["pending"]))
        self.assertEqual(s["free_attraction"]["subtotal_brl"], s["known_destination"]["subtotal_brl"])
        self.assertTrue(s["free_attraction"]["free_visits"])
        self.assertTrue(any("ingresso" in p.lower() for p in s["unknown_attraction"]["pending"]))
        self.assertEqual(s["paid_attraction"]["subtotal_brl"] -
                         s["removed_paid_attraction"]["subtotal_brl"], Decimal("201.60"))
        self.assertEqual(s["target_60k"]["subtotal_brl"], s["target_70k"]["subtotal_brl"])
        self.assertEqual(s["dated_visit"]["subtotal_brl"], s["known_destination"]["subtotal_brl"])
        self.assertEqual(s["mandatory_preference_only"]["subtotal_brl"], s["empty"]["subtotal_brl"])

    def test_housing_durations_and_consumer_scope(self):
        s = self.scenarios
        self.assertEqual(s["housing_two_months"]["groups"]["housing"]["amount_brl"], Decimal("8190.00"))
        self.assertEqual(s["housing_prorata"]["groups"]["housing"]["amount_brl"], Decimal("8053.50"))
        self.assertEqual(s["housing_with_deposit"]["deposit_brl"], Decimal("2000.00"))
        self.assertEqual(s["housing_with_deposit"]["groups"]["housing"]["amount_brl"], Decimal("10300.00"))
        self.assertEqual(s["housing_with_deposit"]["subtotal_brl"] - s["empty"]["subtotal_brl"],
                         Decimal("10300.00") - s["empty"]["groups"]["housing"]["amount_brl"])
        self.assertEqual(s["base_change"]["groups"]["housing"]["amount_brl"],
                         s["known_destination"]["groups"]["housing"]["amount_brl"])
        self.assertGreater(s["europe_longer"]["subtotal_brl"], s["empty"]["subtotal_brl"])
        self.assertEqual(s["italy_15_without_hypothesis"]["groups"]["italy"]["amount_brl"],
                         s["empty"]["groups"]["italy"]["amount_brl"])
        self.assertFalse(s["italy_15_with_hypothesis"]["italy_hypothesis_adopted"])
        self.assertTrue(s["italy_15_with_hypothesis"]["italy_hypothesis_applied"])
        self.assertGreater(s["higher_outing_fx"]["subtotal_brl"], s["known_destination"]["subtotal_brl"])
        self.assertEqual(s["higher_outing_fx"]["groups"]["food"]["amount_brl"],
                         s["known_destination"]["groups"]["food"]["amount_brl"])
        self.assertNotEqual(s["reprice_inherited_euro"]["groups"]["food"]["amount_brl"],
                            s["known_destination"]["groups"]["food"]["amount_brl"])
        self.assertEqual(self.report["consumer_comparison"]["same_scope_comparison_delta_brl"], 0)

    def test_italy_fixture_uses_actual_selection(self):
        cases = self.report["italy_cases"]
        self.assertTrue(all(p["eligible"] for p in cases.values()))
        self.assertEqual(cases["fifteen_days"]["window"]["nights"], 14)
        self.assertNotEqual(cases["redistributed_nights"]["replacement_brl"],
                            cases["fifteen_days"]["replacement_brl"])
        self.assertAlmostEqual(cases["paid_italy_attraction"]["components_eur"]["known_tickets"] -
                         cases["fifteen_days"]["components_eur"]["known_tickets"], 36)


    def test_canonical_edits_and_separate_wishlist(self):
        s, edits = self.scenarios, self.report["canonical_edits"]
        self.assertEqual(s["wish_only"], s["empty"])
        self.assertEqual(s["canonical_known"]["subtotal_brl"] - s["empty"]["subtotal_brl"],
                         Decimal("176.40"))
        self.assertEqual(s["canonical_unknown"]["subtotal_brl"], s["canonical_known"]["subtotal_brl"])
        self.assertTrue(any("interlaken" in p.lower() for p in s["canonical_unknown"]["pending"]))
        self.assertEqual(s["canonical_paid"]["subtotal_brl"] - s["canonical_mulhouse"]["subtotal_brl"],
                         Decimal("201.60"))
        self.assertEqual(s["canonical_paid"]["subtotal_brl"] - s["canonical_unpaid"]["subtotal_brl"],
                         Decimal("201.60"))
        self.assertEqual(s["canonical_remove_nancy"], s["empty"])
        for revision, (name, edit) in enumerate(edits.items()):
            self.assertEqual(edit["revision"], revision)
            self.assertEqual(edit["wish_ids"], ["nancy"])
            self.assertEqual({r["id"] for r in edit["selected"]},
                             set(s[name]["destination_ids"]))
        self.assertEqual(edits["canonical_known"]["packages"], {})
        self.assertEqual(edits["canonical_known"]["flexible_visits"][0]["destination_id"], "nancy")
        self.assertEqual(edits["canonical_paid"]["packages"], {"mulhouse": ["mulhouse_train"]})
        self.assertEqual(edits["canonical_unpaid"]["packages"], {})
        self.assertEqual(edits["canonical_remove_nancy"]["flexible_visits"], [])
        self.assertEqual(edits["canonical_remove_nancy"]["packages"], {})

    def test_italy_duration_isolation(self):
        s = self.scenarios
        original = s["empty"]
        redistributed = s["italy_15_without_hypothesis"]
        extended = s["italy_15_extended_without_hypothesis"]
        self.assertEqual((original["italy_days"], original["base_days"]), (10, 60))
        self.assertEqual((redistributed["italy_days"], redistributed["base_days"]), (15, 55))
        self.assertEqual((extended["italy_days"], extended["base_days"]), (15, 60))
        for key in ("italy", "housing", "food", "transport"):
            self.assertEqual(extended["groups"][key]["amount_brl"], original["groups"][key]["amount_brl"])
        self.assertEqual(extended["subtotal_brl"], original["subtotal_brl"])
        self.assertLess(redistributed["subtotal_brl"], original["subtotal_brl"])
        for prefix in ("italy_15", "italy_15_extended"):
            without, with_ = s[prefix + "_without_hypothesis"], s[prefix + "_with_hypothesis"]
            self.assertFalse(with_["italy_hypothesis_adopted"])
            self.assertTrue(with_["italy_hypothesis_applied"])
            self.assertEqual(with_["italy_decision_origin"],"manual")
            for key in ("housing", "food", "transport"):
                self.assertEqual(with_["groups"][key]["amount_brl"], without["groups"][key]["amount_brl"])
            self.assertEqual(with_["subtotal_brl"] - without["subtotal_brl"],
                             with_["groups"]["italy"]["amount_brl"] - without["groups"]["italy"]["amount_brl"])

    def test_cli_executed_and_diagnostic_receipt(self):
        completed = subprocess.run([sys.executable, "-m", "tools.audit_fin06a_financial_traceability"],
                                   capture_output=True, text=True, check=True, timeout=120)
        observed = json.loads(completed.stdout)
        self.assertEqual(observed["scenarios"]["empty"]["subtotal_brl"], "66183.00")
        self.assertEqual(observed["scenarios"]["consumer_fixture"]["subtotal_brl"], "66986.88")
        names = ["empty", "canonical_known", "canonical_unknown", "canonical_mulhouse",
                 "canonical_paid", "canonical_unpaid", "canonical_remove_nancy",
                 "italy_15_without_hypothesis", "italy_15_with_hypothesis",
                 "italy_15_extended_without_hypothesis", "italy_15_extended_with_hypothesis",
                 "target_60k", "target_70k"]
        receipt = {}
        for name in names:
            row = observed["scenarios"][name]
            receipt[name] = {
                "subtotal": row["subtotal_brl"], "destinations": row["destination_ids"],
                "groups": {k: v["amount_brl"] for k, v in row["groups"].items()},
                "pending": row["pending"], "other_pending": row["other_pending"],
            }
        print("FIN06A_CLI_OBSERVED " + json.dumps(receipt, ensure_ascii=False, sort_keys=True))


class FinancialConsumerParityTests(unittest.TestCase):
    def test_same_public_fixture_in_real_renderers(self):
        plan = consumer_fixture(load_attractions())
        data = load_data()
        expected = grounded_itinerary_projection(data, False, plan)
        historical = official_budget_for_plan(data, False, plan)
        subtotal = money_brl(expected["partial_total_brl"])
        rent = money_brl(next(r["amount_brl"] for r in expected["rows"] if r["key"] == "rent"))
        common = """
from tools.audit_fin06a_financial_traceability import consumer_fixture
from data_model import load_data
from attractions_model import load_attractions
catalog = load_attractions()
plan = consumer_fixture(catalog)
data = load_data()
"""
        cases = {
            "Planejar": """
from itinerary_flow_ui import _compact_budget
_compact_budget(plan,catalog,data,False,visual=True,show_link=False)
""",
            "Visão financeira": """
from budget_sections_ui import render_budget_summary
render_budget_summary(data,plan,False)
""",
            "Simulações (premissas equivalentes)": """
from route_budget_ui import render_route_budget
render_route_budget(data,False,plan,context="simulation",grounded=True)
""",
            "Memória de cálculo": """
from budget_sections_ui import render_budget_details
render_budget_details(data,plan,False)
""",
            "Cotações": """
from financial_quotes_ui import _render_housing
_render_housing(data,plan,False,None)
""",
        }
        observed = {}
        for name, script in cases.items():
            # Exclude only private quote editor; actual public financial renderers run.
            with patch("budget_sections_ui.render_quotes_details"):
                app = AppTest.from_string(common + script, default_timeout=120).run()
            self.assertFalse(app.exception, [e.message for e in app.exception])
            rent_row = next(r for r in expected["rows"] if r["key"] == "rent")
            if name == "Cotações":
                label = ("Estimativa de moradia do roteiro atual"
                         if rent_row.get("decision_origin") == "automatic"
                         else "Provisão de moradia do roteiro atual")
            else:
                label = "Subtotal das despesas consideradas"
            metric = next(m.value for m in app.metric if m.label == label)
            self.assertEqual(metric, rent if name == "Cotações" else subtotal)
            observed[name] = {"metric": label, "value": metric,
                              "fixture_destinations": len(expected["destination_ids"])}
            if name == "Memória de cálculo":
                caption = next(c.value for c in app.caption if "projeção histórica ajustada:" in c.value)
                self.assertIn(money_brl(historical["total"]), caption)
                observed[name]["historical_reference"] = money_brl(historical["total"])
        self.assertEqual(len(expected["destination_ids"]), 5)
        self.assertNotEqual(historical["total"], expected["partial_total_brl"])
        print("FIN06A_UI_OBSERVED " + json.dumps(observed, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    unittest.main()
