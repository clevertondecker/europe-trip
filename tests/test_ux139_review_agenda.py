"""Compact review is a read-only presentation over canonical planning."""
import unittest
from copy import deepcopy
from datetime import date
from pathlib import Path
from unittest.mock import patch, MagicMock

from attractions_model import load_attractions
from itinerary_flow_model import ITALY_STAGE, FRANCE_STAGE
from tools.visual_qa.review_agenda_fixture import build_review_fixture, build_review_groups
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
global_continuity=st.session_state.get("qa_global",False)
if global_continuity:
    from continuity_ui import render_global_private_save
    with st.sidebar:
        render_global_private_save(plan,catalog)
render_review(plan,catalog,view,global_continuity=global_continuity)
""",default_timeout=120)
        app.session_state["advisor_plan"]=deepcopy(self.plan)
        app.session_state["ux48_weekend_groups"]=deepcopy(self.groups)
        app.session_state["qa_global"]=global_continuity
        return app

    def test_edit_cancel_search_pagination_and_organizer_focus(self):
        with patch("continuity_ui._private_store",return_value=None):
            app=self.app().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(app.button(key="flow_workspace_italy").label,"Revisar proposta italiana")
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
            app.text_input(key="flow_journey_workspace_search_"+FRANCE_STAGE).set_value("Strasbourg").run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertIn("flow_workspace_organize_strasbourg",{b.key for b in app.button})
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
            self.assertEqual(sum(b.key=="ux75_private_save_now" for b in app.button),1)
            self.assertEqual(app.button(key="ux75_private_save_now").label,"Salvar minha viagem")
            self.assertFalse(any("Rascunho salvo" in e.value for e in app.success))
            app.button(key="ux75_private_save_now").click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertTrue(any("Rascunho salvo" in e.value for e in app.success))
            from itinerary_flow_model import schedule_italy_day
            app.session_state["advisor_plan"]=schedule_italy_day(self.plan,self.catalog,"italy_amalfi","2027-09-19")
            app.run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertFalse(any("Rascunho salvo" in e.value for e in app.success))
            self.assertEqual(sum(b.key=="ux75_private_save_now" for b in app.button),1)
            from private_continuity_store import StorageConflict
            store.save.side_effect=StorageConflict("QA conflict")
            app.button(key="ux75_private_save_now").click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertTrue(any("Conflito" in e.value for e in app.error))
            self.assertFalse(any("Rascunho salvo" in e.value for e in app.success))
            store.save.side_effect=None
            local=self.app().run()
            self.assertFalse(local.exception,[e.message for e in local.exception])
            self.assertEqual(local.button(key="ux75_private_save_now").label,"Salvar rascunho")
            local.button(key="ux75_private_save_now").click().run()
            self.assertFalse(local.exception,[e.message for e in local.exception])
            self.assertEqual(local.session_state["ux36_cloud_status"],"Salvo em espaço privado")
            self.assertEqual(local.session_state["advisor_plan"],self.plan)


    def test_europe_groups_atomic_and_avulsos_in_chronology(self):
        board=deepcopy(self.view["board"])
        group=sorted([t for t in board if t["group_id"]],key=lambda t:t["group_sequence"])
        # The second member has an exact day, but group order is still explicit.
        group[1]["individual_dates"]=[group[1]["group_dates"][-1]]
        single=next(t for t in board if t["stage"]==FRANCE_STAGE and not t["group_id"])
        single["individual_dates"]=["2027-09-24"]
        # A dated individual must precede an undated group.
        for member in group:
            member["group_dates"]=[]
            member["group_period"]="Fim de semana a definir"
            member["individual_dates"]=[]
        entries=review_agenda(self.view["rows"],board,FRANCE_STAGE)
        self.assertEqual(entries[0]["row"]["id"],single["id"])
        self.assertEqual([e["row"]["id"] for e in entries if e["timing"]["group_id"]],
                         [t["id"] for t in group])
        # With an interval and an individual date in the second member, the
        # first member remains first; neither inherits the other's date.
        for member in group:
            member["group_dates"]=["2027-10-02","2027-10-03"]
        group[1]["individual_dates"]=["2027-10-03"]
        entries=review_agenda(self.view["rows"],board,FRANCE_STAGE)
        members=[e for e in entries if e["timing"]["group_id"]]
        self.assertEqual([e["row"]["id"] for e in members],[t["id"] for t in group])
        self.assertEqual([e["day"] for e in members],["Flexível","03 out"])
        self.assertIn("02 out a 03 out",members[0]["heading"])

    def test_actual_app_changes_only_selected_italian_day_and_returns(self):
        from streamlit.testing.v1 import AppTest
        from tests.nav_helpers import open_public
        from itinerary_flow_model import schedule_italy_day
        path=Path(__file__).resolve().parents[1]/"app.py"
        with patch("continuity_ui._private_store",return_value=None):
            app=AppTest.from_file(str(path),default_timeout=120).run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            app.session_state["advisor_plan"]=deepcopy(self.plan)
            app.session_state["ux48_weekend_groups"]=deepcopy(self.groups)
            app.session_state["ux502_interests"]=deepcopy(self.wishes)
            open_public(app,"Planejar","Meus destinos")
            app.button(key="flow_workspace_organize_italy_amalfi").click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(app.segmented_control(key="flow_organize_mode").value,"Definir data")
            self.assertEqual(app.date_input(key="flow_organize_date_Itália").value,date(2027,9,17))
            app.date_input(key="flow_organize_date_Itália").set_value(date(2027,9,19)).run()
            self.assertEqual(app.session_state["advisor_plan"],self.plan)
            before_review=deepcopy(app.session_state["advisor_plan"])
            app.button(key="flow_organize_save_date").click().run()
            self.assertEqual(app.session_state["advisor_plan"],before_review)
            app.button(key="fin12b_confirm_"+("flow_organize_save_date")).click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            expected=schedule_italy_day(self.plan,self.catalog,"italy_amalfi","2027-09-19")
            self.assertEqual(app.session_state["advisor_plan"],expected)
            self.assertEqual(app.session_state["ux48_weekend_groups"],self.groups)
            app.button(key="flow_journey_skip_dates").click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            ordered=[b.key for b in app.button if b.key in (
                "flow_workspace_organize_italy_amalfi","flow_workspace_organize_italy_minori","flow_workspace_organize_italy_maiori")]
            self.assertEqual(ordered,["flow_workspace_organize_italy_minori","flow_workspace_organize_italy_amalfi","flow_workspace_organize_italy_maiori"])
            self.assertEqual(app.session_state["advisor_plan"],expected)
            app.button(key="flow_workspace_organize_italy_maiori").click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(app.segmented_control(key="flow_organize_mode").value,"Definir data")
            app.button(key="ux129_cancel_visit").click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(app.session_state["advisor_plan"],expected)

    def test_details_keep_credit_and_unavailable_logistics_read_only(self):
        photo={"url":"https://upload.wikimedia.org/wikipedia/commons/a/aa/QA.jpg",
               "source_page":"https://commons.wikimedia.org/wiki/File:QA.jpg",
               "author":"QA credit","license":"CC BY 4.0",
               "license_url":"https://creativecommons.org/licenses/by/4.0/"}
        with patch("continuity_ui._private_store",return_value=None), \
             patch("destination_photo_assets.preferred_destination_photo",return_value=photo), \
             patch("ux47_destination_card_model.destination_card_view",side_effect=ValueError("QA unavailable")):
            app=self.app().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            app.checkbox(key="flow_journey_workspace_photo_italy_amalfi").check().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertTrue(any("QA credit" in c.value and "CC BY 4.0" in c.value for c in app.caption))
            app.checkbox(key="flow_journey_workspace_logistics_italy_amalfi").check().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertTrue(any("Referências de logística ou custos ainda indisponíveis" in c.value for c in app.caption))
            self.assertEqual(app.session_state["advisor_plan"],self.plan)
            self.assertEqual(app.session_state["ux48_weekend_groups"],self.groups)
