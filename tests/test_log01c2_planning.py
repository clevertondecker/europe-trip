"""LOG01C2 research drafts are conditional, not confirmed routes."""
import unittest
from copy import deepcopy
from collections import Counter

from attractions_model import (load_attractions,load_base_routes,consultation_places_for_base,
    provisional_day_input)
from trip_plan_model import new_plan, BASES, apply_proposal
from destination_recommender import recommend_destinations
from travel_optimizer import propose_schedule, available_days
from smart_calendar_model import suggest_calendar
from planning_store import set_package
from travel_profile_scenarios import build_profile_scenarios
from scenario_editor_model import new_board,reprice_board
from data_model import load_data
from tools.log01a_logistics_audit import build_audit
from streamlit.testing.v1 import AppTest


class ResearchPlanningTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog=load_attractions()
        cls.routes=load_base_routes()

    def test_all_pairs_and_new_rail_candidates(self):
        counts=Counter()
        for base in sorted(BASES):
            plan=new_plan(base=base)
            items=consultation_places_for_base(self.catalog,self.routes,base)
            recs={r["destination_id"]:r for r in recommend_destinations(plan,self.catalog,self.routes,
                max_travel_minutes=None,allow_overnight=True,limit=100,
                include_unverified_routes=False,use_research_references=True)}
            for item in items:
                dest=item["destination"]["id"]
                view=item["consultation"]
                ids=[a for a in self.catalog["attractions"] if a["destination_id"]==dest]
                attr=min(ids,key=lambda a:a["visit_minutes"])
                duration=attr["visit_minutes"]
                insight=provisional_day_input(view,duration)
                single=deepcopy(plan)
                single["packages"]={dest:[attr["id"]]}
                optimizer=propose_schedule(single,self.catalog,self.routes,max_variants=1,
                                           use_research_references=True)
                calendar=suggest_calendar(single,self.catalog,self.routes,max_options=1,
                                          use_research_references=True)
                expected=insight["eligible"] and item["destination"]["kind"]!="overnight"
                self.assertEqual(bool(optimizer),expected,(base,dest,"optimizer"))
                self.assertEqual(bool(calendar),expected,(base,dest,"calendar"))
                counts["pairs_exercised"]+=1
                qualified=view["qualified_duration"]
                if view["category"]=="local":
                    self.assertIsNone(insight["minutes"])
                    self.assertTrue(insight["eligible"])
                elif view["category"]=="rail_time":
                    self.assertIn(dest,recs)
                    self.assertEqual(recs[dest]["qualified_rail_filter_minutes"],qualified["minutes"])
                    self.assertEqual(recs[dest]["train_minutes_one_way"],item["route"]["train_minutes_one_way"])
                    if item["route"]["train_minutes_one_way"] is None:
                        counts["recovered_rail_filter"]+=1
                        if item["destination"]["kind"]=="overnight":
                            counts["overnight_rail_candidates"]+=1
                        if item["destination"]["kind"]!="overnight":
                            counts["ordinary_rail_candidates"]+=1
                            if insight["eligible"]:
                                counts["provisional_ordinary_rail"]+=1
                                counts["optimizer_admitted"]+=int(bool(optimizer))
                                counts["calendar_admitted"]+=int(bool(calendar))
                            else:
                                counts["editorial_guard_exclusions"]+=1
                else:
                    self.assertNotIn(dest,recs)
                    self.assertFalse(insight["eligible"])
                    if view["category"]=="integral" and item["route"]["train_minutes_one_way"] is None:
                        counts["integral_not_admitted_as_rail"]+=1
        # DATA50B2: Esch–Colmar/Basel/Freiburg switch integral to rail (ordinary);
        # Interlaken adds an overnight reference. Obernai/Belfort are supplemental.
        # Namur adds Basel (ordinary, replaces integral) and Interlaken (overnight).
        # Arlon–Interlaken adds one overnight reference.
        # Liège–Interlaken adds one overnight reference.
        # Trier–Colmar replaces one ordinary core integral option.
        # DATA53: eight overnight references, not ordinary day-trip candidates.
        # DATA54 adds twenty-four recovered rail pairs in the live catalog.
        totals = build_audit(catalog=self.catalog, routes=self.routes)["totals"]
        self.assertEqual(counts["recovered_rail_filter"], totals["core_qualified_rail_without_primary_time"])
        self.assertEqual(counts["integral_not_admitted_as_rail"], totals["core_qualified_integral_without_primary_time"])
        self.assertGreaterEqual(counts["recovered_rail_filter"], 316)
        self.assertGreaterEqual(counts["integral_not_admitted_as_rail"], 80)
        self.assertGreater(counts["provisional_ordinary_rail"],0)
        self.assertLessEqual(counts["provisional_ordinary_rail"],counts["ordinary_rail_candidates"])
        self.assertEqual(counts["ordinary_rail_candidates"],
                         counts["recovered_rail_filter"] - counts["overnight_rail_candidates"])
        self.assertGreaterEqual(counts["ordinary_rail_candidates"],194)
        self.assertEqual(counts["pairs_exercised"],612)
        self.assertEqual(counts["calendar_admitted"],counts["provisional_ordinary_rail"])
        self.assertEqual(counts["optimizer_admitted"],counts["provisional_ordinary_rail"])
        print("LOG01C2_CANDIDATES",dict(counts))

    def test_real_research_draft_and_explicit_approval(self):
        plan=None
        for base in sorted(BASES):
            for item in consultation_places_for_base(self.catalog,self.routes,base):
                d=item["destination"]
                if d["kind"]=="overnight" or item["route"]["train_minutes_one_way"] is not None:
                    continue
                attr=min((a for a in self.catalog["attractions"] if a["destination_id"]==d["id"]),
                         key=lambda a:a["visit_minutes"])
                if item["consultation"]["category"]=="rail_time" and provisional_day_input(
                    item["consultation"],attr["visit_minutes"])["eligible"]:
                    plan=set_package(new_plan(base=base),d["id"],[attr["id"]],
                        valid_destinations={d["id"]},valid_attractions={attr["id"]})
                    dest=d["id"]
                    break
            if plan:break
        self.assertIsNotNone(plan)
        before=deepcopy(plan)
        self.assertEqual(propose_schedule(plan,self.catalog,self.routes),[])
        candidates=propose_schedule(plan,self.catalog,self.routes,use_research_references=True)
        self.assertTrue(candidates)
        prop=candidates[0]
        self.assertIn(dest,prop["placed"])
        self.assertFalse(prop["score"]["confirmed_2027"])
        self.assertIsNone(prop["score"]["known_roundtrip_train_minutes"])
        self.assertIsNone(prop["score"]["known_outbound_train_minutes"])
        self.assertGreater(prop["score"]["research_outbound_train_minutes"],0)
        self.assertTrue(set(prop["assignments"])<={d["date"] for d in available_days(plan)})
        self.assertEqual(apply_proposal(plan,prop,approved=False),before)
        self.assertEqual(plan,before)
        smart=suggest_calendar(plan,self.catalog,self.routes,use_research_references=True)
        self.assertTrue(smart)
        self.assertTrue(all(c["conditional"] and not c["reservation"] for c in smart[0]["changes"]))
        self.assertIn("planning_reference",smart[0]["changes"][0])
        self.assertEqual(plan,before)
        trip=load_data()
        scenarios=build_profile_scenarios(plan,self.catalog,self.routes,trip,False,6.3,7.1,
                                           use_research_references=True)
        for scenario in scenarios:
            self.assertTrue(scenario["research_mode"])
            self.assertEqual(scenario["proposal_packages"][dest],plan["packages"][dest])
            self.assertFalse(scenario["quote_complete_for_2027"])
            board=new_board(plan,scenario)
            sim=reprice_board(board,plan,self.catalog,self.routes,trip,False,6.3,7.1,
                              use_research_references=True)
            self.assertTrue(sim["research_mode"])
            self.assertEqual(sim["calendar"],scenario["preview_assignments"])
            self.assertEqual(sim["provisional_references"],scenario["provisional_references"])
            self.assertEqual(plan,before)

    def test_integral_candidate_does_not_pass_rail_limit_or_day_guard(self):
        p=new_plan(base="angers")
        recs=recommend_destinations(p,self.catalog,self.routes,max_travel_minutes=1440,limit=100,
            allow_overnight=True,include_unverified_routes=True,use_research_references=True)
        lux=next(r for r in recs if r["destination_id"]=="luxembourg")
        self.assertEqual(lux["consultation"]["category"],"integral")
        self.assertIsNone(lux["qualified_rail_filter_minutes"])
        self.assertIsNone(lux["train_minutes_one_way"])
        self.assertIsNone(lux["fare_eur_person_oneway"])
        self.assertFalse(provisional_day_input(lux["consultation"],30)["eligible"])
        p["packages"]={"luxembourg":["lux_bock"]}
        self.assertEqual(propose_schedule(p,self.catalog,self.routes,use_research_references=True),[])
        self.assertEqual(suggest_calendar(p,self.catalog,self.routes,use_research_references=True),[])

    def test_integral_only_scenario_retains_unresolved_reason(self):
        p=new_plan(base="angers")
        p["packages"]={"luxembourg":["lux_bock"]}
        pending=propose_schedule(p,self.catalog,self.routes,use_research_references=True,
                                 include_unresolved_only=True)
        self.assertTrue(pending)
        self.assertEqual(pending[0]["assignments"],{})
        self.assertEqual(pending[0]["placed"],[])
        self.assertEqual(pending[0]["unresolved"][0]["destination"],"luxembourg")
        self.assertIn("integral",pending[0]["unresolved"][0]["reason"].lower())

    def test_active_calendar_research_opt_in_does_not_mutate(self):
        app=AppTest.from_string("""
from smart_calendar_ui import _suggest
from attractions_model import load_attractions,load_base_routes
from trip_plan_model import new_plan
import streamlit as st
if "test_plan" not in st.session_state:
    plan=new_plan(base="angers")
    plan["packages"]={"luxembourg":["lux_bock"]}
    st.session_state["test_plan"]=plan
_suggest(st.session_state["test_plan"],load_attractions(),load_base_routes(),None)
""",default_timeout=90).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        original=deepcopy(app.session_state["test_plan"])
        app.checkbox(key="ux35_research_drafts").check().run()
        app.button(key="ux35_suggest").click().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(app.session_state["test_plan"],original)
        self.assertEqual(app.session_state["ux35_proposals"][0]["status"],"diagnostic_only")
        self.assertTrue(any("integral" in x.value.lower() for x in app.warning))
        self.assertNotIn("ux35_review",{b.key for b in app.button})
        app.checkbox(key="ux35_research_drafts").uncheck().run()
        self.assertFalse(app.session_state.get("ux35_proposals",[]))
        self.assertEqual(app.session_state["test_plan"],original)

    def test_shared_weekend_constraints_and_no_mutation(self):
        from ux48_weekend_groups_model import (empty_groups,create_group,available_weekends,
                                               set_rest_weekend,planning_constraints,validate_groups)
        plan=new_plan()
        for dest in ("colmar","strasbourg"):
            plan["packages"][dest]=[next(a["id"] for a in self.catalog["attractions"]
                                         if a["destination_id"]==dest)]
        state=empty_groups(plan)
        free=[r["start"] for r in available_weekends(state,plan,self.catalog)
              if r["status"]=="livre · não reservado"]
        state=create_group(state,plan,self.catalog,name="Colmar",destinations=["colmar"],
                           start_date=free[0],nights=1)
        state=set_rest_weekend(state,plan,self.catalog,free[1],True)
        before=deepcopy((plan,state))
        grouped,reserved=planning_constraints(state,plan,self.catalog)
        self.assertEqual(grouped,{"colmar"})
        for mode in (False,True):
            for prop in propose_schedule(plan,self.catalog,self.routes,weekend_groups=state,
                                         use_research_references=mode,include_unresolved_only=True):
                self.assertNotIn("colmar",prop["placed"])
                self.assertFalse(set(prop["assignments"])&reserved)
                validate_groups(state,{**plan,"assignments":prop["assignments"]},self.catalog)
            for prop in suggest_calendar(plan,self.catalog,self.routes,weekend_groups=state,
                                         use_research_references=mode,include_unresolved_only=True):
                self.assertNotIn("colmar",[x["destination_id"] for x in prop["changes"]])
                self.assertFalse(set(prop["assignments"])&reserved)
                validate_groups(state,{**plan,"assignments":prop["assignments"]},self.catalog)
        self.assertEqual((plan,state),before)
