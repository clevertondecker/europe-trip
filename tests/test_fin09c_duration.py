"""FIN09C: duration boundaries, immutable choices and canonical financial replay."""
from copy import deepcopy
from datetime import date,timedelta
from decimal import Decimal
import base64
import json
import unittest
from unittest.mock import patch

from attractions_model import load_attractions
from calendar_model import calendar_plan
from data_model import load_data,get_scenario
from italy_housing_model import current_duration_rows
from planning_workflow_model import compare_alternative,preview_settings,approve_settings,alternative_timing_conflicts
from rec08_economic_comparison_model import housing_window
from route_budget_model import grounded_itinerary_projection,simulation_evidence_inputs,route_budget_projection
from stay_financial_projection import food_period_counts
from trip_plan_model import new_plan,validate_plan
from trip_plan_repository import GitHubPlanRepository
from unified_budget import resolve_french_budget,scenario_total
from budget_composition_model import compose_budget,simulation_origins
from ux48_weekend_groups_model import empty_groups,create_group
from tests.test_fin08_reserve_replay import fixture


class Fin09CDurationTests(unittest.TestCase):
    def test_bounds_defaults_calendar_and_roundtrip(self):
        old=new_plan()
        self.assertEqual((old["total_days"],old["italy_days"],old["vacation_days"],old["setup_days"]),(70,10,25,4))
        validate_plan(old)
        p={**fixture(),"vacation_days":30}
        for total in (45,50,65,75):
            with self.subTest(total=total):
                candidate={**p,"total_days":total}
                validate_plan(candidate)
                window=housing_window(candidate)
                departure=date.fromisoformat(candidate["departure_date"])
                rows=calendar_plan(departure,total,15,30,4)
                self.assertEqual(len(rows),total)
                self.assertEqual(rows[-1]["date"],(departure+timedelta(days=total-1)).isoformat())
                self.assertEqual(window["checkout"],rows[-1]["date"])
                self.assertEqual(window["nights"],total-16)
                self.assertEqual(sum(r["activity"]=="Instalação" for r in rows),4)
                periods=food_period_counts(candidate)
                self.assertEqual(periods["vacation"],15)
                self.assertEqual(periods["remote_weekdays"]+periods["remote_weekends"],total-30)
                self.assertEqual(periods["remote_weekdays"],sum("Trabalho remoto" in r["activity"] for r in rows))
                self.assertEqual(periods["remote_weekends"],sum("Fim de semana" in r["activity"] for r in rows))
                repo=GitHubPlanRepository("fixture-token")
                encoded=base64.b64encode(json.dumps(candidate).encode()).decode()
                with patch.object(repo,"_request",return_value={"content":encoded,"sha":"fixture"}):
                    self.assertEqual(repo.load(candidate["plan_id"]),(candidate,"fixture"))
        for invalid in (44,76,45.0,True):
            with self.subTest(invalid=invalid),self.assertRaises(ValueError):
                validate_plan({**p,"total_days":invalid})

    def test_conflicts_preserve_assignments_and_groups(self):
        p={**fixture(),"vacation_days":30}
        p["assignments"]={"2027-10-30":"basel"}
        catalog=load_attractions()
        groups=create_group(empty_groups(p),p,catalog,name="Suíça",destinations=["basel"],
            start_date="2027-10-30",nights=1)
        before=deepcopy((p,groups))
        comparison=compare_alternative(p,{"total_days":45},groups=groups,catalog=catalog)
        self.assertFalse(comparison["can_apply_official"])
        self.assertIn("2027-10-30"," ".join(comparison["timing_conflicts"]))
        self.assertIn("Suíça"," ".join(comparison["timing_conflicts"]))
        for field in ("assignments","packages","flexible_visits","italy_proposal"):
            self.assertEqual(comparison["alternative"][field],p[field])
        self.assertEqual((p,groups),before)
        with self.assertRaises(ValueError):
            preview_settings(p,{"total_days":45})
        valid=compare_alternative(p,{"total_days":65},groups=groups,catalog=catalog)
        self.assertTrue(valid["can_apply_official"])
        shortened=compare_alternative(p,{"total_days":60},groups=groups,catalog=catalog)
        self.assertTrue(shortened["can_apply_official"])

    def test_checkout_is_consumption_not_full_day_availability(self):
        from smart_calendar_model import availability_matrix
        from calendar_assignment_validation import validate_new_assignments
        from travel_optimizer import available_days
        p={**fixture(),"vacation_days":30,"total_days":46}
        # 08 Sep + 45 days = Saturday 23 Oct.
        checkout=housing_window(p)["checkout"]
        last=availability_matrix(p)[-1]
        self.assertEqual(last["date"],checkout)
        self.assertTrue(last["return_day"])
        self.assertFalse(last["open_full_day"])
        self.assertNotIn(checkout,{r["date"] for r in available_days(p)})
        with self.assertRaisesRegex(ValueError,"checkout"):
            validate_new_assignments(p,{checkout:"basel"})
        original={**p,"total_days":65,"assignments":{checkout:"basel"}}
        result=compare_alternative(original,{"total_days":46})
        self.assertFalse(result["can_apply_official"])
        self.assertEqual(result["alternative"]["assignments"],original["assignments"])

    def test_conflicting_duration_does_not_produce_artificial_subtotal(self):
        p={**fixture(),"vacation_days":30,"assignments":{"2027-10-30":"basel"}}
        data=load_data()
        with patch("route_budget_model.grounded_itinerary_projection",return_value={"fixture":True}) as project:
            rows=current_duration_rows(data,False,p,6.3,7.1)
        short=next(r for r in rows if r["total_days"]==45)
        self.assertIsNone(short["report"])
        self.assertTrue(short["conflicts"])
        self.assertFalse(any(call.args[2]["total_days"]==45 for call in project.call_args_list))

    def test_integrated_replay_and_simulation_parity(self):
        p={**fixture(),"vacation_days":30}
        original=deepcopy(p)
        data=load_data()
        scenario=get_scenario(data,p["budget_scenario"])
        budget=resolve_french_budget(scenario,False)
        comparisons={r["total_days"]:r for r in current_duration_rows(data,False,p,6.3,7.1)}
        baseline=comparisons[65]["report"]
        self.assertEqual(baseline["partial_total_brl"],Decimal("103457.34"))
        fixed={r["key"]:r["amount_brl"] for r in baseline["rows"]
               if r["key"].startswith("italy_") or r["key"] in ("reference_0","reference_3","reference_4","reserve")}
        previous=None
        for total in (45,50,65):
            with self.subTest(total=total):
                candidate=approve_settings(p,preview_settings(p,{"total_days":total}),confirmed=True)
                window=housing_window(candidate)
                days=total-15
                report=comparisons[total]["report"]
                self.assertTrue(report["available"],report["pending"])
                self.assertEqual(report["destination_ids"],baseline["destination_ids"])
                rows={r["key"]:r["amount_brl"] for r in report["rows"]}
                self.assertEqual({k:rows[k] for k in fixed},fixed)
                self.assertEqual(sum(v for v in rows.values() if v is not None),report["partial_total_brl"])
                self.assertNotIn("deposit",rows)
                if previous is not None:
                    self.assertGreater(rows["groceries"],previous["groceries"])
                    self.assertGreater(rows["dining"],previous["dining"])
                previous=rows
                inputs=dict(french_days=days,lodging_nights=window["nights"],outings_weekly=0,
                            outing_couple_eur=0,fx_brl_per_eur=6.3,use_budget_dining=True,compare_historical_cap=False)
                automatic=simulation_evidence_inputs(candidate,inputs,eur_fx=6.3,chf_fx=7.1)
                result=scenario_total(scenario,budget,**inputs,**automatic)
                origins=simulation_origins(budget,result,fx=6.3,chf_fx=7.1,window=window)
                composition=compose_budget(scenario,budget,result,custom=True,origins=origins,
                    country="França",italy_days=15,window=window)
                simulation=route_budget_projection(candidate,result,composition=composition,use_researched_outings=True,
                    eur_fx=6.3,chf_fx=7.1)
                self.assertEqual(simulation["partial_total_brl"],report["partial_total_brl"])
                self.assertEqual({r["key"]:r["amount_brl"] for r in simulation["rows"]},rows)
                self.assertEqual(simulation["deposit_brl"],report["deposit_brl"])
                print("FIN09C_REPLAY",{"total_days":total,"periods":comparisons[total]["food_periods"],
                    "nights":window["nights"],"subtotal":str(report["partial_total_brl"]),
                    "deposit":str(report["deposit_brl"]),"rows":{k:str(v) for k,v in rows.items()},
                    "destinations":report["destination_ids"],"pending":report["pending"],
                    "other_pending":report["other_pending"],
                    "rent_detail":next(r["detail"] for r in report["rows"] if r["key"]=="rent")})
        self.assertEqual(p,original)

    def test_checkout_mutations_and_legacy_roundtrip(self):
        from ux48_weekend_groups_model import update_group,remove_group,set_rest_weekend,export_groups,import_groups
        p={**fixture(),"vacation_days":30,"total_days":47}
        catalog=load_attractions()
        empty=empty_groups(p)
        self.assertEqual(housing_window(p)["checkout"],"2027-10-24")
        with self.assertRaisesRegex(ValueError,"checkout"):
            create_group(empty,p,catalog,name="Novo",destinations=["basel"],start_date="2027-10-23")
        with self.assertRaisesRegex(ValueError,"checkout"):
            set_rest_weekend(empty,p,catalog,"2027-10-23",True)
        valid=create_group(empty,p,catalog,name="Suíça",destinations=["basel"],start_date="2027-10-16",nights=1)
        gid=valid["groups"][0]["id"]
        with self.assertRaisesRegex(ValueError,"checkout"):
            update_group(valid,p,catalog,gid,start_date="2027-10-23")
        longer={**p,"total_days":48}
        near=create_group(empty,longer,catalog,name="Suíça",destinations=["basel"],start_date="2027-10-23",nights=1)
        with self.assertRaisesRegex(ValueError,"checkout"):
            update_group(near,longer,catalog,near["groups"][0]["id"],nights=2)
        legacy=deepcopy(valid)
        legacy["groups"][0]["start_date"]="2027-10-23"
        self.assertEqual(import_groups(export_groups(legacy,p,catalog),p,catalog),legacy)
        edited=update_group(legacy,p,catalog,gid,notes="Nota revisada")
        self.assertEqual(edited["groups"][0]["start_date"],"2027-10-23")
        self.assertEqual(remove_group(edited,p,catalog,gid),empty)
        other=create_group(legacy,p,catalog,name="Obernai",destinations=["obernai"],start_date="2027-10-16")
        self.assertEqual(len(other["groups"]),2)
        legacy_rest={**empty,"rest_weekends":["2027-10-23"]}
        self.assertEqual(set_rest_weekend(legacy_rest,p,catalog,"2027-10-23",False),empty)
        self.assertEqual(set_rest_weekend(legacy_rest,p,catalog,"2027-10-16",True)["rest_weekends"],
                         ["2027-10-16","2027-10-23"])
        self.assertEqual(valid["groups"][0]["start_date"],"2027-10-16")

    def test_effective_window_conflicts_for_both_stages_and_exploratory_totals(self):
        p={**fixture(),"vacation_days":30,"italy_days":10,"italy_proposal":None,
           "assignments":{"2027-09-22":"basel"}}
        catalog=load_attractions()
        groups=create_group(empty_groups(p),p,catalog,name="Obernai",destinations=["obernai"],
                            start_date="2027-09-25",nights=1)
        before=deepcopy((p,groups))
        for total in (65,70,85):
            candidate={**p,"total_days":total,"italy_days":15}
            conflicts=alternative_timing_conflicts(p,candidate,groups=groups,catalog=catalog)
            self.assertIn("2027-09-22"," ".join(conflicts))
            self.assertIn("Obernai"," ".join(conflicts))
        official=compare_alternative(p,{"italy_days":15},groups=groups,catalog=catalog)
        self.assertFalse(official["can_apply_official"])
        self.assertEqual(official["alternative"]["assignments"],p["assignments"])
        self.assertEqual(alternative_timing_conflicts(p,{**p,"total_days":90},groups=groups),[])
        short={**p,"total_days":38,"italy_days":8}
        self.assertEqual(alternative_timing_conflicts(p,short,groups=groups),[])
        late={**p,"assignments":{"2027-10-30":"basel"}}
        self.assertIn("2027-10-30"," ".join(alternative_timing_conflicts(late,{**late,"total_days":38,"italy_days":8})))
        italian={**p,"assignments":{},"flexible_visits":[*p["flexible_visits"],
            {"destination_id":"italy_amalfi","stage":"Itália","attractions":[],
             "period":"Durante a Costa Amalfitana","exact_date":"2027-09-17"}]}
        self.assertIn("italy_amalfi"," ".join(alternative_timing_conflicts(italian,{**italian,"italy_days":8})))
        self.assertEqual((p,groups),before)

    def test_short_duration_manual_and_adopted_precedence(self):
        from financial_adoption_model import adopt_italy,adopt_food,adopt_housing,decisions,simulation_adoptions
        from tests.test_fin06b_financial_adoption import italy_fixture
        from tests.test_housing_assisted import sample
        from base_research_expanded_model import load_research
        from data26a_housing_evidence_model import project_housing_evidence
        from rec06_base_research_model import load_rec06
        from housing_finance_model import housing_finance_options
        p={**fixture(),"vacation_days":30,"total_days":45,"base_city":"metz"}
        data=load_data()
        state={"rec03a_identity":"fin09c-public-fixture"}
        adopt_italy(state,p,italy_fixture(p))
        window=housing_window(p)
        adopt_food(state,p,base_id=p["base_city"],window=window,scenario_id=p["budget_scenario"],
                   fx=6.3,groceries_eur_day=20,use_budget_dining=False,outings=3,spend=40)
        budget=resolve_french_budget(get_scenario(data,p["budget_scenario"]),False)
        tax=budget["reference_tax_provision_brl"]
        # DATA26A structured public research deliberately covers 56–60 nights.
        # Short private observations use the existing flexible HOUSING01 adapter.
        observation=sample(base=p["base_city"],total=2000,checkin=window["checkin"],
                           checkout=window["checkout"],refundable_deposit=500)
        research=load_research(include_candidates=True)
        evidence=project_housing_evidence(research=research)
        options=housing_finance_options(window,research,evidence,load_rec06(),
                                       [observation],(),p["plan_id"])
        row=next(r for r in options if r["kind"]=="assisted")
        self.assertTrue(row["applicable"])
        self.assertFalse(row["independently_verified"])
        adopt_housing(state,p,{"row":row,"window":window,"scenario_id":p["budget_scenario"],
                              "eur_fx":6.3,"chf_fx":7.1,"charged_months":None,
                              "supplements":{},"included_fee_brl":0.0},tax)
        records=decisions(state,p)
        before=deepcopy((p,state))
        active,_=simulation_adoptions(p,records,tax,use_adopted=True)
        self.assertEqual(set(active),{"italy","food","housing"})
        active,status=simulation_adoptions({**p,"total_days":50},records,tax,use_adopted=True)
        self.assertEqual(set(active),{"italy"})
        self.assertEqual(status["housing"]["state"],"review")
        self.assertEqual(status["food"]["state"],"review")
        reports={r["total_days"]:r["report"] for r in current_duration_rows(data,False,p,6.3,7.1,adoptions=records)}
        current=grounded_itinerary_projection(data,False,p,eur_fx=6.3,chf_fx=7.1,adoptions=records)
        self.assertEqual(reports[45]["partial_total_brl"],current["partial_total_brl"])
        self.assertEqual(reports[45]["rows"],current["rows"])
        self.assertEqual(current["adoption_status"]["food"]["state"],"adopted")
        self.assertEqual(current["adoption_status"]["housing"]["state"],"adopted")
        self.assertEqual(reports[50]["adoption_status"]["housing"]["state"],"review")
        self.assertEqual(current["deposit_brl"],Decimal("3150.00"))
        self.assertEqual(reports[50]["adoption_status"]["food"]["state"],"review")
        self.assertEqual(reports[50]["adoption_status"]["italy"]["state"],"adopted")
        self.assertNotIn("groceries",current["stay_automatic_keys"])
        self.assertIn("groceries",reports[50]["stay_automatic_keys"])
        adopted_rows={r["key"]:r["amount_brl"] for r in current["rows"]}
        self.assertEqual(adopted_rows["groceries"],Decimal("3780.00"))
        self.assertEqual(adopted_rows["rent"],Decimal("12600.00"))
        scenario=get_scenario(data,p["budget_scenario"])
        budget=resolve_french_budget(scenario,False)
        inputs=dict(french_days=30,lodging_nights=29,outings_weekly=3,outing_couple_eur=40,
                    fx_brl_per_eur=6.3,use_budget_dining=False,compare_historical_cap=False,
                    groceries_override_eur_day=20)
        automatic=simulation_evidence_inputs(p,inputs,eur_fx=6.3,chf_fx=7.1)
        result=scenario_total(scenario,budget,**inputs,**automatic)
        origins=simulation_origins(budget,result,fx=6.3,chf_fx=7.1,window=window,
                                   use_budget_dining=False,outings=3,spend=40,groceries_override=20)
        composition=compose_budget(scenario,budget,result,custom=True,origins=origins,
                                   country="França",italy_days=15,window=window)
        manual=route_budget_projection(p,result,composition=composition,use_researched_outings=True)
        rows={r["key"]:r for r in manual["rows"]}
        for key in ("groceries","dining"):
            self.assertEqual(rows[key]["amount_brl"],adopted_rows[key])
            self.assertEqual(rows[key]["origin"],"Hipótese manual")
            self.assertNotIn(key,manual["stay_automatic_keys"])
        self.assertEqual((p,state),before)

    def test_full_app_changed_italy_window_blocks_grounded_comparison(self):
        from pathlib import Path
        from streamlit.testing.v1 import AppTest
        p={**fixture(),"vacation_days":30,"italy_days":10,"italy_proposal":None,
           "assignments":{"2027-09-22":"basel"}}
        app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py"),default_timeout=120)
        app.session_state["advisor_plan"]=deepcopy(p)
        with patch("quote_research_ui._store",return_value=None):
            app.run()
            app.button(key="ux64_sidebar_nav_2").click().run()
            app.segmented_control(key="ux64_public_task").set_value("Simulações").run()
            app.checkbox(key="ux127_custom_simulation").check().run()
            app.button(key="fin01_use_plan_duration").click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            app.slider(key="fin05c_italy_days").set_value(15).run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertTrue(any("Comparação financeira bloqueada" in w.value for w in app.warning))
            self.assertTrue(any("Comparação indisponível" in w.value for w in app.warning))
            self.assertTrue(any("2027-09-22" in c.value for c in app.caption))
            self.assertEqual(app.session_state["advisor_plan"],p)
