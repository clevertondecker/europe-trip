import copy
import unittest
from city_research_round2 import load_round2, validate_round2, dining_references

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
        self.assertEqual(references["lille"]["amount_eur_two"], 60)
        self.assertEqual(references["dijon"]["amount_eur_two"], 43.5)
        self.assertNotIn("saint_louis", references)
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

    def test_missing_cowork_schedule_may_be_unknown(self):
        metz = next(city for city in self.data["cities"] if city["id"] == "metz")
        self.assertIsNone(metz["coworking"]["schedule"])
        self.assertIsNone(metz["coworking"]["late_work_compatible"])

if __name__ == "__main__":
    unittest.main()
