"""Integrated 15-day honeymoon pilot: actual widgets and canonical archive.

No live prices, network photos, real account or private writes are needed.
"""
from copy import deepcopy
from datetime import date,timedelta
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from attractions_model import load_attractions
from continuity_archive_model import make_archive, export_archive, import_archive, preview_restore, confirm_restore
from itinerary_flow_model import ITALY_STAGE, FRANCE_STAGE, add_undated_choices, selected_rows_for_stage
from trip_plan_model import new_plan
from trip01_supplemental_discovery import build_trip_discovery
from ux502_destination_interests_model import empty_interests, set_interest
from tests.nav_helpers import open_public

ROOT=Path(__file__).resolve().parents[1]


class ItalianPilotTests(TestCase):
    def test_15_day_wishlist_timeline_edit_adopt_organize_archive(self):
        catalog=load_attractions()
        discovery=build_trip_discovery()
        original=add_undated_choices(new_plan(),catalog,["strasbourg"],FRANCE_STAGE)
        wishlist=empty_interests()
        for key,priority in (
            ("italy_rome","must_visit"),("italy_maiori","must_visit"),
            ("italy_minori","interested"),("italy_amalfi","must_visit"),
            ("italy_ravello","must_visit"),("italy_positano","interested"),
            ("italy_capri","maybe"),("italy_naples","maybe"),
            ("interlaken","interested"),("strasbourg","must_visit"),("freiburg","interested"),
        ):
            wishlist=set_interest(wishlist,key,priority,discovery)
        with patch("ux501_destination_discovery_ui.resolve_destination_photos",return_value={}), \
                patch("continuity_ui._private_store",return_value=None):
            app=AppTest.from_file(str(ROOT/"app.py"),default_timeout=120)
            app.session_state["advisor_plan"]=deepcopy(original)
            app.session_state["ux502_interests"]=deepcopy(wishlist)
            app.run()

            def clean():
                self.assertFalse(app.exception,[e.message for e in app.exception])

            def field(suffix):
                return next(w for w in app.number_input if w.key and
                            w.key.startswith("ita01_") and w.key.endswith(suffix))

            open_public(app,"Explorar","Descobrir")
            app.segmented_control(key="ux501_stage_selector").set_value(ITALY_STAGE).run()
            app.text_input(key="ux501_search").set_value("Capri").run()
            clean()
            app.segmented_control(key="ux64_public_task").set_value("Minha lista").run()
            app.button(key="ita05a_wishlist_proposal").click().run()
            clean()
            next(w for w in app.slider if w.key and w.key.startswith("ita01_") and w.key.endswith("_days")).set_value(15).run()
            field("_rome").set_value(5).run()
            clean()
            selected=next(w for w in app.multiselect
                          if w.label=="Outros destinos da proposta (opcionais)")
            self.assertFalse({"italy_capri","italy_naples"} & set(selected.value))
            days=[w.value for w in app.markdown if w.value.startswith("**Dia ") and " · " in w.value]
            self.assertEqual(len(days),15)
            self.assertEqual(sum("Troca de hospedagem" in x for x in days),1)
            self.assertTrue(any("Dia livre sugerido" in x for x in days))
            app.button(key="ita05c_edit_day_5").click().run()
            free_day=next(w for w in app.text_area if w.key and
                          w.key.startswith("ita01_editor_") and w.key.endswith("_5_note"))
            free_day.set_value("Descanso, gastronomia e tempo a dois").run()
            next(w for w in app.button if w.key and w.key.endswith("_5_save")).click().run()
            clean()
            self.assertEqual(app.session_state["advisor_plan"],original)
            app.button(key="italy_starter_open").click().run()
            app.button(key="italy_starter_cancel").click().run()
            clean()
            self.assertEqual(app.session_state["advisor_plan"],original)
            app.button(key="italy_starter_open").click().run()
            app.button(key="italy_starter_confirm").click().run()
            clean()
            adopted=deepcopy(app.session_state["advisor_plan"])
            self.assertEqual(adopted["italy_days"],15)
            self.assertIn("Descanso, gastronomia e tempo a dois",adopted["italy_proposal"]["days_detail"][4][2])
            self.assertEqual(adopted["revision"],original["revision"]+1)
            self.assertEqual(adopted["total_days"],original["total_days"])
            self.assertEqual(selected_rows_for_stage(adopted,catalog,FRANCE_STAGE),
                             selected_rows_for_stage(original,catalog,FRANCE_STAGE))
            self.assertEqual(app.session_state["ux502_interests"],wishlist)
            app.button(key="ita05d_edit_visit_italy_ravello").click().run()
            clean()
            self.assertEqual(app.session_state["flow_journey_visit_focus"],(ITALY_STAGE,"italy_ravello"))
            app.segmented_control(key="flow_organize_mode").set_value("Definir data").run()
            chosen=date.fromisoformat(adopted["departure_date"])+timedelta(days=9)
            app.date_input(key="flow_organize_date_Itália").set_value(chosen).run()
            before_review=deepcopy(app.session_state["advisor_plan"])
            app.button(key="flow_organize_save_date").click().run()
            self.assertEqual(app.session_state["advisor_plan"],before_review)
            app.button(key="fin12b_confirm_"+("flow_organize_save_date")).click().run()
            clean()
            organized=deepcopy(app.session_state["advisor_plan"])
            visit=next(v for v in organized["flexible_visits"] if v["destination_id"]=="italy_ravello")
            self.assertEqual(visit["exact_date"],chosen.isoformat())
            app.button(key="ita05a_organize_proposal").click().run()
            clean()
            self.assertEqual(app.session_state["advisor_plan"],organized)
            self.assertEqual(sum("Visita do roteiro: Ravello" in x.value for x in app.markdown),1)
            open_public(app,"Orçamento","Visão financeira")
            clean()
            self.assertEqual(app.session_state["advisor_plan"],organized)

        archive=make_archive(organized,catalog,destination_interests=wishlist)
        restored=import_archive(export_archive(archive,catalog),catalog)
        self.assertEqual(restored["plan"],organized)
        self.assertEqual(restored["destination_interests"],wishlist)
        other=new_plan()
        review=preview_restore(other,restored,catalog)
        self.assertEqual(confirm_restore(other,restored,review,catalog,confirmed=True),organized)
