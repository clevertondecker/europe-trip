"""UX135B: compare presentation without inventing a new recommendation."""
import unittest
from copy import deepcopy
from rec09_base_fit_ui import equivalent_cost_rows,_pending_area

class UX135PresentationTests(unittest.TestCase):
    def test_group_requires_same_scope_and_known_subtotals(self):
        names={"a":"A","b":"B","c":"C"}
        p={"shared_categories":["housing"],"rows":{"a":{"shared_eur":0},"b":{"shared_eur":100}}}
        before=deepcopy(p)
        self.assertEqual(equivalent_cost_rows(["a","b"],names,p),
            [{"Cidade":"A","Subtotal equivalente (€)":0},{"Cidade":"B","Subtotal equivalente (€)":100}])
        self.assertEqual(p,before)
        self.assertFalse(equivalent_cost_rows(["a","b","c"],names,p))
        self.assertFalse(equivalent_cost_rows(["a","b"],names,{**p,"shared_categories":[]}))
        for bad in (None,float("nan"),-1,True):
            invalid={**p,"rows":{**p["rows"],"b":{"shared_eur":bad,"full_hypothetical_eur":900}}}
            self.assertFalse(equivalent_cost_rows(["a","b"],names,invalid))
        self.assertFalse(equivalent_cost_rows(["a","b"],names,None))

    def test_pending_area_maps_existing_research_kind(self):
        self.assertEqual(_pending_area("housing_quote"),"Custos · moradia")
        self.assertEqual(_pending_area("housing_internet"),"Rotina")
        self.assertEqual(_pending_area("fare_2027"),"Logística · tarifas")

    def test_pair_selector_is_view_only_for_two_to_five(self):
        from streamlit.testing.v1 import AppTest
        for n in (2,3,4,5):
            with self.subTest(n=n):
                app=AppTest.from_string("""
import streamlit as st
from itertools import combinations
from ux_widget_state import select_comparison_pair
from rec03b_handoffs import CHOICE
from trip_plan_model import new_plan
s=st.session_state
if CHOICE not in s:
    s[CHOICE]=list("abcde")[:COUNT]
    s["advisor_plan"]=new_plan()
    s["data47e_inputs"]={"sentinel":"same"}
pairs=[{"base_ids":list(p)} for p in combinations(s[CHOICE],2)]
selected=select_comparison_pair(pairs,{b:b.upper() for b in s[CHOICE]},"ux135_summary_pair")
st.write("Par: "+"/".join(selected["base_ids"]))
""".replace("COUNT",str(n)),default_timeout=60).run()
                self.assertFalse(app.exception,[x.message for x in app.exception])
                original={k:deepcopy(app.session_state[k]) for k in ("rec03a_handoff_base_selection","advisor_plan","data47e_inputs")}
                if n==2:
                    self.assertFalse(app.selectbox)
                else:
                    widget=app.selectbox(key="ux135_summary_pair")
                    self.assertEqual(len(widget.options),n*(n-1)//2)
                    widget.select_index(len(widget.options)-1).run()
                    self.assertFalse(app.exception,[x.message for x in app.exception])
                    self.assertTrue(any("Par: "+chr(95+n)+"/"+chr(96+n) in m.value for m in app.markdown))
                for k,v in original.items():
                    self.assertEqual(app.session_state[k],v)

    def test_pair_tie_and_small_logistic_delta_do_not_claim_superiority(self):
        from unittest.mock import patch
        from rec09_base_fit_ui import _render_pair_difference
        pair={"base_ids":["a","b"],"logistics":{"difference_min":2,"destination_ids":["x"],"outcome":"win"},
              "tradeoff":True,"tradeoff_basis":"hypothetical"}
        finance={"base_ids":["a","b"],"difference_eur":0,"shared_categories":["housing"],
                 "omitted_categories":["outings"],"unmodeled_difference_can_reverse":True}
        with patch("rec09_base_fit_ui.st") as ui:
            _render_pair_difference(pair,{"pairs":[finance]},{"a":"A","b":"B"},{})
            captions=" ".join(str(c.args[0]) for c in ui.caption.call_args_list)
            self.assertIn("diferença pequena",captions)
            self.assertIn("Mesmo subtotal",captions)
            self.assertIn("Despesas omitidas podem inverter",captions)
            ui.markdown.assert_not_called()


    def test_actual_summary_pair_changes_only_presentation(self):
        from streamlit.testing.v1 import AppTest
        from test_ux135_comparison_sections import APP
        script=APP.replace('render_inline_comparison(interests,scope,["colmar","strasbourg"],',
                           'render_inline_comparison(interests,scope,["colmar","strasbourg","mulhouse","lille","metz"],')
        app=AppTest.from_string(script,default_timeout=120).run()
        self.assertFalse(app.exception,[x.message for x in app.exception])
        self.assertTrue(any("Diferenças relevantes" in m.value for m in app.markdown))
        self.assertEqual(len(app.selectbox(key="ux135_summary_pair").options),10)
        before={k:deepcopy(app.session_state[k]) for k in ("advisor_plan","ux502_interests","rec03a_scope","data47e_inputs")}
        table=next(x.value for x in app.dataframe if "Critério" in x.value.columns).copy()
        self.assertEqual(len(table.columns),6)
        app.selectbox(key="ux135_summary_pair").select_index(9).run()
        self.assertFalse(app.exception,[x.message for x in app.exception])
        self.assertTrue(any("Lille × Metz" in m.value for m in app.markdown))
        current=next(x.value for x in app.dataframe if "Critério" in x.value.columns)
        self.assertTrue(table.equals(current))
        for key,value in before.items():
            self.assertEqual(app.session_state[key],value)
        app.segmented_control(key="ux135_area").set_value("Custos").run()
        self.assertFalse(app.exception,[x.message for x in app.exception])
        self.assertTrue(any("Resultado comparável" in m.value for m in app.markdown))
        self.assertTrue(any("Subtotal equivalente (€)" in x.value.columns for x in app.dataframe))
        self.assertTrue(any(w.key=="ux135_cost_pair" for w in app.selectbox))
        app.segmented_control(key="ux135_area").set_value("Resumo").run()
        self.assertFalse(app.exception,[x.message for x in app.exception])
        self.assertTrue(any("Lille × Metz" in m.value for m in app.markdown))
        self.assertEqual(app.session_state["advisor_plan"],before["advisor_plan"])


    def test_chart_rendering_uses_only_equivalent_rows_and_handles_ties(self):
        from unittest.mock import patch
        from rec09_base_fit_ui import render_equivalent_cost_comparison
        names={"a":"A","b":"B"}
        preview={"shared_categories":["housing"],"rows":{"a":{"shared_eur":0},"b":{"shared_eur":150}}}
        with patch("rec09_base_fit_ui.st") as ui:
            render_equivalent_cost_comparison(["a","b"],names,preview)
            ui.bar_chart.assert_called_once_with(
                [{"Cidade":"A","Subtotal equivalente (€)":0},{"Cidade":"B","Subtotal equivalente (€)":150}],
                x="Cidade",y="Subtotal equivalente (€)",horizontal=True)
            captions=" ".join(c.args[0] for c in ui.caption.call_args_list)
            self.assertIn("Fora do subtotal",captions)
            self.assertIn("Podem inverter",captions)
            for changed in (
                    {**preview,"rows":{"a":{"shared_eur":150},"b":{"shared_eur":150}}},
                    {**preview,"shared_categories":[]},
                    {**preview,"rows":{"a":{"shared_eur":None},"b":{"shared_eur":150}}},
                    {**preview,"rows":{"a":{"shared_eur":150}}}):
                ui.reset_mock()
                render_equivalent_cost_comparison(["a","b"],names,changed)
                ui.bar_chart.assert_not_called()
                captions=" ".join(c.args[0] for c in ui.caption.call_args_list)
                self.assertTrue("Mesmo subtotal" in captions or "Sem subtotal equivalente" in captions)

    def test_real_chart_updates_on_scenario_change(self):
        import streamlit as st
        from unittest.mock import patch
        from streamlit.testing.v1 import AppTest
        from test_ux135_comparison_sections import APP
        with patch("rec09_base_fit_ui.st.bar_chart",wraps=st.bar_chart) as chart:
            app=AppTest.from_string(APP,default_timeout=120).run()
            self.assertFalse(app.exception,[x.message for x in app.exception])
            app.segmented_control(key="ux135_area").set_value("Custos").run()
            self.assertFalse(app.exception,[x.message for x in app.exception])
            for base,amount in (("colmar","1000"),("strasbourg","1400")):
                next(w for w in app.selectbox if w.key and w.key.endswith("_"+base)).set_value("__manual__").run()
                self.assertFalse(app.exception,[x.message for x in app.exception])
                next(w for w in app.text_input if w.key.endswith("_"+base+"_manual")).set_value(amount).run()
                self.assertFalse(app.exception,[x.message for x in app.exception])
                next(w for w in app.selectbox if w.key.endswith("_"+base+"_utility_scope")).set_value("excluded").run()
                self.assertFalse(app.exception,[x.message for x in app.exception])
            def compare_chart():
                expected=next(x.value for x in app.dataframe if "Subtotal equivalente (€)" in x.value.columns)
                chart.reset_mock()
                app.segmented_control(key="ux135_area").set_value("Resumo").run()
                self.assertFalse(app.exception,[x.message for x in app.exception])
                chart.assert_called_once()
                actual=chart.call_args.args[0]
                self.assertEqual({r["Cidade"]:r["Subtotal equivalente (€)"] for r in actual},
                    expected.set_index("Cidade")["Subtotal equivalente (€)"].to_dict())
                return actual
            first=compare_chart()
            app.segmented_control(key="ux135_area").set_value("Custos").run()
            self.assertFalse(app.exception,[x.message for x in app.exception])
            next(w for w in app.radio if w.key.endswith("_style")).set_value("comfortable").run()
            self.assertFalse(app.exception,[x.message for x in app.exception])
            second=compare_chart()
            self.assertNotEqual(first,second)

    def test_overview_includes_nonfirst_tradeoff_without_ranking(self):
        from unittest.mock import patch
        from rec09_base_fit_ui import _render_tradeoff_overview
        pairs=[{"base_ids":["a","b"],"tradeoff":False,"logistics":None},
               {"base_ids":["a","c"],"tradeoff":False,"logistics":None},
               {"base_ids":["b","c"],"tradeoff":False,
                "logistics":{"outcome":"win","difference_min":25}}]
        preview={"pairs":[{"base_ids":["b","c"],"difference_eur":100}]}
        with patch("rec09_base_fit_ui.st") as ui:
            _render_tradeoff_overview({"pairs":pairs},preview,{"a":"A","b":"B","c":"C"})
            captions=" ".join(c.args[0] for c in ui.caption.call_args_list)
            self.assertIn("1 de 3",captions)
            self.assertIn("B × C",captions)
            self.assertNotIn("A × B",captions)
            self.assertIn("Não é ranking",captions)
