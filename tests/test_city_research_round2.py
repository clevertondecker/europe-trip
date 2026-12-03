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
        self.assertTrue(dining_reference_usable(references["lille"]))
        self.assertFalse(dining_aggregate_usable(references["dijon"]))
        self.assertFalse(dining_aggregate_usable(references["angers"]))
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
        for row in self.data["dining_references"]:
            menus = row.get("direct_dinner_menus", [])
            if not menus:
                continue
            sample = dinner_menu_sample(row)
            prices = [m["price_eur_person"] * 2 for m in menus
                      if m["evidence"]["dinner_confirmation"] != "inconclusive"
                      and m["evidence"]["location_locator"]]
            self.assertEqual(sample["count"], len(menus))
            self.assertEqual(sample["qualified_count"], len(prices))
            self.assertEqual(sample["minimum_reference"], len(prices) >= 3)
            if not dining_aggregate_usable(row):
                self.assertEqual(dining_reference_usable(row), len(prices) >= 3)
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

    def test_inconclusive_evidence_cannot_close_research(self):
        row = copy.deepcopy(dining_references(self.data)["annecy"])
        menus = row["direct_dinner_menus"][:3]
        row["direct_dinner_menus"] = menus
        for m in menus:
            m["evidence"]["dinner_confirmation"] = "explicit"
            m["evidence"]["location_locator"] = "controlled location fixture"
        self.assertTrue(dining_reference_usable(row))
        menus[0]["evidence"]["dinner_confirmation"] = "inconclusive"
        self.assertEqual(dinner_menu_sample(row)["qualified_count"], 2)
        self.assertFalse(dining_reference_usable(row))
        menus[1]["evidence"]["location_locator"] = None
        self.assertEqual(dinner_menu_sample(row)["qualified_count"], 1)
        menus[2]["evidence"]["location_locator"] = None
        self.assertIsNone(dinner_menu_sample(row)["range_eur_two"])

    def test_structured_evidence_contract(self):
        for field, value in (("municipality_id", "other_city"), ("dinner_confirmation", "invented"),
                             ("meal_locator", ""), ("dinner_locator", ""), ("venue_profile", "invented"),
                             ("valid_to", "2025-01-01")):
            broken = copy.deepcopy(self.data)
            row = next(r for r in broken["dining_references"] if r["base_id"] == "annecy")
            row["direct_dinner_menus"][0]["evidence"][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_round2(broken)
        broken = copy.deepcopy(self.data)
        row = next(r for r in broken["dining_references"] if r["base_id"] == "annecy")
        e = row["direct_dinner_menus"][0]["evidence"]
        e.update(origin="source_checked", address=None)
        with self.assertRaises(ValueError):
            validate_round2(broken)

    def test_menu_only_reference_never_invents_aggregate(self):
        row = dining_references(self.data)["arras"]
        self.assertIsNone(row["amount_eur_two"])
        self.assertIsNone(row["source_url"])
        self.assertFalse(dining_aggregate_usable(row))
        self.assertEqual(dining_reference_usable(row), dinner_menu_sample(row)["minimum_reference"])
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
