import unittest
from tools.base04e_expanded_service_review import STATION_SET, TARGETS
from tools.base04e_week_service_review import STATIONS, station_ok

class ExpandedServiceReviewTests(unittest.TestCase):
    def test_bindings_are_explicit_and_original_unchanged(self):
        self.assertTrue(set(TARGETS)<=set(STATION_SET))
        self.assertEqual({k:STATION_SET[k] for k in STATIONS},STATIONS)
        self.assertNotIn("belfort",STATIONS)
        s={"stop_id":"SNCF:OCETrainTER87184002","parent_station":"ST:151804",
           "stop_name":"Belfort-Ville","stop_lat":"47.633278","stop_lon":"6.854053","location_type":"0"}
        self.assertTrue(station_ok("fluo_integrated","belfort",s,"87184002",stations=STATION_SET))
        self.assertFalse(station_ok("fluo_integrated","belfort",s,"87184002"))
        self.assertFalse(station_ok("fluo_integrated","belfort",dict(s,parent_station="ST:other"),"87184002",stations=STATION_SET))
