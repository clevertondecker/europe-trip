"""DATA46F: composed dinner prices retain item-level provenance."""
import unittest
from copy import deepcopy
from city_research_round2 import validate_a_la_carte_composition, dinner_menu_sample, dinner_menu_range_label


class Data46fCompositionTest(unittest.TestCase):
    def fixture(self):
        return {
            "meal_kind": "a_la_carte", "price_eur_person": 30.3,
            "evidence": {"origin": "source_checked", "dinner_confirmation": "explicit",
                         "location_locator": "Address", "meal_locator": "Dinner card",
                         "meal_source_url": "https://example.org/dinner",
                         "dinner_locator": "Dinner hours"},
            "components": [
                {"course": role, "name": role, "price_eur": price,
                 "source_url": "https://example.org/dinner", "source_locator": role}
                for role, price in (("starter", 7.1), ("main", 17.2), ("dessert", 6))
            ],
        }

    def test_valid_and_separate_ranges(self):
        meal = self.fixture()
        validate_a_la_carte_composition(meal)
        fixed = {"price_eur_person": 40, "evidence": meal["evidence"]}
        validate_a_la_carte_composition(fixed)
        sample = dinner_menu_sample({"direct_dinner_menus": [meal, fixed]})
        self.assertEqual(sample["by_kind"]["a_la_carte"]["range_eur_two"], [60.6, 60.6])
        self.assertEqual(sample["by_kind"]["set_menu"]["range_eur_two"], [80, 80])
        self.assertFalse(sample["minimum_reference"])
        self.assertEqual(dinner_menu_range_label({"direct_dinner_menus": [meal, fixed]}),
                         "Menu fechado: 80 · À la carte (soma): 60.6")

    def test_invalid_compositions(self):
        for change in ("total", "duplicate", "missing", "inferred", "migration", "url", "boolean", "kind"):
            with self.subTest(change=change):
                meal = deepcopy(self.fixture())
                if change == "total": meal["price_eur_person"] = 31
                if change == "duplicate": meal["components"][1]["course"] = "starter"
                if change == "missing": meal["components"].pop()
                if change == "inferred": meal["evidence"]["dinner_confirmation"] = "general_menu"
                if change == "migration": meal["evidence"]["origin"] = "migrated_record"
                if change == "url": meal["components"][0]["source_url"] = "http://example.org"
                if change == "boolean": meal["components"][0]["price_eur"] = True
                if change == "kind": meal["meal_kind"] = "unknown"
                with self.assertRaises(ValueError):
                    validate_a_la_carte_composition(meal)
