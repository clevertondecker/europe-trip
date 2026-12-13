"""FIN10B: shared expenses are partial, scoped and reconciled."""
import unittest
from copy import deepcopy
from decimal import Decimal as D
from unittest.mock import patch

from attractions_model import load_attractions
from data_model import load_data
from financial_dashboard_model import planning_reserve_summary
from route_budget_model import grounded_itinerary_projection,outing_hypothesis_scope
from tests.test_fin08_reserve_replay import fixture
from ux45_outing_contract import apply_outing
from ux48_weekend_groups_model import empty_groups,create_group,update_group


class Fin10GroupFinancialTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog=load_attractions()
        cls.data=load_data()

    def setUp(self):
        self.plan={**fixture(),"base_city":"colmar","vacation_days":20}
        for dest in ("lauterbrunnen","wengen"):
            ids=[a["id"] for a in self.catalog["attractions"] if a["destination_id"]==dest][:1]
            self.plan,_=apply_outing(self.plan,self.catalog,dest,ids,confirmed=True)
        self.dests=["interlaken","lauterbrunnen","wengen"]

    def group(self,**kw):
        return create_group(empty_groups(self.plan),self.plan,self.catalog,name="Alpes",
                            destinations=self.dests,start_date="2027-10-09",**kw)

    def project(self,groups=None,plan=None,**kw):
        return grounded_itinerary_projection(self.data,False,plan or self.plan,eur_fx=6.3,chf_fx=7.1,
                                              groups=groups,**kw)

    def bridge(self,report):
        self.assertTrue(report["available"],report["pending"])
        total=sum((D(str(row["amount_brl"])) for row in report["breakdown"]),D(0))
        self.assertEqual(total,report["known_outings_brl"] or D(0))
        details=[d for d in report["destination_details"].values()]+list(report["group_details"].values())
        self.assertEqual(sum((d["known_brl"] or D(0) for d in details),D(0)),total)
        self.assertEqual(sum((r["amount_brl"] for r in report["rows"] if r["amount_brl"] is not None),D(0)),
                         report["partial_total_brl"])

    def test_temporary_base_hotel_once_and_dispersion(self):
        legacy=self.group(nights=2)
        base=self.project(legacy)
        self.assertFalse(base["group_details"])
        state=self.group(strategy="temporary_base",nights=2,overnight_location_id="interlaken")
        before=deepcopy((self.plan,state))
        with patch("log01d_fare_planning_model.directed_fare_references",return_value={}):
            report=self.project(state)
        self.bridge(report)
        gid=state["groups"][0]["id"]
        details=report["group_details"][gid]
        hotel=[r for r in report["breakdown"] if r["kind"]=="extra_hotel"]
        self.assertEqual(len(hotel),1)
        self.assertEqual((hotel[0]["group_id"],hotel[0]["quantity"],hotel[0]["currency"]),
                         (gid,2,"CHF"))
        self.assertNotIn("destination_id",hotel[0])
        self.assertEqual(D(str(hotel[0]["amount_brl"])),D("2982.00"))
        self.assertEqual(details["known_brl"],D("2982.00"))
        from financial_dashboard_model import dashboard_projection
        from stage_expense_distribution_ui import STAY_KEYS, stage_distribution, outing_details
        from data_model import money_brl
        view=dashboard_projection(report)
        snapshot=deepcopy(report)
        item=next(i for i in stage_distribution(view,report,STAY_KEYS)["expenses"] if i["key"]=="outings")
        self.assertEqual(item["value"],view["by_key"]["outings"]["amount_brl"])
        self.assertEqual(item["value"],report["known_outings_brl"])
        html=outing_details(report,item["value"])
        self.assertIn("Alpes · viagem agrupada",html)
        self.assertIn("Compartilhado: "+money_brl(details["known_brl"]),html)
        self.assertIn("Subtotal parcial do grupo: "+money_brl(details["total_known_brl"]),html)
        self.assertNotIn("Detalhamento parcial ou incompatível",html)
        self.assertEqual(report,snapshot)
        broken=deepcopy(report)
        broken["group_details"][gid]["total_known_brl"]+=D("0.01")
        self.assertIn("Detalhamento parcial ou incompatível",outing_details(broken,item["value"]))
        self.assertEqual(report["partial_total_brl"]-base["partial_total_brl"],D("2982.00"))
        self.assertEqual(planning_reserve_summary(report,self.plan)["outing_hotel_upside_brl"],D("426.00"))
        self.assertEqual(report["deposit_brl"],base["deposit_brl"])
        self.assertEqual({r["key"]:r["amount_brl"] for r in report["rows"] if r["key"]!="excursions"},
                         {r["key"]:r["amount_brl"] for r in base["rows"] if r["key"]!="excursions"})
        self.assertEqual((self.plan,state),before)

    def test_partial_exact_pair_and_scope_invalidation(self):
        self.plan["assignments"]={"2027-10-10":"lauterbrunnen","2027-10-11":"wengen"}
        state=self.group(strategy="temporary_base",nights=2,overnight_location_id="interlaken")
        gid=state["groups"][0]["id"]
        def ref(a,b,cur,value,observed):
            return {"origin_id":a,"destination_id":b,"currency":cur,"couple_amount":value,
                    "source_url":"https://example.org/synthetic-test-only","observed_date":observed,
                    "checked_at":"2026-12-01","basis":"calendar_from","brand":"fixture",
                    "fare_class":"second","conditions":"Preço desde, por adulto na fonte.",
                    "eligibility_verified":False}
        synthetic={("colmar","interlaken"):{"references":[ref("colmar","interlaken","EUR",40,"2026-12-12")]},
                   ("interlaken","lauterbrunnen"):{"references":[ref("interlaken","lauterbrunnen","CHF",16,"2026-12-13")]}}
        with patch("log01d_fare_planning_model.directed_fare_references",return_value=synthetic):
            report=self.project(state)
            self.bridge(report)
            legs=[r for r in report["group_details"][gid]["breakdown"] if r["kind"]=="rail_direction"]
            self.assertEqual(len(legs),2)
            self.assertEqual({(r["origin_id"],r["arrival_id"],r["currency"],r["known_eur"]) for r in legs},
                             {("colmar","interlaken","EUR",40),("interlaken","lauterbrunnen","CHF",16)})
            self.assertEqual(sum(D(str(r["amount_brl"])) for r in legs),D("365.60"))
            self.assertTrue(any("lauterbrunnen → interlaken" in x for x in report["group_details"][gid]["pending"]))
            scope=outing_hypothesis_scope("fixture",self.plan,report)
            renamed=update_group(state,self.plan,self.catalog,gid,name="Outro",notes="Somente edição")
            self.assertEqual(outing_hypothesis_scope("fixture",self.plan,self.project(renamed)),scope)
            changed=update_group(state,self.plan,self.catalog,gid,strategy="continuous")
            self.assertNotEqual(outing_hypothesis_scope("fixture",self.plan,self.project(changed)),scope)

    def test_wrong_base_and_undated_groups_do_not_price_hotel(self):
        state=self.group(strategy="temporary_base",nights=1,overnight_location_id="interlaken")
        gid=state["groups"][0]["id"]
        for plan,groups in (({**self.plan,"base_city":"selestat"},state),
                            (self.plan,update_group(state,self.plan,self.catalog,gid,start_date=None))):
            with self.subTest(base=plan["base_city"],start=groups["groups"][0]["start_date"]):
                report=self.project(groups,plan)
                self.bridge(report)
                self.assertFalse(report["group_details"][gid]["breakdown"])
                self.assertTrue(report["group_details"][gid]["pending"])


    def test_published_swiss_tariffs_cover_window_not_unknown_weekday(self):
        from log01d_fare_planning_model import directed_fare_references
        from outing_financial_projection import _select_direction
        pairs=[("interlaken","lauterbrunnen"),("lauterbrunnen","interlaken"),
               ("interlaken","wengen"),("wengen","interlaken"),
               ("lauterbrunnen","wengen"),("wengen","lauterbrunnen")]
        refs=directed_fare_references(pairs)
        expected=(16.4,16.4,31.2,31.2,14.8,14.8)
        for pair,price in zip(pairs,expected):
            chosen,_=_select_direction(refs[pair],None,window=("2027-10-09","2027-10-11"))
            self.assertEqual((chosen["currency"],chosen["couple_amount"],chosen["basis"]),
                             ("CHF",price,"published_tariff"))
            self.assertEqual((chosen["origin_id"],chosen["destination_id"]),pair)
            published=[r for r in refs[pair]["references"] if r["basis"]=="published_tariff"]
            self.assertIsNone(_select_direction({"references":published},None,
                                                window=("2027-12-10","2027-12-12"))[0])

    def test_group_replay_45_50_65_with_published_fares(self):
        state=self.group(strategy="temporary_base",nights=2,overnight_location_id="interlaken")
        gid=state["groups"][0]["id"]
        for total in (45,50,65):
            with self.subTest(total=total):
                plan={**self.plan,"total_days":total}
                baseline=self.project(plan=plan)
                report=self.project(state,plan)
                self.bridge(report)
                group=report["group_details"][gid]
                published=[row for row in group["breakdown"] if
                           row.get("reference",{}).get("basis")=="published_tariff"]
                self.assertEqual(len(published),4)
                self.assertEqual(sum(D(str(row["known_eur"])) for row in published),D("95.2"))
                self.assertEqual(sum(D(str(row["amount_brl"])) for row in published),D("675.92"))
                envelope=planning_reserve_summary(report,plan)
                self.assertEqual(envelope["outing_hotel_upside_brl"],D("426.00"))
                self.assertEqual(report["deposit_brl"],baseline["deposit_brl"])
                print("FIN10_GROUP_REPLAY",{"days":total,"strategy":"temporary_base",
                    "baseline":str(baseline["partial_total_brl"]),
                    "subtotal":str(report["partial_total_brl"]),
                    "shared":str(group["known_brl"]),"group_total":str(group["total_known_brl"]),
                    "reserve":str(envelope["recommended_brl"]),"deposit":str(envelope["deposit_brl"]),
                    "pending":group["pending"]})

    def test_fin11a_regular_dated_reference_and_delta(self):
        from data26b1_fare_reference_model import load_fare_references, validate_observed_regular_directions
        from log01d_fare_planning_model import regular_direction_references
        from outing_financial_projection import _select_direction
        from datetime import date
        from italy_housing_model import current_duration_rows
        raw=load_fare_references()
        samples=raw["observed_regular_directions"]
        self.assertEqual(len(samples),2)
        for change in ({"amount_minor":7901},{"discount_eligibility":"card"},{"passengers":2},
                       {"currency":"EUR"},{"travel_date":"2027-01-17"}):
            broken=deepcopy(samples)
            broken[0].update(change)
            with self.assertRaises(ValueError):
                validate_observed_regular_directions(broken,date.fromisoformat(raw["checked_at"]))
        refs=regular_direction_references([("colmar","interlaken"),("interlaken","colmar")])
        out=refs[("colmar","interlaken")][0]
        self.assertEqual((out["currency"],out["couple_amount"]),( "CHF",158))
        self.assertIsNone(_select_direction({"references":[out]},None)[0])
        self.assertIsNone(_select_direction({"references":[out]},"2027-10-10")[0])
        self.assertEqual(_select_direction({"references":[out]},"2027-10-09")[0]["basis"],"observed_regular")
        self.assertIsNone(_select_direction({"references":[out,{**out,"couple_amount":160}]},"2027-10-09")[0])
        state=self.group(strategy="temporary_base",nights=2,overnight_location_id="interlaken")
        gid=state["groups"][0]["id"]
        for vacation in (20,30):
            for total in (45,50,65):
                plan={**self.plan,"total_days":total,"vacation_days":vacation}
                snapshot=deepcopy((plan,state))
                with patch("log01d_fare_planning_model.regular_direction_references",return_value={}):
                    before=self.project(state,plan)
                after=self.project(state,plan)
                self.bridge(after)
                old={r["key"]:r["amount_brl"] for r in before["rows"]}
                new={r["key"]:r["amount_brl"] for r in after["rows"]}
                self.assertEqual({k:v for k,v in old.items() if k!="excursions"},
                                 {k:v for k,v in new.items() if k!="excursions"})
                self.assertEqual(after["partial_total_brl"]-before["partial_total_brl"],D("2243.60"))
                legs=[r for r in after["group_details"][gid]["breakdown"] if
                      r.get("reference",{}).get("basis")=="observed_regular"]
                self.assertEqual(len(legs),2)
                self.assertEqual(sum(D(str(r["amount_brl"])) for r in legs),D("2243.60"))
                self.assertEqual(after["group_details"][gid]["known_brl"],D("5901.52"))
                self.assertEqual(after["deposit_brl"],before["deposit_brl"])
                e=planning_reserve_summary(after,plan)
                self.assertFalse(e["complete"])
                print("FIN11A_REGULAR_REPLAY",{"days":total,"vacation":vacation,
                    "before":str(before["partial_total_brl"]),"after":str(after["partial_total_brl"]),
                    "recommendation":str(e["recommended_brl"]),"deposit":str(e["deposit_brl"]),
                    "cash":str(e["cash_with_known_deposit_brl"]),"pending":after["pending"]})
                self.assertEqual((plan,state),snapshot)
        # Independent undated outings keep the same coverage as FIN11C.
        direct=self.project()
        self.assertFalse(any(r.get("reference",{}).get("basis")=="observed_regular"
                             for r in direct["breakdown"]))
        context=direct["destination_details"]["interlaken"]["financial_selection"]["regular_direction_context"]
        self.assertEqual(len(context),2)
        self.assertFalse(any(r["included_in_budget"] for r in context))
        # A scheduled single destination has a real occurrence in either direction.
        plan={**self.plan,"assignments":{"2027-10-09":"interlaken"}}
        report=self.project(plan=plan)
        self.bridge(report)
        legs=[r for r in report["destination_details"]["interlaken"]["breakdown"]
              if r.get("reference",{}).get("basis")=="observed_regular"]
        self.assertEqual(len(legs),1)
        self.assertEqual(legs[0]["direction"],"outbound")
        self.assertEqual(D(str(legs[0]["amount_brl"])),D("1121.80"))
        context=report["destination_details"]["interlaken"]["financial_selection"]["regular_direction_context"]
        self.assertEqual([r["direction"] for r in context if r["included_in_budget"]],["outbound"])

    def test_fin12a_remove_member_preserves_shared_scope_and_reprices(self):
        from ux45_outing_contract import remove_outing
        from ux48_weekend_groups_model import reconcile_removed_outings
        state=self.group(strategy="temporary_base",nights=2,overnight_location_id="interlaken")
        gid=state["groups"][0]["id"]
        snapshot=deepcopy((self.plan,state))
        before=self.project(state)
        trimmed,_=remove_outing(self.plan,self.catalog,"wengen",confirmed=True)
        groups=reconcile_removed_outings(state,trimmed,self.catalog)
        self.assertEqual(groups["groups"][0]["strategy"],"temporary_base")
        self.assertEqual(groups["groups"][0]["overnight_location_id"],"interlaken")
        after=self.project(groups,trimmed)
        self.bridge(before)
        self.bridge(after)
        self.assertEqual(before["group_details"][gid]["known_brl"],D("5901.52"))
        self.assertEqual(after["group_details"][gid]["known_brl"],D("5458.48"))
        self.assertEqual(before["partial_total_brl"]-after["partial_total_brl"],D("443.04"))
        old={r["key"]:r["amount_brl"] for r in before["rows"] if r["key"]!="excursions"}
        new={r["key"]:r["amount_brl"] for r in after["rows"] if r["key"]!="excursions"}
        self.assertEqual(old,new)
        self.assertNotIn("wengen",after["destination_details"])
        self.assertFalse(any(r.get("origin_id")=="wengen" or r.get("arrival_id")=="wengen"
                             for r in after["breakdown"]))
        # Removing the actual overnight location requires review, not an
        # invented replacement hotel or a transfer to an unrelated city.
        without_pole,_=remove_outing(trimmed,self.catalog,"interlaken",confirmed=True)
        revised=reconcile_removed_outings(groups,without_pole,self.catalog)
        self.assertNotIn("strategy",revised["groups"][0])
        self.assertNotIn("overnight_location_id",revised["groups"][0])
        unknown=self.project(revised,without_pole)
        self.assertFalse(unknown["group_details"])
        self.assertFalse(any(r["kind"]=="extra_hotel" for r in unknown["breakdown"]))
        empty,_=remove_outing(without_pole,self.catalog,"lauterbrunnen",confirmed=True)
        self.assertFalse(reconcile_removed_outings(revised,empty,self.catalog)["groups"])
        self.assertEqual((self.plan,state),snapshot)
        print("FIN12A_A1_GROUP_REPLAY",{"before":str(before["partial_total_brl"]),
              "after":str(after["partial_total_brl"]),"known_group_before":"5901.52",
              "known_group_after":"5458.48","delta":"-443.04"})

    def test_fin12a_group_preparation_matches_confirmed_mutation(self):
        from ux45_outing_contract import remove_outing
        from ux48_weekend_groups_model import prepare_plan_groups
        from planning_session import _commit
        import planning_session
        state=self.group(strategy="temporary_base",nights=2,overnight_location_id="interlaken")
        session={"advisor_plan":deepcopy(self.plan),"ux48_weekend_groups":deepcopy(state)}
        before=deepcopy(session)
        candidate,_=remove_outing(self.plan,self.catalog,"wengen",confirmed=True)
        preview=prepare_plan_groups(self.plan,candidate,state,self.catalog)
        self.assertEqual(session,before)
        self.assertEqual(state,before["ux48_weekend_groups"])
        preview_report=self.project(preview,candidate)
        with patch.object(planning_session.st,"session_state",session), \
             patch.object(planning_session,"bootstrap",return_value=self.plan), \
             patch.object(planning_session,"sync_legacy_view"):
            self.assertEqual(_commit(candidate),candidate)
        self.assertEqual(session["ux48_weekend_groups"],preview)
        confirmed_report=self.project(session["ux48_weekend_groups"],session["advisor_plan"])
        self.assertEqual(preview_report,confirmed_report)
        self.assertEqual(preview_report["group_details"][state["groups"][0]["id"]]["known_brl"],D("5458.48"))
        incompatible=deepcopy(self.plan)
        incompatible["assignments"]["2027-10-09"]="basel"
        with self.assertRaises(ValueError):
            prepare_plan_groups(self.plan,incompatible,state,self.catalog)
        foreign={**candidate,"plan_id":"trip-other-fixture"}
        with self.assertRaises(ValueError):
            prepare_plan_groups(self.plan,foreign,state,self.catalog)
        self.assertIsNone(prepare_plan_groups(self.plan,candidate,None,self.catalog))
        self.assertEqual(state,before["ux48_weekend_groups"])

    def test_fin12a_review_contract_rejects_stale_and_confirms_once(self):
        from ux45_outing_contract import remove_outing
        from financial_comparison_model import review_itinerary_change
        import planning_session
        state=self.group(strategy="temporary_base",nights=2,overnight_location_id="interlaken")
        session={"advisor_plan":deepcopy(self.plan),"ux48_weekend_groups":deepcopy(state),
                 "rec03a_identity":"fixture"}
        snapshot=deepcopy(session)
        candidate,_=remove_outing(self.plan,self.catalog,"wengen",confirmed=True)
        current=self.project(state)
        review=review_itinerary_change(self.data,False,self.plan,candidate,
            identity="fixture",groups=state,current_report=current)
        self.assertEqual(session,snapshot)
        self.assertEqual(review["before"]["partial_total_brl"]-review["after"]["partial_total_brl"],D("443.04"))
        with patch.object(planning_session.st,"session_state",session), \
             patch.object(planning_session,"bootstrap",return_value=self.plan), \
             patch.object(planning_session,"sync_legacy_view"):
            self.assertIsNone(planning_session.confirm_financial_review(
                self.data,False,review,candidate,confirmed=False))
            self.assertEqual(session,snapshot)
            with self.assertRaises(ValueError):
                planning_session.confirm_financial_review(self.data,False,review,candidate,
                                                            confirmed=True,eur_fx=6.4)
            self.assertEqual(session,snapshot)
            with patch.object(planning_session,"_commit",wraps=planning_session._commit) as commit:
                confirmed=planning_session.confirm_financial_review(self.data,False,review,candidate,confirmed=True)
                commit.assert_called_once()
        self.assertEqual(confirmed["after"],review["after"])
        self.assertEqual(confirmed["after_envelope"],review["after_envelope"])
        self.assertEqual(session["advisor_plan"],candidate)
        self.assertEqual(session["ux48_weekend_groups"],review["groups"])

    def test_fin12a_group_only_review_shares_mutation_and_rejects_old_groups(self):
        from financial_comparison_model import review_itinerary_change
        import planning_session
        state=self.group(strategy="temporary_base",nights=2,overnight_location_id="interlaken")
        gid=state["groups"][0]["id"]
        changed=update_group(state,self.plan,self.catalog,gid,nights=1)
        review=review_itinerary_change(self.data,False,self.plan,self.plan,
            identity="fixture",groups=state,candidate_groups=changed)
        session={"advisor_plan":deepcopy(self.plan),"ux48_weekend_groups":deepcopy(state),
                 "rec03a_identity":"fixture"}
        with patch.object(planning_session.st,"session_state",session), \
             patch.object(planning_session,"bootstrap",return_value=self.plan):
            changed_other=update_group(state,self.plan,self.catalog,gid,nights=3)
            session["ux48_weekend_groups"]=changed_other
            with self.assertRaises(ValueError):
                planning_session.confirm_financial_review(self.data,False,review,self.plan,
                    candidate_groups=changed,confirmed=True)
            self.assertEqual(session["ux48_weekend_groups"],changed_other)
            session["ux48_weekend_groups"]=state
            result=planning_session.confirm_financial_review(self.data,False,review,self.plan,
                candidate_groups=changed,confirmed=True)
        self.assertEqual(result["after"],review["after"])
        self.assertEqual(session["ux48_weekend_groups"],changed)
        self.assertEqual(session["advisor_plan"],self.plan)

    def test_independent_editorial_order_does_not_change_scope(self):
        self.plan["assignments"]={"2027-10-09":"lauterbrunnen","2027-10-10":"wengen"}
        state=self.group(strategy="independent")
        gid=state["groups"][0]["id"]
        report=self.project(state)
        reordered=update_group(state,self.plan,self.catalog,gid,
                               destinations=list(reversed(self.dests)),strategy="independent")
        self.assertEqual(outing_hypothesis_scope("fixture",self.plan,report),
                         outing_hypothesis_scope("fixture",self.plan,self.project(reordered)))


    def test_continuous_internal_fares_and_hotel_quantities(self):
        for nights in (0,1,2):
            state=self.group(strategy="continuous",nights=nights,
                             overnight_location_id="interlaken" if nights else None)
            gid=state["groups"][0]["id"]
            report=self.project(state)
            self.bridge(report)
            detail=report["group_details"][gid]
            internal=[r for r in detail["breakdown"] if r.get("reference",{}).get("basis")=="published_tariff"]
            self.assertEqual([(r["origin_id"],r["arrival_id"]) for r in internal],
                             [("interlaken","lauterbrunnen"),("lauterbrunnen","wengen")])
            self.assertEqual(sum(D(str(r["amount_brl"])) for r in internal),D("221.52"))
            hotels=[r for r in detail["breakdown"] if r["kind"]=="extra_hotel"]
            self.assertEqual(sum(r["quantity"] for r in hotels),nights)
            self.assertEqual(len(hotels),int(nights>0))

    def test_selected_duration_reuses_group_projection(self):
        from italy_housing_model import current_duration_rows
        state=self.group(strategy="temporary_base",nights=2,overnight_location_id="interlaken")
        gid=state["groups"][0]["id"]
        rows=current_duration_rows(self.data,False,self.plan,6.3,7.1,groups=state)
        for total in (45,50,65):
            with self.subTest(total=total):
                plan={**self.plan,"total_days":total}
                selected=next(r["report"] for r in rows if r["total_days"]==total)
                reference=self.project(state,plan)
                self.assertIsNotNone(selected)
                self.assertEqual(selected["partial_total_brl"],reference["partial_total_brl"])
                self.assertEqual(selected["group_details"][gid],reference["group_details"][gid])
                self.assertEqual(planning_reserve_summary(selected,plan),
                                 planning_reserve_summary(reference,plan))


    def test_shared_calendar_conflict_keeps_group_pending(self):
        state=self.group(strategy="temporary_base",nights=2,overnight_location_id="interlaken")
        gid=state["groups"][0]["id"]
        conflicting=deepcopy(state)
        conflicting["rest_weekends"]=["2027-10-09"]
        report=self.project(conflicting)
        self.bridge(report)
        self.assertFalse(report["group_details"][gid]["breakdown"])
        self.assertTrue(report["group_details"][gid]["pending"])

    def test_insufficient_independent_dates_do_not_infer_three_day_trips(self):
        state=self.group(strategy="independent")
        gid=state["groups"][0]["id"]
        report=self.project(state)
        self.bridge(report)
        self.assertFalse(report["group_details"][gid]["breakdown"])
        self.assertTrue(any("Datas de bate-volta insuficientes" in x for x in report["group_details"][gid]["pending"]))

    def test_simulated_group_envelope_matches_current_projection(self):
        from data_model import get_scenario
        from rec08_economic_comparison_model import housing_window
        from unified_budget import resolve_french_budget,scenario_total
        from budget_composition_model import compose_budget,simulation_origins
        from route_budget_model import route_budget_projection,simulation_evidence_inputs
        state=self.group(strategy="temporary_base",nights=2,overnight_location_id="interlaken")
        plan=self.plan
        window=housing_window(plan)
        scenario=get_scenario(self.data,plan["budget_scenario"])
        budget=resolve_french_budget(scenario,False)
        inputs=dict(french_days=50,lodging_nights=window["nights"],outings_weekly=0,
            outing_couple_eur=0,fx_brl_per_eur=6.3,use_budget_dining=True,compare_historical_cap=False)
        automatic=simulation_evidence_inputs(plan,inputs,eur_fx=6.3,chf_fx=7.1)
        result=scenario_total(scenario,budget,**inputs,**automatic)
        origins=simulation_origins(budget,result,fx=6.3,chf_fx=7.1,window=window)
        composition=compose_budget(scenario,budget,result,custom=True,origins=origins,
            country="França",italy_days=15,window=window)
        simulation=route_budget_projection(plan,result,composition=composition,use_researched_outings=True,
            eur_fx=6.3,chf_fx=7.1,groups=state)
        current=self.project(state)
        self.bridge(simulation)
        self.assertEqual(current["group_details"],simulation["group_details"])
        # Compare canonical monetary rows, not consumer-specific presentation labels.
        def amounts(report):
            return {row["key"]: row["amount_brl"] for row in report["rows"]}
        self.assertEqual(amounts(current), amounts(simulation))
        for key in ("basket", "pending", "conditional", "destination_details", "breakdown"):
            self.assertEqual(current[key], simulation[key], key)
        for key in ("partial_total_brl","known_outings_brl","deposit_brl"):
            self.assertEqual(current[key],simulation[key],key)
        a=planning_reserve_summary(current,plan)
        b=planning_reserve_summary(simulation,plan)
        for key in ("recommended_brl","currency_sensitivity","cash_with_known_deposit_brl"):
            self.assertEqual(a[key],b[key],key)
