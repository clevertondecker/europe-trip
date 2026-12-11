"""FIN07A/A: transient evidence contract, not a live evidence resolver."""
import unittest
from copy import deepcopy
from decimal import Decimal

from data_model import load_data, get_scenario
from unified_budget import ITALY_ESTIMATE_LABELS, normalize_italy_estimate, scenario_total, resolve_french_budget
from route_budget_model import current_itinerary_projection
from financial_dashboard_model import dashboard_projection
from trip_plan_model import new_plan
from financial_adoption_model import italy_financial_scope, adopt_italy, decisions, remove_adoption
from financial_comparison_model import compare_route_estimates
from tests.test_fin06b_financial_adoption import italy_fixture


def estimate(days=10,plan=None):
    plan=plan or {**new_plan(base="metz"),"italy_days":days}
    rows = {key: {"amount_brl": None, "coverage": "unknown", "evidence_kind": "unknown",
                  "reason": "Sem referência compatível"} for key in ITALY_ESTIMATE_LABELS}
    for key, value in (("lodging", 9000), ("food", 3000)):
        rows[key] = {"amount_brl": value, "coverage": "complete", "evidence_kind": "estimate",
                     "source": "fixture sintética", "reason": "Hipótese de teste"}
    return {"italy_days": days, "scope":italy_financial_scope(plan), "components": rows}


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
        self.assertTrue(report["italy_historical_fallback"])
        self.assertTrue(dashboard_projection(report)["by_key"]["italy"]["missing"])
        self.assertTrue(all(r["amount_brl"] is None for r in report["rows"] if r.get("component")))
        self.assertEqual(report["partial_total_brl"],current_itinerary_projection(self.data,False,self.plan)["partial_total_brl"])
        self.plan["italy_days"]=12
        e["italy_days"]=12
        e["scope"]=italy_financial_scope(self.plan)
        changed=current_itinerary_projection(self.data,False,self.plan,italy_estimate=e)
        self.assertFalse(changed["italy_historical_fallback"])
        self.assertTrue(all(r["amount_brl"] is None for r in changed["rows"] if r.get("category")=="italy"))

    def test_scope_and_actual_adoption_precedence(self):
        inputs=italy_fixture(self.plan)
        e=estimate(plan=self.plan)
        state={"rec03a_identity":"synthetic"}
        adopt_italy(state,self.plan,inputs)
        saved=decisions(state,self.plan)
        adopted=current_itinerary_projection(self.data,False,self.plan,italy_estimate=e,adoptions=saved)
        self.assertTrue(adopted["italy_hypothesis_adopted"])
        self.assertEqual(adopted["italy_decision_origin"],"adopted")
        self.assertEqual(decisions(state,self.plan),saved)
        remove_adoption(state,self.plan,"italy")
        auto=current_itinerary_projection(self.data,False,self.plan,italy_estimate=e,adoptions=decisions(state,self.plan))
        self.assertEqual(auto["italy_decision_origin"],"automatic")
        changed=deepcopy(self.plan)
        changed["italy_proposal"]["rome_nights"]=3
        changed["italy_proposal"]["coast_nights"]=6
        with self.assertRaises(ValueError):
            current_itinerary_projection(self.data,False,changed,italy_estimate=e)
        fresh=estimate(plan=changed)
        review=current_itinerary_projection(self.data,False,changed,italy_estimate=fresh,adoptions=saved)
        self.assertEqual(review["adoption_status"]["italy"]["state"],"review")
        self.assertEqual(review["italy_decision_origin"],"automatic")

    def test_provenance_and_comparison(self):
        e=estimate()
        evidence={"reference_id":"room-1","source_url":"https://example.org","checked_at":"2026-12-01",
                  "period":"setembro","currency":"EUR","unit":"night","unit_amount":150,
                  "quantity":4,"fx":6.3,"conditions":["café incluído"],"amount_brl":3780}
        e["components"]["lodging"].update(amount_brl=3780,provenance=[evidence])
        r=current_itinerary_projection(self.data,False,self.plan,italy_estimate=e)
        row=next(x for x in r["rows"] if x["key"]=="italy_lodging")
        self.assertEqual(row["provenance"],[evidence])
        legacy=current_itinerary_projection(self.data,False,self.plan)
        comparison=compare_route_estimates(legacy,r)
        self.assertIsNone(comparison["partial_delta_brl"])
        self.assertIsNone(next(x for x in comparison["rows"] if x["key"]=="italy")["delta_brl"])
        for item in e["components"].values():
            item.update(amount_brl=None,coverage="not_applicable",evidence_kind="not_applicable",reason="Não aplicável",provenance=[])
        with self.assertRaises(ValueError):
            normalize_italy_estimate(e)


    def test_provenance_rejects_inconsistent_amount_and_double_fx(self):
        from unified_budget import normalize_estimate_component
        component={"amount_brl":3780,"coverage":"complete","evidence_kind":"estimate",
                   "source":"fixture","reason":"Quatro noites",
                   "provenance":[{"currency":"EUR","unit_amount":150,"quantity":4,"fx":6.3,"amount_brl":3780}]}
        self.assertEqual(normalize_estimate_component(component)["amount_brl"],3780)
        for changed in ({"amount_brl":9000},{"provenance":[{"currency":"EUR","unit_amount":150,
                         "quantity":4,"fx":6.3,"amount_brl":9000}]},
                        {"provenance":[{"currency":"BRL","fx":6.3,"amount_brl":3780}]}):
            with self.assertRaises(ValueError):
                normalize_estimate_component({**component,**changed})
        with self.assertRaises(ValueError):
            normalize_estimate_component({**component,"amount_brl":0.001,"provenance":[]})

    def test_direct_projection_scope_and_pending_range(self):
        from route_budget_model import itinerary_projection_inputs, route_budget_projection
        plan={**self.plan,"packages":{"interlaken":[]}}
        basis,kw=itinerary_projection_inputs(self.data,False,plan,italy_estimate=estimate(plan=plan),target=70000)
        report=route_budget_projection(plan,basis,pending_range=(100,200),**kw)
        self.assertIsNotNone(report["conditional_range_brl"])
        self.assertIsNone(report["range_difference_to_target_brl"])
        with self.assertRaises(ValueError):
            route_budget_projection({**plan,"departure_date":"2027-09-10"},basis,**kw)
        with self.assertRaises(ValueError):
            route_budget_projection(plan,basis)

    def test_partial_ledger_renders_in_real_route_consumer(self):
        from streamlit.testing.v1 import AppTest
        script = """
from route_budget_ui import render_route_budget
from route_budget_model import itinerary_projection_inputs
from trip_plan_model import new_plan
from data_model import load_data, get_scenario
from unified_budget import resolve_french_budget
from budget_composition_ui import render_budget_composition
from tests.test_fin07a_evidence_contract import estimate
data=load_data()
plan=new_plan(base="metz")
basis,kw=itinerary_projection_inputs(data,False,plan,italy_estimate=estimate(plan=plan))
render_route_budget(data,False,plan,result=basis,composition=kw["composition"],target=70000)
scenario=get_scenario(data,plan["budget_scenario"])
render_budget_composition(scenario,resolve_french_budget(scenario,False),basis,italy_days=plan["italy_days"])
"""
        app=AppTest.from_string(script,default_timeout=120).run()
        self.assertFalse(app.exception,[x.message for x in app.exception])
        ledgers=[x.value for x in app.dataframe if "Categoria" in x.value.columns]
        route=next(x for x in ledgers if "Valor considerado" in x.columns)
        row=route[route["Categoria"]=="Transporte entre hospedagens"].iloc[0]
        self.assertEqual(row["Valor considerado"],"A pesquisar")
        composition=next(x for x in ledgers if "Variação (R$)" in x.columns)
        row=composition[composition["Categoria"]=="Transporte entre hospedagens"].iloc[0]
        self.assertEqual(row["Simulado (R$)"],"A pesquisar")
        self.assertEqual(row["Variação (R$)"],"Não comparável")
        self.assertTrue(any("diferença não comparável" in x.value for x in app.caption))
