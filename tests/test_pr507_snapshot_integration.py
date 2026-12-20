"""PR507: canonical snapshot and structural/financial scope regression tests."""
from copy import deepcopy
import json
import unittest
from datetime import date, timedelta

from attractions_model import load_attractions
from calendar_model import italy_transfer_days
from continuity_archive_model import (make_archive, export_archive, import_archive,
                                      preview_restore, confirm_restore)
from data_model import load_data
from financial_adoption_archive import archive_records, restore_financial_records
from financial_comparison_model import review_itinerary_change, require_current_review
from financial_adoption_model import adopt_italy, decisions, italy_financial_scope, resolve_adoptions
from itinerary_flow_model import (adopt_italy_starter, get_choice, italy_starter_preview,
                                  schedule_italy_day, upsert_choice, validate_flow_backup)
from italy_honeymoon_model import (AIRPORT_TICKET_IDS, ITALY_COST_INPUTS,
                                   flexible_proposal_snapshot, italy_budget_preview,
                                   italy_confirmation_fingerprint, load_honeymoon, ticket_sample)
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

    def test_legacy_manual_rows_survive_backup_and_compatible_extension(self):
        catalog = load_attractions()
        legacy = deepcopy(self.snapshot)
        legacy["days_detail"][1][0] = "Aniversário em Roma"
        legacy["days_detail"][2][2] = "Jantar reservado por conta própria"
        legacy["days_detail"][3][2] = "Passeio particular sem programação fixa"
        plan = deepcopy(self.plan)
        plan["italy_proposal"] = legacy
        attraction = get_choice(catalog, "italy_rome")["attractions"][0]["id"]
        plan = upsert_choice(plan, catalog, "italy_rome", [attraction], "Durante Roma")
        restored = json.loads(json.dumps(plan))
        validate_plan(restored)
        validate_flow_backup(restored, catalog)
        self.assertEqual(restored, plan)
        self.assertNotIn("day_overrides", restored["italy_proposal"])
        # Shorten a different stay and extend Rome, retaining its legacy rows.
        extended = self.build(legacy, rome_nights=6, coast_nights=7, days_detail=None)
        self.assertEqual(extended["days_detail"][1:4], legacy["days_detail"][1:4])
        self.assertEqual(restored["flexible_visits"], plan["flexible_visits"])
        # Removing a non-generated row requires explicit editorial reset.
        with self.assertRaises(ValueError):
            self.build(legacy, rome_nights=3, coast_nights=10, days_detail=None)

    def test_legacy_coastal_change_requires_explicit_reset(self):
        legacy = deepcopy(self.snapshot)
        legacy["days_detail"][5][0] = "Transferência personalizada"
        legacy["days_detail"][5][2] = "Motorista reservado diretamente"
        before = deepcopy(legacy)
        other = next(b["id"] for b in self.payload["coast_bases"] if b["id"] != "maiori")
        with self.assertRaises(ValueError):
            self.build(legacy, coast_base=other, days_detail=None)
        self.assertEqual(legacy, before)
        reset = self.build(legacy, coast_base=other, days_detail=None, reset_editorial=True)
        self.assertEqual(reset["coast_base_proposed"], other)
        self.assertEqual(legacy, before)
        self.assertNotIn("Motorista reservado diretamente", str(reset["days_detail"]))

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

    def test_explicit_reset_removes_only_selected_override(self):
        overrides = {
            "stay:rome:1": {"kind": "transfer", "mode": "rail",
                            "origin": "Roma", "destination": "Florença"},
            "stay:rome:2": {"kind": "rest", "title": "Descanso"},
        }
        edited = self.build(self.snapshot, day_overrides=overrides)
        remaining = {"stay:rome:2": overrides["stay:rome:2"]}
        reset = self.build(edited, day_overrides=remaining)
        self.assertEqual(reset["day_overrides"], remaining)
        self.assertEqual(edited["day_overrides"], overrides)
        self.assertEqual(reset["days_detail"], edited["days_detail"])
        self.assertEqual(reset["itinerary_place_ids"], edited["itinerary_place_ids"])
        self.assertEqual(reset["rome_nights"], edited["rome_nights"])
        self.assertEqual(reset["coast_nights"], edited["coast_nights"])
        self.assertEqual(reset["naples_nights"], edited["naples_nights"])
        self.assertEqual(self.build(reset), reset)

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

    def test_editorial_adoption_preserves_dated_visits_and_financial_decision(self):
        catalog = load_attractions()
        attraction = get_choice(catalog, "italy_rome")["attractions"][0]["id"]
        plan = upsert_choice(self.plan, catalog, "italy_rome", [attraction], "Durante Roma")
        day = (date.fromisoformat(plan["departure_date"]) + timedelta(days=1)).isoformat()
        plan = schedule_italy_day(plan, catalog, "italy_rome", day)
        original = deepcopy(plan)
        overrides = {"stay:rome:1": {"kind": "transfer", "mode": "rail",
                                     "origin": "Roma", "destination": "Florença"}}
        config = dict(rome_nights=5, coast_nights=8, naples_nights=1, coast_base="maiori",
                      itinerary_place_ids=self.snapshot["itinerary_place_ids"],
                      days_detail=self.snapshot["days_detail"], day_overrides=overrides)
        adoption = dict(configuration=config, new_visit_destinations=[], new_visit_attractions={})
        preview = italy_starter_preview(plan, catalog, "balanced", **adoption)
        self.assertEqual(preview["snapshot"]["day_overrides"], overrides)
        self.assertEqual(preview["candidate_visits"], plan["flexible_visits"])
        self.assertFalse(preview["date_conflicts"])
        self.assertFalse(preview["to_add"])
        self.assertIsNone(preview["conflict"])
        self.assertEqual(adopt_italy_starter(plan, catalog, "balanced", **adoption), original)
        updated = adopt_italy_starter(plan, catalog, "balanced", confirmed=True, **adoption)
        self.assertEqual(plan, original)
        self.assertEqual(updated["flexible_visits"], plan["flexible_visits"])
        self.assertEqual(updated["italy_proposal"], preview["snapshot"])
        self.assertEqual(updated["departure_date"], plan["departure_date"])
        self.assertEqual(updated["italy_days"], plan["italy_days"])
        self.assertEqual(italy_transfer_days(updated), italy_transfer_days(plan))
        self.assertEqual(italy_financial_scope(updated), italy_financial_scope(plan))

        visits = plan["flexible_visits"]
        sample = ticket_sample(self.payload, "balanced", snapshot=plan["italy_proposal"], visits=visits)
        allocations = {item["id"]: "italy" for item in sample["items"]
                       if item["id"] in AIRPORT_TICKET_IDS}
        inputs = dict(snapshot=plan["italy_proposal"], days=plan["italy_days"], visits=visits,
                      variant="balanced", values={key: 100 for key in ITALY_COST_INPUTS},
                      fx=6.3, remaining=100, allocations=allocations)
        state = {}
        adopt_italy(state, plan, inputs)
        saved = decisions(state, plan)
        before, before_status = resolve_adoptions(plan, saved, 0)
        after, after_status = resolve_adoptions(updated, decisions(state, updated), 0)
        self.assertEqual(before_status["italy"]["state"], "adopted")
        self.assertEqual(after_status, before_status)
        self.assertEqual(after, before)
        self.assertEqual(after["italy"]["inputs"], before["italy"]["inputs"])

        # Financial parity does not authorize use of an old confirmation.
        with self.assertRaises(ValueError):
            adopt_italy(state, updated, inputs)
        after_sample = ticket_sample(self.payload, "balanced",
                                     snapshot=updated["italy_proposal"], visits=visits)
        self.assertEqual(after_sample, sample)
        new_preview = italy_budget_preview(
            self.payload, "balanced", inputs["values"], inputs["fx"], italy_days=inputs["days"],
            remaining_allowance_eur=inputs["remaining"], airport_allocations=allocations,
            snapshot=updated["italy_proposal"], visits=visits)
        old_preview = before["italy"]["value"]
        self.assertEqual(new_preview["components_eur"], old_preview["components_eur"])
        self.assertEqual(new_preview["replacement_brl"], old_preview["replacement_brl"])
        self.assertEqual(new_preview["airport_allocations"], old_preview["airport_allocations"])
        scenario = next(s for s in self.payload["scenarios"] if s["id"] == "balanced")
        def fingerprint(priced, tickets):
            return italy_confirmation_fingerprint(italy_financial_scope(plan), scenario, 1000,
                                                  inputs["values"], inputs["remaining"], priced, tickets)
        self.assertNotEqual(fingerprint(old_preview, sample), fingerprint(new_preview, after_sample))
        self.assertEqual(decisions(state, updated), saved)
        validate_flow_backup(json.loads(json.dumps(updated)), catalog)

        # Review the canonical ledger, not just the manual hypothesis.
        data = load_data()
        review = review_itinerary_change(data, False, plan, updated, identity="pr507-fixture",
                                         adoptions=saved)
        self.assertTrue(review["before"]["available"])
        self.assertTrue(review["after"]["available"])
        self.assertEqual(review["before"]["partial_total_brl"], review["after"]["partial_total_brl"])
        self.assertEqual([(row["key"], row["amount_brl"]) for row in review["before"]["rows"]],
                         [(row["key"], row["amount_brl"]) for row in review["after"]["rows"]])
        self.assertEqual(review["after"]["adoption_status"]["italy"]["state"], "adopted")
        changed_mode = self.build(plan["italy_proposal"], day_overrides={
            "stay:rome:1": {**overrides["stay:rome:1"], "mode": "air"}})
        other = change_plan(plan, {"italy_proposal": changed_mode})
        refreshed = review_itinerary_change(data, False, plan, other, identity="pr507-fixture",
                                            adoptions=saved)
        self.assertEqual(refreshed["after"]["partial_total_brl"], review["after"]["partial_total_brl"])
        with self.assertRaises(ValueError):
            require_current_review(review, refreshed)

        # Persist inputs only, then rehydrate against the edited plan.
        section = archive_records(saved, updated)
        exported = export_archive(make_archive(updated, catalog, financial_adoptions=section), catalog)
        imported = import_archive(exported, catalog)
        restored = confirm_restore(plan, imported, preview_restore(plan, imported, catalog),
                                   catalog, confirmed=True)
        self.assertEqual(restored["italy_proposal"], updated["italy_proposal"])
        self.assertEqual(restored["flexible_visits"], plan["flexible_visits"])
        records = restore_financial_records(imported["financial_adoptions"], restored, local_backup=True)
        resolved, status = resolve_adoptions(restored, records, 0)
        self.assertEqual(status["italy"]["state"], "adopted")
        self.assertEqual(resolved["italy"]["value"]["components_eur"], old_preview["components_eur"])
        self.assertEqual(resolved["italy"]["value"]["replacement_brl"], old_preview["replacement_brl"])

    def test_continuity_archive_roundtrip_legacy_and_explicit_restore(self):
        catalog = load_attractions()
        legacy = make_archive(self.plan, catalog)
        legacy["schema_version"] = 1
        legacy.pop("financial_adoptions")
        imported_legacy = import_archive(json.dumps(legacy).encode("utf-8"), catalog)
        self.assertNotIn("day_overrides", imported_legacy["plan"]["italy_proposal"])
        edited = self.build(self.snapshot, day_overrides={"stay:rome:1": {"kind": "rest"}})
        updated = change_plan(self.plan, {"italy_proposal": edited})
        archive = import_archive(export_archive(make_archive(updated,catalog),catalog),catalog)
        review = preview_restore(self.plan,archive,catalog)
        self.assertEqual(confirm_restore(self.plan,archive,review,catalog), self.plan)
        restored = confirm_restore(self.plan,archive,review,catalog,confirmed=True)
        self.assertEqual(restored["italy_proposal"], edited)
        reset_review = preview_restore(restored,imported_legacy,catalog)
        reset = confirm_restore(restored,imported_legacy,reset_review,catalog,confirmed=True)
        self.assertNotIn("day_overrides", reset["italy_proposal"])
        self.assertGreater(reset["revision"],restored["revision"])
