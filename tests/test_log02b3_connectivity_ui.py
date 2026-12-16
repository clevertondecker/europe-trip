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

    def test_return_summary_preserves_seasonal_route_kinds(self):
        def route(kind, months):
            return {"kind":kind,"observed_service_months":months}
        opts=[{"airport_code":"CDG","italy_arrival":[],"ground":[],"fares":[],
               "brazil_return":[route("published_direct",[9,10])]},
              {"airport_code":"GVA","italy_arrival":[],"ground":[],"fares":[],
               "brazil_return":[route("announced_direct",None)]},
              {"airport_code":"BSL_MLH_EAP","italy_arrival":[],"ground":[],"fares":[],
               "brazil_return":[route("connection",[9,11])]}]
        report={"cities":[{"base_id":"a","options":opts}]}
        original=deepcopy(report)
        names={"a":"A"}
        inside=summary_rows(report,names,9,9)[0]
        outside=summary_rows(report,names,9,11)[0]
        self.assertEqual(inside["Retorno direto publicado"],"CDG")
        self.assertEqual(outside["Retorno direto publicado"],"CDG (alerta sazonal)")
        self.assertEqual(outside["Retorno direto anunciado"],"GVA (sazonalidade desconhecida)")
        self.assertEqual(outside["Retorno com conexão"],"BSL / MLH / EAP")
        self.assertEqual(summary_rows(report,names,9)[0]["Retorno direto anunciado"],"GVA")
        self.assertEqual(report,original)

    def test_price_units_and_exchange_are_read_only(self):
        report=project_access(["mulhouse"])
        before=deepcopy(report)
        rows=fare_rows(report,{"mulhouse":"Mulhouse"},6.3)
        self.assertTrue(rows)
        self.assertTrue(all("Casal · ida" in r for r in rows))
        cdg=next(r for r in rows if r["Trecho"]=="CDG → GRU")
        self.assertEqual(cdg["Moeda original"],"EUR")
        # Independent expectation: EUR 446–507 per traveler, two travelers,
        # exchange rate BRL 6.30/EUR; check arithmetic AND formatting.
        self.assertEqual(cdg["Casal · câmbio hipotético (R$)"],
                         "R$ 5.619,60 – R$ 6.388,20")
        usd=next(r for r in rows if r["Moeda original"]=="USD")
        self.assertEqual(usd["Casal · câmbio hipotético (R$)"],"Sem câmbio desta moeda")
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
render_budget_access("mulhouse","Mulhouse",{"checkin":"2027-09-19"},6.3,
    next(row["amount"] for row in st.session_state["scenario"]["components"] if row["name"].startswith("Passagens e deslocamentos aéreos")))
""")
        app.session_state["test_plan"]=deepcopy(plan)
        app.session_state["scenario"]=deepcopy(scenario)
        app.run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertTrue(any("Passagens e deslocamentos entre etapas" in e.label for e in app.expander))
        self.assertTrue(any("Casal · ida" in t.value.columns for t in app.dataframe))
        self.assertEqual(app.session_state["test_plan"],plan)
        self.assertEqual(app.session_state["scenario"],scenario)
        self.assertFalse(app.number_input)
        self.assertFalse(app.checkbox)

    def test_details_only_after_explicit_city_selection(self):
        from streamlit.testing.v1 import AppTest
        app=AppTest.from_string("""
from log02b3_connectivity_ui import render_comparison_access
from trip_plan_model import new_plan
render_comparison_access(["mulhouse","strasbourg"],{"mulhouse":"Mulhouse","strasbourg":"Strasbourg"},new_plan())
""").run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(len(app.dataframe),1)
        self.assertIn("Acesso terrestre na chegada",app.dataframe[0].value.columns)
        self.assertIn("Retorno · 2 × tarifa individual",app.dataframe[0].value.columns)
        selector=next(w for w in app.selectbox if w.key.startswith("log02b3_detail_"))
        self.assertIsNone(selector.value)
        selector.set_value("mulhouse").run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(sum("Aeroporto → base" in t.value.columns for t in app.dataframe),1)
        self.assertTrue(any("Data da amostra" in t.value.columns for t in app.dataframe))
        self.assertFalse(any(m.value=="**Strasbourg**" for m in app.markdown))
        next(w for w in app.selectbox if w.key.startswith("log02b3_detail_")).set_value("strasbourg").run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertFalse(any(m.value=="**Mulhouse**" for m in app.markdown))
        self.assertEqual(sum("Aeroporto → base" in t.value.columns for t in app.dataframe),1)

    def test_real_budget_references_and_composition_import_fallback(self):
        import sys
        from pathlib import Path
        from unittest.mock import patch
        from streamlit.testing.v1 import AppTest
        app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py"),default_timeout=120).run()
        plan=deepcopy(app.session_state["advisor_plan"])
        app.button(key="ux64_sidebar_nav_2").click().run()
        app.segmented_control(key="ux64_public_task").set_value("Simulações").run()
        def clean():
            self.assertFalse(app.exception,[e.message for e in app.exception])
        def total():
            return next(m.value for m in app.markdown if m.value.startswith("**Total pela referência histórica:** "))
        clean()
        self.assertFalse(app.checkbox(key="ux127_custom_simulation").value)
        self.assertTrue(app.slider(key="unified_stay").disabled)
        # Compare fallback and return against the initial read-only mode.
        clean()
        baseline=total()
        self.assertTrue(any("Escopo e limitações" in t.value.columns for t in app.dataframe))
        with patch.dict(sys.modules,{"budget_composition_model":None,"budget_composition_ui":None}):
            app.run()
            clean()
            self.assertEqual(total(),baseline)
            self.assertTrue(any("Composição detalhada temporariamente indisponível" in w.value for w in app.warning))
            self.assertFalse(any("Composição reconciliada" in w.value for w in app.info))
        app.run()
        clean()
        self.assertEqual(total(),baseline)
        self.assertTrue(any("Escopo e limitações" in t.value.columns for t in app.dataframe))
        app.checkbox(key="ux127_custom_simulation").check().run()
        app.selectbox(key="ux94_simulation_city").set_value("mulhouse").run()
        app.checkbox(key="fin01_fx_override").check().run()
        app.number_input(key="unified_fx").set_value(7.2).run()
        clean()
        def fares():
            return next(t.value for t in app.dataframe if "Casal · câmbio hipotético (R$)" in t.value.columns)
        rows=fares()
        self.assertTrue(all("Mulhouse" in name for name in rows["Cidade-base"]))
        self.assertIn("Fonte",rows.columns)
        self.assertIn("Limitações",rows.columns)
        current=total()
        # The same scenario with this read-only panel disabled has the same result.
        with patch("log02b3_connectivity_ui.render_budget_access",side_effect=ImportError("simulated")):
            app.run()
            clean()
            self.assertEqual(total(),current)
        app.run()
        clean()
        self.assertEqual(total(),current)
        self.assertEqual(app.session_state["advisor_plan"],plan)
        app.checkbox(key="ux127_custom_simulation").uncheck().run()
        clean()
        self.assertEqual(total(),baseline)

    def test_benchmark_excludes_only_the_new_default_section(self):
        from streamlit.testing.v1 import AppTest
        from tools.benchmark_ux135_comparison import render_fingerprint
        old_script='import streamlit as st\nst.markdown("Matriz antiga")\nst.dataframe([{"Antigo": 1}])\n'
        new_section='from log02b3_connectivity_ui import render_comparison_access\nrender_comparison_access(["mulhouse","strasbourg"],{"mulhouse":"Mulhouse","strasbourg":"Strasbourg"})\n'
        old=AppTest.from_string(old_script).run()
        added=AppTest.from_string(old_script+new_section).run()
        modified=AppTest.from_string(old_script.replace('{"Antigo": 1}','{"Antigo": 2}')+new_section).run()
        for app in (old,added,modified):
            self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(render_fingerprint(old,legacy=True),render_fingerprint(added,legacy=True))
        self.assertNotEqual(render_fingerprint(old),render_fingerprint(added))
        self.assertNotEqual(render_fingerprint(old,legacy=True),render_fingerprint(modified,legacy=True))
