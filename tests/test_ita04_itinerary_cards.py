"""The shared card is a passive projection, not a second travel planner."""
import unittest
from copy import deepcopy
from unittest.mock import patch

from attractions_model import load_attractions
from itinerary_flow_model import (
    ITALY_STAGE, add_undated_choices, selected_rows, schedule_italy_day,
    get_choice,
)
from trip_plan_model import new_plan
from ux47_destination_card_model import destination_card_view


class ItalianCardTests(unittest.TestCase):
    def test_undated_and_dated_italian_cards_do_not_use_french_guide(self):
        catalog = load_attractions()
        plan = add_undated_choices(new_plan(), catalog, ["italy_rome"], ITALY_STAGE)
        before = deepcopy(plan)
        row = next(r for r in selected_rows(plan, catalog) if r["id"] == "italy_rome")
        with patch("ux47_destination_card_model.build_outing_guide",
                   side_effect=AssertionError("French guide invoked")):
            empty = destination_card_view(plan, catalog, None, row)
            self.assertEqual(empty["country"], "Itália")
            self.assertEqual(empty["attractions"], [])
            self.assertIsNone(empty["period"])
            self.assertFalse(empty["organized"])
            self.assertFalse(empty["cost_complete"])
            self.assertFalse(empty["reservation_confirmed"])
            self.assertEqual(plan, before)
            attraction = get_choice(catalog, "italy_rome")["attractions"][0]
            selected = {**row, "attractions": [attraction["id"]]}
            card = destination_card_view(plan, catalog, None, selected)
            self.assertEqual(card["attractions"], [attraction["name"]])
            self.assertEqual(card["attraction_count"], 1)
            self.assertEqual(card["activity_details"][0]["name"], attraction["name"])
            self.assertFalse(card["cost_complete"])
            dated = schedule_italy_day(plan, catalog, "italy_rome", plan["departure_date"])
            dated_row = next(r for r in selected_rows(dated, catalog) if r["id"] == "italy_rome")
            result = destination_card_view(dated, catalog, None, dated_row)
            self.assertTrue(result["organized"])
            self.assertEqual(result["dates"], [plan["departure_date"]])
            self.assertEqual(dated["assignments"], plan["assignments"])
        self.assertEqual(plan, before)
