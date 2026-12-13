"""FIN12A A3: a confirmed material edit cannot resurrect an old fare."""
from copy import deepcopy
import unittest

from attractions_model import load_attractions
from financial_adoption_archive import archive_records, restore_financial_records
from financial_adoption_model import (_fare_scope, reconcile_fare_adoptions,
    reconcile_session_fares, resolve_fares, decisions, KEY)
from itinerary_flow_model import add_undated_choices, FRANCE_STAGE
from tests.test_fin08_reserve_replay import fixture
from ux45_outing_contract import remove_outing


class Fin12FareInvalidationTests(unittest.TestCase):
    def setUp(self):
        self.plan = fixture()
        self.catalog = load_attractions()
        self.choice = {"couple_eur": 42, "source_url": "https://example.org/fare",
                       "observed_date": "2026-10-09", "checked_at": "2026-10-09",
                       "basis": "historical_from", "conditions": "Indicative",
                       "eligibility_verified": False}
        self.ref = {"kind": "independent", "outbound": {"references": [self.choice]},
                    "inbound": {"references": []}}
        self.records = {"fares": {dest: {
            "scope": _fare_scope(self.plan, dest, self.ref),
            "choices": {"outbound": deepcopy(self.choice), "inbound": None}}
            for dest in ("interlaken", "basel")}}

    def test_remove_and_reinsert_requires_explicit_readoption(self):
        original = deepcopy(self.records)
        removed, _ = remove_outing(self.plan, self.catalog, "interlaken", confirmed=True)
        changed = reconcile_fare_adoptions(self.plan, removed, self.records,
                                           catalog=self.catalog)
        self.assertEqual(self.records, original)
        self.assertTrue(changed["fares"]["interlaken"]["invalidated"])
        self.assertEqual(changed["fares"]["basel"], original["fares"]["basel"])
        restored = add_undated_choices(removed, self.catalog, ["interlaken"], FRANCE_STAGE)
        changed = reconcile_fare_adoptions(removed, restored, changed, catalog=self.catalog)
        active, status = resolve_fares(restored, ["interlaken", "basel"],
            {"interlaken": self.ref, "basel": self.ref}, changed["fares"])
        self.assertNotIn("interlaken", active)
        self.assertEqual(status["interlaken"], "review")
        self.assertIn("basel", active)
        archived = archive_records(changed, restored)
        self.assertTrue(restore_financial_records(archived, restored)["fares"]
                        ["interlaken"]["invalidated"])

    def test_revision_only_is_not_a_material_change(self):
        candidate = {**self.plan, "revision": self.plan["revision"] + 1}
        self.assertEqual(reconcile_fare_adoptions(self.plan, candidate, self.records,
                         catalog=self.catalog), self.records)

    def test_scope_change_and_session_owner(self):
        candidate = {**self.plan, "base_city": "colmar"}
        state = {"rec03a_identity": "synthetic",
                 KEY: {"owner": ("synthetic", self.plan["plan_id"]),
                       "records": deepcopy(self.records)}}
        expected = reconcile_fare_adoptions(self.plan, candidate, self.records,
                                             catalog=self.catalog)
        reconcile_session_fares(state, self.plan, candidate)
        self.assertEqual(decisions(state, candidate), expected)
        self.assertTrue(all(rec["invalidated"] for rec in expected["fares"].values()))
        self.assertTrue(state["ux36_cloud_dirty"])
        state["rec03a_identity"] = "other"
        self.assertEqual(decisions(state, candidate), {})
