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
            app.button(key="flow_workspace_edit_italy_amalfi").click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertTrue(app.text_input(key="flow_journey_filter_query").disabled)
            app.button(key="flow_workspace_cancel_italy_amalfi").click().run()
            app.button(key="flow_journey_filter_reset").click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual({b.key for b in app.button if b.key and b.key.startswith("flow_workspace_organize_")},expected)
            self.assertEqual(app.session_state["advisor_plan"],plan)
            self.assertEqual(app.session_state["ux48_weekend_groups"],groups)
