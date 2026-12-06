"""Exercise actual Streamlit stage controls without depending on remote photos."""
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from tests.nav_helpers import open_public
from itinerary_flow_model import FRANCE_STAGE, ITALY_STAGE

ROOT = Path(__file__).resolve().parents[1]


class ItalianDiscoveryAppTests(unittest.TestCase):
    def test_stage_switch_search_and_wishlist_without_plan_mutation(self):
        with patch("ux501_destination_discovery_ui.resolve_destination_photos", return_value={}):
            app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120).run()
            original = deepcopy(app.session_state["advisor_plan"])
            open_public(app, "Explorar", "Descobrir")
            self.assertFalse(app.exception, [x.message for x in app.exception])
            self.assertEqual(app.segmented_control(key="ux501_stage_selector").value, FRANCE_STAGE)
            app.text_input(key="ux501_search").set_value("strasbourg").run()
            app.button(key="ux502_add_strasbourg").click().run()
            app.segmented_control(key="ux501_stage_selector").set_value(ITALY_STAGE).run()
            self.assertFalse(app.exception, [x.message for x in app.exception])
            self.assertEqual(app.text_input(key="ux501_search").value, "")
            app.text_input(key="ux501_search").set_value("Vaticano").run()
            self.assertIn("ux502_add_italy_rome", {x.key for x in app.button})
            app.button(key="ux502_add_italy_rome").click().run()
            app.segmented_control(key="ux64_public_task").set_value("Minha lista").run()
            self.assertFalse(app.exception, [x.message for x in app.exception])
            keys = {x.key for x in app.selectbox if x.key}
            self.assertTrue(any(k.startswith("ux502_priority_italy_rome_") for k in keys))
            self.assertFalse(any(k.startswith("ux502_priority_strasbourg_") for k in keys))
            self.assertNotIn("rec03a_open_from_wishlist", {x.key for x in app.button})
            app.segmented_control(key="ux501_stage_selector").set_value(FRANCE_STAGE).run()
            keys = {x.key for x in app.selectbox if x.key}
            self.assertTrue(any(k.startswith("ux502_priority_strasbourg_") for k in keys))
            app.segmented_control(key="ux64_public_task").set_value("Descobrir").run()
            self.assertEqual(app.text_input(key="ux501_search").value, "strasbourg")
            app.segmented_control(key="ux501_stage_selector").set_value(ITALY_STAGE).run()
            self.assertEqual(app.text_input(key="ux501_search").value, "Vaticano")
            self.assertFalse(app.exception, [x.message for x in app.exception])
            self.assertEqual(app.session_state["advisor_plan"], original)
            self.assertEqual({r["destination_id"] for r in app.session_state["ux502_interests"]["items"]},
                             {"strasbourg", "italy_rome"})


    def test_italy_first_navigation_and_ita02_documentary_details(self):
        from tests.nav_helpers import open_support
        with patch("ux501_destination_discovery_ui.resolve_destination_photos", return_value={}):
            app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120).run()
            original = deepcopy(app.session_state["advisor_plan"])
            open_support(app, "Itália")
            app.button(key="ita04_italy_discover").click().run()
            self.assertFalse(app.exception, [x.message for x in app.exception])
            self.assertEqual(app.segmented_control(key="ux501_stage_selector").value, ITALY_STAGE)
            app.text_input(key="ux501_search").set_value("Sotto i Limoni").run()
            self.assertFalse(app.exception, [x.message for x in app.exception])
            self.assertTrue(any("Sotto i Limoni" in row.value for row in app.markdown))
            self.assertTrue(any("Preço anunciado" in row.value for row in app.caption))
            app.segmented_control(key="ux501_stage_selector").set_value(FRANCE_STAGE).run()
            self.assertFalse(app.exception, [x.message for x in app.exception])
            self.assertEqual(app.text_input(key="ux501_search").value, "")
            app.segmented_control(key="ux501_stage_selector").set_value(ITALY_STAGE).run()
            self.assertEqual(app.text_input(key="ux501_search").value, "Sotto i Limoni")
            self.assertEqual(app.session_state["advisor_plan"], original)
