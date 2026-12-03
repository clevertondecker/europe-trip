import copy
import unittest
from city_research_round2 import load_round2, validate_round2, dining_references, dining_reference_usable, dining_aggregate_usable, dinner_menu_sample

class Round2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load_round2()

    def test_four_cities_same_fields(self):
        self.assertEqual({x["id"] for x in self.data["cities"]},
                         {"mulhouse", "strasbourg", "metz", "nancy"})
        for city in self.data["cities"]:
            self.assertGreater(city["residential_rent_eur_sqm_month"], 0)
            self.assertGreater(city["restaurant_two_midrange_eur"], 0)

    def test_distinguishes_monthly_residential_from_short_stay(self):
        self.assertIn("não é oferta", self.data["method"]["rent"].lower())
        self.assertEqual(self.data["common_sources"][0]["as_of"], "2026-11-01")

    def test_coworking_not_falsely_ready_for_2027(self):
        for city in self.data["cities"]:
            self.assertFalse(city["coworking"]["verified_2027"])
            self.assertTrue(city["coworking"]["price_basis"])

    def test_new_city_requires_same_research_fields(self):
        invalid = copy.deepcopy(self.data)
        invalid["cities"].append({"id": "colmar"})
        with self.assertRaises((ValueError, KeyError)):
            validate_round2(invalid)

    def test_dining_only_evidence_preserves_other_dimensions(self):
        references = dining_references(self.data)
        self.assertEqual(references["lille"]["amount_eur_two"], 70)
        self.assertEqual(references["dijon"]["amount_eur_two"], 42)
        self.assertNotIn("saint_louis", references)
        self.assertTrue(dining_reference_usable(references["lille"]))
        self.assertFalse(dining_aggregate_usable(references["dijon"]))
        self.assertTrue(dining_reference_usable(references["dijon"]))
        self.assertFalse(dining_aggregate_usable(references["angers"]))
        self.assertTrue(dining_reference_usable(references["angers"]))
        self.assertEqual(references["mulhouse"]["amount_eur_two"], 67.5)
        for row in self.data["dining_references"]:
            self.assertFalse(row["verified_2027"])
            self.assertNotIn("coworking", row)
            self.assertNotIn("residential_rent_eur_sqm_month", row)
        self.assertEqual(len(references), len(self.data["cities"]) + len(self.data["dining_references"]))

    def test_invalid_dining_only_observations(self):
        for key, value in (("amount_eur_two", 0), ("amount_eur_two", True),
                           ("amount_eur_two", float("nan")), ("range_eur_two", [80, 90]),
                           ("source_url", "http://example.com"), ("verified_2027", True),
                           ("unit", "EUR_per_person"), ("base_id", "mulhouse"),
                           ("checked_at", "2027-01-01")):
            with self.subTest(key=key, value=value):
                broken = copy.deepcopy(self.data)
                broken["dining_references"][0][key] = value
                with self.assertRaises(ValueError):
                    validate_round2(broken)
        broken = copy.deepcopy(self.data)
        broken["dining_references"].append(copy.deepcopy(broken["dining_references"][0]))
        with self.assertRaises(ValueError):
            validate_round2(broken)

    def test_direct_menu_sample_distinct_from_aggregate(self):
        references = dining_references(self.data)
        for base, bounds in (("annecy", [50,80]), ("dijon", [71.8,98]), ("reims", [72,96]),
                             ("angers", [50,66]), ("colmar", [79.8,116]),
                             ("rennes", [66,72]), ("le_mans", [57.8,88]), ("besancon", [46,92]), ("namur", [80,99.8]), ("liege", [78,122])):
            row = references[base]
            self.assertFalse(dining_aggregate_usable(row))
            self.assertTrue(dining_reference_usable(row))
            self.assertEqual(dinner_menu_sample(row)["range_eur_two"], bounds)
        for base in ("belfort", "saverne"):
            self.assertFalse(dining_reference_usable(references[base]))
            self.assertFalse(dinner_menu_sample(references[base])["minimum_reference"])
        for key, value in (("price_eur_person", True), ("currency", "CHF"),
                           ("service","lunch_only"), ("price_basis","per_couple"),
                           ("verified_2027", True), ("source_url","http://example.org")):
            broken = copy.deepcopy(self.data)
            row = next(r for r in broken["dining_references"] if r["base_id"] == "annecy")
            row["direct_dinner_menus"][0][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_round2(broken)
        broken = copy.deepcopy(self.data)
        row = next(r for r in broken["dining_references"] if r["base_id"] == "annecy")
        row["direct_dinner_menus"].append(copy.deepcopy(row["direct_dinner_menus"][0]))
        with self.assertRaises(ValueError):
            validate_round2(broken)

    def test_partial_samples_do_not_close_research(self):
        refs = dining_references(self.data)
        self.assertEqual(dinner_menu_sample(refs["belfort"])["count"], 2)
        self.assertEqual(dinner_menu_sample(refs["belfort"])["range_eur_two"], [50, 68])
        self.assertEqual(dinner_menu_sample(refs["saverne"])["count"], 2)
        self.assertEqual(dinner_menu_sample(refs["saverne"])["range_eur_two"], [68, 104])
        self.assertIsNone(refs["saverne"]["amount_eur_two"])
        self.assertFalse(dining_reference_usable(refs["saverne"]))
        for base, bounds in (("saarbrucken", [98, 98]), ("esch", [100, 100])):
            self.assertEqual(dinner_menu_sample(refs[base])["count"], 1)
            self.assertEqual(dinner_menu_sample(refs[base])["range_eur_two"], bounds)
            self.assertFalse(dining_reference_usable(refs[base]))

    def test_haguenau_menu_only_sample(self):
        row = dining_references(self.data)["haguenau"]
        self.assertIsNone(row["amount_eur_two"])
        self.assertFalse(dining_aggregate_usable(row))
        self.assertTrue(dining_reference_usable(row))
        self.assertEqual(dinner_menu_sample(row)["range_eur_two"], [60, 90])

    def test_menu_only_reference_never_invents_aggregate(self):
        row = dining_references(self.data)["arras"]
        self.assertIsNone(row["amount_eur_two"])
        self.assertIsNone(row["source_url"])
        self.assertFalse(dining_aggregate_usable(row))
        self.assertTrue(dining_reference_usable(row))
        self.assertEqual(dinner_menu_sample(row)["range_eur_two"], [39.6, 76])
        for key, value in (("amount_eur_two", 50), ("source_url", "https://example.org"),
                           ("review_status", "supported"), ("direct_dinner_menus", [])):
            broken = copy.deepcopy(self.data)
            entry = next(r for r in broken["dining_references"] if r["base_id"] == "arras")
            entry[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_round2(broken)

    def test_review_gate_and_catalogue_growth(self):
        from unittest.mock import patch
        from base_research_expanded_model import load_research
        future = load_research(include_candidates=True)
        future["cities"].append({"id": "future_city"})
        with patch("base_research_expanded_model.load_research", return_value=future):
            validate_round2(self.data)
        for base, key, value in (("aachen","city_contributors",1),
                                 ("aachen","source_updated_at","2025-01"),
                                 ("aachen","low_contribution_warning",True),
                                 ("aachen","range_eur_two",None),
                                 ("angers","review_status","supported"),
                                 ("offenburg","review_status","supported")):
            broken = copy.deepcopy(self.data)
            row = next(r for r in broken["dining_references"] if r["base_id"] == base)
            row[key] = value
            with self.subTest(base=base, key=key), self.assertRaises(ValueError):
                validate_round2(broken)

    def test_missing_cowork_schedule_may_be_unknown(self):
        metz = next(city for city in self.data["cities"] if city["id"] == "metz")
        self.assertIsNone(metz["coworking"]["schedule"])
        self.assertIsNone(metz["coworking"]["late_work_compatible"])

if __name__ == "__main__":
    unittest.main()
