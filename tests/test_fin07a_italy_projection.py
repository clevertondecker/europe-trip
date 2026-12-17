"""FIN07A/B: real public catalogues, synthetic itineraries, no private input."""
import unittest
from copy import deepcopy
from datetime import date
from decimal import Decimal
from unittest.mock import patch

from data_model import load_data
from italy_financial_projection import researched_italy_estimate, select_lodging
from italy_housing_model import load_italy_housing
from italy_honeymoon_model import load_honeymoon, flexible_proposal_snapshot
from route_budget_model import current_itinerary_projection
from trip_plan_model import new_plan


def plan_for(days=10,coast="maiori",rome=4):
    plan=new_plan(base="metz")
    plan.update(italy_days=days,italy_proposal=flexible_proposal_snapshot(
        load_honeymoon(),"balanced",rome_nights=rome,coast_nights=days-1-rome,
        naples_nights=0,coast_base=coast,reset_editorial=True))
    return plan


class ItalyProjectionTests(unittest.TestCase):
    def test_catalogue_selection_no_cheapest_and_date_compatibility(self):
        housing=load_italy_housing()
        choice,_=select_lodging(housing,"rome",date(2027,9,9),4)
        self.assertEqual(choice[1]["id"],"eden_cusmano_double")
        choice,reason=select_lodging(housing,"maiori",date(2027,9,13),5)
        self.assertIsNone(choice)
        self.assertIn("acquamarine_double",reason)
        self.assertIn("pensione_reale_double",reason)
        self.assertIsNone(select_lodging(housing,"rome",date(2027,9,15),4)[0])
        self.assertEqual(select_lodging(housing,"minori",date(2027,9,13),5)[0][1]["id"],"europa_double")

    def test_duration_and_city_change_and_canonical_ledger(self):
        data=load_data()
        a=plan_for()
        before=deepcopy(a)
        estimate=researched_italy_estimate(a,6.3)
        self.assertEqual(a,before)
        rows=estimate["components"]
        self.assertEqual(rows["lodging"]["amount_brl"],12096) # 4*255 + 5*180, comfort references
        self.assertEqual(rows["lodging"]["coverage"],"partial")
        self.assertEqual(rows["food"]["amount_brl"],7815.15) # (142.05*10-20*9)*6.3
        self.assertIsNone(rows["airport_transfer"]["amount_brl"])
        self.assertEqual(rows["local_transport"]["amount_brl"],151.2)
        self.assertEqual(rows["local_transport"]["coverage"],"partial")
        self.assertTrue(all(x["reference_id"]!="rome_salerno" for x in rows["intercity"]["provenance"]))
        report=current_itinerary_projection(data,False,a,use_researched_italy=True)
        self.assertFalse(report["italy_hypothesis_adopted"])
        self.assertEqual(report["italy_decision_origin"],"automatic")
        self.assertEqual(sum(r["amount_brl"] for r in report["rows"] if r["amount_brl"] is not None),
                         report["partial_total_brl"])
        b=researched_italy_estimate(plan_for(12,"minori"),6.3)["components"]
        self.assertGreater(b["lodging"]["amount_brl"],researched_italy_estimate(plan_for(10,"minori"),6.3)["components"]["lodging"]["amount_brl"])
        self.assertGreater(b["food"]["amount_brl"],rows["food"]["amount_brl"])
        c=researched_italy_estimate(plan_for(15,"minori",5),6.3)["components"]
        self.assertGreater(c["food"]["amount_brl"],b["food"]["amount_brl"])

    def test_manual_reference_prefill_uses_original_eur_and_leaves_gaps(self):
        from italy_financial_projection import fin03b_reference_inputs
        p=plan_for()
        before=deepcopy(p)
        values=fin03b_reference_inputs(p,6.3)
        self.assertEqual(p,before)
        self.assertEqual(values["rome_hotel_night"],255)
        self.assertEqual(values["coast_hotel_night"],180)
        self.assertAlmostEqual(values["food_couple_per_day"],142.05,places=2) # no unconfirmed breakfast discount
        self.assertEqual(values,fin03b_reference_inputs(p,7.01))
        self.assertNotIn("naples_hotel_night",values)
        self.assertNotIn("extra_local_transport",values)
        self.assertNotIn("additional_admissions",values)
        self.assertNotIn("remaining_allowance",values)
        p["italy_days"]=12
        self.assertEqual(fin03b_reference_inputs(p,6.3),{})

    def test_prefill_widget_preserves_manual_amounts_and_does_not_adopt(self):
        from streamlit.testing.v1 import AppTest
        from financial_adoption_model import KEY
        plan=plan_for()
        app=AppTest.from_string("""
import streamlit as st
from data_model import load_data, get_scenario
from italy_budget_ui import render_italy_budget_hypothesis
plan=st.session_state["test_plan"]
render_italy_budget_hypothesis(get_scenario(load_data(),plan["budget_scenario"]),
                              plan,6.3,allow_current_adoption=True)
""",default_timeout=120)
        app.session_state["test_plan"]=deepcopy(plan)
        with patch("italy_housing_ui.render_housing_inputs",return_value=False), \
             patch("italy_housing_ui.render_base_comparison"), \
             patch("italy_housing_ui.render_duration_comparison"), \
             patch("italy_housing_ui.render_exit_comparison"), \
             patch("italy_housing_ui.render_comparison_airports",return_value={}):
            app.run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            def field(suffix):
                return next(w for w in app.number_input if w.key and w.key.endswith("_"+suffix))
            field("coast_hotel_night").set_value(123.0).run()
            field("extra_local_transport").set_value(0.0).run()
            next(w for w in app.button if w.key and w.key.endswith("_fill_researched")).click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(field("rome_hotel_night").value,255)
            self.assertEqual(field("coast_hotel_night").value,123)
            self.assertEqual(field("extra_local_transport").value,0)
            self.assertEqual(field("food_couple_per_day").value,142.05)
            self.assertIsNone(field("remaining_allowance").value)
            self.assertNotIn(KEY,app.session_state)
            self.assertEqual(app.session_state["test_plan"],plan)
            app.run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(field("coast_hotel_night").value,123)
            self.assertEqual(field("rome_hotel_night").value,255)
            self.assertNotIn(KEY,app.session_state)

    def test_unallocated_airport_reference_remains_actionable_and_unpriced(self):
        rows=researched_italy_estimate(plan_for(12,"minori"),6.3)["components"]
        airport=rows["airport_transfer"]
        self.assertIsNone(airport["amount_brl"])
        self.assertEqual(airport["coverage"],"unknown")
        self.assertIn("€28 para o casal",airport["reason"])
        self.assertIn("FIN03B",airport["reason"])
        self.assertIn("não pressupor Nápoles",airport["reason"])
        self.assertIsNone(rows["other"]["amount_brl"])
        self.assertIn("opcionais não escolhidos",rows["other"]["reason"])
        counted={item["reference_id"] for row in rows.values()
                 for item in row.get("provenance",[])}
        self.assertNotIn("fco_termini",counted)
        self.assertNotIn("naples_alibus",counted)

    def test_selected_admissions_and_no_airport_double_count(self):
        p=plan_for(coast="minori")
        p["flexible_visits"]=[{"destination_id":"italy_rome","stage":"Itália",
             "attractions":["italy_rome__1","italy_rome__2"],"period":"Durante Roma"}]
        a=researched_italy_estimate(p,6.3)["components"]
        self.assertEqual(a["attractions"]["amount_brl"],567)
        self.assertEqual({x["reference_id"] for x in a["attractions"]["provenance"]},
                         {"colosseum_forum","vatican_online"})
        self.assertIsNone(a["airport_transfer"]["amount_brl"])
        p["flexible_visits"]=[]
        no_selection=researched_italy_estimate(p,6.3)["components"]["attractions"]
        self.assertIsNone(no_selection["amount_brl"])
        self.assertEqual(no_selection["coverage"],"not_applicable")

    def test_missing_distribution_and_catalogue_fail_safe(self):
        p=new_plan(base="metz")
        r=current_itinerary_projection(load_data(),False,p,use_researched_italy=True)
        self.assertTrue(r["italy_historical_fallback"])
        p=plan_for()
        with patch("italy_financial_projection.load_italy_housing",side_effect=ValueError("fixture")):
            r=researched_italy_estimate(p,6.3)
        self.assertEqual(r["coverage"],"unknown")


    def test_additional_experiences_without_overlapping_meals(self):
        p=plan_for(coast="minori")
        p["flexible_visits"]=[
            {"destination_id":"italy_ravello","stage":"Itália",
             "attractions":["italy_ravello__1","italy_ravello__3"],"period":"Durante a Costa Amalfitana"},
            {"destination_id":"italy_amalfi","stage":"Itália",
             "attractions":["italy_amalfi__6"],"period":"Durante a Costa Amalfitana"},
            {"destination_id":"italy_rome","stage":"Itália",
             "attractions":["italy_rome__5"],"period":"Durante Roma"}]
        r=researched_italy_estimate(p,6.3)["components"]["attractions"]
        self.assertEqual(r["amount_brl"],226.8)
        self.assertEqual(r["coverage"],"partial")
        self.assertEqual({x["reference_id"] for x in r["provenance"]},
                         {"italy_ravello__1","italy_ravello__3","italy_rome__5"})
        self.assertIn("alimentação",r["reason"])
        p["flexible_visits"]=p["flexible_visits"][-1:]
        free=researched_italy_estimate(p,6.3)["components"]["attractions"]
        self.assertEqual(free["amount_brl"],0)
        self.assertTrue(free["documented_free"])
        self.assertEqual(free["coverage"],"complete")

    def test_fin12a_selected_visits_never_disappear_from_coverage(self):
        from attractions_model import load_attractions
        from ux45_outing_contract import apply_outing, remove_outing
        from route_budget_model import grounded_itinerary_projection
        from italy_honeymoon_model import priced_visit_scope
        catalog=load_attractions()
        p=plan_for(coast="minori")
        baseline=researched_italy_estimate(p,6.3)["components"]
        selected,_=apply_outing(p,catalog,"italy_ravello",[],confirmed=True)
        before=deepcopy(selected)
        r=researched_italy_estimate(selected,6.3)["components"]
        self.assertEqual(r["local_transport"]["amount_brl"],baseline["local_transport"]["amount_brl"])
        self.assertIn("Ravello: deslocamento da visita a pesquisar",r["local_transport"]["reason"])
        self.assertIsNone(r["attractions"]["amount_brl"])
        self.assertEqual(r["attractions"]["coverage"],"unknown")
        self.assertIn("Ravello: atividades a definir",r["attractions"]["reason"])
        self.assertEqual(r["lodging"],baseline["lodging"])
        self.assertEqual(selected,before)
        paid,_=apply_outing(selected,catalog,"italy_ravello",["italy_ravello__1"],confirmed=True)
        priced=researched_italy_estimate(paid,6.3)["components"]
        self.assertGreater(priced["attractions"]["amount_brl"],0)
        self.assertEqual(priced["lodging"],baseline["lodging"])
        free,_=apply_outing(p,catalog,"italy_rome",["italy_rome__5"],confirmed=True)
        free_rows=researched_italy_estimate(free,6.3)["components"]
        self.assertEqual(free_rows["attractions"]["amount_brl"],0)
        self.assertTrue(free_rows["attractions"]["documented_free"])
        self.assertIn("Roma:",free_rows["local_transport"]["reason"])
        for dest in ("italy_capri","italy_pompeii"):
            chosen,_=apply_outing(p,catalog,dest,[],confirmed=True)
            estimate=researched_italy_estimate(chosen,6.3)["components"]
            self.assertIn("Capri:" if dest=="italy_capri" else "Pompeia:",estimate["local_transport"]["reason"])
            self.assertEqual(estimate["lodging"],baseline["lodging"])
        removed,_=remove_outing(paid,catalog,"italy_ravello",confirmed=True)
        self.assertEqual(priced_visit_scope(removed["flexible_visits"]),priced_visit_scope(p["flexible_visits"]))
        self.assertEqual(researched_italy_estimate(removed,6.3)["components"],baseline)
        data=load_data()
        old=grounded_itinerary_projection(data,False,selected,eur_fx=6.3,chf_fx=7.1)
        new=grounded_itinerary_projection(data,False,paid,eur_fx=6.3,chf_fx=7.1)
        for report in (old,new):
            self.assertEqual(sum(x["amount_brl"] for x in report["rows"] if x["amount_brl"] is not None),
                             report["partial_total_brl"])
        self.assertGreater(new["partial_total_brl"],old["partial_total_brl"])
        print("FIN12A_A1_ITALY_REPLAY",{"ravello_unpriced":str(old["partial_total_brl"]),
              "ravello_selected_admission":str(new["partial_total_brl"]),
              "delta":str(new["partial_total_brl"]-old["partial_total_brl"])})

    def test_distinct_naples_overnight_and_airport_scope(self):
        p=plan_for()
        p["italy_proposal"]=flexible_proposal_snapshot(load_honeymoon(),"balanced",
            rome_nights=4,coast_nights=4,naples_nights=1,coast_base="maiori",reset_editorial=True)
        rows=researched_italy_estimate(p,6.3)["components"]
        self.assertIn("dt_service:maiori:naples_station",
                      {x["reference_id"] for x in rows["intercity"]["provenance"]})
        self.assertIsNone(rows["airport_transfer"]["amount_brl"])
        self.assertNotIn("naples_alibus",{x["reference_id"] for x in rows["local_transport"]["provenance"]})

    def test_opt_in_precedence_and_no_private_mutation(self):
        from tests.test_fin06b_financial_adoption import italy_fixture
        from financial_adoption_model import adopt_italy, decisions, remove_adoption
        p=plan_for()
        state={"rec03a_identity":"fin07a-italy-test"}
        adopt_italy(state,p,italy_fixture(p))
        saved=decisions(state,p)
        before=deepcopy((state,p))
        with patch("italy_financial_projection.researched_italy_estimate",side_effect=AssertionError("must not resolve")):
            report=current_itinerary_projection(load_data(),False,p,use_researched_italy=True,adoptions=saved)
        self.assertTrue(report["italy_hypothesis_adopted"])
        self.assertEqual((state,p),before)
        remove_adoption(state,p,"italy")
        report=current_itinerary_projection(load_data(),False,p,use_researched_italy=True,adoptions=decisions(state,p))
        self.assertEqual(report["italy_decision_origin"],"automatic")

    def test_ambiguous_boat_and_from_prices_are_not_summed(self):
        p=plan_for(coast="minori")
        p["flexible_visits"]=[
            {"destination_id":"italy_minori","stage":"Itália","attractions":["italy_minori__5"],
             "period":"Durante a Costa Amalfitana"},
            {"destination_id":"italy_salerno","stage":"Itália","attractions":["italy_salerno__3"],
             "period":"Durante a Costa Amalfitana"}]
        rows=researched_italy_estimate(p,6.3)["components"]
        self.assertIsNone(rows["attractions"]["amount_brl"])
        self.assertIn("Sotto i Limoni",rows["attractions"]["reason"])
        self.assertIn("pôr do sol",rows["attractions"]["reason"])


    def test_injected_catalogues_validate_and_keep_unknown(self):
        p=plan_for()
        housing=load_italy_housing()
        housing["properties"][0]["offers"][0]["nightly_eur_min"]=-1
        self.assertEqual(researched_italy_estimate(p,6.3,housing=housing)["coverage"],"unknown")
        honeymoon=load_honeymoon()
        honeymoon["prices"].append(deepcopy(honeymoon["prices"][0]))
        self.assertEqual(researched_italy_estimate(p,6.3,honeymoon=honeymoon)["coverage"],"unknown")

    def test_exact_date_qualifies_ticket_not_whole_stage(self):
        from italy_financial_projection import _ticket_window,_ticket_period_matches
        from datetime import date
        price=next(x for x in load_honeymoon()["prices"] if x["id"]=="capri_landing")
        start,end=date(2027,3,29),date(2027,4,7)
        visits=[{"destination_id":"italy_capri","attractions":[],"exact_date":"2027-04-03"}]
        self.assertFalse(_ticket_period_matches(price,start,end))
        self.assertTrue(_ticket_period_matches(price,*_ticket_window(price,visits,start,end,[4,5,0])))
        visits[0]["exact_date"]="2027-03-31"
        self.assertFalse(_ticket_period_matches(price,*_ticket_window(price,visits,start,end,[4,5,0])))

    def test_tax_reference_expiration_and_historical_scope(self):
        from italy_financial_projection import _tax_period
        tax={"effective_from":"2026-01-01","effective_to":"2026-12-31"}
        self.assertIn("histórica",_tax_period(tax,date(2027,9,13),5))
        self.assertIsNone(_tax_period(tax,date(2028,9,13),5))
        self.assertIsNone(_tax_period({"effective_from":"2027-10-01","effective_to":None},
                                      date(2027,9,13),5))

    def test_non_equivalent_conditions_prevent_stable_id_tiebreak(self):
        housing=load_italy_housing()
        prop=next(p for p in housing["properties"] if p["id"]=="eden_cusmano")
        other=deepcopy(prop["offers"][0])
        other["id"]="eden_cusmano_other"
        other["min_nights"]=2
        prop["offers"].append(other)
        choice,reason=select_lodging(housing,"rome",date(2027,9,9),4)
        self.assertIsNone(choice)
        self.assertIn(other["id"],reason)
        self.assertIn(prop["source_url"],reason)

    def test_fin08_comfort_across_published_season_boundary(self):
        p=plan_for(15,"maiori",5)
        p["departure_date"]="2027-09-08"
        rows=researched_italy_estimate(p,6.3)["components"]
        lodging={x["reference_id"]:x for x in rows["lodging"]["provenance"]}
        self.assertEqual(lodging["quodlibet_rome_double_mid"]["quantity"],1)
        self.assertEqual(lodging["quodlibet_rome_double_high"]["quantity"],4)
        self.assertEqual(lodging["quodlibet_rome_double_mid"]["unit_amount"],175)
        self.assertEqual(lodging["quodlibet_rome_double_high"]["unit_amount"],255)
        self.assertEqual(sum(x["quantity"] for x in lodging.values()),14)
        tax=[x for x in rows["taxes"]["provenance"] if x["reference_id"].startswith("quodlibet_rome")]
        self.assertEqual(len(tax),1)
        self.assertEqual(tax[0]["quantity"],10)

    def test_fin08_naples_nominal_rate_not_discount_floor(self):
        p=plan_for()
        p["italy_proposal"]=flexible_proposal_snapshot(load_honeymoon(),"balanced",
            rome_nights=4,coast_nights=4,naples_nights=1,coast_base="maiori",reset_editorial=True)
        rows=researched_italy_estimate(p,6.3)["components"]
        medea=next(x for x in rows["lodging"]["provenance"] if x["reference_id"]=="medea_naples_double")
        self.assertEqual(medea["unit_amount"],136)
        self.assertFalse(any(x["reference_id"]=="medea_naples_double:tax" for x in rows["taxes"]["provenance"]))

    def test_fin09a_food_profile_arithmetic(self):
        profiles={p["id"]:p for p in load_italy_housing()["food_profiles"]}
        D=lambda v:Decimal(str(v))
        self.assertEqual(D(profiles["economy"]["dinner_per_couple"]),
                         (D(32)+D(2*20+2*2+2*3.5+2))/2)
        self.assertEqual(D(profiles["economy"]["snacks_drinks_per_couple"]),D(2*3.5+6))
        simple=D(2*12+3+2*2.5+2*3.5)
        traditional=D(2*20+3+2*2.5+7+2*6.5)
        special=D(78+29)
        self.assertEqual(D(profiles["balanced"]["dinner_per_couple"]),
                         D("0.30")*simple+D("0.45")*traditional+D("0.25")*special)
        upper=D(2*50+26+3)
        self.assertEqual(D(profiles["comfortable"]["dinner_per_couple"]),
                         (D("0.25")*traditional+D("0.50")*special+D("0.25")*upper).quantize(D(1)))
        keys=("breakfast_per_couple","lunch_per_couple","dinner_per_couple","snacks_drinks_per_couple")
        totals=[sum(D(profiles[name][k]) for k in keys) for name in ("economy","balanced","comfortable")]
        self.assertEqual(totals,[D("99.5"),D("142.05"),D("202")])
