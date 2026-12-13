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
from planning_workflow_model import compare_alternative,preview_settings,approve_settings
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
                    "destinations":report["destination_ids"],"pending":report["pending"]})
        self.assertEqual(p,original)
