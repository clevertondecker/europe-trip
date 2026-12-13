"""FIN07A/D: independent legs and supplements, no implicit adoption."""
import unittest
from copy import deepcopy
from decimal import Decimal
from unittest.mock import patch

from data_model import load_data
from trip_plan_model import new_plan
from attractions_model import load_attractions
from route_budget_model import current_itinerary_projection
from outing_financial_projection import _select_direction
from financial_adoption_model import adopt_fare,decisions
from log01d_fare_planning_model import itinerary_fare_references


def plan_for(base="mulhouse",packages=None):
    p=new_plan(base=base)
    p["packages"]=packages if packages is not None else {"strasbourg":[]}
    return p


class OutingProjectionTests(unittest.TestCase):
    def setUp(self):
        self.data=load_data()
        self.catalog=load_attractions()

    def project(self,plan,**kw):
        return current_itinerary_projection(self.data,False,plan,use_researched_outings=True,**kw)

    def test_independent_real_directions_and_no_legacy_roundtrip(self):
        p=plan_for()
        report=self.project(p,eur_fx=6.3)
        rows=report["destination_details"]["strasbourg"]["breakdown"]
        self.assertEqual({r["direction"]:r["known_eur"] for r in rows if r["kind"]=="rail_direction"},
                         {"outbound":22,"inbound":32})
        self.assertFalse(any(r["kind"]=="legacy_roundtrip" for r in rows))
        self.assertEqual(report["known_outings_brl"],Decimal("340.20"))
        self.assertEqual(sum(r["amount_brl"] for r in report["rows"] if r["amount_brl"] is not None),
                         report["partial_total_brl"])
        self.assertIsNone(self.project(p,target=70000)["partial_difference_to_target_brl"])

    def test_unilateral_adoption_preserved_and_return_resolved(self):
        p=plan_for()
        refs=itinerary_fare_references(p,["strasbourg"])["strasbourg"]
        state={"rec03a_identity":"fin07a-d-fixture"}
        adopt_fare(state,p,"strasbourg",{"outbound":refs["outbound"]["references"][0],"inbound":None})
        saved=decisions(state,p)
        before=deepcopy((p,state))
        report=self.project(p,adoptions=saved)
        rows=report["destination_details"]["strasbourg"]["breakdown"]
        self.assertEqual({r["direction"]:r["decision_origin"] for r in rows if r["kind"]=="rail_direction"},
                         {"outbound":"adopted","inbound":"automatic"})
        self.assertEqual((p,state),before)

    def test_conflicting_prices_and_discount_remain_pending(self):
        ref={"couple_eur":20,"basis":"calendar_from","source_url":"https://example.org/fare",
             "checked_at":"2026-12-08","observed_date":"2026-12-12","conditions":"Published from, availability pending",
             "brand":"TER","fare_class":"second","eligibility_verified":False}
        self.assertIsNone(_select_direction({"references":[ref,{**ref,"couple_eur":30}]},None)[0])
        self.assertIsNone(_select_direction({"references":[{**ref,"conditions":"Carte Fluo requise"}]},None)[0])
        self.assertIsNone(_select_direction({"references":[ref]},"2027-09-20")[0])
        self.assertEqual(_select_direction({"references":[ref,deepcopy(ref)]},None)[0]["couple_eur"],20)

    def test_group_excludes_independent_fares_and_keeps_admission(self):
        p=plan_for(packages={"strasbourg":[],"colmar":[]})
        from ux48_weekend_groups_model import empty_groups,create_group
        groups=create_group(empty_groups(p),p,self.catalog,name="Fixture",destinations=["strasbourg","colmar"],nights=1)
        report=self.project(p,groups=groups)
        self.assertTrue(all(d["grouping_unresolved"] for d in report["destination_details"].values()))
        self.assertFalse(any(r["kind"] in ("legacy_roundtrip","rail_direction") for r in report["breakdown"]))
        self.assertIsNone(report["known_outings_brl"])
        self.assertIsNone(next(r for r in report["rows"] if r["key"]=="excursions")["amount_brl"])

    def test_documented_free_admission_and_transport_no_duplicate(self):
        p=plan_for(base="colmar",packages={"basel":["basel_munster"],"luxembourg":[]})
        report=self.project(p)
        rows=report["breakdown"]
        ticket=next(r for r in rows if r.get("attraction_id")=="basel_munster")
        self.assertTrue(ticket["documented_free"])
        self.assertEqual(ticket["known_eur"],0)
        self.assertTrue(any(r["kind"]=="local_transport" and r["destination_id"]=="luxembourg" and r["documented_free"] for r in rows))
        self.assertFalse(any("basel_zone_day" in str(r) for r in rows))
        self.assertEqual(len([r for r in rows if r.get("attraction_id")=="basel_munster"]),1)

    def test_corrupt_references_keep_unknown_and_no_fictitious_return(self):
        p=plan_for()
        with patch("log01d_fare_planning_model.itinerary_fare_references",side_effect=ValueError("fixture")),patch(
                "outing_cost_evidence.load_outing_evidence",side_effect=ValueError("fixture")):
            report=self.project(p)
        self.assertIsNone(report["known_outings_brl"])
        self.assertEqual(report["outing_estimate_coverage"],"unknown")
        self.assertFalse(report["breakdown"])
        self.assertTrue(any("nenhum retorno presumido" in x for x in report["pending"]))

    def test_empty_selection_is_not_a_free_trip(self):
        p=plan_for(packages={})
        report=self.project(p)
        self.assertEqual(report["outing_estimate_coverage"],"not_applicable")
        self.assertIsNone(next(r for r in report["rows"] if r["key"]=="excursions")["amount_brl"])


    def test_same_price_different_restrictions_are_not_equivalent(self):
        ref={"couple_eur":20,"basis":"calendar_from","source_url":"https://example.org/fare",
             "checked_at":"2026-12-08","observed_date":"2026-12-12",
             "conditions":"Regular fare","brand":"TER","fare_class":"second"}
        other={**ref,"conditions":"Nonrefundable fare"}
        self.assertIsNone(_select_direction({"references":[ref,other]},None)[0])

    def test_seasonal_hotel_context_not_point_price(self):
        from outing_financial_projection import _hotel_context
        from outing_cost_evidence import planning_references_for_destination
        refs=planning_references_for_destination("interlaken")
        visit={"kind":"dated_span","dates":["2027-10-09","2027-10-10"],"candidate_external_nights":1}
        candidates=[x for r in refs if (x:=_hotel_context(r,visit,None,"metz","interlaken")) is not None]
        self.assertEqual([r["id"] for r in candidates],["bernerhof_oct"])
        self.assertEqual(candidates[0]["planned_nights"],1)
        self.assertFalse(candidates[0]["included_in_budget"])
        self.assertTrue(all(_hotel_context(r,{"kind":"dated_day"},None,"metz","interlaken") is None for r in refs))

    def test_cumulative_currency_provenance_and_unknown_compare(self):
        from financial_comparison_model import compare_route_estimates
        p=plan_for(packages={"strasbourg":[],"lauterbrunnen":["laut_trummelbach"]})
        report=self.project(p,eur_fx=6.333,chf_fx=7.117)
        self.assertEqual(sum(Decimal(str(r["amount_brl"])) for r in report["breakdown"]),report["known_outings_brl"])
        self.assertTrue(all(r["fx"]==(6.333 if r["currency"]=="EUR" else 7.117) for r in report["breakdown"]))
        self.assertIsNone(compare_route_estimates(report,report)["partial_delta_brl"])

    def test_researched_consumer_does_not_label_automatic_as_adopted(self):
        from streamlit.testing.v1 import AppTest
        script="""
from data_model import load_data
from trip_plan_model import new_plan
from route_budget_ui import render_route_budget
p=new_plan(base="mulhouse")
p["packages"]={"strasbourg":[]}
render_route_budget(load_data(),False,p,use_researched_outings=True,target=70000)
"""
        app=AppTest.from_string(script,default_timeout=120).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertTrue(any("diferença não comparável" in x.value for x in app.caption))
        # UX146 exposes independent origin/decision columns in the selected ledger.
        ledger=next(frame.value for frame in app.dataframe
                    if {"Despesa","Origem","Decisão"}<=set(frame.value.columns))
        self.assertIn("Automática",set(ledger["Decisão"]))
        self.assertNotIn("Adotada",set(ledger["Decisão"]))


    def test_single_destination_group_uses_defined_overnight_window(self):
        from outing_financial_projection import _direction_days
        visit={"dates":[],"kind":"hypothetical_one_visit"}
        signature=(("interlaken",),"metz","Férias restantes","2027-10-09",1)
        self.assertEqual(_direction_days(visit,signature,"metz"),("2027-10-09","2027-10-10"))
        self.assertEqual(_direction_days(visit,(*signature[:-1],0),"metz"),(None,None))
        self.assertEqual(_direction_days({"dates":["2027-10-12"],"kind":"dated_day"},None,"metz"),
                         ("2027-10-12","2027-10-12"))
