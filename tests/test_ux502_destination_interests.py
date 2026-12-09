"""UX 5.0.2 — destinations are not attractions or confirmed outings."""
import unittest
from tests.nav_helpers import open_public
from copy import deepcopy
from pathlib import Path
from streamlit.testing.v1 import AppTest
from ux501_destination_discovery_model import build_destination_discovery
from ux502_destination_interests_model import (
    empty_interests, validate_interests, set_interest, remove_interest,
    reconcile_transient, selected_destinations_for_comparison,
    export_interests, import_interests,
)
from attractions_model import load_attractions
from continuity_archive_model import make_archive,export_archive,import_archive

ROOT=Path(__file__).resolve().parents[1]


class DestinationInterestsModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.discovery=build_destination_discovery()

    def test_priorities_order_immutable_and_removal(self):
        initial=empty_interests()
        a=set_interest(initial,"bruges_be","interested",self.discovery)
        a=set_interest(a,"colmar","must_visit",self.discovery)
        a=set_interest(a,"lille","discarded",self.discovery)
        a=set_interest(a,"basel","maybe",self.discovery)
        self.assertEqual(initial,empty_interests())
        self.assertEqual(selected_destinations_for_comparison(a,self.discovery),
                         ["colmar","bruges_be","basel"])
        self.assertEqual(set_interest(a,"colmar","must_visit",self.discovery),a)
        self.assertEqual(len(a["items"]),4)
        self.assertEqual(len(remove_interest(a,"lille",self.discovery)["items"]),3)

    def test_invalid_destination_duplicate_schema_and_attraction(self):
        with self.assertRaises(ValueError):
            set_interest(empty_interests(),"lux_bock","interested",self.discovery)
        with self.assertRaises(ValueError):
            set_interest(empty_interests(),"unknown","interested",self.discovery)
        bad=empty_interests()
        bad["items"]=[{"destination_id":"colmar","priority":"maybe"}]*2
        with self.assertRaises(ValueError):
            validate_interests(bad,self.discovery)
        bad["schema_version"]=99
        with self.assertRaises(ValueError):
            validate_interests(bad,self.discovery)

    def test_round_trip_and_transient_reconciliation(self):
        a=set_interest(empty_interests(),"colmar","must_visit",self.discovery)
        b=import_interests(export_interests(a,self.discovery),self.discovery)
        self.assertEqual(b,a)
        existing,missing=reconcile_transient(b,["colmar","bruges_be"],self.discovery)
        self.assertEqual(existing,a)
        self.assertEqual(missing,["bruges_be"])

    def test_legacy_archive_and_new_optional_field(self):
        from trip_plan_model import new_plan
        plan=new_plan()
        catalog=load_attractions()
        old=make_archive(plan,catalog)
        old.pop("destination_interests")
        legacy=import_archive(__import__("json").dumps(old).encode(),catalog)
        self.assertEqual(legacy["destination_interests"],empty_interests())
        new=set_interest(empty_interests(),"colmar","must_visit",self.discovery)
        doc=make_archive(plan,catalog,destination_interests=new)
        self.assertEqual(import_archive(export_archive(doc,catalog),catalog)["destination_interests"],new)


class DestinationInterestsAppTests(unittest.TestCase):
    def test_list_filter_priority_and_tripplan_isolation(self):
        app=AppTest.from_file(str(ROOT/"app.py"),default_timeout=120).run()
        original=deepcopy(app.session_state["advisor_plan"])
        open_public(app,"Explorar","Minha lista")
        app.session_state["ux502_interests"]=set_interest(
            set_interest(empty_interests(),"colmar","must_visit"),
            "bruges_be","interested")
        app.run()
        self.assertFalse(app.exception,[x.message for x in app.exception])
        self.assertEqual(app.session_state["advisor_plan"],original)
        self.assertEqual(selected_destinations_for_comparison(
            app.session_state["ux502_interests"]),["colmar","bruges_be"])
        app.segmented_control(key="ux64_public_task").set_value("Descobrir").run()
        app.selectbox(key="ux501_country").set_value("Bélgica").run()
        self.assertEqual(app.session_state["advisor_plan"],original)
        self.assertEqual(len(app.session_state["ux502_interests"]["items"]),2)


    def test_clear_discovery_filters_is_stage_local_and_preserves_wishlist(self):
        from unittest.mock import patch
        import ux501_destination_discovery_ui as ui
        state = {
            "ux501_active_stage": "Itália",
            "ux501_country": "Itália", "ux501_categories": ["praia"],
            "ux501_search": "Roma", "ux501_page": 3,
            "ux502_discovery_filters": {"ux501_search": "Colmar", "ux501_page": 2},
            "ux502_italy_discovery_filters": {"ux501_search": "Roma", "ux501_page": 3},
            "ux502_interests": set_interest(empty_interests(), "colmar", "must_visit"),
            "advisor_plan": {"revision": 7},
        }
        before = deepcopy(state)
        with patch.object(ui.st, "session_state", state):
            ui._clear_filters()
        self.assertEqual(state["ux502_italy_discovery_filters"], ui._FILTER_DEFAULTS)
        self.assertEqual(state["ux502_discovery_filters"], before["ux502_discovery_filters"])
        for key in ("ux501_active_stage", "ux502_interests", "advisor_plan"):
            self.assertEqual(state[key], before[key])
        self.assertEqual(state["ux501_page"], 1)
        self.assertEqual(state["ux501_search"], "")
        state["ux501_categories"].append("teste")
        self.assertEqual(state["ux502_italy_discovery_filters"]["ux501_categories"], [])

    def test_discovery_empty_reset_and_wishlist_management(self):
        app=AppTest.from_file(str(ROOT/"app.py"),default_timeout=120).run()
        open_public(app,"Explorar","Descobrir")
        original=deepcopy(app.session_state["advisor_plan"])
        app.text_input(key="ux501_search").set_value("qa-ux137b-sem-resultados").run()
        self.assertTrue(any("Nenhum destino corresponde" in x.value for x in app.info))
        app.button(key="ux137b_clear_filters").click().run()
        self.assertEqual(app.text_input(key="ux501_search").value,"")
        self.assertEqual(app.session_state["ux501_page"],1)
        app.text_input(key="ux501_search").set_value("Colmar").run()
        app.button(key="ux502_add_colmar").click().run()
        app.segmented_control(key="ux64_public_task").set_value("Minha lista").run()
        priority=next(x for x in app.selectbox if x.key and x.key.startswith("ux502_priority_colmar_"))
        priority.set_value("must_visit").run()
        self.assertEqual(selected_destinations_for_comparison(app.session_state["ux502_interests"]),["colmar"])
        from rec03a_session import SCOPE
        interests=deepcopy(app.session_state["ux502_interests"])
        app.button(key="rec03a_open_from_wishlist").click().run()
        self.assertEqual(app.segmented_control(key="ux64_public_task").value,"Comparar bases")
        self.assertFalse((app.session_state.get(SCOPE) or {}).get("confirmed"))
        app.multiselect(key="rec03a_scope_widget").set_value(["colmar"]).run()
        app.button(key="rec03a_confirm_subset").click().run()
        self.assertEqual(app.session_state[SCOPE]["destination_ids"],["colmar"])
        self.assertTrue(app.session_state[SCOPE]["confirmed"])
        self.assertEqual(app.session_state["ux502_interests"],interests)
        self.assertEqual(app.session_state["advisor_plan"],original)
        app.segmented_control(key="ux64_public_task").set_value("Descobrir").run()
        self.assertEqual(app.text_input(key="ux501_search").value,"Colmar")
        app.segmented_control(key="ux64_public_task").set_value("Minha lista").run()
        app.button(key="ux502_remove_colmar").click().run()
        self.assertEqual(app.session_state["ux502_interests"]["items"],[])
        self.assertEqual(app.session_state["advisor_plan"],original)
        self.assertFalse(app.exception,[x.message for x in app.exception])

    def test_selectboxes_rebind_after_replacement_same_revision(self):
        app=AppTest.from_file(str(ROOT/"app.py"),default_timeout=120).run()
        open_public(app,"Explorar","Minha lista")
        first=set_interest(empty_interests(),"colmar","must_visit")
        app.session_state["ux502_interests"]=first
        app.run()
        before=[x for x in app.selectbox if x.key and x.key.startswith("ux502_priority_colmar_")]
        self.assertEqual(len(before),1)
        self.assertEqual(before[0].value,"must_visit")
        # Simulate imported JSON or restored private archive: same revision,
        # different priority. The former Streamlit widget must not win.
        restored=set_interest(empty_interests(),"colmar","maybe")
        self.assertEqual(first["revision"],restored["revision"])
        app.session_state["ux502_interests"]=restored
        app.run()
        after=[x for x in app.selectbox if x.key and x.key.startswith("ux502_priority_colmar_")]
        self.assertEqual(len(after),1)
        self.assertNotEqual(before[0].key,after[0].key)
        self.assertEqual(after[0].value,"maybe")
        self.assertEqual(app.session_state["ux502_interests"],restored)
        self.assertFalse(app.exception,[x.message for x in app.exception])


class PrivateWishlistPersistenceTests(unittest.TestCase):
    def setUp(self):
        from trip_plan_model import new_plan
        self.plan=new_plan()
        self.catalog=load_attractions()
        self.interests=set_interest(empty_interests(),"colmar","must_visit")

    def test_confirmed_private_save_and_archive_roundtrip(self):
        from unittest.mock import Mock,patch
        import continuity_ui
        state={"advisor_plan":deepcopy(self.plan),
               "ux502_interests":deepcopy(self.interests),
               "ux36_cloud_generation":7,"ux36_cloud_dirty":True}
        storage=Mock()
        storage.save.return_value=8
        with patch.object(continuity_ui.st,"session_state",state), \
             patch.object(continuity_ui,"_private_store",return_value=storage):
            continuity_ui.save_private_now(self.plan,self.catalog)
        args=storage.save.call_args.args
        self.assertEqual(args[1],7)
        archived=import_archive(args[0],self.catalog)
        self.assertEqual(archived["destination_interests"],self.interests)
        self.assertEqual(state["ux36_cloud_generation"],8)
        self.assertEqual(state["ux502_private_saved_revision"],self.interests["revision"])
        self.assertFalse(state["ux36_cloud_dirty"])
        self.assertEqual(state["ux36_cloud_status"],"Salvo em espaço privado")

    def test_network_failure_and_generation_conflict_do_not_claim_saved(self):
        from unittest.mock import Mock,patch
        import continuity_ui
        from private_continuity_store import StorageUnavailable,StorageConflict
        for failure in (StorageUnavailable("offline"),StorageConflict("generation")):
            with self.subTest(failure=type(failure).__name__):
                state={"advisor_plan":deepcopy(self.plan),
                       "ux502_interests":deepcopy(self.interests),
                       "ux36_cloud_generation":7,"ux36_cloud_dirty":True}
                storage=Mock()
                storage.save.side_effect=failure
                with patch.object(continuity_ui.st,"session_state",state), \
                     patch.object(continuity_ui,"_private_store",return_value=storage):
                    with self.assertRaises(type(failure)):
                        continuity_ui.save_private_now(self.plan,self.catalog)
                self.assertTrue(state["ux36_cloud_dirty"])
                self.assertNotIn("ux502_private_saved_revision",state)
                self.assertNotIn("Salvo",state.get("ux36_cloud_status",""))
                self.assertEqual(state["ux36_cloud_generation"],7)

    def test_restore_private_recovers_wishes_only_after_validated_load(self):
        from unittest.mock import Mock,patch
        import continuity_ui
        archive=make_archive(self.plan,self.catalog,destination_interests=self.interests)
        storage=Mock()
        storage.load.return_value=(export_archive(archive,self.catalog),23)
        state={}
        with patch.object(continuity_ui.st,"session_state",state), \
             patch.object(continuity_ui,"_private_store",return_value=storage), \
             patch.object(continuity_ui,"sync_legacy_view"):
            continuity_ui.restore_private_on_start(self.catalog)
        self.assertEqual(state["ux502_interests"],self.interests)
        self.assertEqual(state["ux502_private_saved_revision"],self.interests["revision"])
        self.assertEqual(state["ux36_cloud_generation"],23)
        self.assertFalse(state["ux36_cloud_dirty"])
        self.assertEqual(state["advisor_plan"],self.plan)

    def test_ui_shows_saved_only_after_storage_confirmation(self):
        from unittest.mock import Mock,patch
        import continuity_ui
        from private_continuity_store import StorageConflict
        app=AppTest.from_file(str(ROOT/"app.py"),default_timeout=120).run()
        open_public(app,"Explorar","Minha lista")
        app.session_state["ux502_interests"]=deepcopy(self.interests)
        fake=Mock()
        fake.load.return_value=None  # Initial read confirms no object; conflict simulates a competing create.
        fake.save.side_effect=StorageConflict("stale")
        with patch.object(continuity_ui,"_private_store",return_value=fake), \
             patch("ux502_destination_interests_ui.st.download_button") as download, \
             patch("ux502_destination_interests_ui.st.file_uploader") as upload:
            app.run()
            # Check rendered controls, not just session keys.
            self.assertFalse(any(c.kwargs.get("key")=="ux502_download"
                                 for c in download.call_args_list))
            self.assertFalse(any(c.kwargs.get("key")=="ux502_upload"
                                 for c in upload.call_args_list))
            self.assertFalse(any("Lista salva no armazenamento privado" in x.value for x in app.success))
            app.button(key="ux502_cloud_save").click().run()
        self.assertFalse(any("Lista salva no armazenamento privado" in x.value for x in app.success))
        self.assertTrue(app.session_state.get("ux36_cloud_dirty",False))
        with patch.object(continuity_ui,"_private_store",return_value=fake), \
             patch("ux502_destination_interests_ui.st.download_button") as download:
            app.run()
            self.assertTrue(any(c.kwargs.get("key")=="ux502_download"
                                for c in download.call_args_list))
        fake.save.side_effect=None
        fake.save.return_value=8
        with patch.object(continuity_ui,"_private_store",return_value=fake):
            app.button(key="ux502_cloud_save").click().run()
        self.assertFalse(app.exception,[x.message for x in app.exception])
        self.assertEqual(app.session_state["ux502_private_saved_revision"],self.interests["revision"])
        self.assertFalse(app.session_state["ux36_cloud_dirty"])
        self.assertEqual(app.session_state["ux502_status"], "Salvo no armazenamento privado")


    def test_local_export_is_reachable_when_store_unavailable(self):
        from unittest.mock import patch
        import continuity_ui
        app=AppTest.from_file(str(ROOT/"app.py"),default_timeout=120).run()
        open_public(app,"Explorar","Minha lista")
        app.session_state["ux502_interests"]=deepcopy(self.interests)
        with patch.object(continuity_ui,"_private_store",return_value=None), \
             patch("ux502_destination_interests_ui.st.download_button") as download:
            app.run()
            self.assertFalse(app.exception,[x.message for x in app.exception])
            self.assertTrue(any(c.kwargs.get("key")=="ux502_download"
                                for c in download.call_args_list))

    def test_legacy_wishlist_import_is_available_on_demand(self):
        from unittest.mock import Mock,patch
        import continuity_ui
        app=AppTest.from_file(str(ROOT/"app.py"),default_timeout=120).run()
        open_public(app,"Explorar","Minha lista")
        app.session_state["ux502_interests"]=deepcopy(self.interests)
        store=Mock()
        with patch.object(continuity_ui,"_private_store",return_value=store):
            app.run()
            self.assertFalse(app.exception,[x.message for x in app.exception])
            with patch("ux502_destination_interests_ui.st.file_uploader") as uploader:
                app.checkbox(key="ux502_legacy_import_open").check().run()
                self.assertFalse(app.exception,[x.message for x in app.exception])
                self.assertTrue(any(c.kwargs.get("key")=="ux502_upload"
                                    for c in uploader.call_args_list))
            self.assertTrue(app.session_state["ux502_legacy_import_open"])


if __name__=="__main__":
    unittest.main()
