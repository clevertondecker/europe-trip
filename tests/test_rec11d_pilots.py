"""Contract tests for the REC11D artifact replay gate (not new observations)."""
import json
import unittest
from copy import deepcopy

from tools.audit_rec11d_pilots import MANIFEST, FEED, pilot_candidates


class Rec11dPilotTest(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        # Minimal synthetic export reconstructed from the existing manifest.
        # The actual artifact is verified separately by its pinned report hash.
        rows, stations = [], {}
        for old in self.manifest["castle_reviews"]:
            legs = [{**leg, "route_type": "3" if i == len(old["legs"])-1 else "2"}
                    for i, leg in enumerate(old["legs"])]
            for ident, label in ((legs[0]["origin_stop_id"], old["base_id"]),
                                 (legs[-1]["destination_stop_id"], old["destination_id"])):
                stations[ident] = {"stop_id": ident, "routing_labels": [label]}
            connections = []
            for left, right, wait in zip(legs, legs[1:], old["transfer_wait_seconds"]):
                a, b = left["destination_stop_id"], right["origin_stop_id"]
                connections.append({"from_stop_id": a, "to_stop_id": b,
                                    "wait_seconds": wait, "minimum_seconds": 1200,
                                    "status": "same_stop_hypothesis" if a == b else
                                              "published_directed_transfer_hypothesis"})
            rows.append({**old, "status": "candidate_only", "legs": legs,
                         "duration_seconds": old["duration_min"]*60,
                         "transfers": len(legs)-1, "connections": connections})
        self.report = {"service_date": self.manifest["shuttle_evidence"]["service_date"],
                       "feeds": {FEED: {"collection_status": "sample_read",
                           "calendar": {"date_covered": True, "active_services": 1},
                           "research_candidates": rows, "station_inventory": list(stations.values()),
                           "reviewed_directed_transfer_links": [{
                               "from_stop_id": "SNCF:OCETrainTER87214056",
                               "to_stop_id": "CG67:2089A", "minimum_seconds": 1200}]}}}

    def test_manifest_pilots_reconcile(self):
        rows = pilot_candidates(self.manifest, self.report)
        self.assertEqual({r["base_id"]: r["duration_seconds"]//60 for r in rows},
                         {"offenburg": 140, "saint_louis": 113, "saverne": 131})
        self.assertTrue(all(r["status"] == "candidate_only" for r in rows))

    def test_wrong_date_endpoint_or_transfer_rejected(self):
        for change in ("date", "endpoint", "direction", "wait", "duration", "calendar"):
            with self.subTest(change=change):
                report = deepcopy(self.report)
                feed = report["feeds"][FEED]
                row = feed["research_candidates"][0]
                if change == "date":
                    row["service_date"] = "2026-12-06"
                elif change == "endpoint":
                    row["legs"][0]["origin_stop_id"] = "different"
                elif change == "direction":
                    feed["reviewed_directed_transfer_links"][0]["from_stop_id"] = "different"
                elif change == "wait":
                    row["connections"][-1]["minimum_seconds"] = 1800
                elif change == "duration":
                    row["duration_seconds"] += 60
                else:
                    feed["calendar"]["date_covered"] = False
                with self.assertRaises(ValueError):
                    pilot_candidates(self.manifest, report)
