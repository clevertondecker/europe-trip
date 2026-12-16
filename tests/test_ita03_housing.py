"""ITA03: conservative evidence and reuse of the existing Italian budget."""
import unittest
from copy import deepcopy
from italy_housing_model import (load_italy_housing,validate_italy_housing,
    stay_reference,prepare_fin03b_inputs,compare_fin03b_hypotheses,global_duration_rows,exit_comparison,
    evidence_coverage,comparison_calendar_conflicts)
from italy_honeymoon_model import load_honeymoon,flexible_proposal_snapshot


class ItalyHousingTests(unittest.TestCase):
    def setUp(self):
        self.research=load_italy_housing()
        self.italy=load_honeymoon()
        self.food=self.research["food_profiles"][1]

    def snapshot(self,rome=4,coast=4,naples=1,base="maiori"):
        return flexible_proposal_snapshot(self.italy,"balanced",rome_nights=rome,
            coast_nights=coast,naples_nights=naples,coast_base=base)

    def stays(self,base="maiori",naples=True):
        rows={"rome":{"city":"rome","nightly_eur":130,"mandatory_fees_eur":48},
              "coast":{"city":base,"nightly_eur":120,"mandatory_fees_eur":20}}
        if naples:
            rows["naples"]={"city":"naples","nightly_eur":80,"mandatory_fees_eur":6}
        return rows

    def test_sources_and_duplicate_property(self):
        self.assertEqual({p["city"] for p in self.research["properties"]},
            {"rome","maiori","minori","amalfi","salerno","positano","naples"})
        invalid=deepcopy(self.research)
        invalid["properties"].append(deepcopy(invalid["properties"][0]))
        with self.assertRaises(ValueError):
            validate_italy_housing(invalid)

    def test_old_reference_never_confirms_stay(self):
        prop=next(p for p in self.research["properties"] if p["id"]=="fontana")
        out=stay_reference(prop,prop["offers"][0],8)
        self.assertFalse(out["eligible_reference"])
        self.assertIsNone(out["confirmed_total_eur"])
        self.assertIsNone(out["tax_reference_eur"])
        self.assertFalse(out["availability_confirmed"])

    def test_tax_cap_and_room_variants(self):
        p=next(p for p in self.research["properties"] if p["id"]=="europa")
        out=stay_reference(p,p["offers"][0],8)
        self.assertEqual(out["room_reference_range_eur"],[640,640])
        self.assertEqual(out["tax_reference_eur"],48)
        p=next(p for p in self.research["properties"] if p["id"]=="salerno_centro")
        self.assertEqual(stay_reference(p,p["offers"][0],8)["tax_reference_eur"],42)
        p=next(p for p in self.research["properties"] if p["id"]=="santa_lucia")
        self.assertEqual(stay_reference(p,p["offers"][0],8)["tax_reference_eur"],64)
        p=next(p for p in self.research["properties"] if p["id"]=="pensione_reale")
        seasonal=[o for o in p["offers"] if o["status"]=="historical_september"]
        self.assertEqual(len(seasonal),2)
        a,b=[stay_reference(p,o,8) for o in seasonal]
        self.assertEqual(b["room_reference_range_eur"][0]-a["room_reference_range_eur"][0],80)
        dated=[o for o in p["offers"] if o["status"]=="dated_stay_context"]
        self.assertEqual(len(dated),1)
        ref=stay_reference(p,dated[0],8,checkin="2027-09-13")
        self.assertFalse(ref["eligible_reference"])
        self.assertEqual(ref["room_reference_range_eur"],[None,None])
        self.assertIsNone(ref["tax_reference_eur"])
        self.assertEqual(ref["breakfast"],"unknown")
        self.assertIsNone(ref["confirmed_total_eur"])

    def test_unknown_mandatory_tax_not_zero(self):
        stays=self.stays()
        stays["coast"]["mandatory_fees_eur"]=None
        values=prepare_fin03b_inputs(self.snapshot(),stays,self.food,breakfasts_covered=0)
        self.assertIsNone(values["coast_hotel_night"])

    def test_breakfast_removed_once_and_naples_optional(self):
        snap=self.snapshot(5,9,0)
        stays=self.stays(naples=False)
        a=prepare_fin03b_inputs(snap,stays,self.food,breakfasts_covered=0)
        with self.assertRaises(ValueError):
            prepare_fin03b_inputs(snap,stays,self.food,breakfasts_covered=9)
        stays["coast"].update(breakfast_included=True,breakfasts_covered=9)
        b=prepare_fin03b_inputs(snap,stays,self.food,breakfasts_covered=9)
        stays["coast"]["breakfasts_covered"]=10
        with self.assertRaises(ValueError):
            prepare_fin03b_inputs(snap,stays,self.food,breakfasts_covered=10)
        self.assertAlmostEqual((a["food_couple_per_day"]-b["food_couple_per_day"])*15,
                               self.food["breakfast_per_couple"]*9)
        self.assertNotIn("naples_hotel_night",b)
        with self.assertRaises(ValueError):
            prepare_fin03b_inputs(snap,self.stays(),self.food,breakfasts_covered=0)

    def test_date_and_unknown_cap_not_confirmed(self):
        p=next(p for p in self.research["properties"] if p["id"]=="mamma_rosa")
        o=p["offers"][0]
        # The former Mamma Rosa rates page no longer reproduces a tariff.
        self.assertEqual(o["status"],"candidate_only")
        for checkin in ("2027-09-26","2027-09-10"):
            ref=stay_reference(p,o,8,checkin=checkin)
            self.assertIsNone(ref["date_match"])
            self.assertFalse(ref["eligible_reference"])
            self.assertIsNone(ref["confirmed_total_eur"])
        # Exercise the original calendar-boundary invariant with a currently
        # documented 2027 tariff, without assuming confirmed availability.
        p=next(p for p in self.research["properties"] if p["id"]=="medea_naples")
        o=p["offers"][0]
        self.assertIs(stay_reference(p,o,8,checkin="2027-10-26")["date_match"],False)
        valid=stay_reference(p,o,8,checkin="2027-09-10")
        self.assertIs(valid["date_match"],True)
        self.assertFalse(valid["availability_confirmed"])
        self.assertIsNone(valid["confirmed_total_eur"])
        p=next(p for p in self.research["properties"] if p["id"]=="acquamarine")
        self.assertIsNone(stay_reference(p,p["offers"][0],8)["tax_reference_eur"])

    def test_september_calendar_evidence_keeps_historical_scope(self):
        p=next(p for p in self.research["properties"] if p["id"]=="la_bambagina")
        o=p["offers"][0]
        ref=stay_reference(p,o,8,checkin="2027-09-13")
        self.assertEqual(ref["room_reference_range_eur"],[3280,3280])
        self.assertIsNone(ref["date_match"])
        self.assertIsNone(ref["confirmed_total_eur"])
        self.assertFalse(ref["availability_confirmed"])
        self.assertEqual(o["breakfast"],"extra")
        p=next(p for p in self.research["properties"] if p["id"]=="nanninella")
        self.assertIsNone(p["offers"][0]["nightly_eur_min"])
        self.assertEqual(p["cin"],"IT065068C29BIZMTON")

    def test_calendar_extrapolation_and_independent_coverage(self):
        p=next(p for p in self.research["properties"] if p["id"]=="prima_prati")
        o=p["offers"][0]
        self.assertTrue(stay_reference(p,o,8)["extrapolated"])
        self.assertFalse(stay_reference(p,o,8)["eligible_reference"])
        self.assertTrue(stay_reference(p,o,4,checkin="2027-09-09")["extrapolated"])
        self.assertFalse(stay_reference(p,o,4,checkin="2027-09-27")["extrapolated"])
        coverage={r["city"]:r for r in evidence_coverage(self.research,8)}
        self.assertEqual(coverage["salerno"]["eligible_properties"],1)
        p=next(p for p in self.research["properties"] if p["id"]=="salerno_centro")
        self.assertEqual(stay_reference(p,p["offers"][0],8)["room_reference_range_eur"],[880,920])

    def test_airport_attribution_cannot_differ_between_alternatives(self):
        snap=self.snapshot()
        values=prepare_fin03b_inputs(snap,self.stays(),self.food,breakfasts_covered=0,
                                      extra_local_transport=0,additional_admissions=0)
        a={"label":"A","snapshot":snap,"values":values,"remaining_allowance_eur":0,
           "airport_allocations":{"fco_termini":"airfare","naples_alibus":"italy"}}
        b=deepcopy(a)
        b["label"]="B"
        b["airport_allocations"]["fco_termini"]="italy"
        with self.assertRaisesRegex(ValueError,"Atribuição de traslado divergente"):
            compare_fin03b_hypotheses(self.italy,[a,b],[],6.3)
        b["airport_allocations"]["fco_termini"]="airfare"
        rows=compare_fin03b_hypotheses(self.italy,[a,b],[],6.3)
        self.assertEqual(rows[0]["preview"]["replacement_brl"],rows[1]["preview"]["replacement_brl"])

    def test_calendar_conflicts_block_comparison_not_plan(self):
        snap=self.snapshot(4,4,1)
        visits=[{"destination_id":"italy_rome","attractions":[],"period":"Durante Roma",
                 "exact_date":"2027-09-15"}]
        conflicts=comparison_calendar_conflicts(snap,visits,"2027-09-09")
        self.assertTrue(conflicts)
        values=prepare_fin03b_inputs(snap,self.stays(),self.food,breakfasts_covered=0,
                                    extra_local_transport=0,additional_admissions=0)
        row=compare_fin03b_hypotheses(self.italy,[{"snapshot":snap,"values":values,"label":"10",
              "remaining_allowance_eur":0,"airport_allocations":{"fco_termini":"airfare","naples_alibus":"italy"},
              "calendar_conflicts":conflicts}],visits,6.3)[0]
        self.assertFalse(row["preview"]["eligible"])
        self.assertIsNone(row["preview"]["replacement_brl"])
        self.assertIn("calendar_conflicts",row["preview"]["missing_inputs"])

    def test_change_base_rejects_old_selection(self):
        with self.assertRaises(ValueError):
            prepare_fin03b_inputs(self.snapshot(base="amalfi"),self.stays(),self.food,
                                  breakfasts_covered=0)

    def test_base_comparison_same_basket_and_unknown_fields(self):
        visits=[{"destination_id":"italy_rome","attractions":["italy_rome__1"]},
                {"destination_id":"italy_positano","attractions":[]}]
        variants=[]
        for base in ("maiori","minori","amalfi","salerno"):
            snap=self.snapshot(base=base)
            stays=self.stays(base=base)
            if base=="amalfi":
                stays["coast"]["mandatory_fees_eur"]=None
            values=prepare_fin03b_inputs(snap,stays,self.food,breakfasts_covered=0,
                extra_local_transport=100,additional_admissions=0)
            variants.append({"label":base,"snapshot":snap,"values":values,
                             "remaining_allowance_eur":100,
                             "airport_allocations":{"fco_termini":"airfare","naples_alibus":"italy"}})
        before=deepcopy(variants)
        result=compare_fin03b_hypotheses(self.italy,variants,visits,6.3)
        self.assertEqual(len(result),4)
        self.assertEqual(variants,before)
        for row in result:
            p=row["preview"]
            self.assertEqual(p["priced_visit_scope"],
                             [("italy_positano",[]),("italy_rome",["italy_rome__1"])])
            self.assertTrue(p["global_budget_unchanged"])
            if row["base"]=="amalfi":
                self.assertFalse(p["eligible"])
                self.assertIsNone(p["replacement_brl"])
            else:
                self.assertTrue(p["eligible"])
        more=compare_fin03b_hypotheses(self.italy,variants,visits,7)
        self.assertAlmostEqual(more[0]["preview"]["replacement_brl"],
                               round(result[0]["preview"]["illustrative_italy_total_eur"]*7,2),places=2)

    def test_durations_delegate_to_fin03b_fixed_and_variable(self):
        variants=[]
        for rome,coast,naples in ((4,4,1),(4,6,1),(5,8,1)):
            snap=self.snapshot(rome,coast,naples)
            values=prepare_fin03b_inputs(snap,self.stays(),self.food,breakfasts_covered=0,
                extra_local_transport=100,additional_admissions=0)
            variants.append({"label":str(snap["days"]),"snapshot":snap,"values":values,
                             "remaining_allowance_eur":100,
                             "airport_allocations":{"fco_termini":"airfare","naples_alibus":"italy"}})
        visits=[{"destination_id":"italy_rome","attractions":["italy_rome__1"]}]
        result=compare_fin03b_hypotheses(self.italy,variants,visits,6.3)
        a,b,c=[r["preview"] for r in result]
        self.assertTrue(all(p["eligible"] for p in (a,b,c)))
        self.assertEqual([r["days"] for r in result],[10,12,15])
        self.assertEqual(a["known_tickets_eur"],b["known_tickets_eur"])
        self.assertEqual(a["known_tickets_eur"],c["known_tickets_eur"])
        self.assertAlmostEqual(b["components_eur"]["coast_hotel_night"]-
                               a["components_eur"]["coast_hotel_night"],240)
        self.assertEqual(a["airfare_covered_sample_eur"],28)
        self.assertEqual(c["components_eur"]["extra_local_transport"],100)
        self.assertFalse(c["complete_2027_quote"])
        self.assertTrue(c["global_budget_unchanged"])


    def test_global_and_exit_use_partial_not_zero(self):
        from trip_plan_model import new_plan
        from unified_budget import resolve_french_budget
        import json
        from pathlib import Path
        scenario=json.loads((Path(__file__).resolve().parents[1]/"data"/"trip.json").read_text())["budget_scenarios"][1]
        french=resolve_french_budget(scenario,False)
        plan=new_plan()
        before=deepcopy(plan)
        compared=[{"days":10,"preview":{"eligible":True,"replacement_brl":18000}},
                  {"days":15,"preview":{"eligible":False,"replacement_brl":None}}]
        rows=global_duration_rows(compared,scenario,french,plan,6.3)
        self.assertEqual(len(rows),7)
        by_days={(r["italy_days"],r["france_days"]):r for r in rows}
        self.assertFalse(by_days[10,30]["compatible"])
        self.assertIsNone(by_days[10,30]["total_brl"])
        self.assertIsNotNone(by_days[10,60]["total_brl"])
        self.assertTrue(by_days[15,55]["compatible"])
        self.assertIsNone(by_days[15,55]["total_brl"])
        self.assertEqual(plan,before)
        rows=exit_comparison([{"label":"coast","last_night_eur":120,"to_last_hotel_eur":0,
                               "to_airport_eur":160,"other_delta_eur":0},
                              {"label":"naples","last_night_eur":80,"to_airport_eur":10}])
        self.assertEqual(rows[0]["total_eur"],280)
        self.assertIsNone(rows[1]["total_eur"])
        self.assertEqual(rows[1]["known_subtotal_eur"],90)


class ItalyHousingAppTests(unittest.TestCase):
    def test_dated_booking_reference_visible_only_for_matching_window(self):
        from streamlit.testing.v1 import AppTest
        app=AppTest.from_string("""
from italy_housing_ui import render_housing_inputs
from trip_plan_model import new_plan
plan={**new_plan(),"departure_date":"2027-09-08","italy_days":15,"total_days":65}
distribution={"days":15,"rome_nights":5,"coast_nights":8,"naples_nights":1,"coast_base_proposed":"maiori"}
render_housing_inputs(plan,distribution,"dated_",["rome_hotel_night","coast_hotel_night","naples_hotel_night","food_couple_per_day"])
""",default_timeout=120).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        for city,count in (("maiori",8),("rome",8),("naples",5)):
            app.selectbox(key="dated_ita03_city").set_value(city).run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            table=next(f.value for f in app.dataframe if "Total publicado (EUR)" in f.value.columns)
            self.assertEqual(len(table),count)
            self.assertFalse(any("dated_2027" in str(option) for widget in app.selectbox
                                 if widget.key and widget.key.startswith("dated_ita03_offer_")
                                 for option in widget.options))
        app.selectbox(key="dated_ita03_city").set_value("minori").run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertFalse(any("Total publicado (EUR)" in f.value.columns for f in app.dataframe))

    def test_research_and_base_comparison_stay_exploratory(self):
        from streamlit.testing.v1 import AppTest
        app=AppTest.from_string("""
import streamlit as st
from italy_housing_ui import render_housing_inputs, render_base_comparison, render_duration_comparison, render_exit_comparison, render_comparison_airports
from italy_honeymoon_model import load_honeymoon
from trip_plan_model import new_plan
from data_model import load_data,get_scenario
from unified_budget import resolve_french_budget
if "test_plan" not in st.session_state:
    st.session_state["test_plan"]=new_plan()
plan=st.session_state["test_plan"]
distribution={"days":10,"rome_nights":4,"coast_nights":4,"naples_nights":1,
              "coast_base_proposed":"maiori"}
render_housing_inputs(plan,distribution,"test_",["rome_hotel_night","coast_hotel_night",
                      "naples_hotel_night","food_couple_per_day"])
payload=load_honeymoon()
allocations=render_comparison_airports(payload,{}, "test_")
render_base_comparison(payload,"balanced",distribution,{},None,allocations,[],6.3,"test_")
scenario=get_scenario(load_data(),"70k")
render_duration_comparison(payload,"balanced",distribution,{},None,allocations,[],6.3,"test_",plan,scenario,resolve_french_budget(scenario,False))
render_exit_comparison(distribution,"test_")
""",default_timeout=100).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        before=deepcopy(app.session_state["test_plan"])
        app.selectbox(key="test_ita03_city").set_value("amalfi").run()
        app.multiselect(key="test_ita03_compare_amalfi").set_value(["la_bambagina_double"]).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        app.checkbox(key="test_ita03_compare_bases").check().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertTrue(any("Comparação exploratória" in c.value for c in app.caption))
        app.checkbox(key="test_ita03_duration").check().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        app.number_input(key="test_ita03_duration_admissions").set_value(0.)
        for field,value in (("rome_hotel_night",130.),("coast_hotel_night",120.),
                            ("naples_hotel_night",80.),("food_couple_per_day",100.),
                            ("extra_local_transport",150.)):
            app.number_input(key="test_ita03_duration_10_"+field+"_amount").set_value(value)
        app.number_input(key="test_ita03_duration_10_provision").set_value(100.)
        app.radio(key="test_ita03_shared_airport_fco_termini").set_value("airfare")
        app.radio(key="test_ita03_shared_airport_naples_alibus").set_value("italy")
        self.assertEqual(sum(w.key.endswith("airport_fco_termini") for w in app.radio if w.key),1)
        self.assertEqual(sum(w.key.endswith("airport_naples_alibus") for w in app.radio if w.key),1)
        app.run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        global_table=next(df.value for df in app.dataframe if "Sensibilidade histórica/manual" in df.value.columns)
        ten=global_table[(global_table["Itália"]==10)&(global_table["França"]==60)].iloc[0]
        self.assertIn("R$",ten["Sensibilidade histórica/manual"])
        fifteen=global_table[(global_table["Itália"]==15)&(global_table["França"]==60)].iloc[0]
        self.assertEqual(fifteen["Sensibilidade histórica/manual"],"—")
        app.number_input(key="test_ita03_duration_10_rome").set_value(5).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        for field in ("rome_hotel_night","coast_hotel_night","naples_hotel_night",
                      "food_couple_per_day","extra_local_transport"):
            self.assertIsNone(app.number_input(key="test_ita03_duration_10_"+field+"_amount").value)
        self.assertIsNone(app.number_input(key="test_ita03_duration_10_provision").value)
        self.assertEqual(app.number_input(key="test_ita03_duration_admissions").value,0.)
        self.assertEqual(app.radio(key="test_ita03_shared_airport_fco_termini").value,"airfare")
        global_table=next(df.value for df in app.dataframe if "Sensibilidade histórica/manual" in df.value.columns)
        self.assertEqual(global_table[(global_table["Itália"]==10)&(global_table["França"]==60)].iloc[0]["Sensibilidade histórica/manual"],"—")
        app.checkbox(key="test_ita03_exit").check().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(before,app.session_state["test_plan"])


    def test_copy_change_and_account_scope_require_new_confirmation(self):
        from streamlit.testing.v1 import AppTest
        app=AppTest.from_string("""
import streamlit as st
from trip_plan_model import new_plan
from italy_budget_ui import italy_session_scope
from italy_housing_ui import render_housing_inputs
if "test_plan" not in st.session_state:
    st.session_state["test_plan"]=new_plan()
plan=st.session_state["test_plan"]
key="fin03b_"+italy_session_scope(plan)+"_balanced_"
distribution={"days":10,"rome_nights":4,"coast_nights":4,"naples_nights":1,
              "coast_base_proposed":"maiori"}
st.session_state["test_key"]=key
st.session_state["test_dirty"]=render_housing_inputs(plan,distribution,key,
    ["rome_hotel_night","coast_hotel_night","naples_hotel_night","food_couple_per_day"])
""",default_timeout=100).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        key=app.session_state["test_key"]
        before=deepcopy(app.session_state["test_plan"])
        for slot,room in (("rome",130.),("coast",120.),("naples",80.)):
            app.number_input(key=key+"ita03_"+slot+"_manual_room").set_value(room).run()
            app.number_input(key=key+"ita03_"+slot+"_manual_fees").set_value(0.).run()
        app.button(key=key+"ita03_copy").click().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(app.session_state[key+"coast_hotel_night"],120.)
        self.assertFalse(app.session_state["test_dirty"])
        app.session_state["fin03b_apply_test"]=True
        app.number_input(key=key+"ita03_coast_manual_room").set_value(140.).run()
        self.assertTrue(app.session_state["test_dirty"])
        self.assertNotIn("fin03b_apply_test",app.session_state)
        self.assertEqual(app.session_state[key+"coast_hotel_night"],120.)
        app.button(key=key+"ita03_copy").click().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertFalse(app.session_state["test_dirty"])
        self.assertEqual(app.session_state[key+"coast_hotel_night"],140.)
        app.session_state["rec03a_identity"]="other-account"
        app.run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        new_key=app.session_state["test_key"]
        self.assertNotEqual(key,new_key)
        self.assertNotIn(new_key+"coast_hotel_night",app.session_state)
        self.assertEqual(before,app.session_state["test_plan"])


if __name__=="__main__":
    unittest.main()
