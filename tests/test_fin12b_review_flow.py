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
