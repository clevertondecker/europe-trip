"""PR507: canonical snapshot and structural/financial scope regression tests."""
from copy import deepcopy
import json
import unittest

from attractions_model import load_attractions
from calendar_model import italy_transfer_days
from financial_adoption_model import italy_financial_scope
from itinerary_flow_model import validate_flow_backup
from italy_honeymoon_model import flexible_proposal_snapshot, load_honeymoon, ticket_sample
from planning_store import change_plan
from trip_plan_model import new_plan, validate_plan


class EditorialSnapshotTests(unittest.TestCase):
    def setUp(self):
        self.payload = load_honeymoon()
        self.snapshot = flexible_proposal_snapshot(
            self.payload, "balanced", rome_nights=5, coast_nights=8,
            naples_nights=1, coast_base="maiori", reset_editorial=True)
        self.plan = new_plan()
        self.plan.update(italy_days=self.snapshot["days"], italy_proposal=self.snapshot)
        validate_plan(self.plan)

    def build(self, previous, **changes):
        configuration = dict(
            rome_nights=previous["rome_nights"], coast_nights=previous["coast_nights"],
            naples_nights=previous["naples_nights"], coast_base=previous["coast_base_proposed"],
            previous_snapshot=previous, days_detail=previous["days_detail"])
        configuration.update(changes)
        return flexible_proposal_snapshot(self.payload, previous["variant"], **configuration)

    def test_legacy_shape_and_backup(self):
        self.assertNotIn("day_overrides", self.snapshot)
        self.assertEqual(self.build(self.snapshot), self.snapshot)
        validate_flow_backup(self.plan, load_attractions())

    def test_snapshot_roundtrip_and_parity(self):
        original = deepcopy(self.plan)
        overrides = {"stay:rome:1": {"kind": "transfer", "mode": "rail",
                                    "origin": "Roma", "destination": "Florença"}}
        snapshot = self.build(self.snapshot, day_overrides=overrides)
        updated = change_plan(self.plan, {"italy_proposal": snapshot})
        restored = json.loads(json.dumps(updated))
        validate_plan(restored)
        validate_flow_backup(restored, load_attractions())
        self.assertEqual(restored, updated)
        self.assertEqual(restored["italy_proposal"]["day_overrides"], overrides)
        self.assertEqual(self.plan, original)
        self.assertEqual(restored["revision"], self.plan["revision"] + 1)
        for field in self.plan.keys() - {"revision", "italy_proposal"}:
            self.assertEqual(restored[field], self.plan[field])
        self.assertEqual(italy_transfer_days(restored), italy_transfer_days(self.plan))
        self.assertEqual(italy_financial_scope(restored), italy_financial_scope(self.plan))
        self.assertEqual(ticket_sample(self.payload, "balanced", snapshot=snapshot, visits=[]),
                         ticket_sample(self.payload, "balanced", snapshot=self.snapshot, visits=[]))
        self.assertEqual(self.build(snapshot), snapshot)

    def test_transition_identity_survives_new_distribution(self):
        key = "transfer:rome:maiori"
        first = self.build(self.snapshot, day_overrides={key: {"mode": "multimodal"}})
        changed = self.build(first, rome_nights=4, coast_nights=9)
        self.assertEqual(changed["day_overrides"], first["day_overrides"])
        self.assertEqual(changed["rome_nights"], 4)

    def test_removed_identity_requires_explicit_resolution(self):
        first = self.build(self.snapshot, day_overrides={"stay:rome:4": {"kind": "rest"}})
        with self.assertRaises(ValueError):
            self.build(first, rome_nights=4, coast_nights=9)
        reset = self.build(first, rome_nights=4, coast_nights=9, day_overrides={})
        self.assertNotIn("day_overrides", reset)
        self.assertIn("day_overrides", first)

    def test_reset_program_preserves_compatible_overrides(self):
        first = self.build(self.snapshot, day_overrides={"stay:rome:1": {"kind": "rest"}})
        reset = self.build(first, days_detail=None, reset_editorial=True)
        self.assertEqual(reset["day_overrides"], first["day_overrides"])

    def test_rejects_malformed_stored_map(self):
        for bad in (None, [], {"stay:rome:99": {"kind": "rest"}},
                    {"stay:rome:1": {"mode": "teleport"}},
                    {"stay:rome:1": {"overnight": "florence"}}):
            with self.subTest(bad=bad):
                plan = deepcopy(self.plan)
                plan["italy_proposal"]["day_overrides"] = bad
                with self.assertRaises(ValueError):
                    validate_plan(plan)
                with self.assertRaises(ValueError):
                    validate_flow_backup(plan, load_attractions())

    def test_rejects_unrelated_optional_field(self):
        self.plan["italy_proposal"]["new_unknown_field"] = True
        with self.assertRaises(ValueError):
            validate_plan(self.plan)
