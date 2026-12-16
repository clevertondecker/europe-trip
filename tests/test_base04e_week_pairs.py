import unittest
from tools.base04e_week_pairs import keep_extreme
from tools.base04e_normal_week import pair_samples

def route(role,dep,arr):
    o,d=("B","P") if role=="outbound" else ("P","B")
    return {"base_id":"benfeld","destination_id":"paris","direction":role,
            "service_date":"2027-01-11","rail_only":True,"duration_seconds":arr-dep,
            "legs":[{"feed":"sncf","origin_stop_id":o,"destination_stop_id":d,
                     "departure_seconds":dep,"arrival_seconds":arr}]}

class WeekPairsTests(unittest.TestCase):
    def test_extrema_preserve_longer_stay_not_fastest_route(self):
        pool={}
        for row in (route("outbound",6*3600,9*3600),
                    route("outbound",10*3600,12*3600),
                    route("inbound",15*3600,17*3600),
                    route("inbound",20*3600,23*3600)):
            keep_extreme(pool,row)
        a=[r for _,r in pool.values() if r["direction"]=="outbound"]
        b=[r for _,r in pool.values() if r["direction"]=="inbound"]
        self.assertEqual(pair_samples(a,b,180*60)[0],11*3600)

    def test_distinct_endpoints_not_overwritten(self):
        pool={}
        a=route("outbound",6*3600,8*3600)
        b=route("outbound",7*3600,9*3600)
        b["legs"][0]["destination_stop_id"]="OTHER"
        keep_extreme(pool,a)
        keep_extreme(pool,b)
        self.assertEqual(len(pool),2)
