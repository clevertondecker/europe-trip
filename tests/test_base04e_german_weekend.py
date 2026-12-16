import unittest

from tools.base04e_german_weekend import DATES, SOURCES, permitted


class GermanWeekendTest(unittest.TestCase):
    def test_explicit_weekends(self):
        self.assertEqual([d.isoformat() for d in DATES],
                         ["2027-01-09","2027-01-10","2027-01-16","2027-01-17"])
        self.assertEqual([d.weekday() for d in DATES],[5,6,5,6])
        self.assertEqual(set(SOURCES),{"sncf","fluo_integrated","germany_long","germany_regional"})

    def test_reject_unreviewed_bus_and_overnight(self):
        leg={"route_type":"3","route_short_name":"P811","departure_seconds":21600,"arrival_seconds":24000}
        self.assertTrue(permitted("fluo_integrated","chatenois","selestat",leg))
        self.assertFalse(permitted("germany_regional","chatenois","selestat",leg))
        self.assertFalse(permitted("fluo_integrated","barr","selestat",leg))
        self.assertFalse(permitted("fluo_integrated","chatenois","selestat",dict(leg,route_short_name="X")))
        self.assertTrue(permitted("germany_long","offenburg","freiburg",dict(leg,route_type="2")))
        self.assertFalse(permitted("germany_long","offenburg","freiburg",dict(leg,route_type="2",arrival_seconds=86400)))
