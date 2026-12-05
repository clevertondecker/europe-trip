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
        self.assertEqual((len(fr),len(lu),len(de)),(115,21,76))
        self.assertEqual(fr|lu|de,pending)
        self.assertEqual(fr&de,de)
        self.assertFalse(fr&lu or lu&de)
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


    def test_data39b_reviewed_ids_are_not_generic_aliases(self):
        from tools.data37_gtfs_candidates import reviewed_endpoint_matches, batch_endpoint_allowed
        stops={"CG67:2089A":{"stop_id":"CG67:2089A","stop_name":"Gare","parent_station":"ST:8637",
                             "stop_lat":"48.260119","stop_lon":"7.44352","location_type":"0"},
               "unrelated":{"stop_id":"unrelated","stop_name":"Gare","parent_station":"ST:8637",
                            "stop_lat":"48.260119","stop_lon":"7.44352"}}
        self.assertEqual(reviewed_endpoint_matches("fluo_integrated",stops),{"CG67:2089A":"selestat"})
        self.assertEqual(reviewed_endpoint_matches("fluo_67",stops),{})
        stops["CG67:2089A"]["parent_station"]="other"
        self.assertEqual(reviewed_endpoint_matches("fluo_integrated",stops),{})
        fr={"stop_name":"Freiburg, Hauptbahnhof","parent_station":"6vyg",
            "stop_lat":"47.996544","stop_lon":"7.840532"}
        self.assertEqual(reviewed_endpoint_matches("germany_long",{"7knu":fr}),{"7knu":"freiburg"})
        self.assertFalse(batch_endpoint_allowed("luxembourg_city",{"stop_lat":"48.078626","stop_lon":"7.332197"}))
        self.assertTrue(batch_endpoint_allowed("luxembourg_city",{"stop_lat":"49.599969","stop_lon":"6.134240"}))

    def test_data39b_calendar_and_last_mile_control(self):
        from tools.data37_gtfs_candidates import batch_result, validate_batch_source
        original=feed()
        data={name:original.read(name).decode() for name in original.namelist()}
        original.close()
        data["agency.txt"]="agency_id,agency_name,agency_url,agency_timezone\na,Fluo,https://example.com,Europe/Paris\n"
        data["stops.txt"]="stop_id,stop_name,parent_station,stop_lat,stop_lon,location_type\n2089A,Gare,8637,48.260119,7.44352,0\n2187A,Château Haut-Koenigsbourg,198937,48.24972,7.346219,0\n"
        data["routes.txt"]="route_id,route_type,route_short_name\n500,3,500\n"
        data["trips.txt"]="route_id,service_id,trip_id\n500,s,t1\n"
        data["stop_times.txt"]="trip_id,arrival_time,departure_time,stop_id,stop_sequence,pickup_type,drop_off_type\nt1,09:25:00,09:25:00,2089A,1,0,0\nt1,09:55:00,09:55:00,2187A,2,0,0\n"
        def make():
            buf=io.BytesIO()
            with zipfile.ZipFile(buf,"w") as z:
                for k,v in data.items(): z.writestr(k,v)
            return zipfile.ZipFile(buf)
        with make() as z:
            self.assertEqual(validate_batch_source("fluo_67","https://api.grandest2.cityway.fr/exs/GTFS?token=x",z),
                             "https://api.grandest2.cityway.fr/exs/GTFS")
            with self.assertRaises(ValueError):
                validate_batch_source("fluo_68","https://api.grandest2.cityway.fr/exs/GTFS",z)
            with self.assertRaises(ValueError):
                validate_batch_source("fluo_67","https://example.com/GTFS",z)
            sat=batch_result(z,"fluo_67",dt.date(2026,12,5),{("annecy","haut_koenigsbourg")})
        self.assertEqual(sat["collection_status"],"control_only_sample_read")
        self.assertEqual(sat["control_candidates"][0]["duration_seconds"],1800)
        self.assertEqual(sat["last_mile_line_diagnostics"][0]["active_trip_count"],1)
        self.assertEqual(sat["research_pair_diagnostics"][0]["status"],"origin_unmapped")
        with make() as z:
            tue=batch_result(z,"fluo_67",dt.date(2026,12,8),set())
        self.assertEqual(tue["control_candidates"],[])
        data["feed_info.txt"]="feed_start_date,feed_end_date\n20261206,20261231\n"
        with make() as z:
            bad=batch_result(z,"fluo_67",dt.date(2026,12,5),{("annecy","haut_koenigsbourg")})
        self.assertEqual(bad["collection_status"],"inconclusive_calendar")
        self.assertGreater(bad["calendar"]["active_services"],0)
        self.assertEqual(bad["control_candidates"],[])
        self.assertEqual(bad["research_candidates"],[])
        self.assertEqual(bad["research_pair_diagnostics"][0]["status"],"calendar_inconclusive")

    def test_data39b_probe_selection_preserves_legacy(self):
        from tools.data37_gtfs_candidates import probe_selection, FEEDS
        self.assertEqual(set(probe_selection("legacy","","")["feeds"]),set(FEEDS))
        self.assertEqual(probe_selection("data39b","2028-01-01","luxembourg")["days"],["2028-01-01"])
        with self.assertRaises(ValueError):
            probe_selection("legacy","2028-01-01","swiss")
        with self.assertRaises(ValueError):
            probe_selection("data39b","2026-12-05","swiss")


    def test_data39b_homonyms_and_directed_transfer(self):
        from tools.data37_gtfs_candidates import batch_endpoint_allowed, reviewed_transfer_links, batch_aliases
        self.assertFalse(batch_endpoint_allowed("rennes",{"stop_lat":"47.797794","stop_lon":"7.336144"}))
        self.assertTrue(batch_endpoint_allowed("rennes",{"stop_lat":"48.103517","stop_lon":"-1.672744"}))
        self.assertFalse(batch_endpoint_allowed("belfort",{"stop_lat":"47.737804","stop_lon":"7.29626"}))
        a,b="SNCF:OCETrainTER87214056","CG67:2089A"
        original=feed()
        data={name:original.read(name).decode() for name in original.namelist()}
        original.close()
        data["stops.txt"]="stop_id,stop_name,parent_station,location_type\na,Annecy,,0\n"+a+",Sélestat,ST:8637,0\n"+b+",Gare,ST:8637,0\nc,Château Haut-Koenigsbourg,,0\n"
        data["routes.txt"]="route_id,route_type\nr,2\nbus,3\n"
        data["trips.txt"]="route_id,service_id,trip_id\nr,s,t1\nbus,s,t2\n"
        data["stop_times.txt"]="trip_id,arrival_time,departure_time,stop_id,stop_sequence,pickup_type,drop_off_type\nt1,08:00:00,08:00:00,a,1,0,0\nt1,09:00:00,09:00:00,"+a+",2,0,0\nt2,09:25:00,09:25:00,"+b+",1,0,0\nt2,09:55:00,09:55:00,c,2,0,0\n"
        def scan(rule):
            from tools.data37_gtfs_candidates import rows
            data["transfers.txt"]="from_stop_id,to_stop_id,transfer_type,min_transfer_time\n"+rule
            buf=io.BytesIO()
            with zipfile.ZipFile(buf,"w") as z:
                for k,v in data.items(): z.writestr(k,v)
            with zipfile.ZipFile(buf) as z:
                stops={r["stop_id"]:r for r in rows(z,"stops.txt")}
                links=reviewed_transfer_links(z,"fluo_integrated",stops)
                return collect(z,dt.date(2026,12,5),{("annecy","haut_koenigsbourg")},
                    endpoint_aliases=batch_aliases(),transfer_links=links)[0]
        self.assertEqual(scan(""),[])
        self.assertEqual(scan(b+","+a+",0,\n"),[])
        self.assertEqual(scan(a+","+b+",0,\n"+a+","+b+",3,\n"),[])
        self.assertEqual(scan(a+","+b+",2,1800\n"),[])
        result=scan(a+","+b+",0,\n")
        self.assertEqual(len(result),1)
        self.assertEqual(result[0]["duration_seconds"],6900)
        self.assertEqual(result[0]["connections"][0]["wait_seconds"],1500)
        self.assertEqual(result[0]["connections"][0]["status"],"published_directed_transfer_hypothesis")


    def test_data39b_pair_key_not_overwritten_by_transfer_stop(self):
        # Two bases, two different transfer platforms, one destination:
        # original bug used (last_boarding_stop, destination) as the key.
        original=feed()
        data={name:original.read(name).decode() for name in original.namelist()}
        original.close()
        data["stops.txt"]="stop_id,stop_name\na,Annecy\nb,Angers Saint-Laud\nx,Hub X\ny,Hub Y\nd,Colmar\n"
        data["trips.txt"]="route_id,service_id,trip_id\nr,s,t1\nr,s,t2\nr,s,t3\nr,s,t4\nr,s,t5\n"
        data["stop_times.txt"]="trip_id,arrival_time,departure_time,stop_id,stop_sequence,pickup_type,drop_off_type\n"
        for trip,stops in (("t1",[("a","08:00"),("x","09:00")]),("t2",[("b","08:15"),("x","09:00")]),
                           ("t3",[("x","09:25"),("d","10:00")]),("t4",[("a","08:00"),("y","09:05")]),
                           ("t5",[("y","09:30"),("d","10:30")])):
            for i,(sid,clock) in enumerate(stops,1):
                data["stop_times.txt"]+=f"{trip},{clock}:00,{clock}:00,{sid},{i},0,0\n"
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,"w") as z:
            for k,v in data.items(): z.writestr(k,v)
        scope={("annecy","colmar"),("angers","colmar")}
        with zipfile.ZipFile(buf) as z:
            old,_=collect(z,dt.date(2026,12,5),scope,max_transfers=1)
            new,_=collect(z,dt.date(2026,12,5),scope,max_transfers=1,transfer_links={})
        self.assertEqual(len(new),2)
        self.assertEqual({(r["base_id"],r["destination_id"]) for r in new},scope)
        self.assertEqual([(r["base_id"],r["duration_seconds"]) for r in old],
                         [(r["base_id"],r["duration_seconds"]) for r in new])

    def test_data39b_two_transfers_and_revisit(self):
        original=feed()
        data={name:original.read(name).decode() for name in original.namelist()}
        original.close()
        data["stops.txt"]="stop_id,stop_name,parent_station\na,Annecy,P0\na2,Other platform,P0\nx,Hub X,P1\nx2,Hub X platform,P1\ny,Hub Y,P2\ny2,Hub Y platform,P2\nd,Colmar,P3\n"
        data["trips.txt"]="route_id,service_id,trip_id\nr,s,t1\nr,s,t2\nr,s,t3\nr,s,loop\n"
        def scan(first_link,second_link,loop=False):
            starts=[("a","08:00"),("x","09:00")]
            middle=[("x2" if first_link else "x","09:25"),("y","10:00")]
            end=[("y2" if second_link else "y","10:25"),("d","11:00")]
            services=[("t1",starts),("t2",middle),("t3",end)]
            if loop:
                # Faster suffix revisits origin's parent; fallback must
                # preserve the viable continuation, not select the loop.
                services.append(("loop",[(middle[0][0],"09:25"),("a2","09:30")]))
                services.append(("t3",[("a2","09:55"),("d","10:10")]))
                # Keep unique trip IDs for this fixture.
                data["trips.txt"]+="r,s,alternative\n"
                services[-1]=("alternative",services[-1][1])
            data["stop_times.txt"]="trip_id,arrival_time,departure_time,stop_id,stop_sequence,pickup_type,drop_off_type\n"
            for trip,stops in services:
                for i,(sid,clock) in enumerate(stops,1):
                    data["stop_times.txt"]+=f"{trip},{clock}:00,{clock}:00,{sid},{i},0,0\n"
            buf=io.BytesIO()
            with zipfile.ZipFile(buf,"w") as z:
                for k,v in data.items(): z.writestr(k,v)
            links={}
            if first_link: links["x","x2"]=1200
            if second_link: links["y","y2"]=1200
            with zipfile.ZipFile(buf) as z:
                return collect(z,dt.date(2026,12,5),{("annecy","colmar")},transfer_links=links)[0]
        for first,second in ((True,False),(False,True),(True,True)):
            selected=scan(first,second)
            self.assertEqual(len(selected),1)
            self.assertEqual(selected[0]["transfers"],2)
            self.assertEqual(selected[0]["duration_seconds"],10800)
            self.assertEqual(sum(c["from_stop_id"]!=c["to_stop_id"] for c in selected[0]["connections"]),int(first)+int(second))
        selected=scan(False,False,True)
        self.assertEqual(len(selected),1)
        self.assertEqual(selected[0]["duration_seconds"],10800)
        self.assertNotIn("loop",[l["trip_id"] for l in selected[0]["legs"]])

    def test_data39b_export_fails_on_duplicate_or_wrong_scope(self):
        from copy import deepcopy
        from tools.data37_gtfs_candidates import validate_batch_export
        day=dt.date(2026,12,5)
        item={"base_id":"annecy","destination_id":"colmar","service_date":day.isoformat(),
              "status":"candidate_only","valid_for_2027":False,"return_verified":False}
        result={"research_scope":[["annecy","colmar"]],"control_scope":[["colmar","riquewihr"]],
                "research_candidates":[item],"control_candidates":[],"unresolved_research_pairs":[],
                "research_pair_diagnostics":[{"pair":["annecy","colmar"],"status":"candidate_only"}],
                "calendar":{"date_covered":True,"active_services":1},"collection_status":"sample_read",
                "mapped_research_pair_count":1,"calendar_eligible_mapped_pair_count":1}
        self.assertEqual(validate_batch_export(result,day),{"research_pairs":1,"control_pairs":0})
        for key,value in (("research_candidates",[item,item]),("control_candidates",[item]),
                          ("unresolved_research_pairs",[["annecy","colmar"]]),
                          ("calendar",{"date_covered":False,"active_services":1}),
                          ("mapped_research_pair_count",0)):
            bad=deepcopy(result)
            bad[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):
                validate_batch_export(bad,day)
