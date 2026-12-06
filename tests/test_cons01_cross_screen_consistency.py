"""CONS01 regression contracts across public data projections and widgets."""
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from attractions_model import load_attractions
from trip_plan_model import BASES, new_plan
from trip01_supplemental_discovery import build_trip_discovery, build_exploration_discovery
from planning_workflow_model import preview_settings, reviewed_changes, preference_options
from ux37_next_actions_model import next_actions
from ux63_timeline_model import project_timeline
from ux48_weekend_groups_model import create_group, empty_groups
from itinerary_flow_model import add_undated_choices, FRANCE_STAGE
from destination_identity import outing_destination_id
from streamlit.testing.v1 import AppTest


class CrossScreenContracts(unittest.TestCase):
    def test_preview_requires_same_identity_revision_and_delta(self):
        plan=new_plan()
        before=deepcopy(plan)
        preview=preview_settings(plan,{"base_city":"metz","italy_days":8})
        self.assertEqual(reviewed_changes(plan,preview,expected_changes={"base_city":"metz","italy_days":8}),
                         {"base_city":"metz","italy_days":8})
        for changes in ({"base_city":"strasbourg","italy_days":8},
                        {"base_city":"metz","italy_days":9}, {}):
            with self.assertRaises(ValueError):
                reviewed_changes(plan,preview,expected_changes=changes)
        other=new_plan()
        self.assertEqual(other["revision"],plan["revision"])
        with self.assertRaises(ValueError):
            reviewed_changes(other,preview)
        self.assertEqual(before,plan)

    def test_preferences_cover_global_catalog_and_preserve_alias(self):
        plan=new_plan()
        plan["mandatory_destinations"]=["luxembourg_city"]
        discovery=build_trip_discovery()
        before=deepcopy((plan,discovery))
        options=preference_options(plan,discovery)
        self.assertEqual({outing_destination_id(key) for key in options},
                         {outing_destination_id(d["id"]) for d in discovery["destinations"]})
        self.assertEqual(len(options),len(discovery["destinations"]))
        self.assertIn("luxembourg_city",options)
        self.assertNotIn("luxembourg",options)
        for key in ("italy_ravello","obernai","lucerne","angers"):
            self.assertIn(key,options)
        self.assertEqual((plan,discovery),before)

    def test_housing_action_for_all_official_bases_and_grouped_visits(self):
        catalog=load_attractions()
        for base in BASES:
            with self.subTest(base=base):
                plan=new_plan(base=base)
                self.assertIn("housing:"+base,[r["id"] for r in next_actions(plan,catalog,{"items":[]})])
        plan=add_undated_choices(new_plan(),catalog,["interlaken","lauterbrunnen"],FRANCE_STAGE)
        groups=create_group(empty_groups(plan),plan,catalog,name="Suíça",
                           destinations=["interlaken","lauterbrunnen"],
                           period="Trabalho remoto · fim de semana")
        before=deepcopy((plan,groups))
        self.assertTrue(all(r["organized"] and not r["dated"] for r in project_timeline(plan,catalog,groups)))
        ungrouped=next_actions(plan,catalog,{"items":[]},limit=20)
        grouped=next_actions(plan,catalog,{"items":[]},limit=20,weekend_groups=groups)
        self.assertEqual(len([r for r in ungrouped if r["id"].startswith("organize:")]),2)
        self.assertFalse(any(r["id"].startswith("organize:") for r in grouped))
        self.assertEqual((plan,groups),before)

    def test_luxembourg_local_attractions_and_mixed_wishlist(self):
        from ux124_city_profile_model import city_profile
        from ux502_destination_interests_model import set_interest,empty_interests
        catalog=load_attractions()
        discovery=build_trip_discovery()
        wishes=set_interest(empty_interests(),"luxembourg","must_visit",discovery)
        wishes=set_interest(wishes,"italy_rome","interested",discovery)
        before=deepcopy(wishes)
        result=city_profile("luxembourg_city",interests=wishes)
        expected={a["id"] for a in catalog["attractions"] if a["destination_id"]=="luxembourg"}
        self.assertTrue(expected <= {a["id"] for a in result["local_attractions"]})
        local=next(row for row in result["routes"] if row["destination_id"]=="luxembourg")
        self.assertEqual(local["priority"],"must_visit")
        self.assertEqual(wishes,before)

    def test_coverage_detail_uses_exact_destination_key(self):
        source="""
from ux132_research_coverage_model import build_coverage_view
from ux133a_coverage_model import scope_rail
from ux132_research_coverage_ui import render_rail_coverage
from rec06_base_research_model import current_projection_options
view=build_coverage_view(projection_options=current_projection_options())
render_rail_coverage(view=scope_rail(view, ["metz","luxembourg_city"], ["luxembourg"]))
"""
        app=AppTest.from_string(source,default_timeout=120).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        app.segmented_control(key="ux132_coverage_section").set_value("Destinos").run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(app.selectbox(key="ux132_detail_Destinos").value,"luxembourg")
        self.assertTrue(any("cobertura ferroviária" in m.label for m in app.metric))

    def test_real_alternative_review_invalidated_when_widget_changes(self):
        root=Path(__file__).resolve().parents[1]
        app=AppTest.from_file(str(root/"app.py"),default_timeout=120).run()
        before=deepcopy(app.session_state["advisor_plan"])
        app.button(key="workflow_open_alternative").click().run()
        app.selectbox(key="workflow_alt_base").set_value("metz").run()
        app.button(key="workflow_alt_review").click().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertIn("workflow_alt_confirm",{b.key for b in app.button})
        app.selectbox(key="workflow_alt_base").set_value("strasbourg").run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertNotIn("workflow_alt_confirm",{b.key for b in app.button})
        self.assertNotIn("workflow_alt_preview",app.session_state)
        self.assertEqual(app.session_state["advisor_plan"],before)
        app.number_input(key="workflow_alt_italy_days").set_value(8).run()
        app.button(key="workflow_alt_review").click().run()
        self.assertIn("workflow_alt_confirm",{b.key for b in app.button})
        app.button(key="workflow_alt_confirm").click().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(app.session_state["advisor_plan"]["base_city"],"strasbourg")
        self.assertEqual(app.session_state["advisor_plan"]["italy_days"],8)

    def test_workflow_drafts_cleared_on_restore_or_identity_change(self):
        from rec03a_session import clear_recommendation_context,sync_identity
        from ux_planning_journey_model import clear_workflow_context
        plan=new_plan()
        other=new_plan(base="metz")
        preview=preview_settings(plan,{"base_city":"nancy"})
        initial={"advisor_plan":other,"rec03a_identity":"owner:a",
                 "workflow_alt_preview":preview,"workflow_alt_base":"nancy",
                 "workflow_priority_destinations":["obernai"],"workflow_settings_open":True,
                 "ux37_return_research":{"base":"nancy","destination":"colmar"}}
        for clear in (clear_workflow_context,
                      lambda s:clear_recommendation_context(s,clear_finance=True),
                      lambda s:sync_identity(s,"owner:b")):
            state=deepcopy(initial)
            clear(state)
            self.assertFalse(any(k.startswith(("workflow_","ux37_return_")) for k in state))
            self.assertEqual(state["advisor_plan"],other)
        state=deepcopy(initial)
        clear_recommendation_context(state)
        self.assertEqual(state["workflow_alt_preview"],preview)

    def test_italian_preference_conflicts_are_explicit_and_read_only(self):
        from planning_workflow_model import preference_review
        plan=new_plan()
        plan["mandatory_destinations"]=["roma","obernai"]
        plan["excluded_destinations"]=["italy_ravello","lucerne"]
        before=deepcopy(plan)
        self.assertEqual(preference_review(plan,["italy_ravello","italy_amalfi"],
                         scope_ids=["italy_rome","italy_ravello","italy_amalfi"]),
                         {"avoided_included":["italy_ravello"],"priorities_missing":["italy_rome"]})
        self.assertEqual(plan,before)

    def test_next_action_italian_and_european_focus(self):
        from itinerary_flow_model import ITALY_STAGE
        catalog=load_attractions()
        plan=add_undated_choices(new_plan(),catalog,["italy_ravello"],ITALY_STAGE)
        plan=add_undated_choices(plan,catalog,["colmar"],FRANCE_STAGE)
        for target,stage in (("italy_ravello",ITALY_STAGE),("colmar",FRANCE_STAGE)):
            source="""
import streamlit as st
from ux37_next_actions_ui import _open_action
from ux_planning_journey_ui import apply_planning_request
st.button("Abrir",on_click=_open_action,args=(st.session_state["action"],))
apply_planning_request(st.session_state)
"""
            app=AppTest.from_string(source)
            app.session_state["advisor_plan"]=deepcopy(plan)
            app.session_state["action"]=next(a for a in next_actions(plan,catalog,{"items":[]},limit=20)
                                              if a["id"]=="organize:"+target)
            app.run()
            app.button[0].click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(app.session_state["flow_journey_visit_focus"],(stage,target))
            self.assertEqual(app.session_state["flow_active_stage"],stage)
            self.assertEqual(app.session_state["advisor_plan"],plan)

    def test_current_estimate_same_in_overview_and_detail(self):
        from data_model import load_data,money_brl
        from route_budget_model import current_itinerary_projection
        plan=new_plan()
        plan["italy_days"]=15
        plan=add_undated_choices(plan,load_attractions(),["obernai"],FRANCE_STAGE)
        data=load_data()
        expected=current_itinerary_projection(data,False,plan)
        self.assertTrue(expected["pending"])
        common="""
from trip_plan_model import new_plan
from data_model import load_data
from attractions_model import load_attractions
from itinerary_flow_model import add_undated_choices,FRANCE_STAGE
plan=new_plan()
plan["italy_days"]=15
plan=add_undated_choices(plan,load_attractions(),["obernai"],FRANCE_STAGE)
data=load_data()
"""
        overview=AppTest.from_string(common+"""
from itinerary_flow_ui import _compact_budget
_compact_budget(plan,load_attractions(),data,False,visual=True,show_link=False)
""",default_timeout=120).run()
        with patch("budget_sections_ui.render_quotes_details"):
            detail=AppTest.from_string(common+"""
from budget_sections_ui import render_budget_details
render_budget_details(data,plan,False)
""",default_timeout=120).run()
        with patch("budget_sections_ui.render_quotes_summary"):
            summary=AppTest.from_string(common+"""
from budget_sections_ui import render_budget_summary
render_budget_summary(data,plan,False)
""",default_timeout=120).run()
        simulation=AppTest.from_string(common+"""
from route_budget_ui import render_route_budget
render_route_budget(data,False,plan,context="simulation")
""",default_timeout=120).run()
        for app in (overview,detail,summary,simulation):
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(next(m.value for m in app.metric
                if m.label=="Subtotal das despesas consideradas"),money_brl(expected["partial_total_brl"]))
        self.assertTrue(any("referência histórica" in x.value.lower() for x in detail.markdown))


if __name__=="__main__":
    unittest.main()
