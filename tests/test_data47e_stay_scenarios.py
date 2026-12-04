"""DATA47E previews share the established REC08 arithmetic."""
import unittest
from copy import deepcopy
from base_research_expanded_model import load_research
from rec08_economic_comparison_model import (
    project_economics, scenario_housing_options, compare_stay_scenarios,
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
        empty=compare_stay_scenarios(projection,dinner_eur=60)
        for scenario in empty["scenarios"].values():
            for city in scenario["comparison"]["cities"].values():
                self.assertIsNone(city["categories"]["housing"])
                self.assertIsNone(city["hypothetical_full_basket_eur"])
            self.assertFalse(scenario["comparison"]["lowest_hypothetical_bases"])
        picks={base:next(iter(values))["finance_id"] for base,values in options.items()}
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
                                       use_urban=False)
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
        summary=app.session_state["test_summary"]
        self.assertIn("housing",summary["shared_categories"])
        self.assertAlmostEqual(summary["pairs"][0]["difference_eur"],-334.33,places=2)
        self.assertEqual(app.session_state["test_plan"],original)
        self.assertNotIn("rec08_hypotheses",app.session_state)
