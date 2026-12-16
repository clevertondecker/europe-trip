import unittest
from tools.base04e_expanded_week import TARGETS, EXPANDED_HUBS, BASES, DAYS, summarize
from tools.base04e_normal_week import TARGETS as FIRST, edge_plan
from tools.base04e_gap_inventory import PRIORITY

class ExpandedWeekTests(unittest.TestCase):
    def test_complement_is_exact(self):
        self.assertEqual(len(TARGETS),20)
        self.assertFalse(set(FIRST)&set(TARGETS))
        self.assertEqual(set(FIRST)|set(TARGETS),set(PRIORITY))
        self.assertEqual(len(BASES)*len(TARGETS)*len(DAYS)*2,1400)
        edges=edge_plan(TARGETS,EXPANDED_HUBS)
        self.assertTrue(all((b,a) in edges for a,b in edges))
        self.assertIn(("chatenois","selestat"),edges)
        self.assertIn(("basel","interlaken_ost"),edges)
        self.assertIn(("basel","rhine_falls_north"),edges)

    def test_calendar_and_unmapped_gaps(self):
        data={"feed":"sncf","sha256":"test","endpoint_inventory":[{"identity":"benfeld"}],
              "days":[{"service_date":d.isoformat(),"calendar":{"date_covered":False,"active_services":0},
                       "segments":[]} for d in DAYS]}
        report=summarize(data)
        self.assertEqual(len(report["rows"]),700)
        self.assertTrue(all(r["status"]=="calendar_not_covered" for r in report["rows"]))
        self.assertEqual(report["admitted_count"],0)
