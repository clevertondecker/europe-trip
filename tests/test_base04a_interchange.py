import unittest
from tools.base04a_interchange_scan import directed_links


class Base04AInterchangeTest(unittest.TestCase):
    def setUp(self):
        self.bus = "SNCF:OCECarTER87214056"
        self.rail = "SNCF:OCETrainTER87214056"
        self.stops = {s: {"stop_id": s, "stop_name": "Sélestat",
                          "location_type": "0", "parent_station": "ST:8637"}
                      for s in (self.bus, self.rail)}

    def rule(self, kind="0", **kw):
        return {"from_stop_id": self.bus, "to_stop_id": self.rail,
                "transfer_type": kind, "min_transfer_time": "", **kw}

    def test_only_published_direction(self):
        links, _ = directed_links("fluo_integrated", self.stops, [self.rule()])
        self.assertEqual(links, {(self.bus,self.rail): 1200})
        self.assertNotIn((self.rail,self.bus), links)

    def test_conflict_and_specific_rule_rejected(self):
        for rows in ([self.rule(), self.rule("3")],
                     [self.rule(from_trip_id="specific")],
                     [self.rule("2")]):
            self.assertEqual(directed_links("fluo_integrated", self.stops, rows)[0], {})

    def test_distinct_parents_rejected(self):
        self.stops[self.rail]["parent_station"] = "other"
        self.assertEqual(directed_links("fluo_integrated", self.stops, [self.rule()])[0], {})


if __name__ == "__main__":
    unittest.main()
