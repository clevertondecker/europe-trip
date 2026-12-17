"""FIN12B: canonical review interaction, call counts and stale-context guards."""
from copy import deepcopy
from decimal import Decimal
from time import perf_counter
from unittest import TestCase
from unittest.mock import patch
import streamlit as st

import itinerary_financial_review_ui as ui
import planning_session
import route_budget_model as budget
import quote_research_ui as quotes
from attractions_model import load_attractions
from data_model import load_data
from financial_adoption_model import adopt_private_quote, decisions
from financial_comparison_model import review_itinerary_change
from planning_store import change_plan
from quote_research_model import empty_collection, new_quote, upsert_quote
from tests.test_fin08_reserve_replay import fixture


class Fin12BReviewTests(TestCase):
    def setUp(self):
        self.plan=fixture()
        self.catalog=load_attractions()
        self.data=load_data()
        self.state={"advisor_plan":deepcopy(self.plan),"rec03a_identity":"public-fixture",
                    ui.CONTEXT:{"data":self.data,"source_live":False}}
        p=patch.object(st,"session_state",self.state)
        p.start()
        self.addCleanup(p.stop)
        p=patch.object(planning_session,"bootstrap",side_effect=lambda: self.state["advisor_plan"])
        p.start()
        self.addCleanup(p.stop)
        p=patch.object(planning_session,"sync_legacy_view")
        p.start()
        self.addCleanup(p.stop)

    def prepare(self):
        return ui.outing_candidate(self.catalog,"basel",[],remove=True)

    def test_prepare_rerun_cancel_confirm_and_consumed_token(self):
        with patch.object(budget,"grounded_itinerary_projection",wraps=budget.grounded_itinerary_projection) as project, \
                patch.object(quotes,"read_current_private_quotes") as read, \
                patch.object(ui,"render_impact"):
            start=perf_counter()
            pending=ui.start_review(key="remove",prepare=self.prepare,signature=("basel",))
            prep=perf_counter()-start
            self.assertEqual(project.call_count,2)
            self.assertEqual(self.state["advisor_plan"],self.plan)
            self.assertNotIn("ux36_cloud_dirty",self.state)
            for _ in range(3):
                self.assertTrue(ui.render_existing_review("remove",("basel",)))
            self.assertEqual(project.call_count,2)
            ui.discard_review("remove")
            self.assertEqual(self.state["advisor_plan"],self.plan)
            self.assertNotIn(ui.KEY,self.state)
            pending=ui.start_review(key="remove",prepare=self.prepare,signature=("basel",))
            self.assertEqual(project.call_count,4)
            with patch.object(planning_session,"_commit",wraps=planning_session._commit) as commit:
                start=perf_counter()
                feedback=ui.commit_pending("remove",("basel",))
                confirm=perf_counter()-start
                self.assertEqual(feedback.action,"removed")
                commit.assert_called_once()
                with self.assertRaises(ValueError):
                    ui.commit_pending("remove",("basel",))
                commit.assert_called_once()
            self.assertEqual(project.call_count,6)
            self.assertEqual(self.state["advisor_plan"],pending["candidate"])
            self.assertTrue(self.state["ux36_cloud_dirty"])
            read.assert_not_called()
            print("FIN12B_INTERACTION",{"prepare_s":round(prep,3),"confirm_s":round(confirm,3),
                "projections_prepare":2,"projections_confirm":2,"projections_unchanged_reruns":0,
                "private_reads_no_pointers":0})

    def test_italy_shrink_with_dated_visit_reprices_only_on_confirmation(self):
        from itinerary_flow_model import (ITALY_STAGE,add_undated_choices,
            schedule_italy_day,adopt_italy_starter)
        from rec08_economic_comparison_model import housing_window
        p=add_undated_choices(self.plan,self.catalog,["italy_amalfi"],ITALY_STAGE)
        p=schedule_italy_day(p,self.catalog,"italy_amalfi","2027-09-21")
        self.state["advisor_plan"]=deepcopy(p)
        config={"rome_nights":4,"coast_nights":6,"naples_nights":0,"coast_base":"minori",
                "reset_editorial":True}
        def prepare():
            candidate=adopt_italy_starter(self.state["advisor_plan"],self.catalog,"balanced",
                confirmed=True,configuration=config,new_visit_destinations=[],
                visit_date_resolutions={"italy_amalfi":"2027-09-15"})
            return candidate,None,None
        pending=ui.start_review(key="italy",prepare=prepare,signature=("11-days",))
        self.assertEqual(self.state["advisor_plan"],p)
        self.assertEqual(housing_window(p)["nights"],49)
        self.assertEqual(housing_window(pending["candidate"])["nights"],53)
        before=pending["review"]["before"]
        after=pending["review"]["after"]
        self.assertTrue(before["available"])
        self.assertTrue(after["available"])
        self.assertNotEqual(before["partial_total_brl"],after["partial_total_brl"])
        ui.discard_review("italy")
        self.assertEqual(self.state["advisor_plan"],p)
        pending=ui.start_review(key="italy",prepare=prepare,signature=("11-days",))
        ui.commit_pending("italy",("11-days",))
        official=self.state["advisor_plan"]
        self.assertEqual((official["italy_days"],official["total_days"]),(11,65))
        self.assertEqual(housing_window(official)["nights"],53)
        replay=budget.grounded_itinerary_projection(self.data,False,official)
        self.assertEqual(replay["partial_total_brl"],pending["review"]["after"]["partial_total_brl"])
        self.assertEqual(replay["rows"],pending["review"]["after"]["rows"])

        # Exercise the canonical persisted backup, not merely a widget rerun.
        from continuity_archive_model import (make_archive,export_archive,import_archive,
            preview_restore,confirm_restore)
        raw=export_archive(make_archive(official,self.catalog),self.catalog)
        archive=import_archive(raw,self.catalog)
        self.assertEqual(archive["plan"],official)
        fresh=deepcopy(p)
        restore=preview_restore(fresh,archive,self.catalog)
        self.assertEqual(confirm_restore(fresh,archive,restore,self.catalog,confirmed=False),fresh)
        restored=confirm_restore(fresh,archive,restore,self.catalog,confirmed=True)
        self.assertEqual((restored["italy_days"],restored["total_days"]),(11,65))
        self.assertEqual(restored["flexible_visits"],official["flexible_visits"])
        self.assertEqual(housing_window(restored)["nights"],53)
        reopened=budget.grounded_itinerary_projection(self.data,False,restored)
        self.assertEqual(reopened["partial_total_brl"],replay["partial_total_brl"])
        self.assertEqual(reopened["rows"],replay["rows"])

    def test_candidate_switch_discards_old_confirmation_and_preserves_plan(self):
        with patch.object(budget,"grounded_itinerary_projection",wraps=budget.grounded_itinerary_projection) as project:
            ui.start_review(key="remove",prepare=self.prepare,signature=("basel",))
            with self.assertRaises(ValueError):
                ui.commit_pending("remove",("interlaken",))
            self.assertNotIn(ui.KEY,self.state)
            self.assertEqual(project.call_count,2)
            self.assertEqual(self.state["advisor_plan"],self.plan)

    def test_incompatible_report_with_same_fx_is_recomputed(self):
        stale=budget.grounded_itinerary_projection(self.data,False,
            {**self.plan,"base_city":"colmar"})
        candidate,_,_=self.prepare()
        before=budget.grounded_itinerary_projection(self.data,False,self.plan)
        actual=review_itinerary_change(self.data,False,self.plan,candidate,identity="public-fixture",
            current_report=stale)
        self.assertEqual(actual["before"],before)
        self.assertNotEqual(actual["before"],stale)

    def test_invalid_candidate_and_unavailable_projection_never_commit(self):
        with patch.object(budget,"grounded_itinerary_projection") as project:
            with self.assertRaises(ValueError):
                ui.start_review(key="bad",signature=(),prepare=lambda:
                    ({**self.plan,"plan_id":"wrong"},None,None))
            project.assert_not_called()
        with patch.object(budget,"grounded_itinerary_projection",return_value={
                "fx_eur":6.3,"fx_chf":7.1,"available":False,"projection_mode":"grounded"}):
            with self.assertRaises(ValueError):
                ui.start_review(key="remove",prepare=self.prepare,signature=("basel",))
        self.assertEqual(self.state["advisor_plan"],self.plan)
        self.assertNotIn(ui.KEY,self.state)

    def test_editorial_changes_do_not_project(self):
        profile="economy" if self.plan["profile"]!="economy" else "balanced"
        with patch.object(budget,"grounded_itinerary_projection") as project, \
                patch.object(quotes,"read_current_private_quotes") as read:
            ui.start_review(key="editorial",signature=profile,
                prepare=lambda:(change_plan(self.plan,{"profile":profile}),None,None),material=False)
            ui.commit_pending("editorial",profile)
            self.assertEqual(self.state["advisor_plan"]["profile"],profile)
            project.assert_not_called()
            read.assert_not_called()

    def test_authority_unavailable_and_restored_rejects_old_review(self):
        self.plan={**self.plan,"assignments":{"2027-10-09":"basel"}}
        self.state["advisor_plan"]=deepcopy(self.plan)
        quote=new_quote(self.plan["plan_id"],"Basel ticket","ticket","12.50","CHF","person",
            city_id="basel",quantity=2,travelers=2,start_date="2027-10-09",end_date="2027-10-09",
            source_url="https://example.org/ticket",researched_at="2026-11-16",
            binding={"destination_id":"basel","attraction_id":"basel_munster",
                "documented_free":False,"conditions":"Adult admission"})
        collection=upsert_quote(empty_collection(),quote)
        quote=collection["quotes"][0]
        adopt_private_quote(self.state,self.plan,self.catalog,collection,quote["id"],
                            quote["binding_revision"],confirmed=True)
        before=deepcopy(self.state["advisor_plan"])
        records=decisions(self.state,self.plan)
        with patch.object(quotes,"read_current_private_quotes",side_effect=[None,collection]) as read, \
                patch.object(budget,"grounded_itinerary_projection",wraps=budget.grounded_itinerary_projection) as project:
            review=ui.start_review(key="remove",signature=("basel",),prepare=self.prepare)["review"]
            self.assertEqual(review["before"]["private_quote_status"][quote["id"]]["state"],"review")
            with self.assertRaises(ValueError):
                ui.commit_pending("remove",("basel",))
            self.assertEqual(read.call_count,2)
            self.assertEqual(project.call_count,4)
            self.assertEqual(self.state["advisor_plan"],before)
            self.assertEqual(decisions(self.state,self.plan),records)
            self.assertNotIn(ui.KEY,self.state)
            print("FIN12B_PRIVATE_AUTHORITY",{"prepare_reads":1,"confirm_reads":1,
                  "prepare_projections":2,"confirm_projections":2,"stale_rejected":True})

    def test_contextual_group_cost_and_shared_components_are_not_allocated(self):
        row={"occurrence_id":"g:hotel","kind":"extra_hotel","amount_brl":100}
        group={"name":"Alpes","scope":{"destinations":["interlaken","wengen"]},
               "total_known_brl":Decimal("200"),"breakdown":(row,),"pending":()}
        report={"available":True,"group_details":{"g":group},"destination_details":{}}
        self.assertEqual(ui.contextual_cost(report,"wengen")["amount"],Decimal("200"))
        self.assertTrue(ui.contextual_cost(report,"wengen")["shared"])
        self.assertIsNone(ui.contextual_cost({**report,"group_details":{"g":group,"h":group}},"wengen"))
        self.assertEqual(ui._preserved_shared(report,{**report,"group_details":{"g":{**group,
            "total_known_brl":Decimal("150")}}}),["Hospedagem compartilhada"])


    def test_historical_fare_removed_and_not_reactivated(self):
        from financial_adoption_model import adopt_fare
        from itinerary_flow_model import add_undated_choices, FRANCE_STAGE
        from tools.audit_fin06a_financial_traceability import consumer_fixture
        plan=add_undated_choices(consumer_fixture(self.catalog),self.catalog,["colmar"],FRANCE_STAGE)
        self.state["advisor_plan"]=plan
        initial=budget.grounded_itinerary_projection(self.data,False,plan)
        ref=initial["destination_details"]["colmar"]["directional_references"]
        out=next(r for r in ref["outbound"]["references"] if r["couple_eur"]==58)
        adopt_fare(self.state,plan,"colmar",{"outbound":out,"inbound":None})
        original=deepcopy(decisions(self.state,plan))
        pending=ui.start_review(key="remove_colmar",signature="colmar",
            prepare=lambda:ui.outing_candidate(self.catalog,"colmar",[],remove=True))
        review=pending["review"]
        self.assertEqual(review["before"]["destination_details"]["colmar"]["fare_adoption_state"],"adopted")
        self.assertNotIn("colmar",review["after"]["destination_details"])
        self.assertIn("Tarifa direcional histórica · "+review["before"]["destination_details"]["colmar"]["name"],
                      ui.impact_summary(review)["revoked"])
        self.assertEqual(decisions(self.state,plan),original)
        ui.commit_pending("remove_colmar","colmar")
        removed=self.state["advisor_plan"]
        self.assertTrue(decisions(self.state,removed)["fares"]["colmar"]["invalidated"])
        ui.start_review(key="restore_colmar",signature="colmar",
            prepare=lambda:(add_undated_choices(removed,self.catalog,["colmar"],FRANCE_STAGE),None,None))
        ui.commit_pending("restore_colmar","colmar")
        restored=self.state["advisor_plan"]
        report=budget.grounded_itinerary_projection(self.data,False,restored,adoptions=decisions(self.state,restored))
        self.assertEqual(report["destination_details"]["colmar"]["fare_adoption_state"],"review")

    def test_actual_group_projection_preserves_shared_services_and_member_pending(self):
        from ux45_outing_contract import apply_outing,remove_outing
        from ux48_weekend_groups_model import empty_groups,create_group,reconcile_removed_outings
        plan={**self.plan,"base_city":"colmar","vacation_days":20}
        for dest in ("lauterbrunnen","wengen"):
            ids=[a["id"] for a in self.catalog["attractions"] if a["destination_id"]==dest][:1]
            plan,_=apply_outing(plan,self.catalog,dest,ids,confirmed=True)
        groups=create_group(empty_groups(plan),plan,self.catalog,name="Alpes",
            destinations=["interlaken","lauterbrunnen","wengen"],start_date="2027-10-09",
            strategy="temporary_base",nights=2,overnight_location_id="interlaken")
        before=budget.grounded_itinerary_projection(self.data,False,plan,groups=groups)
        trimmed,_=remove_outing(plan,self.catalog,"wengen",confirmed=True)
        after=budget.grounded_itinerary_projection(self.data,False,trimmed,
            groups=reconcile_removed_outings(groups,trimmed,self.catalog))
        gid=groups["groups"][0]["id"]
        self.assertIn("Hospedagem compartilhada",ui._preserved_shared(before,after))
        self.assertIn("Trecho compartilhado",ui._preserved_shared(before,after))
        group=before["group_details"][gid]
        expected=set(group["pending"])
        for dest in group["scope"]["destinations"]:
            expected.update(before["destination_details"][dest]["pending"])
        cost=ui.contextual_cost(before,"wengen")
        self.assertEqual(set(cost["pending"]),expected)
        self.assertEqual(cost["amount"],group["total_known_brl"])
        self.assertTrue(cost["shared"])
        # Simulate a cent-allocation shift on a real producer row, preserving
        # the underlying service. A different date or price must not match.
        changed=deepcopy(group)
        hotel=next(r for r in group["breakdown"] if r["kind"]=="extra_hotel")
        other=next(r for r in changed["breakdown"] if r["kind"]=="extra_hotel")
        other["amount_brl"]=float(Decimal(str(other["amount_brl"]))+Decimal("0.01"))
        self.assertTrue(ui._same_shared_service(group,hotel,changed,other))
        self.assertFalse(ui._same_shared_service(group,hotel,{**changed,
            "scope":{**changed["scope"],"start_date":"2027-10-10"}},other))
        self.assertFalse(ui._same_shared_service(group,hotel,changed,{**other,
            "known_eur":other["known_eur"]+1}))
        self.assertFalse(ui._same_shared_service(group,hotel,changed,{**other,
            "amount_brl":other["amount_brl"]+10}))

    def test_contextual_group_retains_unknown_member_pending_without_duplication(self):
        group={"name":"Alpes","scope":{"destinations":["interlaken","wengen"]},
               "total_known_brl":Decimal("200"),"pending":("Transporte a pesquisar",)}
        report={"available":True,"group_details":{"g":group},"destination_details":{
            "interlaken":{"pending":("Transporte a pesquisar",)},
            "wengen":{"pending":("Ingresso a pesquisar",)}}}
        self.assertEqual(ui.contextual_cost(report,"wengen")["pending"],
                         ("Transporte a pesquisar","Ingresso a pesquisar"))


    def test_mixed_overlapping_groups_reject_contextual_totals_for_all_members(self):
        def group(name,members,total):
            return {"name":name,"scope":{"destinations":members},
                    "total_known_brl":Decimal(total),"pending":()}
        groups={"g1":group("G1",["a","b"],"100"),
                "g2":group("G2",["a","c"],"150"),
                "g3":group("G3",["d","e"],"200")}
        report={"available":True,"group_details":groups,"destination_details":{}}
        for dest in ("a","b","c"):
            self.assertIsNone(ui.contextual_cost(report,dest),dest)
        self.assertEqual(ui.contextual_cost(report,"d")["amount"],Decimal("200"))
        self.assertEqual(ui.contextual_cost({**report,"group_details":{"g1":groups["g1"]}},"b")["amount"],Decimal("100"))

    def test_impact_summary_does_not_narrow_to_ambiguous_group_even_if_delta_matches(self):
        def group(name,members,total):
            return {"name":name,"scope":{"destinations":members},
                    "total_known_brl":Decimal(total),"pending":()}
        groups={"g1":group("G1",["a","b"],"100"),
                "g2":group("G2",["a","c"],"150")}
        after={**groups,"g1":group("G1",["a","b"],"120")}
        def review(left,right):
            return {"before":{"group_details":left},"after":{"group_details":right},
                    "before_envelope":{"expenses_before_margins_brl":Decimal("1000")},
                    "after_envelope":{"expenses_before_margins_brl":Decimal("1020")},
                    "comparison":{"coverage_differs":False}}
        summary=ui.impact_summary(review(groups,after))
        self.assertFalse(summary["known"])
        self.assertEqual((summary["before"],summary["after"],summary["delta"]),
                         (Decimal("1000"),Decimal("1020"),Decimal("20")))
        for left,right in (({"g1":groups["g1"]},after),(groups,{"g1":after["g1"]})):
            self.assertFalse(ui.impact_summary(review(left,right))["known"])
        isolated=ui.impact_summary(review({"g1":groups["g1"]},{"g1":after["g1"]}))
        self.assertTrue(isolated["known"])
        self.assertEqual((isolated["before"],isolated["after"]),(Decimal("100"),Decimal("120")))
