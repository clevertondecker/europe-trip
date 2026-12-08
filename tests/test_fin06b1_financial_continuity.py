"""FIN06B1 private continuity: synthetic inputs; no real remote operations."""
import json
import unittest
from copy import deepcopy
from unittest.mock import Mock, patch

from attractions_model import load_attractions
from continuity_archive_model import (make_archive, export_archive, import_archive,
    preview_restore, confirm_restore, persisted_data_fingerprint)
from financial_adoption_archive import (export_financial_decisions, restore_financial_records,
    publish_restored)
from financial_adoption_model import (adopt_housing, adopt_italy, adopt_food, adopt_fare,
    decisions, remove_adoption, resolve_adoptions)
from data_model import load_data, get_scenario
from rec08_economic_comparison_model import housing_window
from route_budget_model import current_itinerary_projection
from tools.audit_fin06a_financial_traceability import consumer_fixture
from itinerary_flow_model import add_undated_choices, FRANCE_STAGE
from unified_budget import resolve_french_budget
from tests.test_fin06b_financial_adoption import housing_fixture, italy_fixture
from private_continuity_store import StorageUnavailable
import continuity_ui as ui


class FinancialContinuityTests(unittest.TestCase):
    def setUp(self):
        self.catalog = load_attractions()
        self.plan = consumer_fixture(self.catalog)
        self.data = load_data()
        self.tax = resolve_french_budget(get_scenario(self.data,self.plan["budget_scenario"]),False)["reference_tax_provision_brl"]
        self.state = {"rec03a_identity":"owner-fixture","advisor_plan":self.plan}
        self.housing = housing_fixture(self.plan)

    def adopt_all(self):
        adopt_housing(self.state,self.plan,self.housing,self.tax)
        adopt_italy(self.state,self.plan,italy_fixture(self.plan))
        adopt_food(self.state,self.plan,base_id=self.plan["base_city"],window=housing_window(self.plan),
                   scenario_id=self.plan["budget_scenario"],fx=6.7,groceries_eur_day=20)
        self.plan = add_undated_choices(self.plan,self.catalog,["colmar"],FRANCE_STAGE)
        self.state["advisor_plan"] = self.plan
        refs = self.project(self.state,self.plan)["destination_details"]["colmar"]["directional_references"]
        adopt_fare(self.state,self.plan,"colmar",{"outbound":refs["outbound"]["references"][0],"inbound":None})

    def project(self,state,plan):
        return current_itinerary_projection(self.data,False,plan,catalog=self.catalog,
                                           adoptions=decisions(state,plan))

    def archive(self):
        return make_archive(self.plan,self.catalog,
            financial_adoptions=export_financial_decisions(self.state,self.plan))

    def test_four_categories_roundtrip_input_only_and_parity(self):
        self.adopt_all()
        original = self.project(self.state,self.plan)
        archive = self.archive()
        recovered = import_archive(export_archive(archive,self.catalog),self.catalog)
        records = recovered["financial_adoptions"]["records"]
        self.assertEqual(set(records),{"housing","italy","food","fares"})
        self.assertNotIn("value",records["housing"])
        self.assertNotIn("value",records["italy"])
        self.assertNotIn("owner-fixture",json.dumps(records))
        fresh = {"rec03a_identity":"owner-fixture"}
        publish_restored(fresh,self.plan,restore_financial_records(recovered["financial_adoptions"],self.plan))
        self.assertEqual(export_financial_decisions(fresh,self.plan),archive["financial_adoptions"])
        with patch("financial_quote_handoff.load_housing_references",return_value=({},[self.housing["row"]])):
            after = self.project(fresh,self.plan)
        self.assertEqual(after["partial_total_brl"],original["partial_total_brl"])
        self.assertEqual(after["deposit_brl"],original["deposit_brl"])
        self.assertEqual(after["known_outings_brl"],original["known_outings_brl"])
        self.assertEqual(sum(r["amount_brl"] for r in after["rows"]),after["partial_total_brl"])
        self.assertEqual(decisions(fresh,{**self.plan,"plan_id":"trip-other"}),{})

    def test_incompatible_scope_preserved_without_source_lookup(self):
        self.adopt_all()
        changed = {**self.plan,"base_city":"strasbourg"}
        section = export_financial_decisions(self.state,changed)
        fresh = {"rec03a_identity":"owner-fixture"}
        publish_restored(fresh,changed,restore_financial_records(section,changed))
        with patch("financial_quote_handoff.load_housing_references",side_effect=AssertionError("must not read incompatible source")):
            active,status = resolve_adoptions(changed,decisions(fresh,changed),self.tax)
        self.assertEqual(status["housing"]["state"],"review")
        self.assertEqual(status["food"]["state"],"review")
        self.assertNotIn("housing",active)
        self.assertIn("italy",active)
        self.assertEqual(export_financial_decisions(fresh,changed),section)

    def test_legacy_backup_migration_preview_loss_and_stale_guard(self):
        self.adopt_all()
        current = self.archive()
        old = deepcopy(current)
        old["schema_version"] = 1
        old.pop("financial_adoptions")
        incoming = import_archive(json.dumps(old).encode(),self.catalog)
        self.assertEqual(incoming["schema_version"],2)
        self.assertEqual(incoming["financial_adoptions"]["records"],{})
        preview = preview_restore(self.plan,incoming,self.catalog,current_archive=current)
        self.assertEqual(set(preview["financial_changes"]["removed"]),{"housing","italy","food","fare:colmar"})
        self.assertEqual(confirm_restore(self.plan,incoming,preview,self.catalog,confirmed=False),self.plan)
        remove_adoption(self.state,self.plan,"food")
        self.assertNotEqual(persisted_data_fingerprint(current),persisted_data_fingerprint(self.archive()))
        with self.assertRaises(ValueError):
            confirm_restore(self.plan,incoming,preview,self.catalog,confirmed=True,current_archive=self.archive())
        malformed = deepcopy(current)
        malformed.pop("financial_adoptions")
        with self.assertRaises(ValueError):
            import_archive(json.dumps(malformed).encode(),self.catalog)

    def test_reject_invalid_values_and_unrecognized_source(self):
        self.adopt_all()
        archive = self.archive()
        broken = deepcopy(archive)
        broken["financial_adoptions"]["records"]["housing"]["inputs"]["eur_fx"] = True
        with self.assertRaises(ValueError):
            import_archive(json.dumps(broken).encode(),self.catalog)
        fresh = {"rec03a_identity":"owner-fixture"}
        publish_restored(fresh,self.plan,restore_financial_records(archive["financial_adoptions"],self.plan))
        with patch("financial_quote_handoff.load_housing_references",return_value=({},[])):
            active,status = resolve_adoptions(self.plan,decisions(fresh,self.plan),self.tax)
        self.assertNotIn("housing",active)
        self.assertEqual(status["housing"]["state"],"review")

    def test_private_save_and_restore_new_session_and_read_failure(self):
        adopt_food(self.state,self.plan,base_id=self.plan["base_city"],window=housing_window(self.plan),
                   scenario_id=self.plan["budget_scenario"],fx=6.7,groceries_eur_day=20)
        store=Mock()
        store.save.return_value=12
        with patch.object(ui.st,"session_state",self.state),patch.object(ui,"_private_store",return_value=store):
            ui.save_private_now(self.plan,self.catalog)
            self.assertTrue(ui.resolve_private_status(self.plan,self.catalog,store_available=True)["saved"])
        raw=store.save.call_args.args[0]
        store.load.return_value=(raw,12)
        fresh={"rec03a_identity":"owner-fixture"}
        with patch.object(ui.st,"session_state",fresh),patch.object(ui,"_private_store",return_value=store),patch.object(ui,"sync_legacy_view"):
            ui.restore_private_on_start(self.catalog)
            self.assertTrue(ui.resolve_private_status(fresh["advisor_plan"],self.catalog,store_available=True)["saved"])
            self.assertEqual(self.project(fresh,fresh["advisor_plan"])["partial_total_brl"],self.project(self.state,self.plan)["partial_total_brl"])
            remove_adoption(fresh,fresh["advisor_plan"],"food")
            self.assertFalse(ui.resolve_private_status(fresh["advisor_plan"],self.catalog,store_available=True)["saved"])
        invalid={"rec03a_identity":"owner-fixture","advisor_plan":self.plan}
        store.load.return_value=(b"{}",13)
        with patch.object(ui.st,"session_state",invalid),patch.object(ui,"_private_store",return_value=store):
            ui.restore_private_on_start(self.catalog)
            with self.assertRaises(StorageUnavailable):
                ui.save_private_now(self.plan,self.catalog)
        self.assertEqual(store.save.call_count,1)


if __name__ == "__main__":
    unittest.main()
