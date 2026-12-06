"""Italian configuration delegates to existing stage-aware navigation."""
import unittest
from copy import deepcopy

from ita04_stage_navigation import open_italian_task
from itinerary_flow_model import ITALY_STAGE
from trip_plan_model import new_plan
from ux_planning_journey_ui import apply_planning_request
from ux502_destination_interests_model import empty_interests, set_interest


class ItalianNavigationTests(unittest.TestCase):
    def test_handoffs_never_mutate_persisted_decisions(self):
        state = {"advisor_plan": new_plan(),
                 "rec03a_identity": "test-account",
                 "ux502_interests": set_interest(empty_interests(), "italy_rome", "must_visit")}
        before = deepcopy((state["advisor_plan"], state["ux502_interests"]))
        for task in ("Descobrir", "Minha lista"):
            open_italian_task(state, task)
            self.assertEqual(state["ux64_public_task"], task)
            self.assertEqual(state["ux501_active_stage"], ITALY_STAGE)
            self.assertEqual((state["advisor_plan"], state["ux502_interests"]), before)
        open_italian_task(state, "Meus destinos")
        apply_planning_request(state)
        self.assertEqual(state["ux64_public_task"], "Meus destinos")
        self.assertEqual(state["flow_journey_stage_hint"], ITALY_STAGE)
        self.assertEqual(state["flow_journey_view"], "review")
        self.assertEqual((state["advisor_plan"], state["ux502_interests"]), before)
        with self.assertRaises(ValueError):
            open_italian_task(state, "Comparar bases")
