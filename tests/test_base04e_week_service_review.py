import unittest
from tools.base04e_week_service_review import clock_match, station_ok, normalized_line

class WeeklyServiceReviewTests(unittest.TestCase):
    def test_clock_is_not_fuzzy(self):
        self.assertEqual(clock_match(600,660,600,660),"exact_arrival")
        self.assertEqual(clock_match(600,660,660,660),"destination_dwell_clock")
        self.assertIsNone(clock_match(600,660,650,650))
        self.assertIsNone(clock_match(600,1200,1200,1200))
        self.assertIsNone(clock_match(600,660,660,720))
        self.assertIsNone(clock_match(600,590,600,600))

    def test_station_binding(self):
        s={"stop_id":"SNCF:OCETrainTER87214122","parent_station":"ST:142050",
           "stop_name":"Benfeld","stop_lat":"48.374069","stop_lon":"7.583866","location_type":"0"}
        self.assertTrue(station_ok("fluo_integrated","benfeld",s,"87214122"))
        self.assertFalse(station_ok("fluo_integrated","benfeld",dict(s,parent_station="ST:other"),"87214122"))
        self.assertFalse(station_ok("fluo_integrated","benfeld",dict(s,stop_id="SNCF:OCECarTER87214122"),"87214122"))
        self.assertFalse(station_ok("fluo_integrated","benfeld",dict(s,stop_lat="48.37"),"87214122"))

    def test_line(self):
        self.assertEqual(normalized_line("FR:Line::ABC:","sncf"),normalized_line("SNCF::abc:","fluo_integrated"))
        self.assertIsNone(normalized_line("ABC","sncf"))
