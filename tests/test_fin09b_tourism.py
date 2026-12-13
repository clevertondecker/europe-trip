"""FIN09B: explicit external hotel nights, single canonical outing aggregation."""
from copy import deepcopy
from decimal import Decimal
import unittest
from data_model import load_data
from attractions_model import load_attractions
from route_budget_model import grounded_itinerary_projection
from ux48_weekend_groups_model import empty_groups,create_group
from tests.test_fin08_reserve_replay import fixture

class Fin09BTourismTests(unittest.TestCase):
    def setUp(self):
        self.plan={**fixture(),"vacation_days":30}
        self.data=load_data()
        self.catalog=load_attractions()

    def project(self,p,**kw):
        return grounded_itinerary_projection(self.data,False,p,eur_fx=6.3,chf_fx=7.1,**kw)

    def test_confirmed_baseline_unchanged_without_attributed_hotel(self):
        for total,expected in ((45,"88974.90"),(50,"94870.97"),(65,"103457.34")):
            with self.subTest(total=total):
                report=self.project({**self.plan,"total_days":total})
                self.assertEqual(report["partial_total_brl"],Decimal(expected))
                self.assertEqual(report["deposit_brl"],Decimal("630.00"))
                self.assertFalse(any(r["kind"]=="extra_hotel" for r in report["breakdown"]))

    def test_explicit_october_single_destination_night(self):
        p=self.plan
        groups=create_group(empty_groups(p),p,self.catalog,name="Interlaken",
            destinations=["interlaken"],start_date="2027-10-09",nights=1)
        before=deepcopy((p,groups))
        base=self.project(p)
        report=self.project(p,groups=groups)
        hotels=[r for r in report["breakdown"] if r["kind"]=="extra_hotel"]
        self.assertEqual(len(hotels),1)
        self.assertEqual((hotels[0]["currency"],hotels[0]["known_eur"],hotels[0]["quantity"]),("CHF",210,1))
        self.assertEqual(Decimal(str(hotels[0]["amount_brl"])),Decimal("1491.00"))
        self.assertEqual(hotels[0]["reference"]["id"],"bernerhof_oct")
        self.assertEqual(hotels[0]["reference"]["couple_unit_min"],180)
        self.assertEqual(hotels[0]["reference"]["couple_unit_max"],240)
        from outing_cost_evidence import complementary_range
        with self.assertRaisesRegex(ValueError,"já incluída"):
            complementary_range([(hotels[0]["reference"],1)],6.3,7.1)
        old={r["key"]:r["amount_brl"] for r in base["rows"]}
        new={r["key"]:r["amount_brl"] for r in report["rows"]}
        self.assertEqual({k:v for k,v in old.items() if k!="excursions"},
                         {k:v for k,v in new.items() if k!="excursions"})
        self.assertEqual(sum(v for v in new.values() if v is not None),report["partial_total_brl"])
        self.assertEqual(report["deposit_brl"],base["deposit_brl"])
        self.assertEqual((p,groups),before)
        print("FIN09B_HOTEL_REPLAY",{"baseline":str(base["partial_total_brl"]),
              "revised":str(report["partial_total_brl"]),"hotel_brl":hotels[0]["amount_brl"],
              "pending":report["pending"]})

    def test_group_without_date_or_multiple_destinations_does_not_infer_hotel(self):
        p=self.plan
        for destinations,start,nights in ((["interlaken"],None,1),
                (["interlaken","basel"],"2027-10-09",1),(["interlaken"],"2027-10-09",0)):
            with self.subTest(destinations=destinations,start=start,nights=nights):
                groups=create_group(empty_groups(p),p,self.catalog,name="Hipótese",
                                    destinations=destinations,start_date=start,nights=nights)
                report=self.project(p,groups=groups)
                self.assertFalse(any(r["kind"]=="extra_hotel" for r in report["breakdown"]))

    def test_two_nights_and_cross_season(self):
        from outing_financial_projection import _supplements
        from outing_cost_evidence import load_outing_evidence
        evidence=load_outing_evidence(catalog=self.catalog)
        for start,nights,expected in (("2027-10-09",2,420),("2027-10-30",3,None)):
            with self.subTest(start=start,nights=nights):
                result=_supplements("interlaken",[],self.catalog,evidence,False,
                    {"kind":"hypothetical_one_visit","dates":[]},
                    (("interlaken",),"selestat","A definir",start,nights),"selestat")
                hotel=result["hotel"]
                if expected is None:
                    self.assertIsNone(hotel)
                else:
                    self.assertEqual(hotel["planning_unit_amount"]*hotel["quantity"],expected)

    def test_selected_published_tickets_and_optional_access(self):
        from outing_financial_projection import _supplements
        from outing_cost_evidence import load_outing_evidence
        evidence=load_outing_evidence(catalog=self.catalog)
        visit={"kind":"hypothetical_one_visit","dates":[]}
        result=_supplements("mulhouse",["mulhouse_auto","mulhouse_historical","mulhouse_train"],
                            self.catalog,evidence,False,visit,None,"selestat")
        self.assertEqual({k:v["amount"] for k,v in result["tickets"].items()},
                         {"mulhouse_auto":19,"mulhouse_historical":0})
        empty=_supplements("mulhouse",[],self.catalog,evidence,False,visit,None,"selestat")
        self.assertEqual(empty["tickets"],{})
        harder=_supplements("interlaken",["interlaken_harder"],self.catalog,evidence,False,visit,None,"selestat")
        self.assertEqual(harder["tickets"],{})

    def test_regional_alternatives_and_dining_context_do_not_change_ledger(self):
        p=self.plan
        report=self.project(p)
        details=report["destination_details"]
        expected={"obernai":{"fluo_group_weekend":40,"alsa_group_alsace":45,"alsa_group_department":28},
                  "basel":{"fluo_group_weekend":40,"alsa_group_alsace":45},
                  "interlaken":{"sbb_saver_day_no_card":104}}
        for dest,prices in expected.items():
            alternatives=details[dest]["directional_references"]["regional_alternatives"]
            self.assertEqual({r["id"]:r["couple_amount"] for r in alternatives},prices)
            self.assertTrue(all(not r["included_in_budget"] for r in alternatives))
        self.assertEqual(details["basel"]["dining_references"][0]["amount"],28)
        self.assertEqual(details["interlaken"]["dining_references"][0]["amount"],16.5)
        self.assertFalse(any(r.get("included_in_budget") for d in details.values()
                             for r in d["dining_references"]))
        self.assertEqual(report["partial_total_brl"],Decimal("103457.34"))
        self.assertEqual(report["known_outings_brl"],Decimal("0.00"))
        self.assertEqual(report["deposit_brl"],Decimal("630.00"))

    def test_grouped_hotel_parity_across_duration_comparison_and_simulation(self):
        from italy_housing_model import current_duration_rows
        from rec08_economic_comparison_model import housing_window
        from data_model import get_scenario
        from route_budget_model import route_budget_projection,simulation_evidence_inputs
        from unified_budget import resolve_french_budget,scenario_total
        from budget_composition_model import compose_budget,simulation_origins
        p=self.plan
        groups=create_group(empty_groups(p),p,self.catalog,name="Interlaken",
                            destinations=["interlaken"],start_date="2027-10-09",nights=1)
        original=deepcopy((p,groups))
        comparisons={r["total_days"]:r["report"] for r in
                     current_duration_rows(self.data,False,p,6.3,7.1,groups=groups)}
        scenario=get_scenario(self.data,p["budget_scenario"])
        budget=resolve_french_budget(scenario,False)
        for total,expected in ((45,"88974.90"),(50,"94870.97"),(65,"103457.34")):
            with self.subTest(total=total):
                candidate={**p,"total_days":total}
                window=housing_window(candidate)
                report=self.project(candidate,groups=groups)
                baseline=self.project(candidate)
                self.assertEqual(baseline["partial_total_brl"],Decimal(expected))
                self.assertEqual(report["partial_total_brl"]-baseline["partial_total_brl"],Decimal("1491.00"))
                self.assertEqual(comparisons[total]["rows"],report["rows"])
                inputs=dict(french_days=total-15,lodging_nights=window["nights"],
                    outings_weekly=0,outing_couple_eur=0,fx_brl_per_eur=6.3,
                    use_budget_dining=True,compare_historical_cap=False)
                automatic=simulation_evidence_inputs(candidate,inputs,eur_fx=6.3,chf_fx=7.1)
                result=scenario_total(scenario,budget,**inputs,**automatic)
                origins=simulation_origins(budget,result,fx=6.3,chf_fx=7.1,window=window)
                composition=compose_budget(scenario,budget,result,custom=True,origins=origins,
                    country="França",italy_days=15,window=window)
                simulation=route_budget_projection(candidate,result,composition=composition,
                    use_researched_outings=True,groups=groups,eur_fx=6.3,chf_fx=7.1)
                amounts=lambda r:{row["key"]:row["amount_brl"] for row in r["rows"]}
                self.assertEqual(amounts(simulation),amounts(report))
                self.assertEqual(simulation["pending"],report["pending"])
                self.assertEqual(simulation["deposit_brl"],baseline["deposit_brl"])
                self.assertEqual(simulation["breakdown"],report["breakdown"])
                self.assertEqual({k:v for k,v in amounts(report).items() if k!="excursions"},
                                 {k:v for k,v in amounts(baseline).items() if k!="excursions"})
                print("FIN09B_GROUP_REPLAY",{"days":total,"baseline":expected,
                      "revised":str(report["partial_total_brl"]),"delta":"1491.00",
                      "deposit":str(report["deposit_brl"]),"pending":report["pending"]})
        self.assertEqual((p,groups),original)

    def test_new_selected_museum_price_reaches_canonical_ledger_once(self):
        from trip_plan_model import new_plan
        from itinerary_flow_model import add_undated_choices,upsert_choice,FRANCE_STAGE
        p=add_undated_choices(new_plan(base="mulhouse"),self.catalog,["mulhouse"],FRANCE_STAGE)
        p=upsert_choice(p,self.catalog,"mulhouse",["mulhouse_auto","mulhouse_historical"])
        report=self.project(p)
        tickets=[r for r in report["breakdown"] if r["kind"]=="admission"]
        self.assertEqual({r["attraction_id"]:r["known_eur"] for r in tickets},
                         {"mulhouse_auto":38,"mulhouse_historical":0})
        self.assertEqual(report["known_outings_brl"],Decimal("239.40"))
        self.assertEqual(next(r["amount_brl"] for r in report["rows"] if r["key"]=="excursions"),
                         Decimal("239.40"))
        self.assertEqual(sum(r["amount_brl"] for r in report["rows"] if r["amount_brl"] is not None),
                         report["partial_total_brl"])

    def test_lunch_difference_uses_actual_automatic_ledger_only(self):
        from outing_cost_evidence import lunch_replacement_reference
        from route_budget_model import outing_hypothesis_scope
        report=self.project(self.plan)
        refs={d:report["destination_details"][d]["dining_references"][0]
              for d in ("basel","interlaken")}
        expected={"basel":("397.60","209.23"),"interlaken":("234.30","45.93")}
        for dest,(alternative,difference) in expected.items():
            ref=refs[dest]
            delta=lunch_replacement_reference(report,ref)
            self.assertIsNotNone(delta)
            self.assertEqual(delta["baseline_brl"],Decimal("188.37"))
            self.assertEqual(delta["alternative_brl"],Decimal(alternative))
            self.assertEqual(delta["difference_brl"],Decimal(difference))
            self.assertEqual(len(delta["baseline_sources"]),2)
            self.assertGreaterEqual(delta["max_couple_lunches"],2)
            self.assertIsNone(lunch_replacement_reference(report,{**ref,"amount":1}))
        manual=deepcopy(report)
        row=next(r for r in manual["rows"] if r["key"]=="dining")
        row["decision_origin"]="manual"
        self.assertIsNone(lunch_replacement_reference(manual,refs["basel"]))
        row["decision_origin"]="adopted"
        self.assertIsNone(lunch_replacement_reference(manual,refs["basel"]))
        self.assertNotEqual(outing_hypothesis_scope("fixture",self.plan,report),
                            outing_hypothesis_scope("fixture",self.plan,manual))
        self.assertEqual(report["partial_total_brl"],Decimal("103457.34"))

    def test_lunch_context_without_ledger_preserves_legacy_scope(self):
        from outing_cost_evidence import lunch_replacement_reference
        from route_budget_model import outing_hypothesis_scope
        report=self.project(self.plan)
        ref=report["destination_details"]["basel"]["dining_references"][0]
        original=outing_hypothesis_scope("fixture",self.plan,report)
        missing={k:v for k,v in report.items() if k!="rows"}
        for legacy in (missing,{**report,"rows":None},{**report,"rows":[]}):
            with self.subTest(rows=legacy.get("rows")):
                self.assertIsNone(lunch_replacement_reference(legacy,ref))
                scope=outing_hypothesis_scope("fixture",self.plan,legacy)
                self.assertEqual(scope,outing_hypothesis_scope("fixture",self.plan,missing))
                self.assertNotEqual(scope,original)

    def test_lunch_calendar_group_dates_and_scope(self):
        from outing_cost_evidence import lunch_replacement_reference
        from route_budget_model import outing_hypothesis_scope
        p=self.plan
        def project_group(start,nights=0,name="Interlaken"):
            groups=create_group(empty_groups(p),p,self.catalog,name=name,
                destinations=["interlaken"],start_date=start,nights=nights)
            return self.project(p,groups=groups)
        def delta(report):
            ref=report["destination_details"]["interlaken"]["dining_references"][0]
            return lunch_replacement_reference(report,ref)
        def scope(report):
            return outing_hypothesis_scope("fixture",p,report)
        # UX48 accepts Saturday starts only, and reserves both weekend days.
        with self.assertRaisesRegex(ValueError,"Fim de semana inválido"):
            project_group("2027-10-10")
        saturday=project_group("2027-10-09")
        self.assertEqual(saturday["destination_details"]["interlaken"]["financial_selection"]["lunch_dates"],
                         ("2027-10-09","2027-10-10"))
        self.assertIsNotNone(delta(saturday))
        self.assertIsNotNone(delta(project_group("2027-10-09",1)))
        self.assertIsNotNone(delta(self.project(p)))
        self.assertNotEqual(scope(project_group("2027-10-16")),scope(saturday))
        self.assertEqual(scope(saturday),scope(project_group("2027-10-09",name="Outro nome")))
        for day,eligible in (("2027-10-10",False),("2027-10-09",True)):
            with self.subTest(day=day):
                assigned={**p,"assignments":{day:"interlaken"}}
                self.assertEqual(delta(self.project(assigned)) is not None,eligible)
                groups=create_group(empty_groups(assigned),assigned,self.catalog,
                    name="Interlaken",destinations=["interlaken"],start_date="2027-10-09",nights=0)
                report=self.project(assigned,groups=groups)
                self.assertEqual(report["destination_details"]["interlaken"]["financial_selection"]["lunch_dates"],(day,))
                self.assertEqual(delta(report) is not None,eligible)

    def test_lunch_invalid_provenance_fails_closed(self):
        from outing_cost_evidence import lunch_replacement_reference
        from route_budget_model import outing_hypothesis_scope
        report=self.project(self.plan)
        ref=report["destination_details"]["basel"]["dining_references"][0]
        for malformed in (None,[{}],[None],[{"reference_id":None}],
                          [{"reference_id":"fin09a:lunch:broken"}]):
            with self.subTest(provenance=malformed):
                broken=deepcopy(report)
                row=next(r for r in broken["rows"] if r["key"]=="dining")
                row["provenance"]=malformed
                self.assertIsNone(lunch_replacement_reference(broken,ref))
                self.assertNotEqual(outing_hypothesis_scope("fixture",self.plan,broken),
                                    outing_hypothesis_scope("fixture",self.plan,report))

    def test_lunch_hypothesis_explicit_confirmation_and_no_full_meal_addition(self):
        from streamlit.testing.v1 import AppTest
        report=self.project(self.plan)
        app=AppTest.from_string("""
import streamlit as st
from route_budget_ui import _prepare_complementary_range
from ux_widget_state import widget_state
_prepare_complementary_range(st.session_state["report"],"fin09b",6.3,7.1)
for name in ("low","high"):
    st.number_input(name,min_value=0.,value=None,
        **widget_state("fin04a_"+name+"_fin09b",None,lambda x:x is None or x>=0))
""",default_timeout=60)
        app.session_state["report"]=report
        app.run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        app.checkbox(key="fin04a_prepare_fin09b").check().run()
        for dest in ("basel","interlaken"):
            widget=app.selectbox(key="fin04a_lunch_fin09b_"+dest)
            widget.set_value(widget.options[1]).run()
        self.assertIsNone(app.number_input(key="fin04a_low_fin09b").value)
        self.assertTrue(next(b for b in app.button if b.key.startswith("fin04a_copy_extra_")).disabled)
        next(c for c in app.checkbox if c.key.startswith("fin04a_confirm_extra_")).check().run()
        next(b for b in app.button if b.key.startswith("fin04a_copy_extra_")).click().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(app.number_input(key="fin04a_low_fin09b").value,255.16)
        self.assertEqual(app.number_input(key="fin04a_high_fin09b").value,255.16)
        self.assertEqual(app.session_state["report"]["partial_total_brl"],Decimal("103457.34"))

    def test_itinerary_regional_alternatives_leave_base_comparison_unchanged(self):
        from data26b1_fare_reference_model import load_fare_references
        from log01d_fare_planning_model import regional_price_options,corridor_candidates
        products=regional_price_options(load_fare_references()["regional_products"])
        self.assertEqual(corridor_candidates("selestat","obernai",products),[])
        self.assertEqual(corridor_candidates("colmar","basel",products),[])
        self.assertEqual(set(corridor_candidates("selestat","obernai",products,itinerary=True)),
                         {"fluo_group_weekend","alsa_group_alsace","alsa_group_department"})
