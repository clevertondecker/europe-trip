"""FIN07A/A: transient evidence contract, not a live evidence resolver."""
import unittest
from copy import deepcopy
from decimal import Decimal

from data_model import load_data, get_scenario
from unified_budget import ITALY_ESTIMATE_LABELS, normalize_italy_estimate, scenario_total, resolve_french_budget
from route_budget_model import current_itinerary_projection
from financial_dashboard_model import dashboard_projection
from trip_plan_model import new_plan


def estimate(days=10):
    rows = {key: {"amount_brl": None, "coverage": "unknown", "evidence_kind": "unknown",
                  "reason": "Sem referência compatível"} for key in ITALY_ESTIMATE_LABELS}
    for key, value in (("lodging", 9000), ("food", 3000)):
        rows[key] = {"amount_brl": value, "coverage": "complete", "evidence_kind": "estimate",
                     "source": "fixture sintética", "reason": "Hipótese de teste"}
    return {"italy_days": days, "components": rows}


class FinancialEvidenceContractTests(unittest.TestCase):
    def setUp(self):
        self.data = load_data()
        self.plan = new_plan(base="metz")
        self.plan.update(total_days=70, italy_days=10, budget_scenario="70k")

    def test_partial_reconciles_without_adoption_or_residual(self):
        e = estimate()
        before = deepcopy((self.data, self.plan, e))
        legacy = current_itinerary_projection(self.data, False, self.plan)
        report = current_itinerary_projection(self.data, False, self.plan, italy_estimate=e, target=70000)
        self.assertEqual((self.data, self.plan, e), before)
        self.assertFalse(report["italy_hypothesis_adopted"])
        self.assertEqual(report["italy_decision_origin"], "automatic")
        self.assertEqual(report["italy_estimate_coverage"], "partial")
        self.assertFalse(report["italy_comparable_to_history"])
        self.assertIsNone(report["partial_difference_to_target_brl"])
        self.assertEqual(report["partial_total_brl"], legacy["partial_total_brl"] - report["italy_reference_brl"] + Decimal("12000"))
        rows = [r for r in report["rows"] if r.get("category") == "italy"]
        self.assertEqual(len(rows), len(ITALY_ESTIMATE_LABELS))
        self.assertTrue(all(r["delta_brl"] is None for r in rows))
        self.assertEqual(sum(r["amount_brl"] for r in rows if r["amount_brl"] is not None), 12000)
        self.assertIsNone(next(r for r in rows if r["component"]=="taxes")["amount_brl"])
        self.assertEqual(sum(r["amount_brl"] for r in report["rows"] if r["amount_brl"] is not None), report["partial_total_brl"])
        self.assertEqual(sum(r["key"]=="reserve" for r in report["rows"]), 1)
        view = dashboard_projection(report)
        self.assertTrue(view["by_key"]["italy"]["missing"])
        self.assertFalse(view["proportional"])
        self.assertEqual(view["by_key"]["italy"]["amount_brl"], 12000)
        self.assertEqual(view["total_brl"], report["partial_total_brl"])
        self.assertEqual(current_itinerary_projection(self.data, False, self.plan), legacy)

    def test_missing_zero_and_nonapplicable_are_distinct(self):
        e = estimate()
        e["components"]["taxes"]["amount_brl"] = 0
        with self.assertRaises(ValueError):
            normalize_italy_estimate(e)
        e["components"]["taxes"] = {"amount_brl":0,"coverage":"complete","evidence_kind":"estimate",
                                     "source":"fixture","reason":"zero arbitrário"}
        with self.assertRaises(ValueError):
            normalize_italy_estimate(e)
        e["components"]["taxes"].update(evidence_kind="published_price",documented_free=True)
        e["components"]["airport_transfer"] = {"amount_brl":None,"coverage":"not_applicable",
            "evidence_kind":"not_applicable","reason":"Não pertence à Itália nesta fixture"}
        normalized = normalize_italy_estimate(e)
        self.assertEqual(normalized["components"]["taxes"]["amount_brl"],0)
        self.assertIsNone(normalized["components"]["airport_transfer"]["amount_brl"])
        self.assertEqual(normalized["components"]["airport_transfer"]["coverage"],"not_applicable")
        self.assertEqual(normalize_italy_estimate(normalized),normalized)

    def test_reject_missing_scope_and_double_override(self):
        e = estimate()
        del e["components"]["other"]
        with self.assertRaises(ValueError):
            normalize_italy_estimate(e)
        with self.assertRaises(ValueError):
            current_itinerary_projection(self.data, False, self.plan, italy_estimate=estimate(12))
        s = get_scenario(self.data,"70k")
        b = resolve_french_budget(s,False)
        kw=dict(french_days=60,outings_weekly=0,outing_couple_eur=0,fx_brl_per_eur=6.3,use_budget_dining=True)
        with self.assertRaises(ValueError):
            scenario_total(s,b,**kw,italy_estimate=estimate(),italy_override_brl=20000)
        self.assertEqual(scenario_total(s,b,**kw,italy_override_brl=20000)["italy_decision_origin"],"manual")
        self.assertEqual(scenario_total(s,b,**kw,italy_override_brl=20000,italy_override_origin="adopted")["italy_decision_origin"],"adopted")

    def test_target_independent_and_duration_loss_not_savings(self):
        a = current_itinerary_projection(self.data,False,self.plan,italy_estimate=estimate(),target=60000)
        b = current_itinerary_projection(self.data,False,self.plan,italy_estimate=estimate(),target=70000)
        self.assertEqual(a["partial_total_brl"],b["partial_total_brl"])
        self.plan.update(italy_days=15)
        e = estimate(15)
        e["components"]["lodging"] = {"amount_brl":None,"coverage":"unknown","evidence_kind":"unknown","reason":"Nova distribuição sem preço"}
        c = current_itinerary_projection(self.data,False,self.plan,italy_estimate=e,target=70000)
        self.assertEqual(c["italy_estimate_coverage"],"partial")
        self.assertFalse(c["italy_comparable_to_history"])
        self.assertIsNone(c["partial_difference_to_target_brl"])
        self.assertTrue(dashboard_projection(c)["by_key"]["italy"]["missing"])

    def test_all_unknown_is_not_free(self):
        e = estimate()
        for key in e["components"]:
            e["components"][key] = {"amount_brl":None,"coverage":"unknown","evidence_kind":"unknown","reason":"Sem preço"}
        report = current_itinerary_projection(self.data,False,self.plan,italy_estimate=e)
        self.assertEqual(report["italy_estimate_coverage"],"unknown")
        self.assertTrue(dashboard_projection(report)["by_key"]["italy"]["missing"])
        self.assertTrue(all(r["amount_brl"] is None for r in report["rows"] if r.get("category")=="italy"))
