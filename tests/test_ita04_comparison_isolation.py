"""Regression contract: honeymoon wishes must not affect base comparison."""
import unittest
from copy import deepcopy
from unittest.mock import patch

from comparison_destinations_model import (
    active_ids, comparison_items, project_comparison_destinations,
)
from recommendation_scope_model import confirm_scope, reconcile_scope
from ux502_destination_interests_model import (
    empty_interests, export_interests, import_interests,
    selected_destinations_for_comparison, set_interest, remove_interest,
)


class ItalyComparisonIsolationTests(unittest.TestCase):
    def test_mixed_interests_do_not_change_european_comparison(self):
        from itinerary_flow_model import ITALY_STAGE, FRANCE_STAGE
        discovery = {"destinations": [{"id": key} for key in (
            "italy_rome", "italy_maiori", "interlaken", "strasbourg", "freiburg",
        )]}
        discovery["destinations"].append({"id": "research_only_italy", "stage": ITALY_STAGE})
        european = empty_interests()
        for key, priority in (
            ("interlaken", "must_visit"), ("strasbourg", "interested"),
            ("freiburg", "interested"),
        ):
            european = set_interest(european, key, priority, discovery)
        mixed = deepcopy(european)
        for key in ("italy_rome", "italy_maiori", "research_only_italy"):
            mixed = set_interest(mixed, key, "must_visit", discovery)
        plan = {"plan_id": "test"}
        planned_rows = [
            {"id": "italy_rome", "name": "Roma", "stage": ITALY_STAGE},
            {"id": "strasbourg", "name": "Strasbourg", "stage": FRANCE_STAGE},
        ]
        with patch("itinerary_flow_model.selected_rows", return_value=planned_rows):
            baseline = project_comparison_destinations(european, plan, discovery, {})
            expected = {"interlaken", "strasbourg", "freiburg"}
            self.assertEqual(set(active_ids(baseline, discovery)), expected)
            scope = confirm_scope(baseline, sorted(expected), discovery)
            legacy_scope = confirm_scope(european, sorted(expected), discovery)
            for document in (
                mixed,
                set_interest(mixed, "italy_rome", "discarded", discovery),
                remove_interest(mixed, "italy_maiori", discovery),
            ):
                projected = project_comparison_destinations(document, plan, discovery, {})
                self.assertEqual(projected.entries, baseline.entries)
                self.assertEqual(projected.unmatched, baseline.unmatched)
                self.assertEqual(comparison_items(projected, discovery), comparison_items(baseline, discovery))
                self.assertEqual(comparison_items(document, discovery), comparison_items(european, discovery))
                self.assertEqual(selected_destinations_for_comparison(document, discovery),
                                 selected_destinations_for_comparison(european, discovery))
                for value, old_scope in ((projected, scope), (document, legacy_scope)):
                    checked = reconcile_scope(value, old_scope, discovery)
                    self.assertEqual(checked["state"], "ready")
                    self.assertEqual(set(checked["scope"]["destination_ids"]), expected)
                    self.assertEqual(checked["pending_ids"], [])
            with self.assertRaises(ValueError):
                confirm_scope(mixed, ["italy_rome"], discovery)
        self.assertEqual(import_interests(export_interests(mixed, discovery), discovery), mixed)
        self.assertEqual(import_interests(export_interests(european, discovery), discovery), european)

    def test_legacy_rome_alias_does_not_enter_comparison(self):
        discovery = {"destinations": [{"id": "rome"}, {"id": "interlaken"}]}
        wishes = set_interest(empty_interests(), "roma", "must_visit", discovery)
        wishes = set_interest(wishes, "interlaken", "interested", discovery)
        self.assertEqual(selected_destinations_for_comparison(wishes, discovery), ["interlaken"])
