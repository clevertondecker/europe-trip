import datetime as dt
import io
import unittest
import zipfile
from tools.data37_gtfs_candidates import collect

def feed(calendar_dates="service_id,date,exception_type\n"):
    files={
        "calendar.txt":"service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday,start_date,end_date\ns,0,0,0,0,0,1,0,20261201,20261231\n",
        "calendar_dates.txt":calendar_dates,
        "stops.txt":"stop_id,stop_name\na,Annecy\nx,Transfer\nb,Colmar\nc,Belfort-Montbéliard TGV\nd,Belfort-Ville\n",
        "routes.txt":"route_id,route_type\nr,2\n",
        "trips.txt":"route_id,service_id,trip_id\nr,s,t1\nr,s,t2\nr,s,t3\n",
        "stop_times.txt":"trip_id,arrival_time,departure_time,stop_id,stop_sequence,pickup_type,drop_off_type\nt1,08:00:00,08:00:00,a,1,0,0\nt1,09:00:00,09:00:00,x,2,0,0\nt2,09:25:00,09:25:00,x,1,0,0\nt2,10:00:00,10:00:00,b,2,0,0\nt3,08:00:00,08:00:00,a,1,0,0\nt3,08:30:00,08:30:00,c,2,0,0\n",
    }
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,"w") as z:
        for k,v in files.items(): z.writestr(k,v)
    return zipfile.ZipFile(buf)

class Data37Test(unittest.TestCase):
    def test_connection_includes_wait_and_rejects_peripheral_station(self):
        rows,stats=collect(feed(),dt.date(2026,12,5),{("annecy","colmar"),("annecy","belfort")})
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["duration_seconds"],7200)
        self.assertEqual(rows[0]["transfers"],1)
        self.assertEqual(rows[0]["status"],"candidate_only")
        self.assertFalse(rows[0]["valid_for_2027"])
    def test_removed_service_not_used(self):
        rows,_=collect(feed("service_id,date,exception_type\ns,20261205,2\n"),dt.date(2026,12,5),{("annecy","colmar")})
        self.assertEqual(rows,[])

    def test_two_transfers_and_explicit_forbidden_connection(self):
        original=feed()
        data={name:original.read(name).decode() for name in original.namelist()}
        original.close()
        data["stops.txt"]+="y,Second Transfer\n"
        data["trips.txt"]+="r,s,t4\n"
        data["stop_times.txt"]=data["stop_times.txt"].replace(
            "t2,10:00:00,10:00:00,b,2,0,0","t2,10:00:00,10:00:00,y,2,0,0")
        data["stop_times.txt"]+="t4,10:25:00,10:25:00,y,1,0,0\nt4,11:00:00,11:00:00,b,2,0,0\n"
        def make():
            buf=io.BytesIO()
            with zipfile.ZipFile(buf,"w") as z:
                for k,v in data.items():
                    z.writestr(k,v)
            return zipfile.ZipFile(buf)
        scope={("annecy","colmar")}
        with make() as z:
            rows,_=collect(z,dt.date(2026,12,5),scope,max_transfers=1)
        self.assertEqual(rows,[])
        with make() as z:
            rows,_=collect(z,dt.date(2026,12,5),scope,max_transfers=2)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["duration_seconds"],10800)
        self.assertEqual(rows[0]["transfers"],2)
        data["transfers.txt"]="from_stop_id,to_stop_id,transfer_type,min_transfer_time\ny,y,3,\n"
        with make() as z:
            rows,_=collect(z,dt.date(2026,12,5),scope,max_transfers=2)
        self.assertEqual(rows,[])
        data["transfers.txt"]="from_stop_id,to_stop_id,transfer_type,min_transfer_time\ny,y,2,1800\n"
        with make() as z:
            rows,_=collect(z,dt.date(2026,12,5),scope,max_transfers=2)
        self.assertEqual(rows,[])

    def test_rail_only_excludes_bus_routes(self):
        original=feed()
        data={name:original.read(name).decode() for name in original.namelist()}
        original.close()
        data["routes.txt"]="route_id,route_type\nr,3\n"
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,"w") as z:
            for k,v in data.items():
                z.writestr(k,v)
        with zipfile.ZipFile(buf) as z:
            rows,_=collect(z,dt.date(2026,12,5),{("annecy","colmar")},rail_only=True)
        self.assertEqual(rows,[])


    def test_research_batch_scope_and_endpoint_safety(self):
        from tools.data37_gtfs_candidates import batch_scope, batch_plan, batch_aliases, public_route_type
        from pathlib import Path
        import json
        root=Path(__file__).resolve().parents[1]
        audit=root/"docs/audits"
        pending=batch_scope(json.loads((audit/"data37_batch_research_2026_11.json").read_text()),
                            json.loads((audit/"data39a_documentary_recovery_2026_11.json").read_text()))
        self.assertEqual(len(pending),136)
        self.assertNotIn(("kehl","belfort"),pending)
        self.assertNotIn(("luxembourg_city","freiburg"),pending)
        fr, controls=batch_plan("fluo_integrated",pending)
        lu, lu_controls=batch_plan("luxembourg",pending)
        de, de_controls=batch_plan("germany_long",pending)
        self.assertEqual((len(fr),len(lu),len(de)),(39,21,76))
        self.assertEqual(fr|lu|de,pending)
        self.assertFalse(fr&lu or fr&de or lu&de)
        self.assertFalse(controls&pending or lu_controls&pending)
        self.assertFalse(de_controls)
        aliases=batch_aliases()
        self.assertNotIn("Riquewihr",aliases["riquewihr"])
        self.assertNotIn("Sélestat",aliases["haut_koenigsbourg"])
        self.assertNotIn("Ettelbruck",aliases["vianden"])
        for route in ("3","2","700","100","900"):
            self.assertTrue(public_route_type(route))
        for route in ("1500","715","1501","invalid"):
            self.assertFalse(public_route_type(route))

    def test_metadata_opt_in_preserves_legacy_candidate(self):
        scope={("annecy","colmar")}
        day=dt.date(2026,12,5)
        with feed() as z:
            old,_=collect(z,day,scope)
            new,_=collect(z,day,scope,include_metadata=True,public_only=True)
        self.assertEqual(old[0]["duration_seconds"],new[0]["duration_seconds"])
        self.assertEqual(old[0]["transfers"],new[0]["transfers"])
        self.assertNotIn("service_id",old[0]["legs"][0])
        self.assertEqual(new[0]["legs"][0]["service_id"],"s")
        self.assertEqual(new[0]["legs"][0]["origin_stop_sequence"],1)
        self.assertFalse(new[0]["valid_for_2027"])
        self.assertFalse(new[0]["return_verified"])

    def test_exact_endpoint_alias_override_rejects_nearest_station(self):
        from tools.data37_gtfs_candidates import batch_aliases
        with feed() as z:
            candidates,_=collect(z,dt.date(2026,12,5),{("annecy","haut_koenigsbourg")},
                                 endpoint_aliases=batch_aliases(),public_only=True)
        self.assertEqual(candidates,[])


    def test_batch_kehl_homonym_is_not_eligible(self):
        from tools.data37_gtfs_candidates import batch_endpoint_allowed, batch_aliases
        wrong={"stop_name":"Kehl","stop_lat":"49.030346","stop_lon":"11.013601"}
        correct={"stop_name":"Kehl","stop_lat":"48.576656","stop_lon":"7.806556"}
        self.assertFalse(batch_endpoint_allowed("kehl",wrong))
        self.assertTrue(batch_endpoint_allowed("kehl",correct))
        self.assertFalse(batch_endpoint_allowed("kehl",{"stop_name":"Kehl"}))
        self.assertIn("Château Haut-Koenigsbourg",batch_aliases()["haut_koenigsbourg"])
        self.assertNotIn("Gare",batch_aliases()["selestat"])
        self.assertNotIn("Freiburg Klinikum",batch_aliases()["freiburg"])
        original=feed()
        data={name:original.read(name).decode() for name in original.namelist()}
        original.close()
        data["stops.txt"]="stop_id,stop_name,stop_lat,stop_lon\na,Kehl,49.030346,11.013601\nx,Transfer,48.5,7.8\nb,Colmar,48.0,7.3\nc,Belfort-Montbéliard TGV,47.5,6.8\nd,Belfort-Ville,47.6,6.8\n"
        def scan():
            buf=io.BytesIO()
            with zipfile.ZipFile(buf,"w") as z:
                for k,v in data.items(): z.writestr(k,v)
            with zipfile.ZipFile(buf) as z:
                return collect(z,dt.date(2026,12,5),{("kehl","colmar")},
                               endpoint_aliases=batch_aliases(),endpoint_filter=batch_endpoint_allowed)[0]
        self.assertEqual(scan(),[])
        data["stops.txt"]=data["stops.txt"].replace("49.030346,11.013601","48.576656,7.806556")
        self.assertEqual(len(scan()),1)


    def test_data39b_initial_artifact_inventory(self):
        from pathlib import Path
        import json
        a=json.loads((Path(__file__).resolve().parents[1]/"docs/audits/data39b_initial_scan_2026_11.json").read_text())
        rows=[dict(zip(a["feed_columns"],r)) for r in a["feeds"]]
        self.assertEqual(len({(r["feed"],r["service_date"]) for r in rows}),12)
        self.assertEqual(len({r["artifact_id"] for r in rows}),12)
        self.assertEqual(sum(r["research_count"] for r in rows),len(a["candidates"]))
        self.assertEqual(sum(r["control_count"] for r in rows),len(a["control"]["artifact_ids"]))
        self.assertEqual(len({(c["base_id"],c["destination_id"]) for c in a["candidates"]}),3)
        self.assertEqual(a["promotion_count"],0)
        for c in a["candidates"]:
            legs=c["legs"]
            self.assertFalse(c["promoted"] or c["return_verified"] or c["valid_for_2027"])
            self.assertEqual(c["duration_min"]*60,legs[-1]["arrival_seconds"]-legs[0]["departure_seconds"])
            for left,right in zip(legs,legs[1:]):
                self.assertEqual(left["destination_stop_id"],right["origin_stop_id"])
                self.assertGreaterEqual(right["departure_seconds"]-left["arrival_seconds"],1200)
