import unittest
from copy import deepcopy
from city_market import load_market, urban_pass_references
from ux132c2_living_coverage_model import build_living_view, city_detail, scope_rows
from data24_audit_model import build_audit


class UrbanReferenceTests(unittest.TestCase):
    def test_five_documentary_references_and_historical_parity(self):
        refs = urban_pass_references()
        self.assertEqual({k: v["fare_eur_month_person"] for k, v in refs.items()},
                         {"lille": 67, "metz": 45.9, "nancy": 47,
                          "mulhouse": 47, "strasbourg": 56})
        view = build_living_view()
        audit = build_audit()["d004"]
        self.assertEqual(view["counts"], audit["counts"])
        for row in audit["rows"]:
            self.assertEqual(city_detail(view, row["id"])["daily_life"], row["daily_life"])
        self.assertEqual(sum(r["urban_pass_reference"] is not None for r in scope_rows(view)), 5)
        self.assertTrue(refs["metz"]["conflict_source_url"])
        self.assertTrue(all(not r["validity_2027_confirmed"] and
                            not r["traveler_eligibility_confirmed"] for r in refs.values()))

    def test_invalid_references_rejected(self):
        data = load_market()
        for field, value in (("fare_eur_month_person", True), ("unit", "couple"),
                             ("validity_2027_confirmed", True), ("source_url", "http://invalid"),
                             ("effective_from", "2027-01-01")):
            bad = deepcopy(data)
            bad["urban_pass_references"][0][field] = value
            with self.assertRaises(ValueError):
                urban_pass_references(bad)
        bad = deepcopy(data)
        bad["urban_pass_references"].append(deepcopy(bad["urban_pass_references"][0]))
        with self.assertRaises(ValueError):
            urban_pass_references(bad)
