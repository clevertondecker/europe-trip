"""FIN08 integrated public replay, no private itinerary or price guarantee."""
from copy import deepcopy
from decimal import Decimal
import unittest

from data_model import load_data
from trip_plan_model import new_plan
from italy_honeymoon_model import load_honeymoon, flexible_proposal_snapshot
from itinerary_flow_model import add_undated_choices, upsert_choice, FRANCE_STAGE
from attractions_model import load_attractions
from route_budget_model import grounded_itinerary_projection, current_itinerary_projection
from financial_dashboard_model import planning_reserve_summary
from rec08_economic_comparison_model import housing_window, project_economics
from base_research_expanded_model import load_research
from fin08_base_tradeoff_model import load_rent_transport_comparison

BASES=["selestat","colmar","metz","strasbourg","mulhouse"]
DESTS=["obernai","basel","interlaken"]


def fixture():
    p={**new_plan(base="selestat"),"departure_date":"2027-09-08","italy_days":15,"total_days":65}
    p["italy_proposal"]=flexible_proposal_snapshot(load_honeymoon(),"balanced",
        rome_nights=5,coast_nights=8,naples_nights=1,coast_base="maiori",reset_editorial=True)
    catalog=load_attractions()
    p=add_undated_choices(p,catalog,DESTS,FRANCE_STAGE)
    return upsert_choice(p,catalog,"basel",["basel_munster"])


class Fin08ReserveReplayTests(unittest.TestCase):
    def test_public_five_bases(self):
        data=load_data()
        p=fixture()
        self.assertEqual(housing_window(p)["nights"],49)
        comparison=load_rent_transport_comparison(project_economics(
            BASES,DESTS,research=load_research(include_candidates=True),plan=p))
        for base in BASES:
            with self.subTest(base=base):
                plan={**p,"base_city":base}
                before=deepcopy(plan)
                old=current_itinerary_projection(data,False,plan,eur_fx=6.3,chf_fx=7.1)
                report=grounded_itinerary_projection(data,False,plan,eur_fx=6.3,chf_fx=7.1)
                self.assertTrue(report["available"],report["pending"])
                reserve=planning_reserve_summary(report,plan)
                self.assertIsNotNone(reserve)
                housing=reserve["housing"]
                italy=reserve["italy"]
                self.assertIsNotNone(housing)
                self.assertIsNotNone(italy)
                self.assertEqual(italy["nights"],14)
                self.assertFalse(italy["missing_ranges"])
                self.assertEqual(housing["expense_brl"],comparison["cities"][base]["rent"]["expense_brl"])
                self.assertGreaterEqual(housing["replacement_count"],1)
                self.assertEqual(sum(r["amount_brl"] for r in report["rows"] if r["amount_brl"] is not None),report["partial_total_brl"])
                self.assertLessEqual(reserve["economy_brl"],reserve["likely_brl"])
                self.assertGreater(reserve["conservative_brl"],reserve["likely_brl"])
                self.assertGreaterEqual(reserve["recommended_brl"],report["partial_total_brl"])
                self.assertEqual(reserve["recommended_brl"],reserve["conservative_brl"]+
                    reserve["general_reserve_brl"]+reserve["italy_margin_remaining_brl"])
                if reserve["deposit_brl"] is not None:
                    self.assertEqual(reserve["cash_with_known_deposit_brl"],reserve["recommended_brl"]+reserve["deposit_brl"])
                self.assertEqual(plan,before)
                self.assertFalse(reserve["complete"])
                print("FIN08_FINAL_REPLAY",{"base":base,"before":str(old["partial_total_brl"]),
                      "ledger":str(report["partial_total_brl"]),"housing_count":housing["count"],
                      "replacement_count":housing["replacement_count"],
                      "housing":{k:str(v) for k,v in housing["band_brl"].items()},
                      "italy":{k:str(italy[k]) for k in ("economy_brl","likely_brl","conservative_brl")},
                      "outings_known":str(report["known_outings_brl"]),
                      "outings_provision":str(reserve["pending_outings_provision_brl"]),
                      "pending_routes":comparison["cities"][base]["pending_destinations"],
                      "envelope":{k:str(reserve[k]) for k in ("economy_brl","likely_brl","conservative_brl",
                          "recommended_brl","deposit_brl","cash_with_known_deposit_brl")}})
        self.assertTrue(all(x["net_savings_brl"] is None and x["winner"] is None for x in comparison["pairs"]))

    def test_exchange_stress_and_manual_context(self):
        data=load_data()
        plan=fixture()
        report=grounded_itinerary_projection(data,False,plan,eur_fx=6.3,chf_fx=7.1)
        reserve=planning_reserve_summary(report,plan)
        stress=grounded_itinerary_projection(data,False,plan,eur_fx=7.0,chf_fx=7.8,target=70000)
        stressed=planning_reserve_summary(stress,plan)
        self.assertGreater(stressed["housing"]["expense_brl"],reserve["housing"]["expense_brl"])
        self.assertGreater(stressed["italy"]["likely_brl"],reserve["italy"]["likely_brl"])
        self.assertGreater(stressed["recommended_brl"],reserve["recommended_brl"])
        # Synthetic manual context verifies supplementary evidence cannot override
        # a row. Actual adoption/override paths retain existing FIN07 tests.
        edited=deepcopy(report)
        next(r for r in edited["rows"] if r["key"]=="rent")["decision_origin"]="manual"
        edited["italy_decision_origin"]="adopted"
        manual=planning_reserve_summary(edited,plan)
        self.assertIsNone(manual["housing"])
        self.assertIsNone(manual["italy"])
        self.assertEqual(manual["ledger_total_brl"],report["partial_total_brl"])
        self.assertFalse(manual["complete"])
