"""FIN06C2: bounded directional and supplemental evidence, no auto-adoption."""
import unittest
from copy import deepcopy
from data26b1_fare_reference_model import load_fare_references, validate_fare_references
from outing_cost_evidence import load_outing_evidence, planning_references_for_destination, validate_evidence
from log01d_fare_planning_model import project_fare_planning, common_fare_scope
from rec08_economic_comparison_model import _rail, comparison_basket, _itinerary_rail_sources
from tools.audit_rec12_recommendations import MUST, INTERESTED


class OutingCostResearchTests(unittest.TestCase):
    def test_scoped_observations_and_independent_returns(self):
        fares=load_fare_references()
        rows=[r for r in fares["additional_directional_references"]
              if r["researched_at"]=="2026-12-08"]
        self.assertEqual(len(rows),23)
        by_pair={(r["origin_id"],r["destination_id"]):r for r in rows}
        self.assertEqual(by_pair["mulhouse","belfort"]["amount_minor"],600)
        self.assertEqual(by_pair["belfort","mulhouse"]["amount_minor"],600)
        self.assertEqual(by_pair["colmar","basel"]["amount_minor"],1800)
        self.assertEqual(by_pair["basel","colmar"]["amount_minor"],1800)
        self.assertEqual(by_pair["mulhouse","strasbourg"]["amount_minor"],1100)
        self.assertEqual(by_pair["strasbourg","mulhouse"]["amount_minor"],1600)
        amsterdam=[r for r in rows if r["destination_id"]=="amsterdam"]
        self.assertEqual([(r["travel_date"],r["amount_minor"]) for r in amsterdam],[("2026-12-12",6900),("2026-12-13",5700)])
        self.assertFalse(any(r["origin_id"]=="amsterdam" for r in rows))
        self.assertTrue(all(not r["valid_for_2027"] for r in rows))
        bad=deepcopy(fares)
        bad["additional_directional_references"].append(deepcopy(rows[0]))
        with self.assertRaises(ValueError):
            validate_fare_references(bad)
        bad=deepcopy(fares)
        bad["additional_directional_references"][0]["source_url"]=rows[1]["source_url"]
        with self.assertRaises(ValueError):
            validate_fare_references(bad)

    def test_rec12_coverage_and_common_scope(self):
        bases=("metz","mulhouse","strasbourg","colmar")
        ids=list(MUST+INTERESTED)
        basket=comparison_basket(ids)
        sources=deepcopy(_itinerary_rail_sources())
        # Replay the historical FIN06C2 delta independently of later research.
        sources["fares"].pop("fin18_calendar_references", None)
        def run(src):
            return project_fare_planning({"base_ids":bases,"cities":{
                b:{"intercity":_rail(b,basket,{b},src)} for b in bases}})
        old=deepcopy(sources)
        old["fares"].pop("additional_directional_references",None)
        before,after=run(old),run(sources)
        for base in bases:
            self.assertGreaterEqual(len(after["cities"][base]["paired_destination_ids"]),
                                    len(before["cities"][base]["paired_destination_ids"]))
        common=common_fare_scope(after["cities"])
        self.assertEqual(set(common["destination_ids"])|set(common["omitted_destination_ids"]),set(ids))
        self.assertIn("paris",common["destination_ids"])
        self.assertIn("strasbourg",common["destination_ids"])
        self.assertIn("colmar",common["destination_ids"])
        self.assertEqual(after["cities"]["mulhouse"]["visits"]["strasbourg"]["two_direction_eur"],[54,54])
        self.assertFalse(after["applied_to_official_budget"])
        print("FIN06C2_REC12", {b:{"before":len(before["cities"][b]["paired_destination_ids"]),
              "after":len(after["cities"][b]["paired_destination_ids"])} for b in bases},common)

    def test_unit_references_do_not_auto_sum(self):
        evidence=load_outing_evidence()
        cts=planning_references_for_destination("strasbourg",evidence)[0]
        self.assertEqual(cts["couple_unit_min"],10.2)
        basel=planning_references_for_destination("basel",evidence)[0]
        self.assertEqual(basel["couple_unit_min"],19.8)
        hotel=planning_references_for_destination("interlaken",evidence)
        self.assertEqual(hotel[0]["couple_unit_min"],240)
        self.assertEqual(hotel[0]["couple_unit_max"],310)
        self.assertTrue(all(not r["included_in_budget"] for r in hotel))
        self.assertEqual(planning_references_for_destination("metz",evidence),[])
        bad=deepcopy(evidence)
        bad["planning_references"][0]["group_max"]=1
        with self.assertRaises(ValueError):
            validate_evidence(bad)


    def test_explicit_units_and_no_stacking(self):
        from outing_cost_evidence import complementary_range
        cts=planning_references_for_destination("strasbourg")[0]
        hotel=planning_references_for_destination("interlaken")[0]
        self.assertEqual(complementary_range([(cts,1),(hotel,2)],6,7),
                         (3421.2,4401.2))
        with self.assertRaises(ValueError):
            complementary_range([(hotel,1),(planning_references_for_destination("interlaken")[1],1)],6,7)
        with self.assertRaises(ValueError):
            complementary_range([(cts,0)],6,7)
        with self.assertRaises(ValueError):
            complementary_range([],6,7)


    def test_riquewihr_ticket_is_not_per_leg_and_scope_is_explicit(self):
        from outing_cost_evidence import complementary_range
        bus=planning_references_for_destination("riquewihr")[0]
        self.assertEqual(bus["unit"],"person_ticket")
        self.assertEqual(bus["couple_unit_min"],8)
        self.assertEqual(complementary_range([(bus,1)],6.3,7.1),(50.4,50.4))
        self.assertEqual(complementary_range([(bus,2)],6.3,7.1),(100.8,100.8))
        self.assertFalse(bus["included_in_budget"])

    def test_prepare_complementary_handoff_requires_confirmation(self):
        from streamlit.testing.v1 import AppTest
        app=AppTest.from_string("""
import streamlit as st
from outing_cost_evidence import planning_references_for_destination
from route_budget_ui import _prepare_complementary_range
from ux_widget_state import widget_state
report={"base_id":"colmar","destination_details":{"riquewihr":{
    "grouping_unresolved":False,
    "complementary_references":planning_references_for_destination("riquewihr")}}}
_prepare_complementary_range(report,"test",6.3,7.1)
for name in ("low","high"):
    st.number_input(name,min_value=0.,value=None,
        **widget_state("fin04a_"+name+"_test",None,lambda x:x is None or x>=0))
""",default_timeout=60).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        app.checkbox(key="fin04a_prepare_test").check().run()
        select=app.selectbox(key="fin04a_extra_test_riquewihr_local_transport")
        select.set_value(select.options[1]).run()
        app.number_input(key="fin04a_extra_test_riquewihr_local_transport_riquewihr_fluo_4h_qty").set_value(2).run()
        self.assertIsNone(app.number_input(key="fin04a_low_test").value)
        button=next(b for b in app.button if b.key.startswith("fin04a_copy_extra_"))
        self.assertTrue(button.disabled)
        next(c for c in app.checkbox if c.key.startswith("fin04a_confirm_extra_")).check().run()
        next(b for b in app.button if b.key.startswith("fin04a_copy_extra_")).click().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(app.number_input(key="fin04a_low_test").value,100.8)
        self.assertEqual(app.number_input(key="fin04a_high_test").value,100.8)
        # A new partial estimate must not silently overwrite the existing range.
        app.number_input(key="fin04a_extra_test_riquewihr_local_transport_riquewihr_fluo_4h_qty").set_value(1).run()
        next(c for c in app.checkbox if c.key.startswith("fin04a_confirm_extra_")).check().run()
        self.assertTrue(next(b for b in app.button if b.key.startswith("fin04a_copy_extra_")).disabled)
        self.assertEqual(app.number_input(key="fin04a_low_test").value,100.8)
        self.assertEqual(app.number_input(key="fin04a_high_test").value,100.8)
        next(c for c in app.checkbox if c.key.startswith("fin04a_replace_extra_")).check().run()
        button=next(b for b in app.button if b.key.startswith("fin04a_copy_extra_"))
        self.assertFalse(button.disabled)
        button.click().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(app.number_input(key="fin04a_low_test").value,50.4)
        self.assertEqual(app.number_input(key="fin04a_high_test").value,50.4)


    def test_amsterdam_comparison_only_and_independent_return(self):
        from attractions_model import load_attractions
        from log01d_fare_planning_model import itinerary_fare_references
        from trip_plan_model import new_plan
        from itinerary_flow_model import add_undated_choices,FRANCE_STAGE
        from financial_adoption_model import adopt_fare
        catalog=load_attractions()
        plan=new_plan(base="strasbourg")
        refs=itinerary_fare_references(plan,["amsterdam"])["amsterdam"]
        out=next(r for r in refs["outbound"]["references"] if r["observed_date"]=="2026-12-12")
        self.assertEqual(out["couple_eur"],138)
        self.assertIsNone(refs["two_direction_eur"])
        state={"rec03a_identity":"fin06c2"}
        with self.assertRaises(ValueError):
            add_undated_choices(plan,catalog,["amsterdam"],FRANCE_STAGE)
        with self.assertRaises(ValueError):
            adopt_fare(state,plan,"amsterdam",{"outbound":out,"inbound":None})
        self.assertEqual(planning_references_for_destination("amsterdam"),[])
        evidence=load_outing_evidence(catalog=catalog)
        refs=planning_references_for_destination("amsterdam",evidence,include_comparison_only=True)
        self.assertEqual(refs[0]["couple_unit_min"],20)
        self.assertTrue(refs[0]["comparison_only"])

    def test_basel_documented_free_entry_preserves_historical_catalog(self):
        from attractions_model import load_attractions
        from outing_cost_evidence import evidence_for_outing
        catalog=load_attractions()
        row=next(a for a in catalog["attractions"] if a["id"]=="basel_munster")
        self.assertEqual(row["ticket"]["status"],"unknown")
        evidence=load_outing_evidence(catalog=catalog)
        before=evidence_for_outing("basel",[],evidence)
        after=evidence_for_outing("basel",["basel_munster"],evidence)
        self.assertFalse(any(r.get("attraction_id")=="basel_munster" for r in before["items"]))
        self.assertEqual([r["amount"] for r in after["items"] if r.get("attraction_id")=="basel_munster"],[0])

    def test_real_new_return_persists_and_removal_reconciles(self):
        from attractions_model import load_attractions
        from log01d_fare_planning_model import itinerary_fare_references
        from trip_plan_model import new_plan
        from itinerary_flow_model import add_undated_choices,remove_choice,FRANCE_STAGE
        from financial_adoption_model import adopt_fare,decisions
        from financial_adoption_archive import export_financial_decisions,restore_financial_records,publish_restored
        from route_budget_model import current_itinerary_projection
        from data_model import load_data
        from decimal import Decimal
        catalog=load_attractions()
        plan=add_undated_choices(new_plan(base="metz"),catalog,["colmar"],FRANCE_STAGE)
        refs=itinerary_fare_references(plan,["colmar"])["colmar"]
        out=next(r for r in refs["outbound"]["references"] if r["couple_eur"]==58)
        back=next(r for r in refs["inbound"]["references"] if r["couple_eur"]==88)
        state={"rec03a_identity":"fin06c2"}
        adopt_fare(state,plan,"colmar",{"outbound":out,"inbound":back})
        def project(p,s):
            return current_itinerary_projection(load_data(),False,p,catalog=catalog,adoptions=decisions(s,p))
        report=project(plan,state)
        self.assertEqual(report["destination_details"]["colmar"]["known_brl"],Decimal("919.80"))
        self.assertEqual(sum(row["amount_brl"] for row in report["rows"]),report["partial_total_brl"])
        archive=export_financial_decisions(state,plan)
        fresh={"rec03a_identity":"fin06c2"}
        publish_restored(fresh,plan,restore_financial_records(archive,plan))
        self.assertEqual(project(plan,fresh)["partial_total_brl"],report["partial_total_brl"])
        self.assertEqual(project(plan,fresh)["destination_details"]["colmar"]["fare_adoption_state"],"adopted")
        removed=remove_choice(plan,catalog,"colmar")
        self.assertNotIn("colmar",project(removed,fresh)["destination_details"])

    def test_common_scope_does_not_compare_partial_or_grouped_destinations(self):
        from tests.test_log01d_fare_planning import fare,visit,projection
        result=project_fare_planning(projection({
            "a":[visit("p",[fare(1000)],[fare(2000)]),visit("x",[fare(1000)]),
                 visit("y",[fare(1000)],[fare(1000)],kind="grouping_unresolved")],
            "b":[visit("p",local=True),visit("x",[fare(500)],[fare(600)]),
                 visit("y",[fare(1000)],[fare(1000)],kind="grouping_unresolved")]}))
        common=common_fare_scope(result["cities"])
        self.assertEqual(common["destination_ids"],["p"])
        self.assertEqual(common["subtotals_eur"],{"a":[60,60],"b":[0,0]})
        self.assertEqual(common["differences"][0]["difference_range_eur"],[60,60])
        self.assertEqual(common["omitted_destination_ids"],["x","y"])
        x=next(row for row in common["destination_rows"] if row["destination_id"]=="x")
        self.assertEqual(x["by_base"]["a"]["status"],"one_direction_only")
        self.assertFalse(x["included"])

    def test_complementary_editor_does_not_offer_local_or_day_trip_hotel(self):
        from streamlit.testing.v1 import AppTest
        app=AppTest.from_string("""
from route_budget_ui import _prepare_complementary_range
from outing_cost_evidence import planning_references_for_destination
hotel=planning_references_for_destination("interlaken")
report={"base_id":"interlaken","destination_details":{"interlaken":{
    "grouping_unresolved":False,"complementary_references":hotel}}}
_prepare_complementary_range(report,"local",6.3,7.1)
report={"base_id":"colmar","destination_details":{"interlaken":{
    "grouping_unresolved":False,"directional_references":{"kind":"dated_day"},
    "complementary_references":hotel}}}
_prepare_complementary_range(report,"day",6.3,7.1)
""").run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertFalse(any(c.key in ("fin04a_prepare_local","fin04a_prepare_day") for c in app.checkbox))
