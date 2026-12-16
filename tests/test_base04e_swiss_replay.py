import unittest
from unittest.mock import patch

from tools.base04e_swiss_replay import allowed, replay, DATES, BASES, SWISS


class SwissReplayTest(unittest.TestCase):
    def test_uncovered_calendar_never_composes_or_pairs(self):
        def report(feed):
            return {"feed": feed, "sha256": "fixture", "days": [
                {"service_date": day, "calendar": {"date_covered": False, "active_services": 0}}
                for day in DATES]}
        with patch("tools.base04e_swiss_replay.compose_day") as compose:
            result = replay(report("sncf"), report("swiss"))
        compose.assert_not_called()
        self.assertEqual(len(result["rows"]), len(BASES) * len(SWISS) * len(DATES))
        self.assertTrue(all(r["status"] == "calendar_not_covered" and
                            r["paired_180"] is None and r["paired_240"] is None
                            for r in result["rows"]))
        self.assertEqual(result["admitted_count"], 0)
        self.assertFalse(result["return_verified"])

    def test_only_reviewed_feeder_is_allowed(self):
        bus = {"route_type": "3", "feed": "fluo_integrated", "route_short_name": "P811",
               "origin_id": "chatenois", "destination_id": "selestat"}
        self.assertTrue(allowed({"base_id": "chatenois", "legs": [bus]}))
        self.assertFalse(allowed({"base_id": "barr", "legs": [bus]}))
        self.assertFalse(allowed({"base_id": "chatenois", "legs": [dict(bus, route_short_name="unknown")]}))
        self.assertFalse(allowed({"base_id": "chatenois", "legs": [bus, bus]}))
