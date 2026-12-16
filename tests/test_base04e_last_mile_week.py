import unittest

from tools.base04e_last_mile_week import scope, allowed
from tools.base04a_last_mile_scan import STOPS


class LastMileWeekTest(unittest.TestCase):
    def test_exact_village_stop_identity(self):
        sid = "CG68:166"
        ident, name, parent, lat, lon = STOPS[sid]
        row = {"stop_id":sid,"stop_name":name,"parent_station":parent,
               "location_type":"0","stop_lat":str(lat),"stop_lon":str(lon)}
        mapping, edges = scope("fluo_integrated", {sid:row})
        self.assertEqual(mapping[sid], ident)
        self.assertIn(("colmar","eguisheim"), edges)
        self.assertIn(("eguisheim","colmar"), edges)
        self.assertNotIn(sid, scope("fluo_integrated",{sid:dict(row,stop_lat="0")})[0])

    def test_luxembourg_modes_and_time(self):
        leg = {"route_type":"3","route_short_name":"181","departure_seconds":21600,
               "arrival_seconds":24000}
        self.assertTrue(allowed("lu","ettelbruck","vianden",leg))
        self.assertTrue(allowed("lu","vianden","ettelbruck",leg))
        self.assertFalse(allowed("lu","luxembourg","ettelbruck",leg))
        self.assertFalse(allowed("lu","ettelbruck","vianden",dict(leg,route_short_name="999")))
        self.assertFalse(allowed("lu","ettelbruck","vianden",dict(leg,arrival_seconds=86400)))
        self.assertTrue(allowed("lu","luxembourg","ettelbruck",dict(leg,route_type="2")))
