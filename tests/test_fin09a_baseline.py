"""Capture FIN08 baseline prior to changing the food producers."""
import unittest
from decimal import Decimal
from data_model import load_data
from route_budget_model import grounded_itinerary_projection
from tests.test_fin08_reserve_replay import fixture, BASES

CONFIRMED={"selestat":"98146.89","colmar":"99670.64","metz":"94090.92",
           "strasbourg":"97667.43","mulhouse":"103927.68"}

class Fin09ABaselineTests(unittest.TestCase):
    def test_fin08_baseline(self):
        data=load_data()
        for vacation in (25,30):
            for base in BASES:
                plan={**fixture(),"base_city":base,"vacation_days":vacation}
                report=grounded_itinerary_projection(data,False,plan,eur_fx=6.3,chf_fx=7.1)
                rows={r["key"]:r["amount_brl"] for r in report["rows"]}
                self.assertTrue(report["available"])
                if vacation==25:
                    self.assertEqual(report["partial_total_brl"],Decimal(CONFIRMED[base]))
                self.assertTrue({"groceries","dining","italy_food"}<=set(rows))
                print("FIN09A_BASELINE",{"base":base,"vacation":vacation,
                      "total":str(report["partial_total_brl"]),
                      "rows":{k:str(v) if v is not None else None for k,v in rows.items()},
                      "deposit":str(report["deposit_brl"])})
