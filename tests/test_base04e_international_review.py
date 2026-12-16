import unittest
from tools.base04e_international_review import endpoint, regular_stop_time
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
        self.assertTrue(endpoint("swiss","bern",s,l,lambda *a:True,{"platform":"bern"}))

    def test_gtfs_regular_defaults_and_restrictions(self):
        for field in ("pickup_type","drop_off_type"):
            for row in ({},{field:""},{field:"0"}):
                self.assertTrue(regular_stop_time(row,field))
            for value in ("1","2","3","unknown",None):
                self.assertFalse(regular_stop_time({field:value},field))
            self.assertFalse(regular_stop_time({field:"", "start_pickup_drop_off_window":"08:00:00"},field))
            self.assertFalse(regular_stop_time({field:"0", "end_pickup_drop_off_window":"09:00:00"},field))

    def test_reviewed_ice_platform_not_generic_ice(self):
        sid="SNCF:OCEICE87212027"
        s=dict(stop_id=sid,parent_station="ST:144528",stop_name="Strasbourg",location_type="0",
               stop_lat="48.58511",stop_lon="7.733882")
        l={"route_type":"2"}
        self.assertTrue(endpoint("fluo_integrated","strasbourg",s,l,lambda *a:False,{sid:"strasbourg"}))
        self.assertFalse(endpoint("fluo_integrated","strasbourg",dict(s,parent_station="wrong"),l,lambda *a:True,{sid:"strasbourg"}))

    def test_swiss_terminal_exact_platform(self):
        sid="ch:1:sloid:7100:2:2"
        s=dict(stop_id=sid,parent_station="Parentch:1:sloid:7100",didok="8507100",stop_name="Thun",
               location_type="",stop_lat="46.75419299",stop_lon="7.63022714",platform_code="2")
        l={"route_type":"2"}
        self.assertTrue(endpoint("swiss","thun",s,l,lambda *a:False,{sid:"thun"}))
        self.assertFalse(endpoint("swiss","thun",dict(s,platform_code="4"),l,lambda *a:True,{sid:"thun"}))
        self.assertFalse(endpoint("swiss","interlaken",s,l,lambda *a:True,{sid:"interlaken"}))
