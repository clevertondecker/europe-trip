import unittest
from tools.base04e_normal_week import DAYS, BASES, TARGETS, edge_plan, pair_samples

def row(origin,dest,dep,arr,day="2027-01-11",feed="sncf"):
    return {"service_date":day,"duration_seconds":arr-dep,"legs":[
        {"feed":feed,"origin_stop_id":origin,"destination_stop_id":dest,
         "departure_seconds":dep,"arrival_seconds":arr}]}

class Base04ENormalWeekTests(unittest.TestCase):
    def test_scope(self):
        self.assertEqual([d.weekday() for d in DAYS],list(range(7)))
        self.assertEqual(len(BASES)*len(TARGETS)*len(DAYS)*2,700)
        self.assertTrue(all((b,a) in edge_plan() for a,b in edge_plan()))
        self.assertTrue(all((b,"paris_est") in edge_plan() for b in BASES))
        self.assertFalse(any("paris_lyon" in e for e in edge_plan()))

    def test_same_day_same_stop_pair(self):
        a=row("base","paris",21600,32400)
        b=row("paris","base",54000,64800)
        self.assertEqual(pair_samples([a],[b],10800)[0],21600)
        self.assertIsNone(pair_samples([a],[b],10799))
        self.assertIsNone(pair_samples([a],[row("paris2","base",54000,64800)],10800))
        self.assertIsNone(pair_samples([a],[row("paris","base",54000,64800,day="2027-01-12")],10800))
        self.assertIsNone(pair_samples([a],[row("paris","base",54000,64800,feed="fluo")],10800))
        self.assertIsNone(pair_samples([a],[row("paris","base",85000,90000)],10800))
