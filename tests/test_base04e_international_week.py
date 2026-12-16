import unittest
from tools.base04e_international_week import SOURCES, GERMAN, SWISS, BRIDGES, valid_url, summary
from tools.base04e_normal_week import edge_plan, DAYS

class InternationalWeekTests(unittest.TestCase):
    def test_scope_and_redirects(self):
        self.assertEqual(len(GERMAN),7)
        self.assertEqual(len(SWISS),4)
        self.assertEqual(len(DAYS),7)
        e=edge_plan(GERMAN+SWISS,BRIDGES)
        for a,b in (("strasbourg","offenburg"),("offenburg","gengenbach"),("basel","interlaken_ost"),("interlaken_ost","lauterbrunnen")):
            self.assertIn((a,b),e)
            self.assertIn((b,a),e)
        for feed,(url,_) in SOURCES.items():
            self.assertTrue(valid_url(feed,url))
            self.assertFalse(valid_url(feed,"https://example.com/latest.zip"))
            if feed!="swiss":
                self.assertFalse(valid_url(feed,url.replace("https:","http:")))

    def test_missing_calendar_is_not_no_service(self):
        data={"feed":"germany_long","sha256":"x","endpoint_inventory":[],"planned_edges":[],"mapped_edges":[],
              "days":[{"service_date":"2027-01-17","calendar":{"date_covered":False,"active_services":0},"segments":[]}]}
        self.assertEqual(summary(data)["covered_days"],[])
