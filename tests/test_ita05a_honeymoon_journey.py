"""Exercise Italian planning through the real public app and canonical widgets."""
from copy import deepcopy
from pathlib import Path
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from attractions_model import load_attractions
from itinerary_flow_model import ITALY_STAGE, add_undated_choices
from trip_plan_model import new_plan
from trip01_supplemental_discovery import build_trip_discovery
from ux502_destination_interests_model import empty_interests, set_interest
from tests.nav_helpers import open_public

ROOT = Path(__file__).resolve().parents[1]


class HoneymoonJourneyTests(unittest.TestCase):
    def test_pending_visits_do_not_hide_proposal_and_import_preserves_choices(self):
        catalog = load_attractions()
        discovery = build_trip_discovery()
        plan = add_undated_choices(new_plan(), catalog,
                                   ["italy_rome", "italy_maiori", "italy_amalfi", "italy_ravello"],
                                   ITALY_STAGE)
        wishes = empty_interests()
        for place, priority in (
            ("italy_capri", "must_visit"),
            ("italy_salerno", "interested"),
            ("italy_pompeii", "discarded"),
            ("italy_naples", "maybe"),
            ("strasbourg", "must_visit"),
        ):
            wishes = set_interest(wishes, place, priority, discovery)
        with patch("ux501_destination_discovery_ui.resolve_destination_photos", return_value={}), \
                patch("continuity_ui._private_store", return_value=None):
            app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
            app.session_state["advisor_plan"] = deepcopy(plan)
            app.session_state["ux502_interests"] = deepcopy(wishes)
            app.run()
            open_public(app, "Planejar", "Visão geral")
            self.assertIn("ux121_italy_proposal", {b.key for b in app.button})
            app.button(key="ux121_italy_proposal").click().run()
            self.assertFalse(app.exception, [e.message for e in app.exception])
            self.assertEqual(app.selectbox(key="ux_improve_view").value, "Itália")
            app.segmented_control(key="italy_honeymoon_variant").set_value("Lua de mel e experiência").run()
            self.assertFalse(app.exception, [e.message for e in app.exception])
            selection = next(w for w in app.multiselect
                             if w.label == "Outros destinos da proposta (opcionais)")
            before = list(selection.value)
            selection_key = selection.key
            self.assertNotIn("italy_capri", before)
            app.button(key="ita05a_import_wishes").click().run()
            self.assertFalse(app.exception, [e.message for e in app.exception])
            after = app.multiselect(key=selection_key).value
            self.assertEqual(set(after), set(before) | {"italy_capri", "italy_salerno"})
            self.assertFalse({"italy_pompeii", "italy_naples", "strasbourg"} & set(after))
            self.assertTrue(any("**Hospedagens:**" in m.value and "Roma" in m.value
                                and "noites" in m.value for m in app.markdown))
            self.assertTrue(app.button(key="ita05a_import_wishes").disabled)
            app.button(key="ita04_italy_wishlist").click().run()
            self.assertFalse(app.exception, [e.message for e in app.exception])
            self.assertEqual(app.segmented_control(key="ux501_stage_selector").value, ITALY_STAGE)
            app.button(key="ita05a_wishlist_proposal").click().run()
            self.assertFalse(app.exception, [e.message for e in app.exception])
            self.assertEqual(app.segmented_control(key="italy_honeymoon_variant").value, "Lua de mel e experiência")
            self.assertEqual(set(app.multiselect(key=selection_key).value), set(after))
            app.button(key="ita04_italy_plan").click().run()
            self.assertFalse(app.exception, [e.message for e in app.exception])
            app.button(key="flow_workspace_italy").click().run()
            self.assertFalse(app.exception, [e.message for e in app.exception])
            app.button(key="ita05a_italy_organize").click().run()
            self.assertFalse(app.exception, [e.message for e in app.exception])
            self.assertEqual(app.session_state["flow_active_stage"], ITALY_STAGE)
            self.assertIn("ita05a_organize_proposal", {b.key for b in app.button})
            self.assertFalse(any("passeio francês" in x.value for x in app.info))
            self.assertNotIn("Em viagens agrupadas", {m.label for m in app.metric})
            app.button(key="ita05a_organize_proposal").click().run()
            self.assertFalse(app.exception, [e.message for e in app.exception])
            self.assertEqual(app.session_state["advisor_plan"], plan)
            self.assertEqual(app.session_state["ux502_interests"], wishes)

    def test_empty_wishlist_also_offers_direct_configuration(self):
        with patch("ux501_destination_discovery_ui.resolve_destination_photos", return_value={}), \
                patch("continuity_ui._private_store", return_value=None):
            app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120).run()
            before = deepcopy(app.session_state["advisor_plan"])
            open_public(app, "Planejar", "Visão geral")
            app.button(key="ux121_italy_proposal").click().run()
            self.assertFalse(app.exception, [e.message for e in app.exception])
            self.assertTrue(app.button(key="ita05a_import_wishes").disabled)
            app.button(key="ita04_italy_wishlist").click().run()
            app.button(key="ita05a_wishlist_proposal").click().run()
            self.assertFalse(app.exception, [e.message for e in app.exception])
            self.assertEqual(app.session_state["advisor_plan"], before)
