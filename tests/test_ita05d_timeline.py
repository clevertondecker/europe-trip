"""ITA05D: nights and official dates remain separate from editorial suggestions."""
from copy import deepcopy
from datetime import date, timedelta
import unittest

from attractions_model import load_attractions
from italy_honeymoon_model import load_honeymoon, proposal_snapshot, flexible_proposal_snapshot
from itinerary_flow_model import adopt_italy_starter, schedule_italy_day
from italy_timeline_ui import project_italy_timeline
from trip_plan_model import new_plan


class ItalianTimelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load_attractions()
        cls.data = load_honeymoon()

    def test_existing_models_and_extended_stay_have_one_row_per_day(self):
        cases = [proposal_snapshot(self.data, style)
                 for style in ("balanced", "economy", "experience")]
        cases.append(flexible_proposal_snapshot(self.data, "balanced", rome_nights=5,
                     coast_nights=8, naples_nights=1, coast_base="maiori"))
        for snapshot in cases:
            with self.subTest(snapshot=snapshot["variant"], days=snapshot["days"]):
                plan = new_plan()
                before = deepcopy((snapshot, plan))
                view = project_italy_timeline(snapshot, plan, self.catalog)
                rows = [d for g in view["groups"] for d in g["days"]] + [view["departure"]]
                self.assertEqual([d["number"] for d in rows], list(range(1,snapshot["days"]+1)))
                self.assertEqual(sum(g["nights"] for g in view["groups"]), snapshot["days"]-1)
                self.assertEqual(sum(d["kind"]=="transfer" for d in rows), len(view["groups"])-1)
                self.assertEqual(rows[0]["kind"], "arrival")
                self.assertEqual(rows[-1]["kind"], "departure")
                self.assertIsNone(rows[-1]["overnight"])
                self.assertFalse(view["adopted"])
                self.assertEqual((snapshot,plan),before)

    def test_manual_move_is_visible_once_in_adopted_timeline(self):
        plan = adopt_italy_starter(new_plan(), self.catalog, "balanced", confirmed=True)
        snap = deepcopy(plan["italy_proposal"])
        start = date.fromisoformat(plan["departure_date"])
        for offset in (7, 9):
            chosen = (start+timedelta(days=offset)).isoformat()
            plan = schedule_italy_day(plan,self.catalog,"italy_ravello",chosen)
            before = deepcopy(plan)
            result = project_italy_timeline(snap,plan,self.catalog)
            self.assertTrue(result["adopted"])
            rows = [d for g in result["groups"] for d in g["days"]]+[result["departure"]]
            hits = [(d["number"],v["exact_dates"]) for d in rows for v in d["official_visits"]
                    if v["id"]=="italy_ravello"]
            self.assertEqual(hits,[(offset+1,[chosen])])
            self.assertNotIn("italy_ravello",{v["id"] for v in result["other_visits"]})
            self.assertEqual(plan,before)
        draft = flexible_proposal_snapshot(self.data,"balanced",rome_nights=5,
                         coast_nights=8,naples_nights=1,coast_base="maiori")
        result = project_italy_timeline(draft,plan,self.catalog)
        self.assertFalse(result["adopted"])
        self.assertEqual([v["exact_dates"] for v in result["other_visits"]
                          if v["id"]=="italy_ravello"],[[chosen]])
        self.assertFalse(any(d["official_visits"] for g in result["groups"] for d in g["days"]))


    def test_render_15_days_with_no_photos_and_real_organizer_handoff(self):
        from streamlit.testing.v1 import AppTest
        from unittest.mock import patch

        source = """
import streamlit as st
from attractions_model import load_attractions
from italy_honeymoon_model import load_honeymoon, flexible_proposal_snapshot
from italy_timeline_ui import render_italy_timeline
from ux_planning_journey_ui import apply_planning_request
apply_planning_request(st.session_state)
snapshot=flexible_proposal_snapshot(load_honeymoon(),"balanced",rome_nights=5,
                                   coast_nights=8,naples_nights=1,coast_base="maiori")
render_italy_timeline(snapshot,st.session_state["advisor_plan"],load_attractions())
"""
        plan = adopt_italy_starter(new_plan(), self.catalog, "balanced", confirmed=True)
        app = AppTest.from_string(source, default_timeout=120)
        app.session_state["advisor_plan"] = deepcopy(plan)
        with patch("destination_photo_assets.preferred_destination_photo", return_value=None):
            app.run()
            self.assertFalse(app.exception, [e.message for e in app.exception])
            days = [m.value for m in app.markdown if m.value.startswith("**Dia ")]
            self.assertEqual(len(days), 15)
            self.assertEqual(sum("Troca de hospedagem" in line for line in days), 2)
            self.assertTrue(any("Rascunho de proposta" in c.value for c in app.caption))
            self.assertTrue(any("Visita do roteiro: Ravello" in m.value for m in app.markdown))
            app.button(key="ita05d_edit_visit_italy_ravello").click().run()
            self.assertFalse(app.exception, [e.message for e in app.exception])
            self.assertEqual(app.session_state["ux64_public_task"], "Organizar")
            self.assertEqual(app.session_state["flow_active_stage"], "Itália")
            self.assertEqual(app.session_state["flow_journey_visit_focus"], ("Itália","italy_ravello"))
            self.assertEqual(app.session_state["advisor_plan"], plan)


    def test_inline_editor_uses_existing_draft_keys_and_does_not_write_plan(self):
        from streamlit.testing.v1 import AppTest
        source = """
import streamlit as st
from italy_honeymoon_ui import render_italy_honeymoon
render_italy_honeymoon()
"""
        app = AppTest.from_string(source,default_timeout=120).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        before = deepcopy(app.session_state["advisor_plan"])
        app.button(key="ita05c_edit_day_7").click().run()
        day = next(w for w in app.text_area if w.key and
                   w.key.startswith("ita01_editor_") and w.key.endswith("_7_activities"))
        day.set_value("Passeio e jantar sem pressa").run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertTrue(any("Passeio e jantar sem pressa" in x.value for x in app.caption))
        self.assertEqual(app.session_state["advisor_plan"],before)
        app.button(key="italy_starter_open").click().run()
        app.button(key="italy_starter_cancel").click().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(app.session_state["advisor_plan"],before)
