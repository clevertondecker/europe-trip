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

    def test_selestat_physical_interchange_is_not_reverse_gtfs_rule(self):
        a="SNCF:OCETrainTER87214056"
        b="SNCF:OCECarTER87214056"
        feed="fluo_integrated"
        left={"feed":feed,"destination_id":"selestat","destination_stop_id":a,
              "arrival_seconds":36000,"route_type":"2"}
        right={"feed":feed,"origin_id":"selestat","origin_stop_id":b,
               "destination_id":"chatenois","destination_stop_id":"SNCF:OCECarTER87640441",
               "route_type":"3","route_short_name":"P811","departure_seconds":37800}
        common={"parent_station":"ST:8637","stop_lat":"48.259824","stop_lon":"7.443157"}
        stops={feed:{a:dict(common,stop_id=a),b:dict(common,stop_id=b,stop_code="4700253")}}
        rules={feed:{}}
        self.assertEqual(connection(left,right,stops,rules)["status"],
                         "documented_physical_interchange_hypothesis")
        right["departure_seconds"]=37799
        self.assertIsNone(connection(left,right,stops,rules))
        right["departure_seconds"]=37800
        rules[feed][(a,b)]=[{"transfer_type":"3"}]
        self.assertIsNone(connection(left,right,stops,rules))
        rules[feed].clear()
        right["route_short_name"]="OTHER"
        self.assertIsNone(connection(left,right,stops,rules))

    def test_colmar_813_exact_platform_both_directions(self):
        f="fluo_integrated"
        a="SNCF:OCETrainTER87182014"
        b="CG68:8036"
        rail={"feed":f,"destination_id":"colmar","destination_stop_id":a,
              "arrival_seconds":36000,"route_type":"2"}
        bus={"feed":f,"origin_id":"colmar","origin_stop_id":b,
              "destination_id":"kaysersberg","route_type":"204",
              "route_short_name":"813","departure_seconds":37800}
        stops={f:{a:{"stop_id":a,"parent_station":"ST:139982"},
                  b:{"stop_id":b,"parent_station":"ST:139982","stop_code":"4792300"}}}
        rules={f:{}}
        self.assertEqual(connection(rail,bus,stops,rules)["status"],
                         "documented_physical_interchange_hypothesis")
        left=dict(bus,origin_id="kaysersberg",destination_id="colmar",destination_stop_id=b,
                  arrival_seconds=36000)
        right=dict(rail,origin_id="colmar",origin_stop_id=a,departure_seconds=37800)
        self.assertEqual(connection(left,right,stops,rules)["status"],
                         "documented_physical_interchange_hypothesis")
        rules[f][(b,a)]=[{"transfer_type":"3"}]
        self.assertIsNone(connection(left,right,stops,rules))
        self.assertIsNotNone(connection(rail,bus,stops,rules))
        bus["route_short_name"]="830"
        self.assertIsNone(connection(rail,bus,stops,rules))

    def test_ettelbruck_rail_bus_180_181_narrow_hypothesis(self):
        f="lu"; a="000140701022"; b="000140701053"
        rail={"feed":f,"destination_id":"ettelbruck","destination_stop_id":a,
              "arrival_seconds":36000,"route_type":"2"}
        bus={"feed":f,"origin_id":"ettelbruck","origin_stop_id":b,
              "destination_id":"vianden","route_type":"3","route_short_name":"181",
              "departure_seconds":37800}
        stops={f:{a:{"stop_id":a,"stop_name":"Ettelbruck, Gare","stop_lat":"49.847968","stop_lon":"6.107725"},
                  b:{"stop_id":b,"stop_name":"Ettelbruck, Gare routière","stop_lat":"49.847235","stop_lon":"6.106127"}}}
        rules={f:{}}
        self.assertEqual(connection(rail,bus,stops,rules)["status"],
                         "documented_physical_interchange_hypothesis")
        self.assertIsNone(connection(rail,dict(bus,departure_seconds=37799),stops,rules))
        rules[f][(a,b)]=[{"transfer_type":"3"}]
        self.assertIsNone(connection(rail,bus,stops,rules))
        left=dict(bus,origin_id="vianden",destination_id="ettelbruck",
                  destination_stop_id=b,arrival_seconds=36000)
        right=dict(rail,origin_id="ettelbruck",origin_stop_id=a,departure_seconds=37800)
        self.assertIsNotNone(connection(left,right,stops,rules))
        self.assertIsNone(connection(dict(left,route_short_name="950"),right,stops,rules))

    def test_dutch_gateway_requires_exact_parent_and_rail(self):
        a="8742"; b="2993267"
        left={"feed":"germany_long","destination_id":"cologne","destination_stop_id":a,
              "arrival_seconds":36000,"route_type":"2"}
        right={"feed":"ovapi_nl","origin_id":"cologne","origin_stop_id":b,
               "departure_seconds":37800,"route_type":"2"}
        stops={"germany_long":{a:{"stop_id":a,"parent_station":"bw2x"}},
               "ovapi_nl":{b:{"stop_id":b,"parent_station":"stoparea:489912"}}}
        rules={"germany_long":{},"ovapi_nl":{}}
        self.assertEqual(connection(left,right,stops,rules)["status"],
                         "cross_feed_rail_station_hypothesis")
        stops["ovapi_nl"][b]["parent_station"]="different"
        self.assertIsNone(connection(left,right,stops,rules))
        stops["ovapi_nl"][b]["parent_station"]="stoparea:489912"
        self.assertIsNone(connection(left,dict(right,route_type="3"),stops,rules))

    def test_colmar_830_and_816_require_reviewed_bus_platform(self):
        f="fluo_integrated"
        a="SNCF:OCETrainTER87182014"; b="CG68:130"
        left={"feed":f,"destination_id":"colmar","destination_stop_id":a,
              "arrival_seconds":36000,"route_type":"2"}
        right={"feed":f,"origin_id":"colmar","origin_stop_id":b,
               "destination_id":"eguisheim","route_short_name":"830",
               "route_type":"204","departure_seconds":37800}
        stops={f:{a:{"stop_id":a,"parent_station":"ST:139982"},
                  b:{"stop_id":b,"parent_station":"ST:139982","stop_code":"4791377"}}}
        self.assertEqual(connection(left,right,stops,{f:{}})["status"],
                         "documented_physical_interchange_hypothesis")
        self.assertIsNotNone(connection(left,dict(right,destination_id="riquewihr",
                         route_short_name="816"),stops,{f:{}}))
        self.assertIsNone(connection(left,dict(right,route_short_name="816"),stops,{f:{}}))
        self.assertIsNone(connection(left,right,stops,{f:{(a,b):[{"transfer_type":"3"}]}}))
        stops[f][b]["stop_code"]="4792300"
        self.assertIsNone(connection(left,right,stops,{f:{}}))

    def test_minimum_and_prohibition(self):
        self.assertEqual(rule_floor([{"transfer_type":"2","min_transfer_time":"2400"}],1200),2400)
        self.assertIsNone(rule_floor([{"transfer_type":"3"}],1200))
        self.assertIsNone(rule_floor([{"transfer_type":"0","from_trip_id":"specific"}],1200))


if __name__=="__main__":
    unittest.main()
