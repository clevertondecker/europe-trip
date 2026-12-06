"""Guard the post-change research scope and archive identity."""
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


if __name__ == "__main__":
    unittest.main()
