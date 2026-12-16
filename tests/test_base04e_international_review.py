import unittest
from tools.base04e_international_review import endpoint
from tools.base04e_chatenois_feeder import STOPS


class InternationalReviewTest(unittest.TestCase):
    def test_feeder_exact_stop(self):
        sid="SNCF:OCECarTER87640441"
        name,parent,lat,lon=STOPS[sid]
        s=dict(stop_id=sid,stop_name=name,parent_station=parent,stop_lat=lat,stop_lon=lon)
        l=dict(feed="fluo_integrated",origin_id="chatenois",destination_id="selestat",
               route_type="3",route_short_name="P811")
        self.assertTrue(endpoint("fluo_integrated","chatenois",s,l,lambda *a:False,{sid:"chatenois"}))
        self.assertFalse(endpoint("fluo_integrated","chatenois",dict(s,stop_lon="0"),l,lambda *a:False,{sid:"chatenois"}))
        self.assertFalse(endpoint("fluo_integrated","chatenois",s,dict(l,route_short_name="other"),lambda *a:False,{sid:"chatenois"}))

    def test_parent_and_inventory_both_required(self):
        s={"stop_id":"platform"}
        l={"route_type":"2"}
        self.assertFalse(endpoint("swiss","thun",s,l,lambda *a:True,{"platform":"bern"}))
        self.assertFalse(endpoint("swiss","thun",s,l,lambda *a:False,{"platform":"thun"}))
        self.assertTrue(endpoint("swiss","thun",s,l,lambda *a:True,{"platform":"thun"}))
