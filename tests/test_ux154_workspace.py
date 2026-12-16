"""UX154 — compact workspace filtering is presentation-only."""
import unittest
from copy import deepcopy

from ux_planning_journey_ui import _workspace_matches, WORKSPACE_LIMIT


class WorkspaceFilterTests(unittest.TestCase):
    def test_filters_are_accent_insensitive_and_use_canonical_organized_state(self):
        entries=[
            {"row":{"name":"Estrasburgo"},"timing":{"organized":True},"day":"Flexível"},
            {"row":{"name":"São Paulo"},"timing":{"organized":False},"day":"A organizar"},
        ]
        before=deepcopy(entries)
        self.assertEqual([e for e in entries if _workspace_matches(e," sao ","Todos")],[entries[1]])
        self.assertEqual([e for e in entries if _workspace_matches(e,"","Organizados")],[entries[0]])
        self.assertEqual([e for e in entries if _workspace_matches(e,"","A organizar")],[entries[1]])
        self.assertEqual(entries,before)
        self.assertGreaterEqual(WORKSPACE_LIMIT,24)

    def test_full_workspace_keeps_all_rows_and_filters_do_not_change_plan(self):
        from streamlit.testing.v1 import AppTest
        from unittest.mock import patch
        from tools.visual_qa.review_agenda_fixture import build_review_fixture, build_review_groups
        from itinerary_flow_model import selected_rows
        from attractions_model import load_attractions
        plan,wishes=build_review_fixture()
        groups=build_review_groups(plan)
        app=AppTest.from_string("""
import streamlit as st
from attractions_model import load_attractions
from planning_session import active_plan
from ux_planning_journey_model import project_planning
from ux_planning_journey_ui import render_review
from trip01_supplemental_discovery import build_trip_discovery
from ux502_destination_interests_model import empty_interests
plan=active_plan()
catalog=load_attractions()
view=project_planning(plan,empty_interests(),build_trip_discovery(),catalog,
                      weekend_groups=st.session_state.get("ux48_weekend_groups"))
render_review(plan,catalog,view,workspace_header=True)
""",default_timeout=120)
        app.session_state["advisor_plan"]=deepcopy(plan)
        app.session_state["ux48_weekend_groups"]=deepcopy(groups)
        rows=selected_rows(plan,load_attractions())
        expected={"flow_workspace_organize_"+r["id"] for r in rows}
        with patch("continuity_ui._private_store",return_value=None):
            app.run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual({b.key for b in app.button if b.key and b.key.startswith("flow_workspace_organize_")},expected)
            self.assertFalse(any(b.key and b.key.startswith("flow_workspace_more_") for b in app.button))
            app.text_input(key="flow_journey_filter_query").set_value("Amalfi").run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual({b.key for b in app.button if b.key and b.key.startswith("flow_workspace_organize_")},{"flow_workspace_organize_italy_amalfi"})
            self.assertFalse(any("Nenhum destino encontrado com esse filtro." in c.value for c in app.caption))
            self.assertFalse(any("Nenhum destino corresponde aos filtros." in i.value for i in app.info))
            app.text_input(key="flow_journey_filter_query").set_value("ZZZ-sem-correspondencia").run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertTrue(any("Nenhum destino corresponde aos filtros." in i.value for i in app.info))
            self.assertFalse(any(b.key and b.key.startswith("flow_workspace_organize_") for b in app.button))
            app.text_input(key="flow_journey_filter_query").set_value("Amalfi").run()
            app.button(key="flow_workspace_edit_italy_amalfi").click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertTrue(app.text_input(key="flow_journey_filter_query").disabled)
            app.button(key="flow_workspace_cancel_italy_amalfi").click().run()
            app.session_state["flow_journey_workspace_limit_italy"]=48
            app.button(key="flow_journey_filter_reset").click().run()
            self.assertEqual(app.session_state["flow_journey_workspace_limit_italy"],48)
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual({b.key for b in app.button if b.key and b.key.startswith("flow_workspace_organize_")},expected)
            self.assertEqual(app.session_state["advisor_plan"],plan)
            self.assertEqual(app.session_state["ux48_weekend_groups"],groups)


    def test_eighteen_destinations_saved_with_mock_store(self):
        from streamlit.testing.v1 import AppTest
        from unittest.mock import patch, MagicMock
        from tools.visual_qa.ux154_workspace_fixture import build_workspace_fixture
        plan,wishes,groups=build_workspace_fixture()
        app=AppTest.from_string("""
import streamlit as st
from attractions_model import load_attractions
from planning_session import active_plan
from ux_planning_journey_ui import render_planning_journey
from continuity_ui import render_global_private_save
plan=active_plan()
catalog=load_attractions()
with st.sidebar:
    render_global_private_save(plan,catalog)
render_planning_journey(plan,catalog,global_continuity=True)
""",default_timeout=120)
        app.session_state["advisor_plan"]=deepcopy(plan)
        app.session_state["ux502_interests"]=deepcopy(wishes)
        app.session_state["ux48_weekend_groups"]=deepcopy(groups)
        app.session_state["ux_area"]="Meu roteiro"
        app.session_state["ux_section"]="Meu planejamento"
        store=MagicMock()
        store.save.return_value=17
        with patch("continuity_ui._private_store",return_value=store):
            app.run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(sum(bool(b.key and b.key.startswith("flow_workspace_organize_")) for b in app.button),18)
            self.assertFalse(any(b.key and b.key.startswith("flow_workspace_more_") for b in app.button))
            self.assertEqual(sum(b.key=="ux75_private_save_now" for b in app.button),1)
            app.button(key="ux75_private_save_now").click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(app.session_state["ux36_cloud_status"],"Salvo em espaço privado")
            self.assertFalse(any("Seu rascunho está salvo em espaço privado." in m.value for m in app.markdown))
            self.assertEqual(app.session_state["advisor_plan"],plan)
            self.assertEqual(app.session_state["ux48_weekend_groups"],groups)
