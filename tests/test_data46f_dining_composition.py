"""DATA46F: composed dinner prices retain item-level provenance."""
import unittest
from copy import deepcopy
from datetime import date
from unittest.mock import patch
from city_research_round2 import validate_a_la_carte_composition, dinner_menu_sample, dinner_menu_range_label, validate_direct_dinner_menus, dining_reference_usable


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
        for change in ("total", "duplicate", "missing", "inferred", "migration", "url", "boolean", "kind", "foreign_https", "null_evidence", "list_evidence", "missing_evidence"):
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
                if change == "foreign_https": meal["components"][0]["source_url"] = "https://other.example/menu"
                if change == "null_evidence": meal["evidence"] = None
                if change == "list_evidence": meal["evidence"] = []
                if change == "missing_evidence": meal.pop("evidence")
                with self.assertRaises(ValueError):
                    validate_a_la_carte_composition(meal)

    def full_menu(self, index, *, composed=False, confirmation="explicit"):
        menu = self.fixture()
        url = f"https://venue{index}.example/menu"
        menu.update(venue_id=f"venue_{index}", name=f"Venue {index}",
                    source_url=url, source_locator="Regular menu", limitations="Food only",
                    currency="EUR", meal="starter_main_dessert", service="regular_dinner",
                    price_basis="per_adult_food_only", source_type="restaurant_official",
                    verified_2027=False, checked_at="2026-12-03")
        menu["evidence"].update(municipality_id="fixture_city", address=f"{index} Main St",
                                location_source_url=url, meal_source_url=url,
                                dinner_source_url=url, dinner_confirmation=confirmation,
                                venue_profile="restaurant", valid_from=None, valid_to=None)
        for item in menu["components"]:
            item["source_url"] = url
        if not composed:
            menu.pop("components")
            menu.pop("meal_kind")
            menu["price_eur_person"] = 40
        return menu

    def test_complete_contract_mixed_sample_and_inconclusive_exclusion(self):
        menus = [self.full_menu(1), self.full_menu(2, confirmation="general_menu"),
                 self.full_menu(3, composed=True)]
        row = {"review_status": "menu_only", "direct_dinner_menus": menus}
        validate_direct_dinner_menus(menus, date(2026, 12, 3), "fixture_city")
        self.assertTrue(dining_reference_usable(row))
        self.assertEqual(dinner_menu_range_label(row), "Menu fechado: 80 · À la carte (soma): 60.6")
        menus[2]["evidence"]["dinner_confirmation"] = "inconclusive"
        validate_direct_dinner_menus(menus, date(2026, 12, 3), "fixture_city")
        self.assertFalse(dining_reference_usable(row))
        self.assertEqual(dinner_menu_range_label(row), "Menu fechado: 80")
        menus[2]["evidence"]["dinner_confirmation"] = "general_menu"
        with self.assertRaises(ValueError):
            validate_direct_dinner_menus(menus, date(2026, 12, 3), "fixture_city")
        self.assertFalse(dining_reference_usable(row))
        menus[2]["evidence"] = None
        with self.assertRaises(ValueError):
            validate_direct_dinner_menus(menus, date(2026, 12, 3), "fixture_city")

    def test_mixed_range_in_rec08_and_ux132(self):
        from rec08_economic_comparison_ui import _dinner_menu_range
        from ux132c2_living_coverage_ui import _render_dining_coverage
        row = {"review_status": "menu_only", "direct_dinner_menus":
               [self.full_menu(1), self.full_menu(2, composed=True)]}
        expected = "Menu fechado: 80 · À la carte (soma): 60.6"
        self.assertEqual(_dinner_menu_range(row), expected)
        with patch("ux132c2_living_coverage_ui.st") as st:
            _render_dining_coverage({"dining_coverage": [
                {"name": "Fixture", "status": "pending", "usable": False, "reference": row}
            ]}, details=True)
            records = st.dataframe.call_args.args[0]
            self.assertEqual(records[0]["Faixa qualificada (€ casal; perfis variados)"], expected)
