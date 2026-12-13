"""FIN08: seasonal references remain illustrative and cannot be adopted."""
from datetime import date
from decimal import Decimal
from copy import deepcopy
import unittest

from housing_finance_model import seasonal_housing_context
from italy_housing_model import load_italy_housing, stay_reference
from italy_financial_projection import select_lodging, select_honeymoon_lodging


def window(start, end):
    return {"checkin": start, "checkout": end,
            "nights": (date.fromisoformat(end)-date.fromisoformat(start)).days,
            "travelers": 2}


class SeasonalContextTests(unittest.TestCase):
    def test_selestat_partial_and_deposit(self):
        scope = window("2027-09-23", "2027-11-11")
        original = deepcopy(scope)
        row, = seasonal_housing_context(["selestat"], scope, eur_fx=6.3, chf_fx=7.1)
        self.assertEqual(row["rent_eur"], Decimal("3080"))
        self.assertEqual(row["tourist_tax_eur"], Decimal("107.80"))
        self.assertEqual(row["partial_expense_eur"], Decimal("3232.80"))
        self.assertEqual(row["deposit_eur"], 100)
        self.assertFalse(row["adoptable"])
        self.assertFalse(row["availability_confirmed"])
        self.assertIsNone(row["confirmed_total_eur"])
        self.assertEqual(scope, original)

    def test_colmar_cross_band_blocks_total(self):
        row, = seasonal_housing_context(["colmar"], window("2027-09-23", "2027-11-11"), eur_fx=6.3, chf_fx=7.1)
        self.assertIsNone(row["partial_expense_eur"])
        row, = seasonal_housing_context(["colmar"], window("2027-09-25", "2027-11-13"), eur_fx=6.3, chf_fx=7.1)
        self.assertEqual(row["partial_expense_eur"], Decimal("3611.30"))
        self.assertIsNone(row["deposit_eur"])

    def test_residual_and_scope(self):
        row, = seasonal_housing_context(["selestat"], window("2027-10-01", "2027-10-09"), eur_fx=6.3, chf_fx=7.1)
        self.assertEqual(row["rent_eur"], Decimal("565"))
        row, = seasonal_housing_context(["selestat"], window("2027-10-01", "2027-10-03"), eur_fx=6.3, chf_fx=7.1)
        self.assertIsNone(row["partial_expense_eur"])
        self.assertEqual(seasonal_housing_context(["metz"], window("2027-10-01", "2027-10-09"), eur_fx=6.3, chf_fx=7.1), [])
        with self.assertRaises(ValueError):
            seasonal_housing_context(["selestat"], {**window("2027-10-01", "2027-10-09"), "travelers": 1}, eur_fx=6.3, chf_fx=7.1)

    def test_haguenau_published_long_stay_discount(self):
        row, = seasonal_housing_context(["haguenau"], window("2027-09-23","2027-11-11"), eur_fx=6.3, chf_fx=7.1)
        self.assertEqual(row["rent_eur"], Decimal("1435"))
        self.assertEqual(row["tourist_tax_eur"], Decimal("294"))
        self.assertEqual(row["partial_expense_eur"], Decimal("1769"))
        self.assertEqual(row["deposit_eur"],400)
        self.assertFalse(row["adoptable"])
        self.assertIn("aquecimento",row["reason"])
        self.assertIsNone(row["confirmed_total_eur"])
        for start,end in (("2027-10-01","2027-10-31"),("2027-07-01","2027-10-07")):
            row, = seasonal_housing_context(["haguenau"],window(start,end),eur_fx=6.3,chf_fx=7.1)
            self.assertIsNone(row["rent_eur"])
            self.assertIsNone(row["partial_expense_eur"])

    def test_medea_discount_range_context_only(self):
        housing = load_italy_housing()
        prop = next(p for p in housing["properties"] if p["id"] == "medea_naples")
        offer = prop["offers"][0]
        reference = stay_reference(prop, offer, 3, checkin="2027-09-20")
        self.assertEqual(reference["room_reference_range_eur"], [285, 408])
        self.assertIsNone(reference["confirmed_total_eur"])
        self.assertFalse(reference["availability_confirmed"])
        old = deepcopy(housing)
        old["properties"] = [p for p in old["properties"] if p["id"] != prop["id"]]
        for fn, extra in ((select_lodging, ()), (select_honeymoon_lodging, ("balanced",))):
            before, _ = fn(old, "naples", date(2027, 9, 20), 3, *extra)
            after, reason = fn(housing, "naples", date(2027, 9, 20), 3, *extra)
            self.assertEqual(before, after)
            self.assertIn("medea_naples_double", reason)
