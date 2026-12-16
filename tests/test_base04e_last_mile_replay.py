import unittest
from tools.base04e_last_mile_replay import permitted, validate, DATES


def leg(a,b,line,mode="3"):
    return {"base_id":a,"destination_id":b,"legs":[{"route_type":mode,"route_short_name":line}]}


class LastMileReplayTest(unittest.TestCase):
    def test_reviewed_routes_only(self):
        self.assertTrue(permitted("fluo_integrated",leg("colmar","eguisheim","830")))
        self.assertTrue(permitted("fluo_integrated",leg("kaysersberg","colmar","813","204")))
        self.assertFalse(permitted("fluo_integrated",leg("colmar","eguisheim","999")))
        self.assertFalse(permitted("fluo_integrated",leg("strasbourg","eguisheim","830")))
        self.assertTrue(permitted("fluo_integrated",leg("chatenois","selestat","P811")))
        self.assertTrue(permitted("lu",leg("vianden","ettelbruck","181")))
        self.assertFalse(permitted("lu",leg("vianden","ettelbruck","999")))
        self.assertTrue(permitted("lu",leg("luxembourg","ettelbruck","RB","2")))

    def test_unreviewed_artifact_rejected(self):
        r={"feed":"lu","promotion_count":0,"valid_for_2027":False,"return_verified":False,
           "sha256":"a"*64,"days":[{"service_date":d} for d in DATES]}
        validate(r,"lu")
        for changed in (dict(r,return_verified=True),dict(r,promotion_count=1),dict(r,days=[])):
            with self.assertRaises(ValueError):
                validate(changed,"lu")
