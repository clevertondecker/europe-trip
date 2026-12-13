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

    def test_invalid_candidate_cannot_replace_adopted_decision(self):
        args=dict(base_id=self.plan["base_city"],window=housing_window(self.plan),
                  scenario_id=self.plan["budget_scenario"],groceries_eur_day=20)
        adopt_food(self.state,self.plan,fx=6.7,**args)
        before=deepcopy(self.state)
        with self.assertRaises(ValueError):
            adopt_food(self.state,self.plan,fx=1001.,**args)
        self.assertEqual(self.state,before)
        self.assertEqual(export_financial_decisions(self.state,self.plan)["records"]["food"]["eur_fx"],6.7)
        broken={**self.housing,"eur_fx":1001.}
        with self.assertRaises(ValueError):
            adopt_housing(self.state,self.plan,broken,self.tax)
        self.assertEqual(self.state,before)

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


class FinancialReviewNavigationTests(unittest.TestCase):
    def test_stale_simulation_mode_does_not_reuse_other_scope(self):
        from financial_review_handoff import enter_simulations
        from financial_quote_handoff import remember_simulation,SIM_DRAFT
        plan=consumer_fixture(load_attractions())
        state={"rec03a_identity":"owner-fixture","advisor_plan":deepcopy(plan)}
        enter_simulations(state,plan)
        state["unified_flight_extra"]=500
        remember_simulation(state,plan,plan["base_city"],plan["total_days"]-plan["italy_days"],True)
        enter_simulations(state,plan)
        self.assertEqual(state["unified_flight_extra"],500)
        changed={**plan,"base_city":"strasbourg"}
        enter_simulations(state,changed)
        self.assertNotIn(SIM_DRAFT,state)
        self.assertNotIn("unified_flight_extra",state)
        self.assertEqual(state["scenario_base_selected"],"strasbourg")
        self.assertEqual(decisions(state,changed),{})

    def test_valid_rec04_handoff_after_scope_change_preserves_candidate(self):
        from financial_review_handoff import enter_simulations
        from financial_quote_handoff import remember_simulation,SIM_DRAFT
        from rec04_simulation_handoff import request_simulation,apply_simulation_request,valid_context
        plan=consumer_fixture(load_attractions())
        state={"rec03a_identity":"owner-fixture","advisor_plan":deepcopy(plan),"rec03a_scope":("old",)}
        enter_simulations(state,plan)
        state["unified_flight_extra"]=500
        remember_simulation(state,plan,plan["base_city"],plan["total_days"]-plan["italy_days"],True)
        changed={**plan,"base_city":"strasbourg"}
        state["advisor_plan"]=deepcopy(changed)
        state["rec03a_scope"]=("new",)
        request_simulation(state,"mulhouse")
        self.assertTrue(apply_simulation_request(state))
        enter_simulations(state,changed)
        self.assertEqual(state["scenario_base_selected"],"mulhouse")
        self.assertEqual(valid_context(state)["city_id"],"mulhouse")
        self.assertNotIn(SIM_DRAFT,state)
        self.assertNotIn("unified_flight_extra",state)
        self.assertEqual(state["advisor_plan"],changed)

    def test_food_review_fx_survives_widget_cleanup_in_same_draft(self):
        from financial_review_handoff import enter_simulations
        from financial_quote_handoff import remember_simulation,restore_simulation
        plan=consumer_fixture(load_attractions())
        state={"rec03a_identity":"owner-fixture","advisor_plan":deepcopy(plan)}
        enter_simulations(state,plan)
        state.update(fin06b1_review_fx=6.7,fin06b1_food_fx=7.15)
        remember_simulation(state,plan,plan["base_city"],plan["total_days"]-plan["italy_days"],True)
        state.pop("fin06b1_food_fx")
        restore_simulation(state,plan)
        self.assertEqual(state["fin06b1_food_fx"],7.15)
        self.assertEqual(state["fin06b1_review_fx"],6.7)
        self.assertEqual(decisions(state,plan),{})

    def test_review_starts_current_context_without_adopting(self):
        from financial_review_handoff import request_review, apply_review, review_focus
        plan=consumer_fixture(load_attractions())
        state={"rec03a_identity":"owner-fixture","advisor_plan":deepcopy(plan)}
        request_review(state,plan,"italy")
        self.assertIsNone(apply_review(state,plan))
        self.assertEqual(state["ux_mode_value"],"Simulação")
        self.assertEqual(state["scenario_base_selected"],plan["base_city"])
        self.assertEqual(state["ux_days_value"],plan["total_days"]-plan["italy_days"])
        self.assertEqual(review_focus(state,plan),"italy")
        from financial_review_handoff import (STAGE_WIDGET, LAST_STAGE, restore_review_stage,
            remember_review_stage)
        self.assertEqual(state[STAGE_WIDGET],"Itália")
        state[STAGE_WIDGET]="Geral"
        remember_review_stage(state)
        self.assertIsNone(apply_review(state,plan))
        self.assertEqual(restore_review_stage(state),"Geral")
        state.pop(STAGE_WIDGET)
        self.assertEqual(restore_review_stage(state),"Geral")
        self.assertEqual(state[LAST_STAGE],"Geral")
        self.assertFalse(state["fin06b_inherit_italy"])
        self.assertEqual(decisions(state,plan),{})
        self.assertEqual(state["advisor_plan"],plan)

    def test_existing_alternative_is_preserved_until_confirmed_reset(self):
        from financial_review_handoff import request_review,apply_review,confirm_reset,cancel_review
        from financial_quote_handoff import remember_simulation,SIM_DRAFT
        plan=consumer_fixture(load_attractions())
        state={"rec03a_identity":"owner-fixture","advisor_plan":deepcopy(plan),
               "ux_mode_value":"Simulação","scenario_base_selected":"strasbourg","ux_days_value":55,
               "unified_flight_extra":500}
        adopt_food(state,plan,base_id=plan["base_city"],window=housing_window(plan),
                   scenario_id=plan["budget_scenario"],fx=6.7,groceries_eur_day=20)
        before=decisions(state,plan)
        remember_simulation(state,plan,"strasbourg",55,True)
        draft=deepcopy(state[SIM_DRAFT])
        request_review(state,plan,"food")
        self.assertEqual(apply_review(state,plan),"food")
        self.assertEqual(state[SIM_DRAFT],draft)
        self.assertEqual(state["unified_flight_extra"],500)
        cancel_review(state)
        self.assertIsNone(apply_review(state,plan))
        request_review(state,plan,"food")
        confirm_reset(state,plan,"food")
        self.assertIsNone(apply_review(state,plan))
        self.assertNotIn(SIM_DRAFT,state)
        self.assertNotIn("unified_flight_extra",state)
        self.assertEqual(decisions(state,plan),before)
        self.assertEqual(state["advisor_plan"],plan)

    def test_first_simulation_consults_then_edits_and_reset_preserves_decisions(self):
        from pathlib import Path
        from streamlit.testing.v1 import AppTest
        from decimal import Decimal
        root=Path(__file__).resolve().parents[1]
        app=AppTest.from_file(str(root/"app.py"),default_timeout=120).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        plan=deepcopy(app.session_state["advisor_plan"])
        app.button(key="ux64_sidebar_nav_2").click().run()
        app.segmented_control(key="ux64_public_task").set_value("Simulações").run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertFalse(app.checkbox(key="ux127_custom_simulation").value)
        self.assertTrue(app.slider(key="unified_stay").disabled)
        self.assertEqual(app.session_state["advisor_plan"],plan)
        self.assertNotIn("fin05d_simulation_draft",app.session_state)
        app.checkbox(key="ux127_custom_simulation").check().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertFalse(app.slider(key="unified_stay").disabled)
        def totals():
            return {m.label:m.value for m in app.metric}
        self.assertEqual(totals()["Subtotal das despesas consideradas"],totals()["Subtotal parcial · roteiro atual"])
        baseline=totals()["Subtotal das despesas consideradas"]
        app.number_input(key="unified_flight_extra").set_value(500).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertNotEqual(totals()["Subtotal das despesas consideradas"],baseline)
        app.button(key="fin06b1_reset_alternative").click().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(totals()["Subtotal das despesas consideradas"],baseline)
        self.assertEqual(app.session_state["advisor_plan"],plan)
        self.assertEqual(decisions(app.session_state,plan),{})
        app.checkbox(key="ux127_custom_simulation").uncheck().run()
        self.assertTrue(app.slider(key="unified_stay").disabled)

    def test_decision_cards_use_existing_projection_and_navigation(self):
        from streamlit.testing.v1 import AppTest
        plan=consumer_fixture(load_attractions())
        source="""
import streamlit as st
from budget_sections_ui import render_budget_summary
from data_model import load_data
render_budget_summary(load_data(),st.session_state["test_plan"],False)
"""
        app=AppTest.from_string(source,default_timeout=120)
        app.session_state["test_plan"]=deepcopy(plan)
        app.session_state["rec03a_identity"]="owner-fixture"
        app.run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(app.button(key="fin06b1_card_food").label,"Personalizar consumo")
        app.button(key="fin06b1_card_food").click().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(app.session_state["ux_section"],"Simulações")
        self.assertEqual(app.session_state["fin06b1_review_request"]["kind"],"food")
        self.assertEqual(app.session_state["test_plan"],plan)
        self.assertEqual(decisions(app.session_state,plan),{})


if __name__ == "__main__":
    unittest.main()
