import unittest
from tools.base04a_corridor_compose import connection, effective_rail, extend_hub_path, rule_floor


class Base04ACompositionTest(unittest.TestCase):
    def setUp(self):
        self.left={"destination_id":"basel","feed":"sncf","destination_stop_id":"a",
                   "arrival_seconds":36000,"route_type":"2"}
        self.right={"origin_id":"basel","feed":"swiss","origin_stop_id":"b",
                    "departure_seconds":37800,"route_type":"2"}
        self.stops={"sncf":{"a":{"stop_id":"a","parent_station":"StopArea:OCE85000109"}},
                    "swiss":{"b":{"stop_id":"b","parent_station":"Parentch:1:sloid:10"}}}
        self.rules={"sncf":{},"swiss":{}}

    def test_cross_feed_requires_explicit_station_identity(self):
        c=connection(self.left,self.right,self.stops,self.rules)
        self.assertEqual(c["status"],"cross_feed_rail_station_hypothesis")
        self.assertEqual(c["minimum_seconds"],1800)
        self.stops["swiss"]["b"]["parent_station"]="ParentBaselBad"
        self.assertIsNone(connection(self.left,self.right,self.stops,self.rules))

    def test_cross_feed_bus_not_allowed(self):
        self.left["route_type"]="3"
        self.assertIsNone(connection(self.left,self.right,self.stops,self.rules))

    def test_rail_coded_coach_cannot_join_as_rail(self):
        self.assertFalse(effective_rail({"route_type":"2","origin_stop_id":"SNCF:OCECarTER87212027"}))
        self.assertFalse(effective_rail({"route_type":"2","trip_id":"OCESN1:CTE:FR"}))
        self.left["origin_stop_id"]="SNCF:OCECarTER87212027"
        self.assertIsNone(connection(self.left,self.right,self.stops,self.rules))

    def test_published_rules_are_directional(self):
        self.right["feed"]="sncf"
        self.stops["sncf"]["b"]={"stop_id":"b","parent_station":"StopArea:OCE85000109"}
        self.left["route_type"]="3"
        self.rules["sncf"][("b","a")]=[{"transfer_type":"0"}]
        self.assertIsNone(connection(self.left,self.right,self.stops,self.rules))
        self.rules["sncf"][("a","b")]=[{"transfer_type":"0"}]
        self.assertEqual(connection(self.left,self.right,self.stops,self.rules)["status"],
                         "published_directed_transfer_hypothesis")
        self.rules["sncf"][("a","b")].append({"transfer_type":"3"})
        self.assertIsNone(connection(self.left,self.right,self.stops,self.rules))

    def test_interior_hub_revisit_rejected(self):
        left={"origin_id":"rouffach","destination_id":"strasbourg",
              "reviewed_hub_path":["rouffach","colmar","selestat","strasbourg"]}
        right={"origin_id":"strasbourg","destination_id":"basel",
               "reviewed_hub_path":["strasbourg","selestat","colmar","basel"]}
        path=extend_hub_path((),left)
        self.assertIsNone(extend_hub_path(path,right))
        valid={"origin_id":"strasbourg","destination_id":"offenburg",
               "reviewed_hub_path":["strasbourg","kehl","offenburg"]}
        self.assertEqual(extend_hub_path(path,valid),
                         ("rouffach","colmar","selestat","strasbourg","kehl","offenburg"))

    def test_minimum_and_prohibition(self):
        self.assertEqual(rule_floor([{"transfer_type":"2","min_transfer_time":"2400"}],1200),2400)
        self.assertIsNone(rule_floor([{"transfer_type":"3"}],1200))
        self.assertIsNone(rule_floor([{"transfer_type":"0","from_trip_id":"specific"}],1200))


if __name__=="__main__":
    unittest.main()
