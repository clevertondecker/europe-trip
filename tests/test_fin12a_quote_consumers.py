"""FIN12A: private quote consumers use authoritative reads, never cached prices."""
from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch

from private_continuity_store import StorageConflict, StorageUnavailable
from quote_research_model import empty_collection, new_quote, upsert_quote
from tests.test_fin08_reserve_replay import fixture
from attractions_model import load_attractions
from financial_adoption_model import adopt_private_quote, decisions
import quote_research_ui as ui


class Fin12QuoteConsumerTests(TestCase):
    def setUp(self):
        self.plan=fixture()
        self.plan["assignments"]={"2027-10-09":"basel"}
        self.catalog=load_attractions()
        q=new_quote(self.plan["plan_id"],"Basel admission","ticket","12.50","CHF","person",
            city_id="basel",quantity=2,travelers=2,start_date="2027-10-09",end_date="2027-10-09",
            source_url="https://example.org/ticket",researched_at="2026-11-16",
            binding={"destination_id":"basel","attraction_id":"basel_munster",
                     "documented_free":False,"conditions":"Adult admission"})
        self.collection=upsert_quote(empty_collection(),q)
        self.quote=self.collection["quotes"][0]
        self.state={"rec03a_identity":"test-owner","advisor_plan":self.plan,
                    "ux38_quotes":deepcopy(self.collection),"ux38_generation":9}
        adopt_private_quote(self.state,self.plan,self.catalog,self.collection,self.quote["id"],
                            self.quote["binding_revision"],confirmed=True)

    def test_projection_reads_only_live_pointers(self):
        records=decisions(self.state,self.plan)
        with patch.object(ui,"read_current_private_quotes",return_value=self.collection) as read:
            self.assertIsNone(ui.projection_quote_collection({}))
            invalid=deepcopy(records)
            invalid["private_quotes"][0]["invalidated"]=True
            self.assertIsNone(ui.projection_quote_collection(invalid))
            read.assert_not_called()
            self.assertEqual(ui.projection_quote_collection(records),self.collection)
            read.assert_called_once_with()

    def test_authoritative_read_never_falls_back_to_session(self):
        with patch.object(ui.st,"session_state",self.state), patch.object(ui,"_store",return_value=object()),                 patch.object(ui,"cloud_load",side_effect=StorageUnavailable("unavailable")):
            self.assertIsNone(ui.read_current_private_quotes())
            self.assertEqual(self.state["ux38_quotes"],self.collection)
        with patch.object(ui.st,"session_state",self.state), patch.object(ui,"_store",return_value=object()),                 patch.object(ui,"cloud_load",return_value=(empty_collection(),None)):
            self.assertEqual(ui.read_current_private_quotes(),empty_collection())

    def test_cas_conflict_preserves_collection_and_adoption(self):
        before=deepcopy(self.state)
        candidate=upsert_quote(self.collection,{**self.quote,"amount":"19"})
        with patch.object(ui.st,"session_state",self.state), patch.object(ui,"_quote_context"),                 patch.object(ui,"cloud_save",side_effect=StorageConflict("conflict")):
            with self.assertRaises(StorageConflict):
                ui._persist(object(),candidate)
        self.assertEqual(self.state,before)
        with patch.object(ui.st,"session_state",self.state), patch.object(ui,"_quote_context"),                 patch.object(ui,"cloud_save",return_value=10):
            ui._persist(object(),candidate)
        self.assertEqual(self.state["ux38_generation"],10)
        self.assertEqual(self.state["ux38_quotes"],candidate)
        self.assertTrue(decisions(self.state,self.plan)["private_quotes"][0]["invalidated"])

    def test_service_options_follow_selected_dated_occurrences(self):
        options=ui._bound_service_options(self.plan,self.catalog,None)
        self.assertIn(("ticket","basel","basel_munster","2027-10-09"),options)
        self.assertIn(("rail","basel","outbound","2027-10-09"),options)
        self.assertIn(("rail","basel","inbound","2027-10-09"),options)
        self.assertFalse(ui._bound_service_options({**self.plan,"assignments":{}},self.catalog,None))
