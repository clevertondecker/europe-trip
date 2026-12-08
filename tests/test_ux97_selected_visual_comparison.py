"""UX97: visual comparison is a read-only view of UX87 and CHOICE."""
from __future__ import annotations
import unittest
from copy import deepcopy
from streamlit.testing.v1 import AppTest
from ux97_comparison_visual_ui import selected_matrix_html,summary_panel_html,_cell_html
from ux502_destination_interests_model import empty_interests,set_interest
from trip01_supplemental_discovery import build_exploration_discovery
from trip_plan_model import new_plan
from rec03b_handoffs import CHOICE

APP="""
import streamlit as st
from rec03a_suggestions_ui import render_recommendation_activity
from trip01_supplemental_discovery import build_exploration_discovery
from trip_plan_model import new_plan
if "advisor_plan" not in st.session_state:
    st.session_state["advisor_plan"]=new_plan()
render_recommendation_activity(plan=st.session_state["advisor_plan"],
                               discovery=build_exploration_discovery())
"""


def fixture(n=2):
    bases=[f"base_{i}" for i in range(n)]
    return {
        "base_ids":bases,
        "names":{base:base.replace("_"," ").title() for base in bases},
        "destinations":[{"id":"paris","name":"Paris","priority":"must_visit"},
                        {"id":"basel","name":"Basileia","priority":"interested"}],
        "cells":{(base,d):{"category":"historical","display_min":75,
                           "label":"1h15 · histórico",
                           "source_url":"https://example.com/rail"}
                 for base in bases for d in ("paris","basel")},
        "common_timed_destination_ids":["paris","basel"],
        "counts":{base:{"historical":2,"reference_only":0,"local":0,
                        "no_time":0} for base in bases}
    }


class VisualProjectionTests(unittest.TestCase):
    def test_same_scope_two_three_five_bases_with_no_new_times(self):
        for n in (2,3,5):
            with self.subTest(n=n):
                data=fixture(n)
                before=deepcopy(data)
                html=selected_matrix_html(data)
                self.assertIn('class="ux97-table"',html)
                self.assertIn('style="min-width:'+str(max(520,160+170*n))+'px"',html)
                self.assertIn('role="region"',html)
                self.assertEqual(html.count("<tr>"),3)
                self.assertEqual(html.count("<td>"),n*2)
                self.assertEqual(html.count('<strong class="ux97-cell-time">1h15</strong>'),n*2)
                self.assertIn("★",html)
                self.assertIn("2 / 2",summary_panel_html(data))
                self.assertEqual(data,before)

    def test_common_time_summary_requires_all_selected_bases(self):
        data=fixture(3)
        data["common_timed_destination_ids"]=["paris"]
        html=summary_panel_html(data)
        self.assertIn("1 / 2",html)
        self.assertIn("em todas as bases selecionadas",html)
        self.assertNotIn("nas duas ou mais bases",html)

    def test_badges_are_semantic_and_unknown_has_no_implicit_zero(self):
        expected=(("historical","Histórico"),("reference_only","Indicativo"),
                  ("local","Acesso local pendente"),("no_time","Sem tempo"))
        for category,label in expected:
            cell={"category":category,"display_min":70 if category in
                  ("historical","reference_only") else None}
            html=_cell_html(cell)
            self.assertIn(label,html)
            if category in ("local","no_time"):
                self.assertNotIn("0 min",html)
                self.assertNotIn("1h10",html)
        with self.assertRaises(ValueError):
            _cell_html({"category":"no_time","display_min":15})
        with self.assertRaises(ValueError):
            _cell_html({"category":"historical","display_min":None})

    def test_segment_sums_and_noncomparable_references_are_not_rail_times(self):
        cell = {"category": "no_time", "display_min": None,
                "village_connection": {"segment_sum_min": 320}}
        html = _cell_html(cell)
        self.assertIn("Conexão pendente", html)
        self.assertNotIn("5h20", html)
        self.assertNotIn("ux97-cell-time", html)
        cell["village_connection"]["full_journey_review"] = {
            "accepted_for_display": True, "duration_min": 331,
        }
        html = _cell_html(cell)
        self.assertIn("5h31", html)
        self.assertIn("Referência integral secundária", html)
        self.assertIn("Não comparável", html)
        self.assertNotIn("ux97-cell-time", html)
        cell["village_connection"]["full_journey_review"]["accepted_for_display"] = False
        html = _cell_html(cell)
        self.assertIn("Conexão pendente", html)
        self.assertNotIn("5h31", html)

    def test_escaping_and_source_caveat_accessibility(self):
        data=fixture(2)
        data["names"][data["base_ids"][0]]='<script>alert(1)</script>'
        data["destinations"][0]["name"]="<b>Paris</b>"
        data["cells"][(data["base_ids"][0],"paris")]["label"]='<img src=x onerror=alert(1)>'
        data["cells"][(data["base_ids"][0],"paris")]["station_caveat"]="verificar"
        result=selected_matrix_html(data)
        self.assertNotIn("<script>",result)
        self.assertNotIn("<b>Paris</b>",result)
        self.assertNotIn("<img ",result)
        self.assertIn("&lt;script&gt;",result)
        self.assertIn("ⓘ",result)
        self.assertIn("role=\"region\"",result)

    def test_station_caveat_is_readable_without_hover_and_escaped(self):
        data=fixture(2)
        cell=data["cells"][(data["base_ids"][0],"paris")]
        cell["station_caveat"]="Troca de estação <script>alert(1)</script>"
        cell["evidence_notes"]="Confirmar o acesso em 2027"
        cell["legacy_divergent_sources"]=True
        html=selected_matrix_html(data)
        self.assertIn("ux97-sr-only",html)
        self.assertIn('aria-hidden="true"',html)
        self.assertIn("Estações: Troca de estação &lt;script&gt;",html)
        self.assertIn("Confirmar o acesso em 2027",html)
        self.assertIn("referências divergentes",html)
        self.assertNotIn("<script>",html)
        # The cell remains read-only and sources stay in the native panel.
        self.assertNotIn("<button",html)
        self.assertNotIn("onclick=",html)

    def test_reject_invalid_scope_or_duplicate_cells(self):
        data=fixture(2)
        data["cells"].pop((data["base_ids"][0],"paris"))
        with self.assertRaises(ValueError):
            selected_matrix_html(data)
        data=fixture(1)
        with self.assertRaises(ValueError):
            selected_matrix_html(data)


class SelectedVisualAppTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.discovery=build_exploration_discovery()

    def test_visual_matrix_always_shows_selected_and_technical_sources_stay_optional(self):
        app=AppTest.from_string(APP,default_timeout=120)
        wishes=empty_interests()
        for city in ("colmar","paris","strasbourg"):
            wishes=set_interest(wishes,city,"interested",self.discovery)
        plan=new_plan()
        app.session_state["ux502_interests"]=deepcopy(wishes)
        app.session_state["advisor_plan"]=deepcopy(plan)
        app.session_state["rec03a_identity"]="unconfigured"
        app.run()
        app.button(key="rec03a_confirm_subset").click().run()
        picks=[x.key for x in app.checkbox if x.key and x.key.startswith("rec03a_pick_")]
        self.assertGreaterEqual(len(picks),2)
        for key in picks[:2]:
            app.checkbox(key=key).check().run()
            self.assertFalse(app.exception,[x.message for x in app.exception])
        self.assertEqual(len(app.session_state[CHOICE]),2)
        self.assertFalse(any("ux97-table" in m.value for m in app.markdown))
        app.segmented_control(key="ux112_active_view").set_value("Minha comparação").run()
        self.assertEqual(app.segmented_control(key="ux135_area").value,"Resumo")
        self.assertFalse(any("ux97-table" in m.value for m in app.markdown))
        app.segmented_control(key="ux135_area").set_value("Logística").run()
        self.assertTrue(any("ux97-table" in m.value for m in app.markdown))
        self.assertTrue(any("ux97-metrics" in m.value for m in app.markdown))
        rendered=[m.value for m in app.markdown]
        # UX112 keeps the comparison within its dedicated native view.
        self.assertLess(next(i for i,x in enumerate(rendered) if "Comparar minhas cidades" in x),
                        next(i for i,x in enumerate(rendered) if "ux97-table" in x))
        self.assertFalse(any("ux96-city-header" in x for x in rendered))
        self.assertTrue(any(x.key=="rec03a_handoff_planning" for x in app.button))
        self.assertFalse(any(x.key=="rec03a_planning_open" for x in app.checkbox))
        # Sources can be explored without first opening the technical matrix.
        self.assertTrue(any(x.key=="rec03a_inline_sources" for x in app.checkbox))
        app.checkbox(key="rec03a_inline_sources").check().run()
        self.assertFalse(app.exception,[x.message for x in app.exception])
        self.assertTrue(app.checkbox(key="rec03a_inline_sources").value)
        # One main practical table; the documentary matrix stays collapsed.
        # Native sources and selection remain available.
        self.assertFalse(any(x.key=="rec03a_inline_matrix" for x in app.checkbox))
        self.assertEqual(sum('class="ux97-table data51c3-table"' in m.value for m in app.markdown),1)
        self.assertEqual(sum('class="ux97-table"' in m.value for m in app.markdown),1)
        documentary=next(e for e in app.expander if e.label=="Fontes e qualidade das informações")
        self.assertTrue(any('class="ux97-table"' in m.value for m in documentary.get("markdown")))
        self.assertFalse(documentary.proto.expanded)
        self.assertTrue(any("Fontes de ida e retorno · DATA51C3" in m.value for m in documentary.get("markdown")))
        self.assertTrue(any("ux97-metrics" in m.value for m in documentary.get("markdown")))
        self.assertTrue(any(w.key=="rec03a_inline_sources" for w in documentary.get("checkbox")))
        for label in ("Chegada e retorno da Europa · aeroportos e conexões","Estimativas de transporte · tarifas e fontes"):
            self.assertFalse(next(e for e in app.expander if e.label==label).proto.expanded)
        self.assertFalse(any(e.label=="Fontes de ida e retorno, contrastes e incerteza" for e in app.expander))
        self.assertEqual(app.session_state["advisor_plan"],plan)
        self.assertEqual(app.session_state["ux502_interests"],wishes)

        # Filters change only the displayed rows/directions.
        original_scope=deepcopy(app.session_state["rec03a_scope"])
        selected_before=deepcopy(app.session_state[CHOICE])
        returns=next(w for w in app.checkbox if w.key and w.key.startswith("ux136_return_"))
        returns.uncheck().run()
        self.assertFalse(app.exception,[x.message for x in app.exception])
        matrix=next(m.value for m in app.markdown if "data51c3-table" in m.value)
        self.assertNotIn("Retorno",matrix)
        self.assertEqual(app.session_state["rec03a_scope"],original_scope)
        self.assertEqual(app.session_state[CHOICE],selected_before)
        self.assertEqual(app.session_state["advisor_plan"],plan)
        next(w for w in app.checkbox if w.key and w.key.startswith("ux136_must_")).check().run()
        self.assertFalse(app.exception,[x.message for x in app.exception])
        matrix=next(m.value for m in app.markdown if "data51c3-table" in m.value)
        self.assertIn("Nenhum destino imperdível neste escopo",matrix)
        next(w for w in app.checkbox if w.key and w.key.startswith("ux136_must_")).uncheck().run()
        next(w for w in app.checkbox if w.key and w.key.startswith("ux136_return_")).check().run()
        self.assertFalse(app.exception,[x.message for x in app.exception])
        # A renderer that fails after writing a partial panel must not break
        # the existing comparison, selection, sources or official plan.
        from unittest.mock import patch
        import streamlit as st
        selected=deepcopy(app.session_state[CHOICE])
        def broken_render(*args, **kwargs):
            st.markdown("DATA51C3_TEST_PARTIAL_RENDER")
            raise ValueError("simulated practical renderer failure")
        with patch("practical_trip_comparison_ui.render_practical_logistics",side_effect=broken_render):
            app.run()
        self.assertFalse(app.exception,[x.message for x in app.exception])
        self.assertTrue(any("Comparação de esforço indisponível" in x.value for x in app.info))
        self.assertEqual(sum('class="ux97-table"' in m.value for m in app.markdown),1)
        self.assertFalse(any("DATA51C3_TEST_PARTIAL_RENDER" in m.value for m in app.markdown))
        self.assertFalse(any("data51c3-table" in m.value for m in app.markdown))
        self.assertEqual(app.session_state[CHOICE],selected)
        self.assertEqual(app.session_state["advisor_plan"],plan)
        self.assertEqual(app.session_state["ux502_interests"],wishes)


if __name__=="__main__":
    unittest.main()
