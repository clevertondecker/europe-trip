"""FIN06C3: public context stays separate from adopted expenses."""
import unittest
from copy import deepcopy
from data_model import load_data, general_expense_references
from dq21_travel_model import airfare_research_context
from italy_housing_model import load_italy_housing, prepare_fin03b_inputs
from italy_honeymoon_model import load_honeymoon, flexible_proposal_snapshot, italy_budget_preview, ticket_sample, AIRPORT_TICKET_IDS


class TripExpensesTests(unittest.TestCase):
    def test_context_does_not_certify_fares_or_change_provisions(self):
        air=airfare_research_context()
        self.assertIsNone(air["complete_couple_total_brl"])
        self.assertFalse(air["eligible_for_simulation"])
        self.assertTrue(all(r["unit"]=="person_roundtrip" for r in air["observations"]))
        data=load_data()
        old=deepcopy(data["budget_scenarios"])
        rows=general_expense_references(data)
        self.assertEqual(data["budget_scenarios"],old)
        self.assertTrue(any(r["amount"] is None for r in rows))
        bad=deepcopy(data)
        bad["general_expense_references"][0]["amount"]=True
        with self.assertRaises(ValueError):
            general_expense_references(bad)

    def test_menu_units_and_revised_comfort_profile(self):
        h=load_italy_housing()
        historical = [p for p in h["properties"] if any(o["status"] != "dated_stay_context" for o in p["offers"])]
        contextual = [p for p in h["properties"] if any(o["status"] == "dated_stay_context" for o in p["offers"])]
        new_indicative = {"vesuvio_weekend_napoli", "vesuvio_decumani_charme", "vesuvio_design_ata"}
        self.assertEqual(len([p for p in historical if p["id"] not in new_indicative]),31)
        self.assertEqual({p["id"] for p in historical if p["id"] in new_indicative},new_indicative)
        self.assertEqual(len(contextual),21)
        self.assertEqual(len(h["properties"]),54)
        self.assertTrue(all(o["nightly_eur_min"] is None and o["nightly_eur_max"] is None
                            for p in contextual for o in p["offers"] if o["status"] == "dated_stay_context"))
        self.assertTrue({"quodlibet_rome", "marina_mergellina", "medea_naples"} <= {p["id"] for p in h["properties"]})
        menu=next(x for x in h["food_evidence"] if x["name"]=="Enjoy Bistrot")
        self.assertIn(("person_cover",2.5),[(i["unit"],i["eur"]) for i in menu["items"]])
        self.assertIn(("shared_bottle",3),[(i["unit"],i["eur"]) for i in menu["items"]])
        self.assertEqual(sum(next(p for p in h["food_profiles"] if p["id"]=="balanced")[k] for k in ("breakfast_per_couple","lunch_per_couple","dinner_per_couple","snacks_drinks_per_couple")),142.05)

    def test_exploratory_duration_uses_existing_fin03b_and_unknowns(self):
        h=load_italy_housing()
        p=load_honeymoon()
        food=next(p for p in h["food_profiles"] if p["id"]=="balanced")
        for italy,europe,rome in ((10,60,4),(12,60,4),(15,60,5),(15,55,5)):
            with self.subTest(italy=italy,europe=europe):
                snapshot=flexible_proposal_snapshot(p,"balanced",rome_nights=rome,
                    coast_nights=italy-1-rome,naples_nights=0,coast_base="maiori",reset_editorial=True)
                values=prepare_fin03b_inputs(snapshot,{},food,breakfasts_covered=0)
                sample=ticket_sample(p,"balanced",snapshot=snapshot,visits=[])
                allocations={r["id"]:"italy" for r in sample["items"] if r["id"] in AIRPORT_TICKET_IDS}
                preview=italy_budget_preview(p,"balanced",values,6.3,italy_days=italy,snapshot=snapshot,
                                             visits=[],airport_allocations=allocations)
                self.assertAlmostEqual(preview["components_eur"]["food_couple_per_day"],142.05*italy)
                self.assertIsNone(preview["replacement_brl"])
                self.assertFalse(preview["eligible"])
                self.assertIn(italy+europe,(70,72,75))


    def test_reference_examples_are_partial_and_reuse_fin03b(self):
        from italy_housing_model import researched_duration_examples
        h=load_italy_housing()
        p=load_honeymoon()
        before=deepcopy(h)
        rows=researched_duration_examples(p,h,6.3)
        self.assertEqual([(r["days"],r["europe_days"]) for r in rows],[(10,60),(12,60),(15,60),(15,55)])
        self.assertEqual(h,before)
        for row in rows:
            preview=row["preview"]
            self.assertTrue(row["reference_only"])
            self.assertIsNone(preview["replacement_brl"])
            self.assertIn("remaining_allowance",preview["missing_inputs"])
            self.assertEqual(row["breakfasts_included"],row["days"]-1)
            self.assertAlmostEqual(preview["components_eur"]["food_couple_per_day"],142.05*row["days"]-20*(row["days"]-1))
            self.assertAlmostEqual(preview["components_eur"]["rome_hotel_night"]+preview["components_eur"]["coast_hotel_night"],
                                   row["room_eur"]+row["fee_allowance_eur"])
            self.assertEqual(preview["airfare_covered_sample_eur"],0)
        self.assertEqual(rows[2]["preview"]["manual_plus_known_reference_eur"],rows[3]["preview"]["manual_plus_known_reference_eur"])
        self.assertAlmostEqual(rows[0]["preview"]["known_tickets_eur"],261.8)
        self.assertAlmostEqual(rows[0]["preview"]["manual_plus_known_reference_eur"],3274.3)
        self.assertAlmostEqual(rows[1]["preview"]["manual_plus_known_reference_eur"],3894.4)
        self.assertAlmostEqual(rows[2]["preview"]["manual_plus_known_reference_eur"],4804.55)

    def test_new_housing_context_not_promoted(self):
        from italy_housing_model import stay_reference, validate_italy_housing
        h=load_italy_housing()
        for ident in ("optimus_bb","villa_maria_minori"):
            prop=next(x for x in h["properties"] if x["id"]==ident)
            self.assertFalse(stay_reference(prop,prop["offers"][0],4,checkin="2027-09-09")["eligible_reference"])
        bad=deepcopy(h)
        bad["local_transport_evidence"].append(deepcopy(bad["local_transport_evidence"][0]))
        with self.assertRaises(ValueError):
            validate_italy_housing(bad)


    def test_september_air_calendar_and_leads_never_become_full_quote(self):
        air=airfare_research_context()
        row=next(r for r in air["observations"] if r["id"]=="lh_fln_fco_sep_14d")
        self.assertEqual((row["amount"],row["start"],row["duration_days"],row["end"]),(7810,"2027-09-22",14,None))
        self.assertEqual(len(air["itinerary_leads"]),3)
        self.assertTrue(all(r["complete_couple_total_brl"] is None for r in air["itinerary_leads"]))
        self.assertFalse(air["eligible_for_simulation"])

    def test_vatican_published_2027_tariff_only_if_selected(self):
        p=load_honeymoon()
        snap=flexible_proposal_snapshot(p,"balanced",rome_nights=4,coast_nights=5,
            naples_nights=0,coast_base="maiori",reset_editorial=True)
        empty=ticket_sample(p,"balanced",snapshot=snap,visits=[])
        chosen=ticket_sample(p,"balanced",snapshot=snap,visits=[{"destination_id":"italy_rome","attractions":["italy_rome__2"]}])
        self.assertNotIn("vatican_online",{r["id"] for r in empty["items"]})
        row=next(r for r in chosen["items"] if r["id"]=="vatican_online")
        self.assertEqual((row["couple_sample_eur"],row["effective_from"]),(54,"2027-01-01"))
        self.assertAlmostEqual(chosen["known_sample_subtotal_eur"]-empty["known_sample_subtotal_eur"],54)
        self.assertFalse(chosen["ticket_prices_valid_for_2027"])


    def test_airfare_manual_scope_and_unknowns(self):
        from dq21_travel_model import manual_airfare_delta, invalidate_airfare_handoff, AIRFARE_COST_FIELDS
        amounts=dict(zip(AIRFARE_COST_FIELDS,(7000,2000,8500,400,300)))
        partial=manual_airfare_delta({**amounts,"extra_baggage":None},16920,confirmed=True)
        self.assertIsNone(partial["delta_brl"])
        self.assertFalse(manual_airfare_delta(amounts,16920)["eligible"])
        result=manual_airfare_delta(amounts,16920,confirmed=True)
        self.assertEqual(result["complete_hypothesis_brl"],18200)
        self.assertEqual(result["delta_brl"],1280)
        self.assertFalse(result["quote_confirmed"])
        state={"unified_flight_extra":1280,"fin06c3_airfare_handoff":{"scope":"a","delta":1280}}
        self.assertFalse(invalidate_airfare_handoff(state,"a"))
        self.assertTrue(invalidate_airfare_handoff(state,"b"))
        self.assertEqual(state["unified_flight_extra"],0)
        state={"unified_flight_extra":500,"fin06c3_airfare_handoff":{"scope":"a","delta":1280}}
        self.assertFalse(invalidate_airfare_handoff(state,"b"))
        self.assertEqual(state["unified_flight_extra"],500)
        with self.assertRaises(ValueError):
            manual_airfare_delta({**amounts,"extra_baggage":True},16920,confirmed=True)

    def test_global_partial_sensitivity_uses_original_budget(self):
        from italy_housing_model import researched_duration_examples, researched_global_examples, global_duration_rows
        from data_model import get_scenario
        from unified_budget import resolve_french_budget
        from trip_plan_model import new_plan
        plan=new_plan()
        scenario=get_scenario(load_data(),"70k")
        french=resolve_french_budget(scenario,False)
        examples=researched_duration_examples(load_honeymoon(),load_italy_housing(),6.3)
        rows=researched_global_examples(examples,scenario,french,plan,6.3)
        self.assertEqual([r["total_days"] for r in rows],[70,72,75,70])
        for row in rows:
            self.assertIsNone(row["complete_total_brl"])
            self.assertFalse(row["adoptable"])
            self.assertAlmostEqual(row["partial_sensitivity_brl"]-row["historical_comparison_brl"],
                                   row["partial_italy_brl"]-row["historical_italy_brl"],places=2)
        self.assertEqual(rows[2]["partial_italy_brl"],rows[3]["partial_italy_brl"])
        self.assertGreater(rows[2]["partial_sensitivity_brl"],rows[3]["partial_sensitivity_brl"])
        other={**plan,"total_days":75}
        actual=global_duration_rows([examples[2]],scenario,french,other,6.3)
        self.assertIn(55,{r["france_days"] for r in actual})

    def test_italy_source_update_preserves_archive_and_requires_reapproval(self):
        from unittest.mock import patch
        from attractions_model import load_attractions
        from tools.audit_fin06a_financial_traceability import consumer_fixture
        from tests.test_fin06b_financial_adoption import italy_fixture
        from financial_adoption_model import adopt_italy, decisions, resolve_adoptions
        from financial_adoption_archive import export_financial_decisions, restore_financial_records, publish_restored
        from route_budget_model import current_itinerary_projection
        from financial_dashboard_model import dashboard_projection
        catalog=load_attractions()
        plan=consumer_fixture(catalog)
        inputs=italy_fixture(plan)
        old=load_honeymoon()
        for row in old["prices"]:
            if row["id"]=="vatican_online":
                row["eur_per_person"]=25
        state={"rec03a_identity":"fin06c3"}
        with patch("financial_adoption_model.load_honeymoon",return_value=old):
            adopt_italy(state,plan,inputs)
        archive=export_financial_decisions(state,plan)
        active,status=resolve_adoptions(plan,decisions(state,plan),1000)
        self.assertNotIn("italy",active)
        self.assertEqual(status["italy"]["state"],"review")
        fresh={"rec03a_identity":"fin06c3"}
        publish_restored(fresh,plan,restore_financial_records(archive,plan))
        self.assertEqual(export_financial_decisions(fresh,plan),archive)
        adopt_italy(fresh,plan,inputs)
        result=current_itinerary_projection(load_data(),False,plan,catalog=catalog,adoptions=decisions(fresh,plan))
        self.assertTrue(result["italy_hypothesis_adopted"])
        self.assertEqual(sum(row["amount_brl"] for row in result["rows"]),result["partial_total_brl"])
        dashboard_projection(result)
        revised={**plan,"italy_days":15,"total_days":75}
        active,status=resolve_adoptions(revised,decisions(fresh,revised),1000)
        self.assertNotIn("italy",active)
        self.assertEqual(status["italy"]["state"],"review")


    def test_airfare_scope_changes_with_italian_allocations(self):
        from dq21_travel_model import airfare_handoff_scope
        from trip_plan_model import new_plan
        plan=new_plan()
        args=("owner",plan,10,60,"metz","70k",16920)
        a={"airport_allocations":{"fco_termini":"italy"},"components_eur":{"extra_local_transport":160}}
        b={**a,"airport_allocations":{"fco_termini":"airfare"}}
        self.assertNotEqual(airfare_handoff_scope(*args,a),airfare_handoff_scope(*args,b))
        self.assertNotEqual(airfare_handoff_scope(*args,a),airfare_handoff_scope(*args,None))
        self.assertNotEqual(airfare_handoff_scope(*args,a),airfare_handoff_scope(*args,{**a,"components_eur":{"extra_local_transport":200}}))

    def test_streamlit_airfare_handoff_requires_explicit_confirmation(self):
        from streamlit.testing.v1 import AppTest
        from dq21_travel_model import AIRFARE_COST_FIELDS
        app=AppTest.from_string("""
import streamlit as st
from financial_quotes_ui import render_airfare_hypothesis
render_airfare_hypothesis("fixture",16920)
st.number_input("Delta",min_value=-16920,max_value=100000,value=0,step=250,key="unified_flight_extra")
""",default_timeout=100).run()
        app.checkbox(key="fin06c3_air_edit_fixture").check().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        for field,value in zip(AIRFARE_COST_FIELDS,(7000,2000,8500,400,300)):
            app.number_input(key="fin06c3_air_fixture_manual_"+field).set_value(value).run()
        self.assertEqual(app.number_input(key="unified_flight_extra").value,0)
        confirm=next(c for c in app.checkbox if c.key and "_confirm_" in c.key)
        confirm.check().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        next(b for b in app.button if b.key and "_apply_" in b.key).click().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(app.number_input(key="unified_flight_extra").value,1280)

    def test_streamlit_italian_references_prepare_without_automatic_application(self):
        from streamlit.testing.v1 import AppTest
        app=AppTest.from_string("""
import streamlit as st
from trip_plan_model import new_plan
from italy_housing_ui import render_housing_inputs
plan=new_plan()
distribution={"days":10,"rome_nights":4,"coast_nights":5,"naples_nights":0,"coast_base_proposed":"maiori"}
render_housing_inputs(plan,distribution,"fixture_",["rome_hotel_night","coast_hotel_night","food_couple_per_day","extra_local_transport"])
""",default_timeout=100).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        app.button(key="fixture_fin06c3_prepare_rooms").click().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(app.number_input(key="fixture_ita03_rome_optimus_bb_double_room").value,150.)
        self.assertEqual(app.number_input(key="fixture_ita03_coast_pensione_reale_double_room").value,180.)
        self.assertIsNone(app.number_input(key="fixture_ita03_rome_optimus_bb_double_fees").value)
        self.assertFalse("fixture_rome_hotel_night" in app.session_state)
        self.assertIn("Optimus B&B",app.selectbox(key="fixture_ita03_offer_rome").value)
        self.assertIn("Pensione Reale",app.selectbox(key="fixture_ita03_offer_coast").value)
        self.assertEqual(app.session_state["fixture_ita03_housing_draft"]["fixture_ita03_offer_rome"],"optimus_bb_double")
        self.assertEqual(app.session_state["fixture_ita03_housing_draft"]["fixture_ita03_food_profile"],"balanced")
        # A subsequent ordinary selection and rerun must still round-trip
        # through the widget labels while retaining canonical evidence IDs.
        app.selectbox(key="fixture_ita03_offer_rome").set_value("Outra hospedagem / manual").run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(app.session_state["fixture_ita03_housing_draft"]["fixture_ita03_offer_rome"],"manual")
        app.button(key="fixture_fin06c3_prepare_rooms").click().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        for slot,offer,fee in (("rome","optimus_bb_double",48.),("coast","pensione_reale_double",40.)):
            app.number_input(key="fixture_ita03_"+slot+"_"+offer+"_fees").set_value(fee).run()
        app.button(key="fixture_ita03_copy").click().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(app.session_state["fixture_rome_hotel_night"],162.)
        self.assertEqual(app.session_state["fixture_coast_hotel_night"],188.)
        app.button(key="fixture_fin06c3_copy_transport").click().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(app.session_state["fixture_extra_local_transport"],184.)
        self.assertIsNone(app.session_state["fixture_remaining_allowance"])
