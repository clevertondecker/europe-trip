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
        self.assertEqual(rows["lodging"]["amount_brl"],2772)
        self.assertEqual(rows["lodging"]["coverage"],"partial")
        self.assertEqual(rows["food"]["amount_brl"],7345.8) # (123*10-16*4)*6.3
        self.assertIsNone(rows["airport_transfer"]["amount_brl"])
        self.assertTrue(all(x["reference_id"]!="rome_salerno" for x in rows["intercity"]["provenance"]))
        report=current_itinerary_projection(data,False,a,use_researched_italy=True)
        self.assertFalse(report["italy_hypothesis_adopted"])
        self.assertEqual(report["italy_decision_origin"],"automatic")
        self.assertEqual(sum(r["amount_brl"] for r in report["rows"] if r["amount_brl"] is not None),
                         report["partial_total_brl"])
        b=researched_italy_estimate(plan_for(12,"minori"),6.3)["components"]
        self.assertGreater(b["lodging"]["amount_brl"],rows["lodging"]["amount_brl"])
        self.assertGreater(b["food"]["amount_brl"],rows["food"]["amount_brl"])
        c=researched_italy_estimate(plan_for(15,"minori",5),6.3)["components"]
        self.assertGreater(c["food"]["amount_brl"],b["food"]["amount_brl"])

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
        self.assertIsNone(researched_italy_estimate(p,6.3)["components"]["attractions"]["amount_brl"])

    def test_missing_distribution_and_catalogue_fail_safe(self):
        p=new_plan(base="metz")
        r=current_itinerary_projection(load_data(),False,p,use_researched_italy=True)
        self.assertTrue(r["italy_historical_fallback"])
        p=plan_for()
        with patch("italy_financial_projection.load_italy_housing",side_effect=ValueError("fixture")):
            r=researched_italy_estimate(p,6.3)
        self.assertEqual(r["coverage"],"unknown")
