import unittest
from tools.base04e_german_weekend_replay import DATES, PINS
from tools.base04e_german_replay import replay, PINS as ORIGINAL


class GermanWeekendReplayTest(unittest.TestCase):
    def test_keeps_exact_dates_and_edition(self):
        self.assertEqual(DATES,("2027-01-09","2027-01-10","2027-01-16","2027-01-17"))
        for f in ORIGINAL:
            self.assertEqual(PINS[f][2],ORIGINAL[f][1])

    def test_missing_dates_not_no_service(self):
        def report(feed):
            return {"feed":feed,"days":[{"service_date":d,
                "calendar":{"date_covered":False,"active_services":0}} for d in DATES]}
        r=replay(report("sncf"),report("germany_long"),report("germany_regional"),dates=DATES)
        self.assertEqual(len(r["rows"]),140)
        self.assertEqual({x["service_date"] for x in r["rows"]},set(DATES))
        self.assertTrue(all(x["status"]=="calendar_not_covered" and x["paired_180"] is None for x in r["rows"]))
        self.assertEqual(r["admitted_count"],0)
