"""DATA47E previews share the established REC08 arithmetic."""
import unittest
from copy import deepcopy
from base_research_expanded_model import load_research
from rec08_economic_comparison_model import (
    project_economics, scenario_housing_options, compare_stay_scenarios,
    scenario_dining_references, scenario_urban_reference,
    STAY_SCENARIOS, stay_scenario_summary, compare_explicit_hypotheses)
from trip_plan_model import new_plan


class StayScenarioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.research=load_research(include_candidates=True)

    def test_real_colmar_strasbourg_preview(self):
        plan=new_plan()
        projection=project_economics(["colmar","strasbourg"],["colmar","strasbourg"],
                                     research=self.research,plan=plan)
        original=deepcopy((plan,projection))
        options=scenario_housing_options(projection)
        self.assertTrue(options["colmar"])
        self.assertTrue(options["strasbourg"])
        from housing_finance_model import listing_key, monthly_stay_amount
        identity="morningcroissant:45779"
        aliases=[o for o in options["colmar"] if listing_key(o["source_url"])==identity]
        self.assertEqual(len(aliases),1)
        self.assertEqual(aliases[0]["scenario_price_basis"],"rec06_precedence")
        self.assertEqual(aliases[0]["monthly_eur"],1180)
        self.assertEqual(aliases[0]["amount_eur"],round(monthly_stay_amount(1180,59),2))
        self.assertEqual(aliases[0]["deposit_eur"],1900)
        self.assertEqual(aliases[0]["cleaning_eur"],150)
        self.assertFalse(aliases[0].get("utilities_fully_included",False))
        self.assertNotIn("morningcroissant:34077",
                         {listing_key(o["source_url"]) for o in options["colmar"]})
        # A stricter REC06 term must still suppress the qualified alias.
        incompatible=deepcopy(projection)
        for item in incompatible["cities"]["colmar"]["housing"]["rec06_listings"]:
            if listing_key(item["source_url"])==identity:
                item["housing_monthly_terms"]["applicable"]=False
        self.assertNotIn(identity,{listing_key(o["source_url"]) for o in
                                  scenario_housing_options(incompatible)["colmar"]})
        empty=compare_stay_scenarios(projection,dinner_eur=60)
        for scenario in empty["scenarios"].values():
            for city in scenario["comparison"]["cities"].values():
                self.assertIsNone(city["categories"]["housing"])
                self.assertIsNone(city["hypothetical_full_basket_eur"])
            self.assertFalse(scenario["comparison"]["lowest_hypothetical_bases"])
        picks={base:next(iter(values))["finance_id"] for base,values in options.items()}
        picks["colmar"]=aliases[0]["finance_id"]
        result=compare_stay_scenarios(projection,housing_ids=picks,dinner_eur=60)
        self.assertEqual(list(result["scenarios"]),list(STAY_SCENARIOS))
        self.assertEqual([x["dinners"] for x in result["scenarios"].values()],[8,16,24])
        for scenario in result["scenarios"].values():
            comp=scenario["comparison"]
            self.assertFalse(comp["all_baskets_complete"])
            self.assertIn("housing",{x["category"] for x in comp["shared_categories"]})
            self.assertEqual(comp["cities"]["colmar"]["categories"]["dining"]["amount_eur"],
                             scenario["dinners"]*60)
            self.assertIsNone(comp["cities"]["colmar"]["categories"]["outings"])
            self.assertEqual(comp["cities"]["colmar"]["categories"]["housing"]["amount_eur"],
                             aliases[0]["amount_eur"])
            self.assertIsNone(comp["cities"]["colmar"]["categories"]["utilities_internet"])
            self.assertIsNone(comp["cities"]["colmar"]["categories"]["fees"])
        self.assertEqual((plan,projection),original)
        with self.assertRaises(ValueError):
            compare_stay_scenarios(projection,housing_ids={"colmar":"invalid"},dinner_eur=60)

    def test_all_bases_preserve_unknowns(self):
        from trip_plan_model import BASES
        for base in sorted(BASES):
            projection=project_economics([base],["colmar"],research=self.research)
            result=compare_stay_scenarios(projection,dinner_eur=None,
                                          use_groceries=False,use_urban=False)
            for scenario in result["scenarios"].values():
                city=scenario["comparison"]["cities"][base]
                self.assertIsNone(city["known_subtotal_eur"])
                self.assertIsNone(city["hypothetical_full_basket_eur"])
                self.assertFalse(scenario["comparison"]["applied_to_official_budget"])

    def test_manual_housing_sensitivity_and_scope(self):
        from housing_finance_model import monthly_stay_amount
        for bases in (["colmar","strasbourg"],["colmar","strasbourg","belfort","lille","angers"]):
            plan=new_plan()
            projection=project_economics(bases,["paris","colmar"],research=self.research,plan=plan)
            before=deepcopy((plan,projection))
            manual={base:1000+i*100 for i,base in enumerate(bases)}
            out=compare_stay_scenarios(projection,housing_monthly=manual,dinner_eur=60,
                                       housing_utility_scopes={base:"excluded" for base in bases},use_urban=False)
            summary=stay_scenario_summary(out,"balanced")
            self.assertEqual(set(summary["rows"]),set(bases))
            self.assertEqual(len(summary["pairs"]),len(bases)*(len(bases)-1)//2)
            self.assertEqual(summary["rows"][bases[0]]["housing_eur"],
                             round(monthly_stay_amount(1000,59),2))
            self.assertTrue(all(p["unmodeled_difference_can_reverse"] for p in summary["pairs"]))
            self.assertFalse(summary["all_baskets_complete"])
            self.assertEqual(summary["pairs"][0]["difference_eur"],
                             round(summary["rows"][bases[0]]["shared_eur"]-
                                   summary["rows"][bases[1]]["shared_eur"],2))
            for base,city in out["scenarios"]["balanced"]["comparison"]["cities"].items():
                self.assertIsNone(city["categories"]["outings"])
                self.assertIsNone(city["deposit_cash_hold_eur"])
                self.assertIsNone(city["hypothetical_full_basket_eur"])
                options=out["housing_options"][base]
                sample=out["housing_sensitivity"][base]
                self.assertEqual(sample["count"],len(options))
                if options:
                    values=[x["amount_eur"] for x in options]
                    self.assertEqual(sample["stay_range_eur"],[min(values),max(values)])
                else:self.assertIsNone(sample["stay_range_eur"])
            self.assertEqual((plan,projection),before)
            with self.assertRaises(ValueError):
                compare_stay_scenarios(projection,housing_monthly={"unknown":1000})
            with self.assertRaises(ValueError):
                compare_stay_scenarios(projection,housing_monthly={bases[0]:-1})

    def test_preview_matches_rec08_explicit_arithmetic(self):
        projection=project_economics(["colmar","strasbourg"],["paris"],
                                     research=self.research,plan=new_plan())
        report=compare_stay_scenarios(projection,housing_monthly={"colmar":1080,"strasbourg":1250},
                                      dinner_eur=60,use_urban=False)
        comp=report["scenarios"]["balanced"]["comparison"]
        entries={base:city["input_provenance"] for base,city in comp["cities"].items()}
        self.assertEqual(comp,compare_explicit_hypotheses(projection,entries))

    def test_streamlit_preview_defaults_and_manual_edit(self):
        from streamlit.testing.v1 import AppTest
        app=AppTest.from_string("""
import streamlit as st
from trip_plan_model import new_plan
from rec08_economic_comparison_model import project_economics
from rec08_economic_comparison_ui import render_stay_scenarios
from base_research_expanded_model import load_research
if "test_plan" not in st.session_state:
    st.session_state["test_plan"]=new_plan()
plan=st.session_state["test_plan"]
projection=project_economics(["colmar","strasbourg"],["colmar","strasbourg"],
                              research=load_research(include_candidates=True),plan=plan)
st.session_state["test_summary"]=render_stay_scenarios(projection,plan)
""",default_timeout=90).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        original=deepcopy(app.session_state["test_plan"])
        self.assertEqual(app.session_state["test_summary"]["label"],"Intermediário")
        for base in ("colmar","strasbourg"):
            widget=next(w for w in app.selectbox if w.key.endswith("_"+base))
            widget.set_value("__manual__").run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            field=next(w for w in app.text_input if w.key.endswith("_"+base+"_manual"))
            field.set_value("1080" if base=="colmar" else "1250").run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            scope=next(w for w in app.selectbox if w.key.endswith("_"+base+"_utility_scope"))
            scope.set_value("excluded").run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
        summary=app.session_state["test_summary"]
        self.assertIn("housing",summary["shared_categories"])
        # Colmar and Strasbourg now both have civil-month urban passes.
        self.assertEqual(summary["rows"]["colmar"]["urban_eur"],204)
        self.assertEqual(summary["rows"]["strasbourg"]["urban_eur"],336)
        self.assertAlmostEqual(summary["pairs"][0]["difference_eur"],-466.33,places=2)
        self.assertEqual(app.session_state["test_plan"],original)
        self.assertNotIn("rec08_hypotheses",app.session_state)
        # Supplements cannot follow a different selected property.
        fees=next(w for w in app.text_input if w.key.endswith("_colmar_fees"))
        fees.set_value("75").run()
        # Editing the manual rent also invalidates property-specific charges.
        field=next(w for w in app.text_input if w.key.endswith("_colmar_manual"))
        field.set_value("1100").run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(next(w for w in app.text_input if w.key.endswith("_colmar_fees")).value,"")
        fees=next(w for w in app.text_input if w.key.endswith("_colmar_fees"))
        fees.set_value("75").run()
        widget=next(w for w in app.selectbox if w.key.endswith("_colmar"))
        widget.select_index(2).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(next(w for w in app.text_input if w.key.endswith("_colmar_fees")).value,"")


    def test_different_utility_scopes_do_not_create_false_rent_advantage(self):
        projection=project_economics(["colmar","strasbourg"],["paris"],research=self.research)
        before=deepcopy(projection)
        opts=scenario_housing_options(projection)
        a=next(o for o in opts["colmar"] if o["name"]=="Alsace Chic")
        b=next(o for o in opts["strasbourg"] if o.get("utilities_included")!=a.get("utilities_included"))
        choices={"colmar":a["finance_id"],"strasbourg":b["finance_id"]}
        out=compare_stay_scenarios(projection,housing_ids=choices,dinner_eur=60,use_urban=False)
        summary=stay_scenario_summary(out,"balanced")
        if b.get("utilities_fully_included"):
            self.assertIsNone(summary["rows"]["colmar"]["full_hypothetical_eur"])
        self.assertNotIn("housing",summary["shared_categories"])
        self.assertIn("housing",summary["excluded_non_equivalent"])
        self.assertEqual(summary["pairs"][0]["difference_eur"],0)
        # A declared manual supplement explicitly covers the remaining utilities.
        supplements={"colmar":{"utilities_internet":{"basis":"manual_hypothesis","amount":120}}}
        if not b.get("utilities_fully_included"):
            supplements["strasbourg"]={"utilities_internet":{"basis":"manual_hypothesis","amount":80}}
        complete_utilities=compare_stay_scenarios(projection,housing_ids=choices,dinner_eur=60,
                                                use_urban=False,extra_entries=supplements)
        self.assertIn("housing",stay_scenario_summary(complete_utilities,"balanced")["shared_categories"])
        self.assertEqual(projection,before)

    def test_local_dining_all_or_common_and_urban_civil_months(self):
        p=project_economics(["colmar","strasbourg","nancy","mulhouse","metz"],["paris"],
                            research=self.research)
        refs=scenario_dining_references(p)
        self.assertIsNone(refs["colmar"])
        report=compare_stay_scenarios(p,dinner_eur=60,use_local_dining=True,
                                      dinner_frequencies={"economy":2,"balanced":6,"comfortable":10})
        self.assertEqual(report["dining_mode"],"common_hypothesis")
        self.assertEqual(report["scenarios"]["balanced"]["dinners"],12)
        cities=report["scenarios"]["balanced"]["comparison"]["cities"]
        for city in cities.values():
            self.assertEqual(city["categories"]["dining"]["amount_eur"],720)
        for base,price in (("strasbourg",56),("nancy",47),("mulhouse",47),("metz",45.9)):
            self.assertEqual(scenario_urban_reference(p["cities"][base],p["basket"])["hypothetical_couple_eur"],
                             2*price*p["basket"]["calendar_months"])
            self.assertIsNotNone(cities[base]["categories"]["urban_transport"])
        self.assertEqual(cities["metz"]["categories"]["urban_transport"]["amount_eur"],
                         2*45.9*p["basket"]["calendar_months"])
        self.assertIn("urban_transport",stay_scenario_summary(report,"balanced")["shared_categories"])
        with self.assertRaises(ValueError):
            compare_stay_scenarios(p,extra_entries={"colmar":{"urban_transport":{"basis":"manual_hypothesis","amount":100}}})
        local=project_economics(["aachen","freiburg","karlsruhe"],["paris"],research=self.research)
        self.assertTrue(all(scenario_dining_references(local).values()))
        report=compare_stay_scenarios(local,dinner_eur=60,use_local_dining=True)
        self.assertEqual(report["dining_mode"],"local_reviewed")
        for base,city in report["scenarios"]["balanced"]["comparison"]["cities"].items():
            self.assertEqual(city["categories"]["dining"]["amount_eur"],
                             16*local["cities"][base]["dining_reference"]["amount_eur_two"])
            self.assertTrue(city["input_provenance"]["dining"]["source_url"])

    def test_preview_state_invalidation(self):
        from rec03a_session import sync_identity
        state={"rec03a_identity":"old","data47e_context":"oldctx","data47e_oldctx_colmar":"__manual__",
               "data47e_oldctx_colmar_manual":"1080","advisor_plan":new_plan()}
        before=deepcopy(state["advisor_plan"])
        sync_identity(state,"new")
        self.assertFalse(any(k.startswith("data47e_") for k in state))
        self.assertEqual(state["advisor_plan"],before)


    def test_mixed_complete_partial_profiles_same_scope(self):
        projection=project_economics(["colmar","strasbourg","lille","angers"],["paris"],
                                     research=self.research)
        from ux44_finance_comparison_model import CATEGORIES
        extras={"colmar":{k:{"basis":"manual_hypothesis","amount":0}
                          for k in ("fees","utilities_internet","urban_transport","outings")}}
        report=compare_stay_scenarios(projection,housing_monthly={"colmar":1000,"strasbourg":1200},
                                      dinner_eur=60,use_urban=False,extra_entries=extras)
        for style in STAY_SCENARIOS:
            comp=report["scenarios"][style]["comparison"]
            summary=stay_scenario_summary(report,style)
            self.assertIsNotNone(comp["cities"]["colmar"]["hypothetical_full_basket_eur"])
            self.assertIsNone(comp["cities"]["strasbourg"]["hypothetical_full_basket_eur"])
            self.assertEqual(set(summary["shared_categories"]),{"dining","groceries"})
            self.assertEqual(len({r["shared_eur"] for r in summary["rows"].values()}),1)
            self.assertFalse(summary["all_baskets_complete"])
            self.assertNotEqual(summary["rows"]["colmar"]["shared_eur"],
                                comp["cities"]["colmar"]["hypothetical_full_basket_eur"])
            self.assertEqual(comp["cities"]["colmar"]["categories"]["fees"]["amount_eur"],0)
            self.assertIsNone(comp["cities"]["lille"]["categories"]["fees"])
        print("DATA47E_MIXED_SCOPE",{"bases":4,"profiles":3,
              "shared":stay_scenario_summary(report,"balanced")["shared_categories"]})


    def test_changed_or_removed_reference_invalidates_only_its_supplements(self):
        from rec08_economic_comparison_ui import _reconcile_scenario_housing
        key="data47e_context_colmar"
        options={"offer":{"finance_id":"offer","amount_eur":2000,"utilities_included":[]}}
        for changed in ({"offer":{"finance_id":"offer","amount_eur":2100,"utilities_included":[]}}, {}):
            state={key:"offer",key+"_fees":"75",key+"_utilities_internet":"120",
                   key+"_manual":"1000",key+"_outings":"200","other_fees":"50"}
            _reconcile_scenario_housing(state,key,options)
            _reconcile_scenario_housing(state,key,options)
            self.assertEqual(state[key+"_fees"],"75")
            _reconcile_scenario_housing(state,key,changed)
            for suffix in ("","_fees","_utilities_internet","_manual"):
                self.assertNotIn(key+suffix,state)
            self.assertEqual(state[key+"_outings"],"200")
            self.assertEqual(state["other_fees"],"50")
            self.assertIsNone(state[key+"_selected_evidence"])


    def test_pair_comparison_survives_third_base_without_housing(self):
        p=project_economics(["colmar","strasbourg","belfort"],["paris"],research=self.research)
        report=compare_stay_scenarios(p,housing_monthly={"colmar":1000,"strasbourg":1200},
            housing_utility_scopes={"colmar":"excluded","strasbourg":"excluded"},
            dinner_eur=60,use_urban=False)
        summary=stay_scenario_summary(report,"balanced")
        self.assertNotIn("housing",summary["shared_categories"])
        pairs={tuple(x["base_ids"]):x for x in summary["pairs"]}
        pair=pairs["colmar","strasbourg"]
        self.assertIn("housing",pair["shared_categories"])
        self.assertAlmostEqual(pair["difference_eur"],-393.33,places=2)
        self.assertTrue(pair["unmodeled_difference_can_reverse"])
        self.assertNotIn("housing",pairs["colmar","belfort"]["shared_categories"])
        self.assertEqual(pairs["colmar","belfort"]["difference_eur"],0)
        self.assertEqual(summary["rows"]["colmar"]["shared_eur"],summary["rows"]["strasbourg"]["shared_eur"])
        # A complete pair is not partial just because a third city is incomplete.
        extras={base:{k:{"basis":"manual_hypothesis","amount":0}
                     for k in ("fees","utilities_internet","urban_transport","outings")}
                for base in ("colmar","strasbourg")}
        full=compare_stay_scenarios(p,housing_monthly={"colmar":1000,"strasbourg":1200},
            housing_utility_scopes={"colmar":"excluded","strasbourg":"excluded"},
            dinner_eur=60,use_urban=False,extra_entries=extras)
        full_summary=stay_scenario_summary(full,"balanced")
        self.assertFalse(full_summary["all_baskets_complete"])
        self.assertFalse(full_summary["pairs"][0]["unmodeled_difference_can_reverse"])
        self.assertTrue(full_summary["pairs"][1]["unmodeled_difference_can_reverse"])

    def test_manual_utility_scope_and_common_grocery_override(self):
        p=project_economics(["colmar","strasbourg"],["paris"],research=self.research)
        kw={"housing_monthly":{"colmar":1000,"strasbourg":900},"dinner_eur":60,"use_urban":False}
        unknown=stay_scenario_summary(compare_stay_scenarios(p,**kw),"balanced")
        self.assertNotIn("housing",unknown["shared_categories"])
        scopes={"colmar":"included","strasbourg":"excluded"}
        report=compare_stay_scenarios(p,**kw,housing_utility_scopes=scopes,groceries_eur=0)
        summary=stay_scenario_summary(report,"balanced")
        self.assertNotIn("housing",summary["shared_categories"])
        for item in report["scenarios"].values():
            for city in item["comparison"]["cities"].values():
                self.assertEqual(city["categories"]["groceries"]["amount_eur"],0)
                self.assertEqual(city["input_provenance"]["groceries"]["basis"],"manual_hypothesis")
        cities=report["scenarios"]["balanced"]["comparison"]["cities"]
        self.assertEqual(cities["colmar"]["categories"]["utilities_internet"]["amount_eur"],0)
        self.assertIsNone(cities["strasbourg"]["categories"]["utilities_internet"])
        supplemented=compare_stay_scenarios(p,**kw,housing_utility_scopes=scopes,
            extra_entries={"strasbourg":{"utilities_internet":{"basis":"manual_hypothesis","amount":300}}})
        summary=stay_scenario_summary(supplemented,"balanced")
        self.assertIn("housing",summary["shared_categories"])
        self.assertIn("utilities_internet",summary["shared_categories"])
        with self.assertRaises(ValueError):
            compare_stay_scenarios(p,**kw,housing_utility_scopes=scopes,
                extra_entries={"colmar":{"utilities_internet":{"basis":"manual_hypothesis","amount":1}}})
        with self.assertRaises(ValueError):
            compare_stay_scenarios(p,**kw,housing_utility_scopes={"colmar":"invalid"})
        with self.assertRaises(ValueError):
            compare_stay_scenarios(p,**kw,groceries_eur=-1)

    def test_preview_tradeoff_uses_pair_direction_not_group_or_adopted_hypotheses(self):
        from rec09_base_fit_ui import preview_tradeoffs
        decision={"pairs":[{"base_ids":["a","b"],"logistics":{"outcome":"win","difference_min":-10,
            "destination_ids":["x"]},"tradeoff":False}]}
        financial={"base_ids":["b","a"],"difference_eur":-120,
                   "shared_categories":["housing"],"unmodeled_difference_can_reverse":True}
        preview={"pairs":[financial]}
        before=deepcopy((decision,preview))
        tradeoffs=preview_tradeoffs(decision,preview)
        self.assertEqual([(x["faster"],x["cheaper"]) for x in tradeoffs],[("a","b")])
        self.assertEqual((decision,preview),before)
        self.assertFalse(preview_tradeoffs(decision,{"pairs":[{**financial,"difference_eur":120}]}))
        self.assertFalse(preview_tradeoffs(decision,{"pairs":[{**financial,"difference_eur":0}]}))
        self.assertFalse(preview_tradeoffs(decision,{"pairs":[]}))
