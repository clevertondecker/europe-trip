"""A local Italian wishlist edit must not invalidate European comparison state."""
import unittest
from copy import deepcopy
from unittest.mock import patch

from comparison_destinations_model import (
    from_state, session_comparison_interests, guard_comparison_revision_context,
)
from itinerary_flow_model import FRANCE_STAGE, ITALY_STAGE, add_undated_choices
from attractions_model import load_attractions
from rec03a_session import SCOPE, sync_identity, clear_recommendation_context, reconcile_session_scope
from rec03b_handoffs import validate_handoff
from rec08_economic_comparison_model import economic_context
from recommendation_scope_model import confirm_scope, reconcile_scope
from trip01_supplemental_discovery import build_exploration_discovery, build_trip_discovery
from trip_plan_model import new_plan
from ux502_destination_interests_model import empty_interests, set_interest, remove_interest
from ux502_destination_interests_ui import _change


class ScopeRevisionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.europe = build_exploration_discovery()
        cls.discovery = build_trip_discovery(european=cls.europe)
        cls.catalog = load_attractions()

    def state(self):
        wishes = set_interest(empty_interests(), "strasbourg", "must_visit", self.discovery)
        state = {"advisor_plan": new_plan(), "ux502_interests": wishes,
                 "rec03a_identity": "owner:test", "rec08_test_draft": {"value": 123},
                 "ux114_test_review": {"valid": True}, "data47e_test": [1, 2]}
        projected = from_state(state, self.europe)
        state[SCOPE] = confirm_scope(projected, ["strasbourg"], self.europe)
        return state

    def edit(self, state, document):
        with patch("ux502_destination_interests_ui.st.session_state", state):
            _change(document, self.discovery)

    def assert_preserved(self, state, scope):
        projected = from_state(state, self.europe)
        checked = reconcile_session_scope(state, projected, self.europe)
        self.assertEqual(checked["scope"], scope)
        self.assertEqual(checked["state"], "ready")
        self.assertEqual(state["rec08_test_draft"], {"value": 123})
        self.assertEqual(state["ux114_test_review"], {"valid": True})
        self.assertEqual(state["data47e_test"], [1, 2])
        self.assertEqual(economic_context({"basket": {}}, state["advisor_plan"]["plan_id"],
                                          state["rec03a_identity"], checked["scope"]),
                         economic_context({"basket": {}}, state["advisor_plan"]["plan_id"],
                                          state["rec03a_identity"], scope))
        self.assertEqual(validate_handoff(scope, projected, self.europe,
                         {"cities": [{"id": "metz"}]}, ["metz"], "profile")["scope"], scope)

    def test_italian_add_priority_remove_and_noop_keep_exact_scope(self):
        state = self.state()
        scope = deepcopy(state[SCOPE])
        plan = deepcopy(state["advisor_plan"])
        for key, priority in (("italy_rome", "must_visit"), ("italy_maiori", "must_visit"),
                              ("italy_rome", "maybe"), ("italy_rome", "maybe")):
            self.edit(state, set_interest(state["ux502_interests"], key, priority, self.discovery))
            self.assert_preserved(state, scope)
        for key in ("italy_rome", "italy_maiori"):
            self.edit(state, remove_interest(state["ux502_interests"], key, self.discovery))
            self.assert_preserved(state, scope)
        self.assertGreater(state["ux502_interests"]["revision"], scope["snapshot"]["revision"])
        self.assertTrue(state["ux36_cloud_dirty"])
        self.assertEqual(state["advisor_plan"], plan)

    def test_european_changes_and_planned_visits_still_invalidate(self):
        state = self.state()
        self.edit(state, set_interest(state["ux502_interests"], "italy_rome", "must_visit", self.discovery))
        old_scope = deepcopy(state[SCOPE])
        self.edit(state, set_interest(state["ux502_interests"], "strasbourg", "maybe", self.discovery))
        checked = reconcile_session_scope(state, from_state(state, self.europe), self.europe)
        self.assertNotEqual(checked["scope"], old_scope)
        self.assertEqual(checked["scope"]["snapshot"]["revision"], state["ux502_interests"]["revision"])
        self.assertNotIn("rec08_test_draft", state)
        state["advisor_plan"] = add_undated_choices(state["advisor_plan"], self.catalog, ["colmar"], FRANCE_STAGE)
        checked = reconcile_session_scope(state, from_state(state, self.europe), self.europe)
        self.assertEqual(checked["pending_ids"], ["colmar"])

    def test_out_of_band_replacement_and_explicit_restore_clear_context(self):
        for reason in ("backwards", "same_revision", "restore", "account"):
            with self.subTest(reason=reason):
                state = self.state()
                self.edit(state, set_interest(state["ux502_interests"], "italy_rome", "must_visit", self.discovery))
                if reason == "backwards":
                    state["ux502_interests"]["revision"] -= 1
                    guard_comparison_revision_context(state)
                elif reason == "same_revision":
                    state["ux502_interests"]["items"][0]["priority"] = "maybe"
                    guard_comparison_revision_context(state)
                elif reason == "restore":
                    clear_recommendation_context(state)
                else:
                    sync_identity(state, "owner:other")
                self.assertNotIn(SCOPE, state)
                self.assertNotIn("rec08_test_draft", state)
                self.assertEqual(session_comparison_interests(state), state["ux502_interests"])

    def test_legacy_session_scope_and_italian_visit_still_isolated(self):
        state = self.state()
        scope = confirm_scope(state["ux502_interests"], ["strasbourg"], self.europe)
        self.edit(state, set_interest(state["ux502_interests"], "italy_rome", "must_visit", self.discovery))
        checked = reconcile_scope(session_comparison_interests(state), scope, self.europe)
        self.assertEqual(checked["scope"], scope)
        before = from_state(state, self.europe)
        state["advisor_plan"] = add_undated_choices(state["advisor_plan"], self.catalog, ["italy_rome"], ITALY_STAGE)
        self.assertEqual(from_state(state, self.europe), before)
