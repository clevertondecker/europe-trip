import unittest
from tools.base04e_german_replay import replay, DATES, summary, pair_record

class GermanReplayTests(unittest.TestCase):
    def test_uncovered_days_are_not_no_service(self):
        def report(feed):
            return {"feed":feed,"days":[{"service_date":d,
                "calendar":{"date_covered":False,"active_services":0},"segments":[]} for d in DATES]}
        out=replay(report("sncf"),report("germany_long"),report("germany_regional"))
        self.assertEqual(len(out["rows"]),245)
        self.assertTrue(all(r["status"]=="calendar_not_covered" for r in out["rows"]))
        self.assertEqual(out["admitted_count"],0)
        self.assertIsNone(summary(out)["benfeld"]["freiburg"]["out_min"])

    def test_no_pair_without_reverse_terminal(self):
        def row(a,b,dep,arr):
            return {"service_date":DATES[0],"duration_seconds":arr-dep,
                    "legs":[{"feed":"germany_regional","origin_stop_id":a,"destination_stop_id":b,
                             "departure_seconds":dep,"arrival_seconds":arr}]}
        out=row("a","b",21600,25200)
        self.assertIsNone(pair_record([out],[row("c","a",54000,57600)],10800))
        self.assertEqual(pair_record([out],[row("b","a",54000,57600)],10800)["stay_seconds"],28800)
