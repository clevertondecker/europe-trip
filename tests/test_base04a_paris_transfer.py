import unittest

from tools.base04a_paris_transfer import reviewed_connection


class Base04AParisTransferTest(unittest.TestCase):
    def setUp(self):
        self.a="StopPoint:OCETGV INOUI-87113001"
        self.b="StopPoint:OCETGV INOUI-87391003"
        self.left={"feed":"sncf","destination_id":"paris_est","destination_stop_id":self.a,
                   "route_type":"2","arrival_seconds":36000}
        self.right={"feed":"sncf","origin_id":"paris_montparnasse","origin_stop_id":self.b,
                    "route_type":"2","departure_seconds":39600}
        self.stops={"sncf":{self.a:{"parent_station":"StopArea:OCE87113001"},
                           self.b:{"parent_station":"StopArea:OCE87391003"}}}
        self.rules={"sncf":{}}

    def test_documentary_transfer_not_same_station(self):
        c=reviewed_connection(self.left,self.right,self.stops,self.rules)
        self.assertEqual(c["status"],"documentary_interstation_transfer_estimate")
        self.assertEqual(c["minimum_seconds"],3600)
        self.assertEqual(c["nominal_urban_duration_seconds"],900)
        self.assertEqual(c["hub"],"paris_est")
        self.assertEqual(c["to_hub"],"paris_montparnasse")
        self.assertFalse(c["urban_service_date_verified"])

    def test_fail_closed_for_short_wait_wrong_parent_bus_and_prohibition(self):
        self.assertIsNone(reviewed_connection(self.left,dict(self.right,departure_seconds=39599),self.stops,self.rules))
        self.assertIsNone(reviewed_connection(self.left,dict(self.right,route_type="3"),self.stops,self.rules))
        self.assertIsNone(reviewed_connection(dict(self.left,arrival_seconds=18000),dict(self.right,departure_seconds=21600),self.stops,self.rules))
        self.rules["sncf"][self.a,self.b]=[{"transfer_type":"3"}]
        self.assertIsNone(reviewed_connection(self.left,self.right,self.stops,self.rules))
        self.rules["sncf"].clear()
        self.stops["sncf"][self.b]["parent_station"]="wrong"
        self.assertIsNone(reviewed_connection(self.left,self.right,self.stops,self.rules))

    def test_independent_reverse_published_direction(self):
        left=dict(self.left,destination_id="paris_montparnasse",destination_stop_id=self.b)
        right=dict(self.right,origin_id="paris_est",origin_stop_id=self.a)
        c=reviewed_connection(left,right,self.stops,self.rules)
        self.assertEqual(c["hub"],"paris_montparnasse")
        self.assertIn("depuis-gare-montparnasse",c["source_url"])

if __name__=="__main__":
    unittest.main()
