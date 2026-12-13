"""Runtime smoke coverage for the new Streamlit exploration flow."""
from copy import deepcopy
import unittest
from tests.nav_helpers import open_public
from pathlib import Path
from streamlit.testing.v1 import AppTest

ROOT=Path(__file__).resolve().parents[1]

class ExplorerSmokeTests(unittest.TestCase):
    def test_route_screen_and_base_switch(self):
        app=AppTest.from_file(str(ROOT/"app.py"),default_timeout=60).run()
        open_public(app,"Planejar","Visão geral")
        app.button(key="ux125b_home_base_outings").click().run()
        self.assertEqual(len(app.exception),0,[e.message for e in app.exception])
        app.selectbox(key="attractions_scenario_base").set_value("strasbourg").run()
        self.assertEqual(app.session_state["advisor_plan"]["base_city"],"mulhouse")
        self.assertEqual(len(app.exception),0,[e.message for e in app.exception])
        app.selectbox(key="attractions_scenario_base").set_value("metz").run()
        self.assertEqual(len(app.exception),0,[e.message for e in app.exception])
        app.selectbox(key="attractions_scenario_base").set_value("nancy").run()
        self.assertEqual(len(app.exception),0,[e.message for e in app.exception])
        app.selectbox(key="attractions_scenario_base").set_value("mulhouse").run()
        self.assertEqual(len(app.exception),0,[e.message for e in app.exception])

    def test_integral_filter_has_no_implicit_180_minute_cap(self):
        app=AppTest.from_file(str(ROOT/"app.py"),default_timeout=100).run()
        open_public(app,"Planejar","Visão geral")
        app.button(key="ux125b_home_base_outings").click().run()
        app.selectbox(key="attractions_scenario_base").set_value("angers").run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertIn("explore_open_luxembourg",{b.key for b in app.button})
        app.selectbox(key="explore_route_filter").set_value("Referência integral qualificada").run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertIn("explore_open_luxembourg",{b.key for b in app.button})
        self.assertTrue(any("Referência integral de ida" in x.value and "307 min" in x.value
                            for x in app.markdown))
        app.checkbox(key="explore_limit_duration").check().run()
        app.slider(key="explore_max_minutes").set_value(300).run()
        self.assertNotIn("explore_open_luxembourg",{b.key for b in app.button})
        app.slider(key="explore_max_minutes").set_value(310).run()
        self.assertIn("explore_open_luxembourg",{b.key for b in app.button})
        app.selectbox(key="explore_route_filter").set_value("Apenas trem documentado / local").run()
        self.assertNotIn("explore_open_luxembourg",{b.key for b in app.button})
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(app.session_state["advisor_plan"]["base_city"],"mulhouse")

    def test_choose_and_save_destination(self):
        app=AppTest.from_file(str(ROOT/"app.py"),default_timeout=60).run()
        open_public(app,"Planejar","Visão geral")
        app.button(key="ux125b_home_base_outings").click().run()
        app.button(key="explore_open_colmar").click().run()
        self.assertEqual(len(app.exception),0,[e.message for e in app.exception])
        before_review=deepcopy(app.session_state["advisor_plan"])
        app.button(key="explore_save_colmar").click().run()
        self.assertEqual(app.session_state["advisor_plan"],before_review)
        app.button(key="fin12b_confirm_"+("explore_save_colmar")).click().run()
        self.assertEqual(len(app.exception),0,[e.message for e in app.exception])
        self.assertIn("colmar",app.session_state["explore_packages"])
        before_review=deepcopy(app.session_state["advisor_plan"])
        app.button(key="explore_schedule_add").click().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(app.session_state["advisor_plan"],before_review)
        app.button(key="fin12b_confirm_"+("explore_schedule_add")).click().run()
        self.assertEqual(len(app.exception),0,[e.message for e in app.exception])
        self.assertTrue(app.session_state["explore_calendar"])
        day=next(iter(app.session_state["explore_calendar"]))
        scheduled=deepcopy(app.session_state["advisor_plan"])
        app.button(key="explore_calendar_remove_"+day).click().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(app.session_state["advisor_plan"],scheduled)
        app.button(key="fin12b_confirm_explore_calendar_remove_"+day).click().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertNotIn(day,app.session_state["advisor_plan"]["assignments"])
        self.assertEqual(app.session_state["advisor_plan"]["packages"],scheduled["packages"])
        app.button(key="explore_to_budget").click().run()
        self.assertEqual(len(app.exception),0,[e.message for e in app.exception])
        self.assertEqual(app.session_state["main_navigation"],"Orçamento")
        self.assertIn("explore_budget_reference",app.session_state)
if __name__=="__main__":unittest.main()
