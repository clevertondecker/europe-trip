"""FIN03B: scoped Italy adoption through the existing canonical budget."""
import unittest
from copy import deepcopy
from decimal import Decimal
from pathlib import Path
from data_model import load_data,get_scenario,money_brl
from italy_honeymoon_model import (load_honeymoon,italy_budget_preview,manual_italy_cost,
                                  ticket_sample,italy_confirmation_fingerprint)
from unified_budget import scenario_total,resolve_french_budget,italy_reference_amount,ITALY_COMPONENT,LIVE_MATCH
from official_budget_model import official_budget_projection,official_simulation_result
from budget_composition_model import compose_budget
from trip_plan_model import new_plan

ROOT=Path(__file__).resolve().parents[1]
VALUES=dict(rome_hotel_night=150,coast_hotel_night=130,food_couple_per_day=75,
            extra_local_transport=150,additional_admissions=0)
AIRPORT_ITALY={"fco_termini":"italy"}
ECONOMY_AIRPORT_ITALY={**AIRPORT_ITALY,"naples_alibus":"italy"}


class ItalyBudgetTests(unittest.TestCase):
    def setUp(self):
        self.data=load_honeymoon()

    def test_partial_and_explicit_zero(self):
        p=italy_budget_preview(self.data,"balanced",VALUES,6.3,airport_allocations=AIRPORT_ITALY,italy_days=10)
        self.assertFalse(p["eligible"])
        self.assertIsNone(p["replacement_brl"])
        self.assertIn("remaining_allowance",p["missing_inputs"])
        p=italy_budget_preview(self.data,"balanced",{},6.3,airport_allocations=AIRPORT_ITALY,italy_days=10,remaining_allowance_eur=0)
        self.assertFalse(p["eligible"])
        self.assertIsNone(p["replacement_brl"])
        self.assertGreater(p["known_tickets_eur"],0)
        p=italy_budget_preview(self.data,"balanced",VALUES,6.3,airport_allocations=AIRPORT_ITALY,italy_days=10,remaining_allowance_eur=0)
        self.assertTrue(p["eligible"])
        self.assertEqual(p["replacement_brl"],15194.34)
        self.assertFalse(p["complete_2027_quote"])
        self.assertFalse(p["extra_night_included"])
        self.assertEqual(p["components_eur"]["additional_admissions"],0)

    def test_duration_variant_and_remaining_allowance(self):
        before=deepcopy(self.data)
        a=italy_budget_preview(self.data,"balanced",VALUES,6.3,airport_allocations=AIRPORT_ITALY,italy_days=10,remaining_allowance_eur=100)
        b=italy_budget_preview(self.data,"balanced",VALUES,6.3,airport_allocations=AIRPORT_ITALY,italy_days=11,remaining_allowance_eur=100)
        self.assertEqual(a["replacement_brl"],15824.34)
        self.assertAlmostEqual(b["replacement_brl"]-a["replacement_brl"],205*6.3)
        self.assertEqual(b["window"]["nights"],10)
        c=italy_budget_preview(self.data,"economy",VALUES,6.3,airport_allocations=ECONOMY_AIRPORT_ITALY,italy_days=10,remaining_allowance_eur=100)
        self.assertIn("naples_hotel_night",c["missing_inputs"])
        c=italy_budget_preview(self.data,"economy",{**VALUES,"naples_hotel_night":90},6.3,airport_allocations=ECONOMY_AIRPORT_ITALY,italy_days=10,remaining_allowance_eur=100)
        self.assertTrue(c["eligible"])
        for days in (8,9,12):
            with self.assertRaises(ValueError):
                italy_budget_preview(self.data,"balanced",VALUES,6.3,airport_allocations=AIRPORT_ITALY,italy_days=days,remaining_allowance_eur=0)
        for amount in (-1,float("nan"),float("inf")):
            with self.assertRaises(ValueError):
                italy_budget_preview(self.data,"balanced",VALUES,6.3,airport_allocations=AIRPORT_ITALY,italy_days=10,remaining_allowance_eur=amount)
        self.assertEqual(self.data,before)

    def test_airport_scope_and_coverage_are_explicit(self):
        a=italy_budget_preview(self.data,"balanced",VALUES,6.3,italy_days=10,remaining_allowance_eur=0)
        self.assertFalse(a["eligible"])
        self.assertIn("airport_scope",a["missing_inputs"])
        self.assertIsNone(a["replacement_brl"])
        b=italy_budget_preview(self.data,"balanced",VALUES,6.3,italy_days=10,remaining_allowance_eur=0,
                               airport_allocations={"fco_termini":"airfare"})
        self.assertTrue(b["eligible"])
        self.assertEqual(b["airfare_covered_sample_eur"],28)
        self.assertAlmostEqual(b["replacement_brl"],15194.34-28*6.3)
        self.assertTrue(any("Ravello" in x for x in b["coverage_items"]))
        with self.assertRaises(ValueError):
            italy_budget_preview(self.data,"balanced",VALUES,6.3,italy_days=10,
                                 remaining_allowance_eur=0,airport_allocations={"pantheon":"airfare"})
        economy=italy_budget_preview(self.data,"economy",{**VALUES,"naples_hotel_night":90},6.3,
                                     italy_days=10,remaining_allowance_eur=0,airport_allocations=AIRPORT_ITALY)
        self.assertFalse(economy["eligible"])
        self.assertIn("airport_scope",economy["missing_inputs"])

    def test_consent_binds_priced_distribution_and_scope(self):
        scenario=get_scenario(load_data(),"70k")
        preview=italy_budget_preview(self.data,"balanced",VALUES,6.3,italy_days=10,
                                     remaining_allowance_eur=200,airport_allocations=AIRPORT_ITALY)
        sample=ticket_sample(self.data,"balanced")
        def signature(p,sc=scenario):
            return italy_confirmation_fingerprint("scope",sc,italy_reference_amount(sc),VALUES,200,p,sample)
        original=signature(preview)
        for changes in ({"coast_base":"minori"},{"window":{**preview["window"],"rome":5,"coast":4}},
                        {"fx":7.1},{"replacement_brl":1},{"airport_allocations":{"fco_termini":"airfare"}},
                        {"coverage_items":["different"]}):
            self.assertNotEqual(original,signature({**preview,**changes}))
        self.assertNotEqual(original,signature(preview,get_scenario(load_data(),"60k")))

    def test_replacement_preserves_canonical_financial_parity(self):
        for sid in ("60k","70k"):
            snapshot=get_scenario(load_data(),sid)
            b=resolve_french_budget(snapshot,False)
            live=deepcopy(snapshot)
            live["components"]=[r for r in live["components"] if r["name"] not in ("França (moradia, compras, lazer)","Seguro e taxas")]
            live["components"] += [{"name":LIVE_MATCH[k],"amount":v} for k,v in b["amounts"].items()]
            insurance=next(r["amount"] for r in snapshot["components"] if r["name"]=="Seguro e taxas")
            live["components"] += [{"name":"Seguro viagem do casal","amount":insurance-1000},
                                   {"name":"Taxas e despesas diversas","amount":1000}]
            live["reported_total_brl"]=sum(r["amount"] for r in live["components"])
            live["effective_eur_brl"]=6.4
            for s,is_live in ((snapshot,False),(live,True)):
                with self.subTest(sid=sid,is_live=is_live):
                    before=deepcopy(s)
                    b=resolve_french_budget(s,is_live)
                    args=dict(french_days=b["french_days"],outings_weekly=2,outing_couple_eur=60,
                              fx_brl_per_eur=7.1,use_budget_dining=True,reprice_euro_components=True,
                              flight_delta_brl=500,reserve_override_brl=6000,excursions_delta_brl=125,
                              housing_fee_brl=600,included_housing_fee_brl=200,comparison_cap_brl=120000)
                    base=scenario_total(s,b,**args)
                    preview=italy_budget_preview(self.data,"balanced",VALUES,7.1,airport_allocations=AIRPORT_ITALY,italy_days=10,remaining_allowance_eur=200)
                    r=scenario_total(s,b,**args,italy_override_brl=preview["replacement_brl"])
                    expected=preview["replacement_brl"]-italy_reference_amount(s)
                    self.assertAlmostEqual(r["total"]-base["total"],expected,places=2)
                    self.assertAlmostEqual(r["margin"]-base["margin"],-expected,places=2)
                    self.assertEqual(r["new_components"],base["new_components"])
                    self.assertEqual(r["reserve_already_in_total"],base["reserve_already_in_total"])
                    self.assertEqual(r["flight_delta"],base["flight_delta"])
                    report=compose_budget(s,b,r,custom=True,italy=preview,terms={"refundable_deposit_brl":400})
                    self.assertTrue(report["composition_reconciled"],report["issues"])
                    self.assertEqual(sum(row["amount_brl"] for row in report["rows"]),Decimal(str(r["total"])))
                    rows=[row for row in report["rows"] if row["label"].startswith("Itália")]
                    self.assertEqual(len(rows),1)
                    self.assertEqual(rows[0]["amount_brl"],Decimal(str(preview["replacement_brl"])))
                    self.assertFalse(report["confirmed_2027"])
                    self.assertEqual(report["resources_with_known_deposit_brl"],report["total_brl"]+400)
                    self.assertEqual(s,before)

    def test_missing_duplicate_reference_and_invalid_replacement(self):
        s=get_scenario(load_data(),"70k")
        b=resolve_french_budget(s,False)
        args=dict(french_days=60,outings_weekly=2,outing_couple_eur=60,fx_brl_per_eur=6.3,use_budget_dining=True)
        for components in ([x for x in s["components"] if x["name"]!=ITALY_COMPONENT],
                           s["components"]+[{"name":ITALY_COMPONENT,"amount":100}]):
            with self.assertRaises(ValueError):
                scenario_total({**s,"components":components},b,**args,italy_override_brl=1000)
        for amount in (-1,float("inf"),float("nan")):
            with self.assertRaises(ValueError):
                scenario_total(s,b,**args,italy_override_brl=amount)
        r=scenario_total(s,b,**args,italy_override_brl=0)
        self.assertEqual(r["italy_override_brl"],0)
        self.assertFalse(compose_budget(s,b,r,custom=True)["composition_reconciled"])

    def test_official_unchanged_and_duration_mismatch_detected(self):
        plan=new_plan()
        plan["italy_days"]=11
        official=official_budget_projection(load_data(),False,plan,{"known_by_currency":{"EUR":0,"CHF":0}})
        s,b=official["scenario"],official["french"]
        before=deepcopy((official,plan))
        result=official_simulation_result(official)
        report=compose_budget(s,b,result,italy_days=11)
        self.assertNotIn("italy_override_brl",result)
        self.assertTrue(any("verba italiana não foi recalculada" in p for p in report["pending"]))
        self.assertEqual((official,plan),before)


class ItalyBudgetAppTests(unittest.TestCase):
    def test_optional_import_failure_preserves_simulation_reference(self):
        import sys
        from unittest.mock import patch
        from streamlit.testing.v1 import AppTest
        app=AppTest.from_file(str(ROOT/"app.py"),default_timeout=120).run()
        plan=deepcopy(app.session_state["advisor_plan"])
        app.button(key="ux64_sidebar_nav_2").click().run()
        app.segmented_control(key="ux64_public_task").set_value("Simulações").run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        def italy_row():
            ledger=next(t.value for t in app.dataframe if "Escopo e limitações" in t.value.columns)
            return ledger[ledger["Categoria"].str.startswith("Itália")].iloc[0].to_dict()
        reference=italy_row()
        app.checkbox(key="ux127_custom_simulation").check().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        reference=italy_row()
        for field,value in {**VALUES,"remaining_allowance":200}.items():
            widget=next(w for w in app.number_input if w.key and w.key.startswith("fin03b_") and w.key.endswith("_"+field))
            widget.set_value(float(value))
        app.run()
        next(w for w in app.radio if w.key and w.key.endswith("_airport_fco_termini")).set_value("italy").run()
        consent=next(w for w in app.checkbox if w.key and w.key.startswith("fin03b_apply_"))
        consent.check().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(italy_row()["Categoria"],"Itália (hipótese manual)")
        self.assertNotEqual(italy_row()["Simulado (R$)"],reference["Simulado (R$)"])
        with patch.dict(sys.modules,{"italy_budget_ui":None}):
            app.run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(italy_row(),reference)
            self.assertTrue(any("Simulação detalhada da Itália temporariamente indisponível" in w.value
                                for w in app.warning))
            draft=app.session_state["fin03b_core_draft"]
            self.assertFalse(any(k.startswith("fin03b_apply_") for k in draft["values"]))
            self.assertTrue(any(k.endswith("_remaining_allowance") for k in draft["values"]))
            self.assertEqual(app.session_state["advisor_plan"],plan)
        app.run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertFalse(any("Simulação detalhada da Itália temporariamente indisponível" in w.value
                             for w in app.warning))
        self.assertEqual(italy_row(),reference)
        self.assertFalse(any(w.value for w in app.checkbox
                             if w.key and w.key.startswith("fin03b_apply_")))
        self.assertEqual(app.session_state["advisor_plan"],plan)

    def test_fin03b_import_in_fresh_process(self):
        import subprocess,sys
        result=subprocess.run([sys.executable,"-c",
            "from italy_honeymoon_ui import render_italy_honeymoon; "
            "from italy_budget_ui import render_italy_budget_hypothesis, offer_support_draft"],
            cwd=ROOT,capture_output=True,text=True,timeout=60)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_adoption_is_explicit_and_reversible_in_existing_simulation(self):
        from streamlit.testing.v1 import AppTest
        app=AppTest.from_file(str(ROOT/"app.py"),default_timeout=120).run()
        plan=deepcopy(app.session_state["advisor_plan"])
        def clean():
            self.assertFalse(app.exception,[e.message for e in app.exception])
        def italy_row():
            ledger=next(t.value for t in app.dataframe if "Escopo e limitações" in t.value.columns)
            return ledger[ledger["Categoria"].str.startswith("Itália")].iloc[0]
        def consent():
            return [w for w in app.checkbox if w.key and w.key.startswith("fin03b_apply_")]
        def distribution():
            rows=[w.value for w in app.markdown if 'class="ux141-expense"' in w.value]
            self.assertTrue(rows)
            return rows
        def matches_applied():
            # This fixture has an aggregate Italy row: the visual distribution
            # must show that exact applied amount, never the editor preview.
            self.assertIn(italy_row()["Simulado (R$)"]," ".join(distribution()))
        app.button(key="ux64_sidebar_nav_2").click().run()
        app.segmented_control(key="ux64_public_task").set_value("Simulações").run()
        clean()
        app.checkbox(key="ux127_custom_simulation").uncheck().run()
        clean()
        initial=italy_row()["Simulado (R$)"]
        official_distribution=distribution()
        self.assertIn(initial," ".join(official_distribution))
        self.assertTrue(any(w.value=="Valores considerados no roteiro salvo" for w in app.caption))
        app.checkbox(key="ux127_custom_simulation").check().run()
        clean()
        self.assertEqual(italy_row()["Simulado (R$)"],initial)
        self.assertFalse(consent())
        def comparison_totals():
            current=next(w.value for w in app.metric if w.label=="Subtotal parcial · roteiro atual")
            alternative=next(w.value for w in app.metric if w.label=="Subtotal das despesas consideradas")
            return current,alternative
        initial_totals=comparison_totals()
        initial_distribution=distribution()
        matches_applied()
        for field,value in {**VALUES,"remaining_allowance":200}.items():
            widget=next(w for w in app.number_input if w.key and w.key.startswith("fin03b_") and w.key.endswith("_"+field))
            widget.set_value(float(value))
        app.run()
        clean()
        self.assertEqual(italy_row()["Simulado (R$)"],initial)
        self.assertFalse(consent())
        next(w for w in app.radio if w.key and w.key.endswith("_airport_fco_termini")).set_value("italy").run()
        clean()
        self.assertEqual(len(consent()),1)
        self.assertEqual(comparison_totals(),initial_totals)
        self.assertEqual(distribution(),initial_distribution)
        consent()[0].check().run()
        clean()
        current,alternative=comparison_totals()
        self.assertEqual(current,initial_totals[0])
        self.assertNotEqual(alternative,initial_totals[1])
        self.assertEqual(italy_row()["Categoria"],"Itália (hipótese manual)")
        self.assertNotEqual(italy_row()["Simulado (R$)"],initial)
        self.assertNotEqual(distribution(),initial_distribution)
        matches_applied()
        self.assertIn("Hipótese manual"," ".join(distribution()))
        self.assertTrue(any("Composição reconciliada" in x.value for x in app.info))
        self.assertEqual(app.session_state["advisor_plan"],plan)
        initial_key=consent()[0].key
        adopted_amount=italy_row()["Simulado (R$)"]
        app.segmented_control(key="ux64_public_task").set_value("Cotações").run()
        clean()
        app.button(key="fin05d_resume_simulation").click().run()
        clean()
        self.assertTrue(consent()[0].value)
        self.assertEqual(consent()[0].key,initial_key)
        self.assertEqual(italy_row()["Simulado (R$)"],adopted_amount)
        matches_applied()
        app.checkbox(key="fin01_fx_override").check().run()
        app.number_input(key="unified_fx").set_value(7.2).run()
        clean()
        self.assertEqual(len(consent()),1)
        self.assertNotEqual(consent()[0].key,initial_key)
        self.assertFalse(consent()[0].value)
        self.assertEqual(italy_row()["Simulado (R$)"],initial)
        matches_applied()
        consent()[0].check().run()
        alternate="60k" if plan["budget_scenario"]=="70k" else "70k"
        app.segmented_control(key="unified_scenario").set_value(alternate).run()
        clean()
        self.assertFalse(consent()[0].value)
        self.assertEqual(italy_row()["Simulado (R$)"],money_brl(italy_reference_amount(get_scenario(load_data(),alternate))))
        app.segmented_control(key="unified_scenario").set_value(plan["budget_scenario"]).run()
        clean()
        self.assertFalse(consent()[0].value)
        consent()[0].check().run()
        field=next(w for w in app.number_input if w.key and w.key.startswith("fin03b_") and w.key.endswith("_remaining_allowance"))
        field.set_value(None).run()
        clean()
        self.assertFalse(consent())
        self.assertEqual(italy_row()["Simulado (R$)"],initial)
        variant=next(w for w in app.selectbox if w.key and w.key.startswith("fin03b_variant_"))
        variant.set_value("economy").run()
        clean()
        self.assertFalse(consent())
        self.assertEqual(italy_row()["Simulado (R$)"],initial)
        self.assertTrue(any(w.key and w.key.endswith("_naples_hotel_night") for w in app.number_input))
        app.checkbox(key="ux127_custom_simulation").uncheck().run()
        clean()
        self.assertEqual(italy_row()["Simulado (R$)"],initial)
        app.checkbox(key="ux127_custom_simulation").check().run()
        clean()
        self.assertFalse(consent())
        self.assertEqual(italy_row()["Simulado (R$)"],initial)
        self.assertEqual(app.session_state["advisor_plan"],plan)
        # Reapply a valid alternative, then consult the official report in
        # the very same session. The preview/applied amount must not leak.
        variant=next(w for w in app.selectbox if w.key and w.key.startswith("fin03b_variant_"))
        variant.set_value("balanced").run()
        clean()
        for field,value in {**VALUES,"remaining_allowance":200}.items():
            next(w for w in app.number_input if w.key and w.key.startswith("fin03b_")
                 and w.key.endswith("_"+field)).set_value(float(value))
        app.run()
        clean()
        next(w for w in app.radio if w.key and w.key.endswith("_airport_fco_termini")).set_value("italy").run()
        clean()
        self.assertEqual(len(consent()),1)
        consent()[0].check().run()
        clean()
        self.assertEqual(italy_row()["Categoria"],"Itália (hipótese manual)")
        self.assertNotEqual(distribution(),official_distribution)
        matches_applied()
        app.checkbox(key="ux127_custom_simulation").uncheck().run()
        clean()
        self.assertEqual(italy_row()["Simulado (R$)"],initial)
        self.assertEqual(distribution(),official_distribution)
        self.assertTrue(any(w.value=="Valores considerados no roteiro salvo" for w in app.caption))
        self.assertFalse(any(w.value=="Valores considerados na alternativa financeira" for w in app.caption))
        self.assertEqual(app.session_state["advisor_plan"],plan)

    def test_support_copy_is_explicit_session_scoped_and_not_adoption(self):
        from streamlit.testing.v1 import AppTest
        app=AppTest.from_string("""
import streamlit as st
from data_model import load_data,get_scenario
from trip_plan_model import new_plan
from italy_budget_ui import offer_support_draft,render_italy_budget_hypothesis
from italy_honeymoon_model import load_honeymoon,manual_italy_cost
if "test_plan" not in st.session_state:
    st.session_state["test_plan"]=new_plan()
plan=st.session_state["test_plan"]
values=dict(rome_hotel_night=150,coast_hotel_night=130,food_couple_per_day=75,
            extra_local_transport=150,additional_admissions=0)
preview=manual_italy_cost(load_honeymoon(),"balanced",values,6.3)
offer_support_draft(plan,"balanced",values,preview)
st.session_state["test_adopted"]=render_italy_budget_hypothesis(get_scenario(load_data(),"70k"),plan,6.3)
""").run()
        def clean():
            self.assertFalse(app.exception,[e.message for e in app.exception])
        clean()
        app.button(key="fin03b_export_support").click().run()
        clean()
        field=next(w for w in app.number_input if w.key and w.key.endswith("_rome_hotel_night"))
        self.assertIsNone(field.value)
        next(w for w in app.button if w.key and w.key.endswith("_import_support")).click().run()
        clean()
        field=next(w for w in app.number_input if w.key and w.key.endswith("_rome_hotel_night"))
        self.assertEqual(field.value,150)
        self.assertIsNone(app.session_state["test_adopted"])
        self.assertFalse(any(w.key and w.key.startswith("fin03b_apply_") for w in app.checkbox))
        app.button(key="fin03b_export_support").click().run()
        app.session_state["rec03a_identity"]="another-account"
        app.run()
        clean()
        self.assertFalse(any(w.key and w.key.endswith("_import_support") for w in app.button))
        self.assertIsNone(app.session_state["test_adopted"])
