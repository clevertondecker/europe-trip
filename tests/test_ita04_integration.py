"""Integration regressions for the global wishlist and European research scope."""
import unittest
from copy import deepcopy
from unittest.mock import Mock, patch

from attractions_model import load_attractions
from base_recommendation_model import recommend_bases
from base_research_expanded_model import load_research
from comparison_destinations_model import project_comparison_destinations, active_ids
from continuity_archive_model import make_archive, export_archive, import_archive
from itinerary_flow_model import add_undated_choices, ITALY_STAGE
from recommendation_scope_model import confirm_scope
from rec08_economic_comparison_model import project_economics
from trip01_supplemental_discovery import build_exploration_discovery, build_trip_discovery
from trip_plan_model import new_plan
from ux502_destination_interests_model import (
    empty_interests, set_interest, remove_interest, validate_interests,
    export_interests, import_interests, selected_destinations_for_comparison,
)
from ux61_destination_board_model import organizer_wishlist_candidates


class ItalianIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.europe = build_exploration_discovery()
        cls.global_discovery = build_trip_discovery(european=cls.europe)
        cls.catalog = load_attractions()

    def wishes(self):
        european = empty_interests()
        for key, priority in (("interlaken", "must_visit"), ("strasbourg", "interested"),
                              ("freiburg", "interested")):
            european = set_interest(european, key, priority, self.global_discovery)
        mixed = set_interest(european, "italy_rome", "must_visit", self.global_discovery)
        mixed = set_interest(mixed, "italy_maiori", "must_visit", self.global_discovery)
        return european, mixed

    def test_real_recommendation_and_economics_unchanged(self):
        european, mixed = self.wishes()
        research = load_research(include_candidates=True)
        self.assertEqual(len(research["cities"]), 34)
        plan = new_plan()
        baseline = project_comparison_destinations(european, plan, self.europe, self.catalog)
        expected = active_ids(baseline, self.europe)
        self.assertEqual(set(expected), {"interlaken", "strasbourg", "freiburg"})
        scope = confirm_scope(baseline, expected, self.europe)
        original = recommend_bases(baseline, scope, discovery=self.europe, research=research)
        self.assertEqual(len(original["candidates"]), 34)
        base_ids = ["strasbourg", "metz", "mulhouse"]
        economics = project_economics(base_ids, expected, research=research, plan=plan)
        changed_plan = add_undated_choices(plan, self.catalog, ["italy_rome"], ITALY_STAGE)
        for document in (mixed, set_interest(mixed, "italy_rome", "discarded", self.global_discovery),
                         remove_interest(mixed, "italy_maiori", self.global_discovery)):
            projected = project_comparison_destinations(document, changed_plan, self.europe, self.catalog)
            self.assertEqual(projected.entries, baseline.entries)
            actual = recommend_bases(projected, scope, discovery=self.europe, research=research)
            self.assertEqual({k:v for k,v in actual.items() if k != "scope"},
                             {k:v for k,v in original.items() if k != "scope"})
            self.assertEqual(project_economics(base_ids, active_ids(projected, self.europe),
                                               research=research, plan=changed_plan), economics)
        self.assertNotIn("italy_rome", {d["id"] for d in self.europe["destinations"]})

    def test_rec05_session_uses_same_projected_scope(self):
        from rec05_priority_research_ui import render_research_from_session
        from itinerary_flow_model import FRANCE_STAGE
        from rec03a_session import SCOPE
        from unittest.mock import MagicMock

        _, mixed = self.wishes()
        plan = add_undated_choices(new_plan(), self.catalog, ["colmar"], FRANCE_STAGE)
        projected = project_comparison_destinations(mixed, plan, self.europe, self.catalog)
        scope = confirm_scope(projected, ["colmar"], self.europe)
        state = {"advisor_plan": plan, "ux502_interests": mixed, SCOPE: scope}
        fake = MagicMock()
        fake.checkbox.return_value = True
        fake.session_state = state
        with patch("rec05_priority_research_ui.st", fake), patch(
                "base_recommendation_model.recommend_bases", return_value={}) as recommend, patch(
                "rec04_candidate_capabilities.candidate_capabilities", return_value={}), patch(
                "rec05_priority_research_ui.prioritize_research", return_value={}), patch(
                "rec05_priority_research_ui._show"):
            render_research_from_session(key="ita04")
        self.assertEqual(recommend.call_args.args[0], projected)
        self.assertEqual(recommend.call_args.args[1], scope)
        self.assertEqual(state[SCOPE], scope)

    def test_real_coverage_and_map_keep_correct_stage_universes(self):
        from ux132_research_coverage_model import build_coverage_view
        from ux132c1_attraction_coverage_model import build_attraction_view
        from ux133a_coverage_model import scope_rail, scope_attractions
        from ux93_map_projection import annotate_map_places, unmapped_wishes

        european, mixed = self.wishes()
        expected = selected_destinations_for_comparison(european, self.europe)
        actual = selected_destinations_for_comparison(mixed, self.europe)
        self.assertEqual(expected, actual)
        rail = build_coverage_view(discovery=self.europe)
        attractions = build_attraction_view(discovery=self.europe)
        bases = [row["id"] for row in rail["bases"]]
        self.assertEqual(len(bases), 34)
        self.assertEqual(len(rail["pairs"]), 34 * rail["destination_count"])
        self.assertFalse(any(dest.startswith("italy_") for _, dest in rail["pairs"]))
        self.assertEqual(scope_rail(rail, bases, expected), scope_rail(rail, bases, actual))
        self.assertEqual(scope_attractions(attractions, expected),
                         scope_attractions(attractions, actual))
        places = [{"id": "rome", "phase": "italy"},
                  {"id": "maiori", "phase": "italy"},
                  {"id": "strasbourg", "phase": "france"}]
        mapped = annotate_map_places(places, mixed, new_plan())
        self.assertTrue(all(p["ux93_group"] == "Na minha lista" for p in mapped))
        self.assertFalse({"italy_rome", "italy_maiori"} & unmapped_wishes(places, mixed))

    def test_default_validation_and_private_archive_roundtrip(self):
        european, mixed = self.wishes()
        self.assertEqual(validate_interests(mixed), mixed)
        self.assertEqual(import_interests(export_interests(mixed)), mixed)
        plan = new_plan()
        archive = make_archive(plan, self.catalog, destination_interests=mixed)
        loaded = import_archive(export_archive(archive, self.catalog), self.catalog)
        self.assertEqual(loaded["destination_interests"], mixed)
        self.assertEqual(loaded["plan"], plan)
        old = make_archive(plan, self.catalog, destination_interests=european)
        self.assertEqual(import_archive(export_archive(old, self.catalog), self.catalog)["destination_interests"],
                         european)
        from ux61_destination_board_model import build_destination_board
        board = {r["id"]: r for r in build_destination_board(mixed, plan, self.global_discovery, self.catalog)}
        self.assertEqual(board["italy_rome"]["stage"], ITALY_STAGE)
        self.assertEqual(board["italy_rome"]["eligibility"]["status"], "eligible")
        candidates = organizer_wishlist_candidates(mixed, plan, self.global_discovery,
                                                  self.catalog, ITALY_STAGE)
        self.assertEqual({r["id"] for r in candidates["eligible"]}, {"italy_rome", "italy_maiori"})

    def test_private_save_and_failure_keep_both_stages(self):
        import continuity_ui
        from private_continuity_store import StorageConflict
        _, mixed = self.wishes()
        plan = new_plan()
        state = {"advisor_plan": deepcopy(plan), "ux502_interests": deepcopy(mixed),
                 "ux36_cloud_generation": 7, "ux36_cloud_dirty": True}
        storage = Mock()
        storage.save.side_effect = StorageConflict("stale")
        with patch.object(continuity_ui.st, "session_state", state), patch.object(
                continuity_ui, "_private_store", return_value=storage):
            with self.assertRaises(StorageConflict):
                continuity_ui.save_private_now(plan, self.catalog)
            self.assertTrue(state["ux36_cloud_dirty"])
            self.assertEqual(state["ux502_interests"], mixed)
            self.assertNotIn("ux502_private_saved_revision", state)
            storage.save.side_effect = None
            storage.save.return_value = 8
            continuity_ui.save_private_now(plan, self.catalog)
        archived = import_archive(storage.save.call_args.args[0], self.catalog)
        self.assertEqual(archived["destination_interests"], mixed)
        self.assertEqual(archived["plan"], plan)
        self.assertEqual(state["ux502_private_saved_revision"], mixed["revision"])
