"""FIN08: no savings claim from unmatched routes or missing rent."""
import unittest
from copy import deepcopy
from decimal import Decimal
from unittest.mock import patch

from fin08_base_tradeoff_model import compare_rent_transport


class TradeoffTests(unittest.TestCase):
    def test_partial_common_scope_and_signed_break_even(self):
        projection={"base_ids":["small","large","unknown"],
                    "basket":{"nights":49,"destination_ids":["paris","colmar"]}}
        fares={"cities":{k:{"visits":{},"paired_destination_ids":["paris"],
                           "pending_destination_ids":["colmar"]} for k in projection["base_ids"]},
               "pairs":[{"base_ids":["small","large"],"destination_ids":["paris"],
                         "omitted_destination_ids":["colmar"],"difference_range_eur":[20,40]},
                        {"base_ids":["small","unknown"],"destination_ids":[],
                         "omitted_destination_ids":["paris","colmar"],"difference_range_eur":None}]}
        refs={"small":{"amount_eur":Decimal("1500")},"large":{"amount_eur":Decimal("2500")},"unknown":None}
        before=deepcopy(projection)
        with patch("fin08_base_tradeoff_model.project_fare_planning",return_value=fares), patch(
                "fin08_base_tradeoff_model._rent_context",side_effect=lambda base,*a:deepcopy(refs[base])):
            result=compare_rent_transport(projection,[],{},eur_fx=6.3,chf_fx=7.1)
        pair=result["pairs"][0]
        self.assertEqual(pair["rent_difference_brl"],Decimal("-6300.00"))
        self.assertEqual(pair["break_even_extra_transport_brl"],Decimal("6300.00"))
        self.assertEqual(pair["common_transport_difference_brl"],(Decimal("126.00"),Decimal("252.00")))
        self.assertEqual(pair["partial_difference_brl"],(Decimal("-6174.00"),Decimal("-6048.00")))
        self.assertEqual(pair["omitted_destination_ids"],["colmar"])
        self.assertFalse(pair["all_destinations_paired"])
        self.assertIsNone(pair["net_savings_brl"])
        self.assertIsNone(pair["winner"])
        self.assertIsNone(result["pairs"][1]["partial_difference_brl"])
        self.assertIsNone(result["pairs"][1]["break_even_extra_transport_brl"])
        self.assertEqual(projection,before)
        self.assertFalse(result["official_plan_modified"])

    def test_public_existing_bases_and_basket(self):
        from base_research_expanded_model import load_research
        from rec08_economic_comparison_model import project_economics
        from trip_plan_model import new_plan
        from fin08_base_tradeoff_model import load_rent_transport_comparison
        research=load_research(include_candidates=True)
        plan={**new_plan(base="selestat"),"departure_date":"2027-09-08","italy_days":15,"total_days":65}
        projection=project_economics(["selestat","haguenau","saverne","colmar","strasbourg"],
            ["paris","colmar","strasbourg","basel","interlaken"],research=research,plan=plan)
        result=load_rent_transport_comparison(projection)
        self.assertEqual(result["nights"],49)
        self.assertEqual(result["cities"]["haguenau"]["rent"]["amount_eur"],Decimal("1435.00"))
        self.assertEqual(result["cities"]["selestat"]["rent"]["amount_eur"],Decimal("3080.00"))
        self.assertTrue(all(p["winner"] is None and p["net_savings_brl"] is None for p in result["pairs"]))
        self.assertTrue(all(set(p["shared_destination_ids"])|set(p["omitted_destination_ids"])==set(result["destination_ids"])
                            for p in result["pairs"]))
        print("FIN08_TRADEOFF_PUBLIC",[(p["base_ids"],str(p["rent_difference_brl"]),p["shared_destination_ids"],
              p["omitted_destination_ids"],str(p["common_transport_difference_brl"])) for p in result["pairs"]])
