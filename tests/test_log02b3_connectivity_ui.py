"""LOG02B3 presentation scope and read-only budget invariants."""
import unittest
from copy import deepcopy
from log02b3_connectivity_ui import project_access,summary_rows,fare_rows,detail_rows,period_months,route_label
from trip_plan_model import BASES,new_plan

class AccessPresentationTests(unittest.TestCase):
    def test_all_bases_and_exact_selection(self):
        report=project_access(sorted(BASES))
        self.assertEqual({r["base_id"] for r in report["cities"]},BASES)
        self.assertFalse(report["confirmed_2027"])
        for c in report["cities"]:
            for o in c["options"]:
                self.assertIsNone(o["complete_cost_couple"])
                pairs={(r["origin"],r["destination"]) for r in o["italy_arrival"]+o["brazil_return"]}
                for p in o["fares"]:
                    self.assertIn((p["origin"],p["destination"]),pairs)
                    self.assertEqual(p["unit"],"person_oneway")
                    self.assertEqual(p["scope"],"airport_pair")
        selected=project_access(["haguenau","annecy"])
        self.assertEqual([r["base_id"] for r in selected["cities"]],["haguenau","annecy"])
        rows=summary_rows(selected,{"haguenau":"Haguenau","annecy":"Annecy"},9)
        self.assertIn("alerta sazonal",rows[0]["Aeroportos desde Nápoles"])
        self.assertEqual(rows[1]["Retorno direto anunciado"],"GVA")
        self.assertEqual(rows[1]["Retorno direto publicado"],"Não pesquisado")
        details=detail_rows(selected["cities"][1],9,11)
        self.assertTrue(any("Direto anunciado" in r["Retorno a GRU"] for r in details))

    def test_price_units_and_exchange_are_read_only(self):
        report=project_access(["mulhouse"])
        before=deepcopy(report)
        rows=fare_rows(report,{"mulhouse":"Mulhouse"},6.3)
        self.assertTrue(rows)
        self.assertTrue(all("Casal · ida" in r for r in rows))
        self.assertTrue(any(r["Trecho"]=="CDG → GRU" and r["Casal · câmbio hipotético (R$)"].startswith("R$") for r in rows))
        self.assertEqual(report,before)
        self.assertEqual(period_months(new_plan()),(9,11))

    def test_budget_panel_does_not_change_plan_or_reference(self):
        from streamlit.testing.v1 import AppTest
        from data_model import load_data,get_scenario
        plan=new_plan()
        scenario=get_scenario(load_data(),"70k")
        app=AppTest.from_string("""
import streamlit as st
from log02b3_connectivity_ui import render_budget_access
from data_model import load_data,get_scenario
from trip_plan_model import new_plan
if "test_plan" not in st.session_state:
    st.session_state["test_plan"]=new_plan()
    st.session_state["scenario"]=get_scenario(load_data(),"70k")
render_budget_access("mulhouse","Mulhouse",{"checkin":"2027-09-19"},6.3,st.session_state["scenario"])
""").run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertTrue(any("Passagens e deslocamentos entre etapas" in e.label for e in app.expander))
        self.assertTrue(any("Casal · ida" in t.value.columns for t in app.dataframe))
        self.assertEqual(app.session_state["test_plan"],plan)
        self.assertEqual(app.session_state["scenario"],scenario)
        self.assertFalse(app.number_input)
        self.assertFalse(app.checkbox)
