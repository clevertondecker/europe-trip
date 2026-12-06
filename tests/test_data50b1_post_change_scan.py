"""Guard the post-change research scope and archive identity."""
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from tools.data50b1_post_change_scan import DAY, SCOPE, SWISS_SOURCE, SOURCES, PINNED, combine, verified_redirect


class Data50b1PostChangeTest(unittest.TestCase):
    def test_scope_and_date(self):
        self.assertEqual(DAY.isoformat(), "2026-12-20")
        self.assertEqual(DAY.weekday(), 6)
        self.assertEqual(len(SCOPE), 11)
        self.assertEqual({base for base, _ in SCOPE},
                         {"aachen", "arlon", "arras", "baden_baden", "dijon",
                          "esch", "liege", "namur", "trier"})

    def test_redirect_requires_exact_resource_and_filename(self):
        self.assertTrue(verified_redirect("swiss", SWISS_SOURCE[0]))
        object_url = ("https://example.r2.cloudflarestorage.com/dx-omd-prod/resources/"
                      "e93d2bc1-9f11-44dc-a159-fe303112879d/gtfs_fp2027_20261202.zip")
        self.assertTrue(verified_redirect("swiss", object_url + "?temporary=token"))
        self.assertFalse(verified_redirect("swiss", object_url.replace("20261202", "20261129")))
        self.assertFalse(verified_redirect("swiss", object_url.replace("e93d2bc1", "wrong")))
        self.assertFalse(verified_redirect("swiss", object_url.replace(".r2.cloudflarestorage.com", ".example.org")))
        self.assertTrue(verified_redirect("germany_long", SOURCES["germany_long"][0]))
        self.assertFalse(verified_redirect("germany_long", object_url))


    def test_crossfeed_separates_endpoints_and_checks_hash(self):
        ost = {"destination_id": "interlaken", "destination_stop": "Interlaken Ost"}
        west = {"destination_id": "interlaken", "destination_stop": "Interlaken West"}
        scans = [{"feed": feed, "sha256": PINNED[feed], "service_date": DAY.isoformat(),
                  "calendar": {"date_covered": True, "active_services": 1},
                  "segments": [ost, west]} for feed in ("sncf", "swiss")]

        def join(inputs, pairs, day):
            self.assertEqual(day, DAY)
            if ("dijon", "interlaken") not in pairs:
                return []
            self.assertEqual(len(inputs[0]["segments"]), 1)
            return [{"base_id": "dijon", "destination_id": "interlaken",
                     "legs": inputs[0]["segments"]}]

        with patch("tools.data50b1_post_change_scan.join_segments", side_effect=join):
            result = combine(scans)
        self.assertEqual([c["legs"][-1]["destination_stop"] for c in result["candidates"]],
                         ["Interlaken Ost", "Interlaken West"])
        self.assertEqual(result["candidate_pairs"], [("dijon", "interlaken")])
        self.assertEqual(result["promotion_count"], 0)
        self.assertEqual(len(scans[0]["segments"]), 2)
        scans[0]["sha256"] = "wrong"
        with self.assertRaisesRegex(ValueError, "Mismatched archive"):
            combine(scans)



    def test_retained_post_change_samples_are_not_admissions(self):
        root = Path(__file__).resolve().parents[1] / "docs/audits"
        single = json.loads((root / "data50b1_post_change_2026_12_20.json").read_text(encoding="utf-8"))
        joined = json.loads((root / "data50b1_post_change_crossfeed_2026_12_20.json").read_text(encoding="utf-8"))
        self.assertEqual(single["service_date"], DAY.isoformat())
        self.assertEqual(single["promotion_count"], 0)
        reports = [r["report"] for r in single["runs"]]
        self.assertEqual({r["feed"] for r in reports}, {"swiss", "germany_long"})
        reports.append(joined["report"])
        observed = set()
        for report in reports:
            self.assertEqual(report["service_date"], DAY.isoformat())
            self.assertEqual({tuple(p) for p in report["scope"]}, SCOPE)
            self.assertEqual(report["promotion_count"], 0)
            feeds = report.get("feeds", [report])
            for feed in feeds:
                self.assertEqual(feed["sha256"], PINNED[feed["feed"]])
                self.assertTrue(feed["calendar"]["date_covered"])
            found = set()
            for candidate in report["candidates"]:
                pair = candidate["base_id"], candidate["destination_id"]
                self.assertIn(pair, SCOPE)
                found.add(pair)
                self.assertEqual(candidate["status"], "candidate_only")
                self.assertFalse(candidate["valid_for_2027"])
                self.assertFalse(candidate["return_verified"])
                legs = candidate["legs"]
                self.assertEqual(candidate["duration_seconds"],
                                 legs[-1]["arrival_seconds"] - legs[0]["departure_seconds"])
                self.assertEqual(candidate["transfers"], len(legs) - 1)
                self.assertIn(legs[-1]["destination_stop"], {"Interlaken Ost", "Interlaken West"})
                for left, right, connection in zip(legs, legs[1:], candidate["connections"]):
                    self.assertEqual(connection["from_stop_id"], left["destination_stop_id"])
                    self.assertEqual(connection["to_stop_id"], right["origin_stop_id"])
                    self.assertEqual(connection["wait_seconds"],
                                     right["departure_seconds"] - left["arrival_seconds"])
                    self.assertGreaterEqual(connection["wait_seconds"], connection["minimum_seconds"])
            self.assertEqual(found, {tuple(p) for p in report["candidate_pairs"]})
            self.assertEqual(SCOPE - found, {tuple(p) for p in report["unresolved_pairs"]})
            observed.update(found)
        self.assertEqual(observed, {("baden_baden", "interlaken"), ("dijon", "interlaken"),
                                    ("liege", "interlaken")})
        self.assertEqual({(c["legs"][-1]["destination_stop"], c["duration_seconds"] // 60)
                          for c in joined["report"]["candidates"]},
                         {("Interlaken Ost", 238), ("Interlaken West", 232)})


if __name__ == "__main__":
    unittest.main()
