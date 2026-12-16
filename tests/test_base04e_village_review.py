import unittest
from tools.base04e_village_review import endpoint_ok, segment_key
from tools.base04a_last_mile_scan import STOPS


class VillageReviewTest(unittest.TestCase):
    def test_exact_village_identity(self):
        sid="CG68:166"
        ident,name,parent,lat,lon=STOPS[sid]
        stop={"stop_id":sid,"stop_name":name,"parent_station":parent,"location_type":"0",
              "stop_lat":str(lat),"stop_lon":str(lon)}
        leg={"route_type":"3","route_short_name":"830"}
        self.assertTrue(endpoint_ok(ident,stop,leg))
        self.assertFalse(endpoint_ok("kaysersberg",stop,leg))
        self.assertFalse(endpoint_ok(ident,dict(stop,parent_station="wrong"),leg))

    def test_colmar_bus_not_any_nearby_stop(self):
        stop={"stop_id":"CG68:130","parent_station":"ST:139982","stop_code":"4791377",
              "stop_lat":"48.073527","stop_lon":"7.347756"}
        leg={"route_type":"3","route_short_name":"830"}
        self.assertTrue(endpoint_ok("colmar",stop,leg))
        self.assertFalse(endpoint_ok("colmar",dict(stop,stop_id="CG68:999"),leg))
        self.assertFalse(endpoint_ok("colmar",dict(stop,stop_code="wrong"),leg))

    def test_segment_identity_includes_both_sequences(self):
        leg=dict(trip_id="x",origin_stop_id="a",destination_stop_id="b",origin_stop_sequence=1,destination_stop_sequence=2)
        self.assertNotEqual(segment_key(leg),segment_key(dict(leg,destination_stop_sequence=3)))
