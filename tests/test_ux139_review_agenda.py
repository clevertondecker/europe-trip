"""Compact review is a read-only presentation over canonical planning."""
import unittest
from copy import deepcopy
from unittest.mock import patch, MagicMock

from attractions_model import load_attractions
from itinerary_flow_model import ITALY_STAGE, FRANCE_STAGE
from tools.visual_qa.global_qa.fixtures import build_review_fixture, build_review_groups
from ux_planning_journey_model import review_agenda, project_planning
from trip01_supplemental_discovery import build_trip_discovery


class ReviewAgendaTests(unittest.TestCase):
    def setUp(self):
        self.plan,self.wishes=build_review_fixture()
        self.catalog=load_attractions()
        self.groups=build_review_groups(self.plan)
        self.view=project_planning(self.plan,self.wishes,build_trip_discovery(),self.catalog,
                                   weekend_groups=self.groups)

    def test_coast_chronology_and_group_interval(self):
        original=deepcopy((self.plan,self.groups,self.view))
        italy=review_agenda(self.view["rows"],self.view["board"],ITALY_STAGE)
        coast=[e for e in italy if e["heading"]=="Durante a Costa Amalfitana"]
        self.assertEqual([e["row"]["name"] for e in coast],["Amalfi","Minori","Maiori"])
        self.assertEqual([e["day"] for e in coast],["17 set","18 set","Flexível"])
        self.assertEqual([e["action"] for e in coast],["Ajustar dia","Ajustar dia","Definir dia"])
        self.assertEqual(italy[-1]["day"],"A organizar")
        europe=review_agenda(self.view["rows"],self.view["board"],FRANCE_STAGE)
        group=[e for e in europe if e["timing"]["group_id"]]
        self.assertEqual(len(group),2)
        self.assertEqual(group[0]["heading"],group[1]["heading"])
        self.assertIn(" a ",group[0]["heading"])
        self.assertTrue(all(e["day"]=="Flexível" and e["action"]=="Definir dia" for e in group))
        self.assertEqual((self.plan,self.groups,self.view),original)

    def app(self,global_continuity=False):
        from streamlit.testing.v1 import AppTest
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
render_review(plan,catalog,view,global_continuity=st.session_state.get("qa_global",False))
""",default_timeout=120)
        app.session_state["advisor_plan"]=deepcopy(self.plan)
        app.session_state["ux48_weekend_groups"]=deepcopy(self.groups)
        app.session_state["qa_global"]=global_continuity
        return app

    def test_edit_cancel_search_pagination_and_organizer_focus(self):
        with patch("continuity_ui._private_store",return_value=None):
            app=self.app().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(app.button(key="flow_workspace_organize_italy_amalfi").label,"Ajustar dia")
            self.assertEqual(app.button(key="flow_workspace_organize_italy_maiori").label,"Definir dia")
            self.assertEqual(app.button(key="flow_workspace_organize_italy_naples").label,"Organizar")
            app.button(key="flow_workspace_edit_italy_amalfi").click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            app.multiselect(key="flow_edit_attr_italy_amalfi").set_value([]).run()
            app.button(key="flow_workspace_cancel_italy_amalfi").click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(app.session_state["advisor_plan"],self.plan)
            app.button(key="flow_workspace_more_"+FRANCE_STAGE).click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            app.text_input(key="flow_journey_workspace_search_"+FRANCE_STAGE).set_value("Paris").run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertIn("flow_workspace_organize_paris",{b.key for b in app.button})
            app.button(key="flow_workspace_organize_italy_amalfi").click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(app.session_state["flow_journey_visit_focus"],(ITALY_STAGE,"italy_amalfi"))
            self.assertEqual(app.session_state["flow_active_stage"],ITALY_STAGE)
            self.assertEqual(app.session_state["advisor_plan"],self.plan)
            self.assertEqual(app.session_state["ux48_weekend_groups"],self.groups)

    def test_global_continuity_does_not_duplicate_save(self):
        store=MagicMock()
        store.save.return_value=17
        with patch("continuity_ui._private_store",return_value=store):
            app=self.app(global_continuity=True).run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertNotIn("ux75_private_save_now",{b.key for b in app.button})
            self.assertFalse(any("Rascunho salvo" in e.value for e in app.success))
            local=self.app().run()
            self.assertFalse(local.exception,[e.message for e in local.exception])
            self.assertEqual(local.button(key="ux75_private_save_now").label,"Salvar rascunho")
            local.button(key="ux75_private_save_now").click().run()
            self.assertFalse(local.exception,[e.message for e in local.exception])
            self.assertEqual(local.session_state["ux36_cloud_status"],"Salvo em espaço privado")
            self.assertEqual(local.session_state["advisor_plan"],self.plan)
