import unittest
from tools.base04e_paris_clock_reconciliation import reconcile


class Base04EClockTests(unittest.TestCase):
    def test_only_exact_dwell_semantics(self):
        key = ("2026-12-19","832006","benfeld","strasbourg",22740,24540)
        s = {"arrival_seconds":24540,"destination_departure_seconds":25020,
             "route":{"route_id":"FR:Line::abc:"}}
        f = {"arrival_seconds":25020,"destination_departure_seconds":25020,
             "route":{"route_id":"SNCF::abc:"}}
        self.assertEqual(reconcile(key,[s],[f])["dwell_seconds"],480)
        self.assertIsNone(reconcile(key,[s],[f,f]))
        self.assertIsNone(reconcile(key,[s],[dict(f, arrival_seconds=24960)]))
        self.assertIsNone(reconcile(key,[s],[dict(f,route={"route_id":"SNCF::different:"})]))
        self.assertIsNone(reconcile(key,[s],[dict(f,destination_departure_seconds=25080)]))
