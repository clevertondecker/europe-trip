"""FIN03A ledger parity against the existing budget authorities."""
import unittest
from copy import deepcopy
from decimal import Decimal
from data_model import load_data,get_scenario
from unified_budget import resolve_french_budget,scenario_total,LIVE_MATCH
from official_budget_model import official_budget_projection,official_simulation_result
from budget_composition_model import compose_budget,simulation_origins
from trip_plan_model import new_plan


class BudgetCompositionTests(unittest.TestCase):
    def assert_ledger(self,report,result):
        self.assertEqual(sum(r["amount_brl"] for r in report["rows"]),Decimal(str(result["total"])))
        self.assertEqual(report["expense_brl"]+report["reserve_brl"],report["total_brl"])
        self.assertTrue(report["composition_reconciled"])
        self.assertFalse(report["confirmed_2027"])
        self.assertFalse(report["assumptions_complete"])
        self.assertEqual(sum(r["key"]=="reserve" for r in report["rows"]),1)

    def test_official_snapshots_and_overage(self):
        data=load_data()
        for sid in ("60k","70k"):
            plan=new_plan()
            plan["budget_scenario"]=sid
            costs={"known_by_currency":{"EUR":2000,"CHF":100},"missing":["Retorno"]}
            snap=official_budget_projection(data,False,plan,costs)
            result=official_simulation_result(snap)
            before=deepcopy((snap,result,plan))
            report=compose_budget(snap["scenario"],snap["french"],result,outing_missing=snap["missing"],
                                  catalog_extra=snap["known_excursions_overage_brl"])
            self.assert_ledger(report,result)
            self.assertEqual(report["source_gap_brl"],Decimal("1") if sid=="60k" else Decimal("0"))
            self.assertEqual(report["split_gap_brl"],0)
            self.assertEqual(report["unexplained_brl"],0)
            self.assertIn("Passeios do roteiro oficial: Retorno",report["pending"])
            self.assertIsNone(report["deposit_brl"])
            self.assertEqual((snap,result,plan),before)

    def test_live_and_snapshot_reconcile_custom_fees_reserve_fx(self):
        snapshot=get_scenario(load_data(),"70k")
        live=deepcopy(snapshot)
        b=resolve_french_budget(snapshot,False)
        live["components"]=[r for r in live["components"] if not r["name"].startswith("França (")]
        live["components"] += [{"name":LIVE_MATCH[k],"amount":v} for k,v in b["amounts"].items()]
        live["components"]=[r for r in live["components"] if r["name"]!="Seguro e taxas"]+[
            {"name":"Seguro viagem do casal","amount":1200},{"name":"Taxas e despesas diversas","amount":1000}]
        live["effective_eur_brl"]=6.4
        for scenario,source in ((snapshot,False),(live,True)):
            budget=resolve_french_budget(scenario,source)
            result=scenario_total(scenario,budget,french_days=64,outing_couple_eur=60,outings_weekly=2,
                fx_brl_per_eur=7.1,rent_override_total_brl=12500,lodging_nights=63,
                groceries_override_eur_day=0,reserve_override_brl=6000,flight_delta_brl=-400,
                housing_fee_brl=700,included_housing_fee_brl=200,excursions_delta_brl=100,
                reprice_euro_components=True,compare_historical_cap=False)
            before=deepcopy((scenario,budget,result))
            report=compose_budget(scenario,budget,result,custom=True,country="Bélgica",italy_days=12,
                housing={"utilities_brl":200,"complete_expense":False},terms={"refundable_deposit_brl":450},
                hypothetical_base=True,outing_missing=["Retorno"],origins={"groceries":("Hipótese manual","Zero explícito"),"reserve":("Hipótese manual","Reserva informada")})
            self.assert_ledger(report,result)
            rows={r["key"]:r for r in report["rows"]}
            self.assertEqual(rows["rent"]["amount_brl"],12500)
            self.assertEqual(rows["groceries"]["amount_brl"],0)
            self.assertEqual(rows["housing_fees"]["amount_brl"],500)
            self.assertEqual(rows["utilities"]["amount_brl"],200)
            self.assertEqual(rows["covered_fees"]["amount_brl"],-200)
            self.assertEqual(report["resources_with_known_deposit_brl"],report["total_brl"]+450)
            self.assertIsNone(result["margin"])
            self.assertTrue(any("Itália diverge" in p for p in report["pending"]))
            self.assertTrue(any("fora da França" in p for p in report["pending"]))
            self.assertEqual((scenario,budget,result),before)

    def test_explicit_zero_deposit_and_unreconciled_fees(self):
        s=get_scenario(load_data(),"60k")
        b=resolve_french_budget(s,False)
        r=scenario_total(s,b,french_days=55,outings_weekly=0,outing_couple_eur=60,fx_brl_per_eur=6.3,use_budget_dining=True)
        report=compose_budget(s,b,r,custom=True,terms={"refundable_deposit_brl":0,"one_time_fee_expense_brl":100,"applied_fee_brl":0})
        self.assert_ledger(report,r)
        self.assertEqual(report["deposit_brl"],0)
        self.assertEqual(report["resources_with_known_deposit_brl"],report["total_brl"])
        self.assertTrue(any("não aplicadas" in p for p in report["pending"]))
        self.assertFalse(any(row["key"]=="housing_fees" for row in report["rows"]))

    def test_incomplete_source_is_explicit_not_a_made_up_expense(self):
        s=get_scenario(load_data(),"70k")
        s=deepcopy(s)
        s["components"]=[r for r in s["components"] if r["name"]!="Itália (~10 dias)"]
        b=resolve_french_budget(s,False)
        r=scenario_total(s,b,french_days=60,outings_weekly=0,outing_couple_eur=60,fx_brl_per_eur=6.3,use_budget_dining=True)
        report=compose_budget(s,b,r)
        self.assertFalse(report["composition_reconciled"])
        self.assertEqual(report["source_gap_brl"],14636)
        self.assertEqual(report["unexplained_brl"],14636)
        self.assertFalse(any(row["key"] in ("source_gap","projection_gap") for row in report["rows"]))
        self.assertFalse(any(row["label"]=="Itália (~10 dias)" for row in report["rows"]))
        self.assertTrue(any("Rubricas ausentes" in x for x in report["issues"]))


    def test_large_projection_difference_not_silently_balanced(self):
        s=get_scenario(load_data(),"70k")
        b=resolve_french_budget(s,False)
        r=scenario_total(s,b,french_days=60,outings_weekly=0,outing_couple_eur=60,fx_brl_per_eur=6.3,use_budget_dining=True)
        bad={**r,"total":r["total"]+2000}
        report=compose_budget(s,b,bad,custom=True)
        self.assertFalse(report["composition_reconciled"])
        self.assertEqual(report["unexplained_brl"],2000)
        self.assertEqual(report["projection_gap_brl"],2000)
        self.assertFalse(any(x["key"]=="projection_gap" for x in report["rows"]))
        rounding=compose_budget(s,b,{**r,"total":r["total"]+0.02},custom=True)
        self.assert_ledger(rounding,{**r,"total":r["total"]+0.02})
        self.assertEqual(rounding["projection_gap_brl"],Decimal("0.02"))

    def test_source_errors_cannot_cancel_or_become_rounding(self):
        s=deepcopy(get_scenario(load_data(),"70k"))
        b=resolve_french_budget(s,False)
        r=scenario_total(s,b,french_days=60,outings_weekly=0,outing_couple_eur=60,fx_brl_per_eur=6.3,use_budget_dining=True)
        next(x for x in s["components"] if x["name"].startswith("França ("))["amount"]+=2000
        next(x for x in s["components"] if x["name"].startswith("Reserva emergencial"))["amount"]-=2000
        report=compose_budget(s,b,r,custom=True)
        self.assertEqual(report["split_gap_brl"],0)
        self.assertFalse(report["composition_reconciled"])
        self.assertTrue(any("Agregado" in x for x in report["issues"]))

    def test_combined_provenance_and_reference(self):
        s=get_scenario(load_data(),"60k")
        b=resolve_french_budget(s,False)
        r=scenario_total(s,b,french_days=60,outings_weekly=0,outing_couple_eur=60,fx_brl_per_eur=7,
                         use_budget_dining=True,reprice_euro_components=True,local_transport_delta_brl=300,
                         rent_delta_brl=-100,excursions_delta_brl=200,compare_historical_cap=False)
        origins=simulation_origins(b,r,fx=7,chf_fx=7.1,transit_delta=300,rent_delta=-100,excursions_delta=200)
        report=compose_budget(s,b,r,custom=True,origins=origins,outing_missing=["Transporte entre mulhouse e paris","Ingresso/atividade: Museu"])
        self.assert_ledger(report,r)
        rows={row["key"]:row for row in report["rows"]}
        self.assertEqual(report["reference_label"],s["label"])
        self.assertEqual(report["reference_total_brl"],Decimal("59975"))
        self.assertIn("reprecificada",rows["transport"]["origin"])
        self.assertIn("ajuste manual",rows["transport"]["origin"])
        self.assertIn("55 dias",rows["transport"]["detail"])
        self.assertIn("60 dias",rows["transport"]["detail"])
        self.assertIn("R$ 300,00",rows["transport"]["detail"])
        self.assertIn("R$ -100,00",rows["rent"]["detail"])
        self.assertIn("Passeios do roteiro oficial: Transporte entre mulhouse e paris",report["pending"])
        self.assertIn("Passeios do roteiro oficial: Ingresso/atividade: Museu",report["pending"])
        self.assertEqual(rows["transport"]["amount_brl"],Decimal(str(r["new_components"]["transport"])))

    def test_adopted_housing_distinguishes_source_types_and_fx(self):
        s=get_scenario(load_data(),"70k")
        b=resolve_french_budget(s,False)
        r=scenario_total(s,b,french_days=60,outings_weekly=0,outing_couple_eur=60,fx_brl_per_eur=7,
                         rent_override_total_brl=12000,use_budget_dining=True,reprice_euro_components=True)
        cases={"structured":"Observação documental estruturada",
               "assisted":"Observação de mercado declarada",
               "simple":"Cotação simples informada",
               "monthly_data47b":"Referência mensal histórica",
               "historical_rec06":"Anúncio histórico",
               "historical_expanded":"Anúncio histórico"}
        for kind,label in cases.items():
            with self.subTest(kind=kind):
                housing={"kind":kind,"name":"Fixture","currency":"CHF","checked_at":"2026-11-01",
                         "source_url":"https://example.com/fixture","charged_months":2,"unit":"month"}
                origins=simulation_origins(b,r,fx=7,chf_fx=7.5,housing=housing,window={"nights":59})
                origin,detail=origins["rent"]
                self.assertIn(label,origin)
                self.assertIn("R$ 7.5/CHF",detail)
                self.assertIn("59 noites",detail)
                self.assertIn("2 mensalidades",detail)
                self.assertIn("hipótese, não reserva",detail)
                self.assertNotIn("reprecificada",origin)

    def test_fractional_live_values_reconcile_with_bounded_rounding(self):
        s=deepcopy(get_scenario(load_data(),"70k"))
        original=resolve_french_budget(s,False)
        s["components"]=[r for r in s["components"] if not r["name"].startswith("França (") and r["name"]!="Seguro e taxas"]
        s["components"] += [{"name":LIVE_MATCH[k],"amount":v+0.0051} for k,v in original["amounts"].items()]
        s["components"] += [{"name":"Seguro viagem do casal","amount":1200.003},{"name":"Taxas e despesas diversas","amount":1000.004}]
        s["reported_total_brl"]=sum(x["amount"] for x in s["components"])
        s["effective_eur_brl"]=6.4334933
        b=resolve_french_budget(s,True)
        r=scenario_total(s,b,french_days=63,outings_weekly=0,outing_couple_eur=60,fx_brl_per_eur=6.9,
                         use_budget_dining=True,reprice_euro_components=True,local_transport_delta_brl=123.45)
        report=compose_budget(s,b,r,custom=True)
        self.assert_ledger(report,r)
        self.assertLessEqual(abs(report["projection_gap_brl"]),Decimal("0.10"))

    def test_partial_fee_reconciliation_and_no_duplicate_utilities(self):
        s=get_scenario(load_data(),"70k")
        b=resolve_french_budget(s,False)
        r=scenario_total(s,b,french_days=60,outings_weekly=0,outing_couple_eur=60,fx_brl_per_eur=6.3,
                         use_budget_dining=True,housing_fee_brl=600,included_housing_fee_brl=100)
        report=compose_budget(s,b,r,custom=True,housing={"utilities_brl":200,"reconcilable_fee_brl":400})
        self.assert_ledger(report,r)
        rows={x["key"]:x for x in report["rows"]}
        self.assertEqual(rows["housing_fees"]["amount_brl"]+rows["utilities"]["amount_brl"]+rows["covered_fees"]["amount_brl"],500)
        self.assertTrue(any("taxas não deduzidas" in x for x in report["pending"]))
        bad=compose_budget(s,b,r,custom=True,housing={"utilities_brl":700})
        self.assertFalse(bad["composition_reconciled"])
        self.assertTrue(any("Contas adicionais incompatíveis" in x for x in bad["issues"]))


    def test_margin_notice_does_not_certify_inconsistent_ledger(self):
        from unittest.mock import patch
        from budget_composition_ui import render_composition_margin_notice
        with patch("budget_composition_ui.st") as ui:
            render_composition_margin_notice({"status":"margem_condicional"},
                                             {"composition_reconciled":False})
            ui.warning.assert_called_once()
            ui.info.assert_not_called()
            ui.success.assert_not_called()
        with patch("budget_composition_ui.st") as ui:
            render_composition_margin_notice({"status":"margem_condicional"},
                                             {"composition_reconciled":True})
            ui.info.assert_called_once()
            self.assertIn("despesas pendentes",ui.info.call_args.args[0])
            ui.success.assert_not_called()


class HousingCommitmentsInputTests(unittest.TestCase):
    def test_blank_zero_and_nonzero_are_independent(self):
        from streamlit.testing.v1 import AppTest
        app=AppTest.from_string("""
import streamlit as st
from rec04_simulation_ui import render_optional_housing_commitments
result=render_optional_housing_commitments(6.3,"mulhouse",tax_provision_brl=1000)
st.session_state["test_terms"]=result
""").run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        def terms():
            self.assertFalse(app.exception,[e.message for e in app.exception])
            return app.session_state["test_terms"]
        self.assertIsNone(terms()["refundable_deposit_brl"])
        app.checkbox(key="rec04_housing_terms_mulhouse").check().run()
        self.assertIsNone(terms()["refundable_deposit_brl"])
        self.assertIsNone(terms()["one_time_fee_expense_brl"])
        app.number_input(key="rec04_fees_mulhouse").set_value(100.).run()
        app.radio(key="fin01_fee_mode_mulhouse").set_value("Despesa adicional confirmada").run()
        self.assertEqual(terms()["applied_fee_brl"],630)
        self.assertIsNone(terms()["refundable_deposit_brl"])
        app.number_input(key="rec04_deposit_mulhouse").set_value(0.).run()
        self.assertEqual(terms()["refundable_deposit_brl"],0)
        app.number_input(key="rec04_deposit_mulhouse").set_value(500.).run()
        self.assertEqual(terms()["refundable_deposit_brl"],3150)
        app.number_input(key="rec04_fees_mulhouse").set_value(None).run()
        self.assertEqual(terms()["applied_fee_brl"],0)
        self.assertEqual(terms()["included_fee_brl"],0)
        self.assertIsNone(terms()["one_time_fee_expense_brl"])
        self.assertEqual(terms()["refundable_deposit_brl"],3150)
        app.number_input(key="rec04_deposit_mulhouse").set_value(None).run()
        self.assertIsNone(terms()["refundable_deposit_brl"])
        app.checkbox(key="rec04_housing_terms_mulhouse").uncheck().run()
        self.assertIsNone(terms()["refundable_deposit_brl"])
        self.assertEqual(terms()["applied_fee_brl"],0)
