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

    def test_adoption_description_does_not_infer_deletion_from_unavailable_read(self):
        record=decisions(self.state,self.plan)["private_quotes"][0]
        before=deepcopy(self.state)
        self.assertIn("Não foi possível verificar",ui.private_adoption_description(record,None))
        self.assertIn("ausente",ui.private_adoption_description(record,empty_collection()))
        changed=upsert_quote(self.collection,{**self.quote,"amount":"19"})
        self.assertIn("revisão incompatível",ui.private_adoption_description(record,changed))
        self.assertIn("a revisar",ui.private_adoption_description(record,self.collection))
        report={"private_quote_status":{self.quote["id"]:{"state":"adopted"}}}
        self.assertIn("ativa e compatível",ui.private_adoption_description(record,self.collection,report))
        self.assertIn("invalidada",ui.private_adoption_description({**record,"invalidated":True},None))
        self.assertEqual(self.state,before)

    def test_failed_refresh_blocks_persist_even_if_called_directly(self):
        self.state["ux38_refresh_failed"]=True
        before=deepcopy(self.state)
        with patch.object(ui.st,"session_state",self.state), patch.object(ui,"_quote_context"), \
                patch.object(ui,"cloud_save") as save:
            with self.assertRaises(StorageConflict):
                ui._persist(object(),self.collection)
            save.assert_not_called()
        self.assertEqual(self.state,before)

    def test_service_options_follow_selected_dated_occurrences(self):
        options=ui._bound_service_options(self.plan,self.catalog,None)
        self.assertIn(("ticket","basel","basel_munster","2027-10-09"),options)
        self.assertIn(("rail","basel","outbound","2027-10-09"),options)
        self.assertIn(("rail","basel","inbound","2027-10-09"),options)
        self.assertFalse(ui._bound_service_options({**self.plan,"assignments":{}},self.catalog,None))


    def test_directional_private_and_historical_choices_replace_each_other(self):
        from financial_adoption_model import adopt_fare, remove_private_quote_adoption
        from financial_adoption_archive import archive_records
        from log01d_fare_planning_model import itinerary_fare_references
        from financial_adoption_model import resolve_private_quote_adoptions
        rail=new_quote(self.plan["plan_id"],"Basel outbound","intercity_train","25","CHF","person_oneway",
            city_id="basel",quantity=2,travelers=2,start_date="2027-10-09",end_date="2027-10-09",
            source_url="https://example.org/train",researched_at="2026-11-16",
            binding={"origin_id":self.plan["base_city"],"destination_id":"basel","direction":"outbound",
                     "fare_class":"second","conditions":"Adult ordinary fare"})
        collection=upsert_quote(self.collection,rail)
        rail=collection["quotes"][-1]
        historical={"couple_eur":42,"source_url":"https://example.org/fare","observed_date":"2026-10-09",
                    "checked_at":"2026-10-09","basis":"historical_from","conditions":"Indicative",
                    "eligibility_verified":False}
        ref={"kind":"independent","status":"partial","outbound":{"references":[historical]},
             "inbound":{"references":[historical]}}
        with patch("log01d_fare_planning_model.itinerary_fare_references",return_value={"basel":ref}):
            adopt_fare(self.state,self.plan,"basel",{"outbound":historical,"inbound":historical})
            adopt_private_quote(self.state,self.plan,self.catalog,collection,rail["id"],
                                rail["binding_revision"],confirmed=True)
            records=decisions(self.state,self.plan)
            self.assertIsNone(records["fares"]["basel"]["choices"]["outbound"])
            self.assertEqual(records["fares"]["basel"]["choices"]["inbound"],historical)
            self.assertIn((rail["id"],rail["binding_revision"]),
                resolve_private_quote_adoptions(self.plan,records,collection,self.catalog)[0])
            remove_private_quote_adoption(self.state,self.plan,rail["id"])
            self.assertIsNone(decisions(self.state,self.plan)["fares"]["basel"]["choices"]["outbound"])
            adopt_private_quote(self.state,self.plan,self.catalog,collection,rail["id"],
                                rail["binding_revision"],confirmed=True)
            adopt_fare(self.state,self.plan,"basel",{"outbound":historical,"inbound":historical})
            records=decisions(self.state,self.plan)
            self.assertNotIn((rail["id"],rail["binding_revision"]),
                resolve_private_quote_adoptions(self.plan,records,collection,self.catalog)[0])
            self.assertIn((self.quote["id"],self.quote["binding_revision"]),
                resolve_private_quote_adoptions(self.plan,records,collection,self.catalog)[0])
            archive_records(records,self.plan)

    def test_duration_and_direct_projection_agree_on_adopted_quote(self):
        from italy_housing_model import current_duration_rows
        from data_model import load_data
        from route_budget_model import grounded_itinerary_projection
        plan={**self.plan,"vacation_days":30}
        records=decisions(self.state,plan)
        data=load_data()
        direct=grounded_itinerary_projection(data,False,plan,adoptions=records,
            private_quote_collection=self.collection)
        rows=current_duration_rows(data,False,plan,6.3,7.1,adoptions=records,
            private_quote_collection=self.collection)
        current=next(r["report"] for r in rows if r["total_days"]==plan["total_days"])
        self.assertEqual(current,direct)
        self.assertEqual(current["private_quote_status"][self.quote["id"]]["state"],"adopted")

    def test_confirmation_rechecks_quote_revision_without_mutating_on_stale_review(self):
        from data_model import load_data
        from financial_comparison_model import review_itinerary_change
        from ux45_outing_contract import remove_outing
        import planning_session
        candidate,_=remove_outing(self.plan,self.catalog,"basel",confirmed=True)
        data=load_data()
        review=review_itinerary_change(data,False,self.plan,candidate,identity="test-owner",
            adoptions=decisions(self.state,self.plan),private_quote_collection=self.collection)
        before=deepcopy(self.state)
        changed=upsert_quote(self.collection,{**self.quote,"amount":"99"})
        with patch.object(planning_session.st,"session_state",self.state), \
                patch.object(planning_session,"bootstrap",return_value=self.plan), \
                patch.object(planning_session,"sync_legacy_view"), \
                patch.object(ui,"read_current_private_quotes",return_value=changed):
            self.assertIsNone(planning_session.confirm_financial_review(
                data,False,review,candidate,confirmed=False))
            self.assertEqual(self.state,before)
            with self.assertRaises(ValueError):
                planning_session.confirm_financial_review(data,False,review,candidate,confirmed=True)
            self.assertEqual(self.state,before)
        with patch.object(planning_session.st,"session_state",self.state), \
                patch.object(planning_session,"bootstrap",return_value=self.plan), \
                patch.object(planning_session,"sync_legacy_view"), \
                patch.object(ui,"read_current_private_quotes",return_value=self.collection):
            confirmed=planning_session.confirm_financial_review(data,False,review,candidate,confirmed=True)
        self.assertEqual(confirmed["after"],review["after"])
        self.assertTrue(decisions(self.state,candidate)["private_quotes"][0]["invalidated"])


    def test_adjacent_city_invalidates_independent_quote_without_blocking_budget(self):
        from financial_adoption_model import reconcile_fare_adoptions, resolve_private_quote_adoptions
        from quote_research_model import bound_occurrence
        from route_budget_model import grounded_itinerary_projection
        from data_model import load_data
        changed={**self.plan,"assignments":{**self.plan["assignments"],"2027-10-10":"interlaken"}}
        with self.assertRaises(ValueError):
            bound_occurrence(self.quote,changed,self.catalog)
        self.assertNotIn(("ticket","basel","basel_munster","2027-10-09"),
                         ui._bound_service_options(changed,self.catalog,None))
        records=decisions(self.state,self.plan)
        self.assertFalse(resolve_private_quote_adoptions(changed,records,self.collection,self.catalog)[0])
        revoked=reconcile_fare_adoptions(self.plan,changed,records,catalog=self.catalog)
        self.assertTrue(revoked["private_quotes"][0]["invalidated"])
        self.assertFalse(resolve_private_quote_adoptions(self.plan,revoked,self.collection,self.catalog)[0])
        report=grounded_itinerary_projection(load_data(),False,changed,adoptions=records,
                                             private_quote_collection=self.collection)
        self.assertTrue(report["available"])
        self.assertEqual(report["private_quote_status"][self.quote["id"]]["state"],"review")
