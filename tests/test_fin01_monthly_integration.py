import unittest
from copy import deepcopy
from base_research_expanded_model import load_research
from data26a_housing_evidence_model import project_housing_evidence
from housing_finance_model import (housing_finance_options, housing_finance_hypothesis,
    monthly_finance_rows, listing_key, missing_supplement_fields)
from rec06_base_research_model import load_rec06
from rec08_economic_comparison_model import (project_economics, planning_references,
    load_economic_sources, housing_window)
from trip_plan_model import new_plan


class MonthlyFinanceIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.research=load_research(include_candidates=True)
        cls.evidence=project_housing_evidence(research=cls.research)
        cls.window=housing_window(new_plan())
        cls.rec06=load_rec06()
        cls.sources=load_economic_sources(cls.research)

    def test_real_reference_same_identity_and_amount_in_both_flows(self):
        plan=new_plan()
        before=deepcopy(plan)
        projection=project_economics(["metz","thionville"],["colmar"],research=self.research,
                                    plan=plan,sources=self.sources)
        rows=housing_finance_options(self.window,self.research,self.evidence,self.rec06)
        by_id={r["id"]:r for r in rows}
        refs=[x for city in projection["cities"].values()
              for x in planning_references(city,projection["basket"]) if x.get("monthly_data47b")]
        self.assertTrue(refs)
        for opt in refs:
            row=by_id[opt["finance_id"]]
            self.assertEqual(row["source_url"],opt["source_url"])
            self.assertEqual(row["checked_at"],opt["checked_at"])
            self.assertEqual(row["currency"],"EUR")
            self.assertEqual(opt["amount_eur"],round(row["amount"]*self.window["nights"]/30,2))
            self.assertFalse(row["complete_expense"])
            self.assertTrue(row["requires_confirmation"])
        self.assertEqual(plan,before)
        self.assertFalse(projection["applied_to_official_budget"])
        self.assertIsNone(projection["cities"]["metz"]["housing"]["documented_expense_range_brl"])

    def test_no_duplicate_rec06_alias_and_no_preliminary_adoption(self):
        rows=housing_finance_options(self.window,self.research,self.evidence,self.rec06)
        monthly=[r for r in rows if r["kind"]=="monthly_data47b"]
        self.assertTrue(monthly)
        legacy={listing_key(r["source_url"]) for r in rows if r["kind"]=="historical_rec06"}
        self.assertFalse(legacy & {listing_key(r["source_url"]) for r in monthly})
        self.assertTrue(all(r["monthly_reference"]["evidence_state"]=="qualified" for r in monthly))
        print("FIN01_MONTHLY_OPTIONS",len(monthly),sorted({r["base_id"] for r in monthly}))

    def test_unknown_and_deposit_are_not_expense_or_double_count(self):
        rows=housing_finance_options(self.window,self.research,self.evidence,self.rec06)
        row=next(r for r in rows if r["id"]=="monthly_data47b:morningcroissant:36362")
        out=housing_finance_hypothesis(row,self.window,eur_fx=1,chf_fx=1)
        self.assertEqual(out["deposit_brl"],450)
        self.assertEqual(out["reconcilable_fee_brl"],50)
        self.assertEqual(out["known_expense_brl"],round(1700*self.window["nights"]/30,2)+50)
        self.assertFalse(out["complete_expense"])
        self.assertNotIn("utilities_total",missing_supplement_fields(row))
        with self.assertRaises(ValueError):
            housing_finance_hypothesis(row,self.window,eur_fx=1,chf_fx=1,supplements={"cleaning_fee":50})

    def test_price_basis_and_duration_gate(self):
        # FIN21: conflicting commercial terms must not become finance rows.
        records=self.evidence["monthly_offers"]["records_by_base"]["thionville"]
        flatio=[r for r in records if r["platform"]=="flatio" and r["listing_id"] in ("101417","101448")]
        self.assertEqual({r["listing_id"] for r in flatio},{"101417","101448"})
        self.assertEqual(monthly_finance_rows(flatio,self.window,set()),[])
        # Exercise the pricing and duration gates with a qualified reference
        # independent of the disputed Thionville listings.
        rows=housing_finance_options(self.window,self.research,self.evidence,self.rec06)
        row=next(r for r in rows if r["id"]=="monthly_data47b:morningcroissant:36362")
        # MC 36362 is a calendar-month reference, not a 30-day tariff.
        self.assertEqual(row["unit"],"month")
        # Synthetic fixture: exercise the 30-day pricing gate without
        # promoting disputed commercial evidence or changing the catalog.
        row=deepcopy(row)
        row["unit"]="30_nights"
        row["monthly_reference"]["price_basis"]="advertised_average_per_30_days"
        with self.assertRaises(ValueError):
            housing_finance_hypothesis(row,self.window,eur_fx=1,chf_fx=1,charged_months=2)
        bad=deepcopy(row["monthly_reference"])
        bad["evidence_state"]="preliminary"
        self.assertEqual(monthly_finance_rows([bad],self.window,set()),[])
        bad=deepcopy(row["monthly_reference"])
        bad["min_stay_days"]=100
        self.assertEqual(monthly_finance_rows([bad],self.window,set()),[])


    def test_same_property_distinct_price_observations_not_independent(self):
        from quote_research_model import new_quote
        from housing_finance_model import known_property_key
        pid="trip-fin01-test"
        quote=new_quote(pid,"Mesmo imóvel","housing","3100","EUR","stay",
            city_id="metz",start_date=self.window["checkin"],end_date=self.window["checkout"],
            source_url="https://www.morningcroissant.com/apts/studio-36362?tracking=x",
            researched_at="2026-12-04")
        rows=housing_finance_options(self.window,self.research,self.evidence,self.rec06,
                                    simple_quotes=[quote],plan_id=pid)
        matches=[r for r in rows if r["base_id"]=="metz" and r["property_key"]=="morningcroissant:36362"]
        self.assertEqual({r["kind"] for r in matches},{"monthly_data47b","simple"})
        self.assertEqual(len({r["id"] for r in matches}),2)
        self.assertTrue(all(r["related_observations"]==2 for r in matches))
        self.assertIsNone(known_property_key("https://www.flatio.com/rent/apartments/metz"))
        self.assertEqual(known_property_key("https://www.flatio.com/rent/apartment/101448-studio?tracking=1"),
                         "flatio:101448")
        self.assertEqual(known_property_key("https://www.immobilienscout24.de/expose/170314245?x=2"),
                         "immoscout24:170314245")

    def test_confirmation_identity_changes_when_evidence_changes(self):
        plan=new_plan()
        projection=project_economics(["metz"],["colmar"],research=self.research,plan=plan,sources=self.sources)
        city=projection["cities"]["metz"]
        def option(row):
            return next(x for x in planning_references(row,projection["basket"])
                        if x.get("finance_id")=="monthly_data47b:morningcroissant:36362")
        original=option(city)
        changed=deepcopy(city)
        row=next(x for x in changed["housing"]["monthly_references"] if x["listing_id"]=="36362")
        row["advertised_monthly"]+=100
        revised=option(changed)
        self.assertEqual(original["finance_id"],revised["finance_id"])
        self.assertNotEqual(original["reference_token"],revised["reference_token"])

    def test_included_utilities_rejected_by_comparison_model(self):
        from rec08_economic_comparison_model import compare_explicit_hypotheses, accepted_estimate
        plan=new_plan()
        projection=project_economics(["metz"],["colmar"],research=self.research,plan=plan,sources=self.sources)
        opt=next(x for x in planning_references(projection["cities"]["metz"],projection["basket"])
                 if x.get("finance_id")=="monthly_data47b:morningcroissant:36362")
        housing=accepted_estimate(opt["amount_eur"],opt["source_url"],opt["limitations"])
        housing["housing_origin"]={"utilities_fully_included":opt["utilities_fully_included"]}
        entries={"metz":{"housing":housing,"utilities_internet":{"amount":50,"basis":"manual_hypothesis"}}}
        with self.assertRaisesRegex(ValueError,"já incluídas"):
            compare_explicit_hypotheses(projection,entries)
        entries["metz"]["utilities_internet"]["amount"]=0
        out=compare_explicit_hypotheses(projection,entries)
        self.assertEqual(out["cities"]["metz"]["known_subtotal_eur"],opt["amount_eur"])

    def test_ui_explicit_adoption_and_simulation_handoff(self):
        from hashlib import sha256
        from streamlit.testing.v1 import AppTest
        script="""import streamlit as st
from trip_plan_model import new_plan
from base_research_expanded_model import load_research
from rec08_economic_comparison_model import project_economics, housing_window
from rec08_economic_comparison_ui import render_manual_basket
from housing_finance_ui import render_housing_evidence
if "advisor_plan" not in st.session_state:
    st.session_state["advisor_plan"]=new_plan()
    st.session_state["rec03a_identity"]="test-owner"
    st.session_state["rec03a_scope"]={"test":"fin01"}
plan=st.session_state["advisor_plan"]
research=load_research(include_candidates=True)
projection=project_economics(["metz"],["colmar"],research=research,plan=plan)
render_manual_basket(projection)
st.session_state["fin01_result"]=render_housing_evidence(plan,"metz",housing_window(plan),1.,1.,1000.)
"""
        app=AppTest.from_string(script,default_timeout=90).run()
        def widget(items,label):
            return next(x for x in items if x.label.startswith(label))
        self.assertFalse(app.exception,[e.message for e in app.exception])
        widget(app.checkbox,"Comparar estimativas próprias").check().run()
        ident=sha256(("https://www.morningcroissant.fr/appartement/studio-mise-au-vert-netflix-36362|Studio Mise au vert").encode()).hexdigest()
        widget(app.selectbox,"Referência de imóvel").set_value(ident).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertTrue(widget(app.button,"Usar esta estimativa de moradia nesta pesquisa").disabled)
        widget(app.checkbox,"Confirmo a hipótese para dois adultos").check().run()
        widget(app.button,"Usar esta estimativa de moradia nesta pesquisa").click().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        saved=app.session_state["rec08_hypotheses"]["metz"]
        self.assertEqual(saved["housing"]["housing_origin"]["finance_id"],"monthly_data47b:morningcroissant:36362")
        self.assertEqual(saved["utilities_internet"]["amount"],0)
        self.assertTrue(widget(app.text_input,"Contas e internet").disabled)
        widget(app.checkbox,"Consultar evidências").check().run()
        widget(app.button,"Reutilizar imóvel do comparador").click().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertIsNone(app.session_state["fin01_result"])
        widget(app.checkbox,"Confirmo que a referência").check().run()
        self.assertFalse(any(x.label.startswith("Informar utilidades") for x in app.checkbox))
        widget(app.checkbox,"Usar esta hipótese").check().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        out=app.session_state["fin01_result"]
        self.assertEqual(out["rent_brl"],saved["housing"]["amount"])
        self.assertEqual(out["deposit_brl"],450)
        self.assertFalse(out["complete_expense"])
