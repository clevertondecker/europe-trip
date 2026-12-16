import unittest
from tools.base04e_german_replay import replay, DATES, summary, pair_record, edition_parent_check, PINS, PARENTS
from tools.base04a_corridor_compose import parent_identity

class GermanReplayTests(unittest.TestCase):
    def test_uncovered_days_are_not_no_service(self):
        def report(feed):
            return {"feed":feed,"days":[{"service_date":d,
                "calendar":{"date_covered":False,"active_services":0},"segments":[]} for d in DATES]}
        out=replay(report("sncf"),report("germany_long"),report("germany_regional"))
        self.assertEqual(len(out["rows"]),245)
        self.assertTrue(all(r["status"]=="calendar_not_covered" for r in out["rows"]))
        self.assertEqual(out["admitted_count"],0)
        self.assertIsNone(summary(out)["benfeld"]["freiburg"]["out_min"])

    def test_no_pair_without_reverse_terminal(self):
        def row(a,b,dep,arr):
            return {"service_date":DATES[0],"duration_seconds":arr-dep,
                    "legs":[{"feed":"germany_regional","origin_stop_id":a,"destination_stop_id":b,
                             "departure_seconds":dep,"arrival_seconds":arr}]}
        out=row("a","b",21600,25200)
        self.assertIsNone(pair_record([out],[row("c","a",54000,57600)],10800))
        self.assertEqual(pair_record([out],[row("b","a",54000,57600)],10800)["stay_seconds"],28800)

    def test_edition_specific_station_binding(self):
        parent,name,lat,lon=PARENTS["strasbourg"]
        p=dict(stop_id=parent,stop_name=name,stop_lat=lat,stop_lon=lon,location_type="1")
        s=dict(stop_id="5wbn",parent_station=parent,stop_lat=lat,stop_lon=lon,location_type="0")
        def report(feed):
            return {"sha256":PINS[feed][1],"days":[{"service_date":DATES[0],
                "source_rows":{"stops":[p,s]},"segments":[{"base_id":"strasbourg","destination_id":"strasbourg",
                   "legs":[{"origin_stop_id":"5wbn","destination_stop_id":"5wbn"}]}]}]}
        check=edition_parent_check({f:report(f) for f in PINS},DATES[0])
        self.assertTrue(check("germany_long","strasbourg",s))
        self.assertFalse(check("germany_long","strasbourg",dict(s,stop_id="unreviewed")))
        self.assertFalse(check("germany_long","strasbourg",dict(s,parent_station="83sy")))
        self.assertFalse(check("germany_long","basel",s))
        self.assertFalse(parent_identity("germany_long","strasbourg",s))
        self.assertTrue(parent_identity("germany_long","strasbourg",dict(s,parent_station="83sy")))

    def test_terminal_extrema_preserve_compatible_pair(self):
        from tools.base04a_corridor_compose import compose_day
        # Two outward services arrive at different platforms. The fastest
        # one cannot match the return; the other is a valid same-day sample.
        feed="sncf"
        stops=[{"stop_id":s,"parent_station":""} for s in ("a","b1","b2")]
        def seg(o,d,a,b,dep,arr,trip):
            return {"base_id":o,"destination_id":d,"legs":[{
                "origin_stop_id":a,"destination_stop_id":b,"departure_seconds":dep,
                "arrival_seconds":arr,"trip_id":trip,"route_type":"2","reviewed_hub_path":[]}]}
        day=DATES[0]
        report={"days":[{"service_date":day,"calendar":{"date_covered":True,"active_services":1},
                        "utc_offset_seconds":3600,"source_rows":{"stops":stops,"transfers":[]},
                        "segments":[seg("benfeld","gengenbach","a","b1",21600,25200,"fast"),
                                    seg("benfeld","gengenbach","a","b2",21600,27000,"compatible"),
                                    seg("gengenbach","benfeld","b2","a",57600,61200,"return")]}],
                "endpoint_inventory":[dict(s,identity="benfeld" if s["stop_id"]=="a" else "gengenbach") for s in stops]}
        scope={"base_ids":["benfeld"],"destination_ids":["gengenbach"]}
        old=compose_day({feed:report},scope,day,max_legs=1)
        new=compose_day({feed:report},scope,day,max_legs=1,pair_limits=(10800,14400))
        self.assertEqual(old["candidates"],new["candidates"])
        self.assertNotIn("paired_extremes",old)
        candidates=[x["candidate"] for x in new["paired_extremes"] if x["limit_seconds"]==10800]
        p=pair_record([c for c in candidates if c["direction"]=="outbound"],
                      [c for c in candidates if c["direction"]=="inbound"],10800)
        self.assertIsNotNone(p)
        self.assertEqual(p["outbound"]["legs"][0]["destination_stop_id"],"b2")
