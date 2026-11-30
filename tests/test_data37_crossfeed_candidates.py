import datetime as dt
import io
import unittest
import zipfile
from copy import deepcopy

from tools.data37_crossfeed_candidates import (
    hub_mapping, join_segments, scan_segments, commercial_number, quality_flags,
)

DAY = dt.date(2026, 12, 5)
SCOPE = {("annecy", "interlaken")}
BASEL_FR = "StopPoint:OCETrain TER-85000109"
BASEL_CH = "ch:1:sloid:10_gen:ch:1:sloid:10:501:1_pf:1"


def fixture(network, *, depart="09:25:00", rule="", exception="", timezone=None):
    if network == "sncf":
        station, start, end = BASEL_FR, "a", BASEL_FR
        stop_rows = f"a,Annecy,,\n{station},Basel SBB,,\n"
        departure, arrival = "08:00:00", "09:00:00"
    else:
        station, start, end = BASEL_CH, BASEL_CH, "b"
        stop_rows = f"{station},Basel SBB,,8500010\nb,Interlaken West,,\n"
        departure, arrival = depart, "11:00:00"
    timezone = timezone or ("Europe/Paris" if network == "sncf" else "Europe/Zurich")
    files = {
        "agency.txt": f"agency_id,agency_timezone\na,{timezone}\n",
        "calendar.txt": ("service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday,start_date,end_date\n"
                         "s,0,0,0,0,0,1,0,20261201,20261231\n"),
        "calendar_dates.txt": "service_id,date,exception_type\n" + exception,
        "stops.txt": "stop_id,stop_name,parent_station,didok\n" + stop_rows,
        "routes.txt": "route_id,route_type\nr,2\n",
        "trips.txt": "route_id,service_id,trip_id\nr,s,t1\n",
        "stop_times.txt": ("trip_id,arrival_time,departure_time,stop_id,stop_sequence,pickup_type,drop_off_type\n"
                           f"t1,{departure},{departure},{start},1,0,0\n"
                           f"t1,{arrival},{arrival},{end},2,0,0\n"),
        "transfers.txt": "from_stop_id,to_stop_id,transfer_type,min_transfer_time\n" + rule,
    }
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for k, v in files.items():
            z.writestr(k, v)
    return zipfile.ZipFile(buf)


def scans(**kwargs):
    with fixture("sncf") as fr, fixture("swiss", **kwargs) as ch:
        return [scan_segments(fr, "sncf", DAY, SCOPE),
                scan_segments(ch, "swiss", DAY, SCOPE)]


class CrossfeedTest(unittest.TestCase):
    def test_crossfeed_namespaced_trips_and_waits(self):
        source = scans()
        result = join_segments(source, SCOPE, DAY)
        self.assertEqual(len(result), 1)
        r = result[0]
        self.assertEqual(r["duration_seconds"], 10800)
        self.assertEqual(r["source_feeds"], ["sncf", "swiss"])
        self.assertEqual(r["connections"][0]["wait_seconds"], 1500)
        self.assertEqual(r["connections"][0]["from_stop_id"], BASEL_FR)
        self.assertEqual(r["connections"][0]["to_stop_id"], BASEL_CH)
        self.assertTrue(all(not r[k] for k in ("promoted", "return_verified", "valid_for_2027")))
        self.assertEqual(r["status"], "candidate_only")
        self.assertEqual(join_segments(source[:1], SCOPE, DAY), [])
        self.assertEqual(join_segments(source, {("annecy", "colmar")}, DAY), [])

    def test_reject_short_wait_and_forbidden_or_longer_minimum(self):
        self.assertEqual(join_segments(scans(depart="09:10:00"), SCOPE, DAY), [])
        for rule in (f"{BASEL_CH},{BASEL_CH},3,\n",
                     f"{BASEL_CH},{BASEL_CH},2,1800\n"):
            self.assertEqual(join_segments(scans(rule=rule), SCOPE, DAY), [])

    def test_calendar_timezone_and_artifact_mismatch(self):
        self.assertEqual(join_segments(scans(exception="s,20261205,2\n"), SCOPE, DAY), [])
        with self.assertRaises(ValueError):
            join_segments(scans(timezone="Europe/London"), SCOPE, DAY)
        source = scans()
        source[1]["service_date"] = "2026-12-06"
        with self.assertRaises(ValueError):
            join_segments(source, SCOPE, DAY)
        source = scans()
        source[1]["segments"][0]["origin_stop_id"] = "unverified"
        with self.assertRaises(ValueError):
            join_segments(source, SCOPE, DAY)

    def test_matching_requires_reviewed_id_and_name(self):
        stops = {
            "fake": {"stop_id": "fake", "stop_name": "Basel SBB"},
            "8500010": {"stop_id": "8500010", "stop_name": "Basel Bad Bf"},
            BASEL_CH: {"stop_id": BASEL_CH, "stop_name": "Basel SBB", "didok": "8500010"},
            "8718400": {"stop_id": "8718400", "stop_name": "Belfort-Montbéliard TGV"},
        }
        self.assertEqual(hub_mapping("swiss", stops), {BASEL_CH: "basel"})

    def test_two_transfers_and_no_cycle(self):
        source = scans()
        ch = source[1]
        orig = ch["segments"][0]
        hub_id = "8718206"
        ch["hub_stop_ids"][hub_id] = "mulhouse"
        ch["transfer_min_seconds"]["mulhouse"] = 1200
        first = dict(orig, destination_id="mulhouse", destination_stop_id=hub_id,
                     destination_stop="Mulhouse", destination_hub="mulhouse",
                     arrival_seconds=10*3600)
        last = dict(orig, trip_id="t2", base_id="mulhouse", origin_stop_id=hub_id,
                    origin_stop="Mulhouse", origin_hub="mulhouse",
                    departure_seconds=10*3600+25*60, arrival_seconds=12*3600)
        ch["segments"] = [first, last]
        self.assertEqual(join_segments(source, SCOPE, DAY, max_transfers=1), [])
        r = join_segments(source, SCOPE, DAY)[0]
        self.assertEqual(r["transfers"], 2)
        self.assertEqual(r["duration_seconds"], 4*3600)
        # Same trip identifier within one network is not a second leg.
        ch["segments"][1]["trip_id"] = first["trip_id"]
        self.assertEqual(join_segments(source, SCOPE, DAY), [])

    def test_second_pass_rejects_corrupted_artifacts(self):
        from tools.data37_crossfeed_review import review
        from tools.data37_gtfs_candidates import FEEDS
        source = scans()
        for s in source:
            s.update(sha256="a"*64, source_url=FEEDS[s["feed"]][1],
                     download_url=FEEDS[s["feed"]][0],
                     retrieved_at="2026-11-30T12:00:00+00:00")
        candidates = join_segments(source, SCOPE, DAY)
        report = {"service_date": DAY.isoformat(), "promotion_count": 0,
                  "scope_size": 1, "rail_scope_size": 1,
                  "candidate_pairs": len(candidates), "candidates": candidates,
                  "feeds": [{k: v for k, v in s.items() if k != "segments"} for s in source]}
        self.assertEqual(review(report, source, SCOPE, DAY)["reviewed_pairs"], 1)
        for field, value in (("duration_seconds", 999), ("promoted", True),
                             ("service_date", "2026-12-06")):
            corrupted = deepcopy(report)
            corrupted["candidates"][0][field] = value
            with self.assertRaises(ValueError):
                review(corrupted, source, SCOPE, DAY)
        corrupted = deepcopy(report)
        corrupted["candidates"][0]["legs"][0]["arrival_seconds"] -= 60
        with self.assertRaises(ValueError):
            review(corrupted, source, SCOPE, DAY)
        corrupted = deepcopy(report)
        corrupted["candidates"][0]["connections"][0]["wait_seconds"] = 0
        with self.assertRaises(ValueError):
            review(corrupted, source, SCOPE, DAY)
        corrupted = deepcopy(report)
        corrupted["feeds"][0]["sha256"] = "b"*64
        with self.assertRaises(ValueError):
            review(corrupted, source, SCOPE, DAY)

    def test_commercial_numbers_never_infer_service_date(self):
        self.assertEqual(commercial_number({"feed":"sncf","trip_id":"OCESN96265F1187_F:OUI:20261212"}),
                         {"number":"96265","origin":"sncf_trip_id_pattern_unverified"})
        self.assertEqual(commercial_number({"feed":"swiss","trip_short_name":"611","trip_id":"other"}),
                         {"number":"611","origin":"trip_short_name"})
        for feed, trip in (("swiss","OCESN96265F1187_F"),("sncf","XOCESN96265F1187_F"),
                           ("sncf","OCESN96265FAKE"),("sncf","20261205")):
            self.assertIsNone(commercial_number({"feed":feed,"trip_id":trip})["number"])

    def test_single_network_comparison_and_distinct_endpoint(self):
        source = scans()
        fr = source[0]
        direct = dict(fr["segments"][0], trip_id="direct", destination_id="interlaken",
                      destination_stop_id="west", destination_stop="Interlaken West",
                      destination_hub=None, arrival_seconds=10*3600)
        fr["segments"].append(direct)
        r = join_segments(source,SCOPE,DAY)[0]
        self.assertEqual(r["single_network_alternative"]["duration_seconds"],7200)
        self.assertEqual(r["selection_status"],"prefer_single_network_sample")
        self.assertIn("better_single_network_sample",r["quality_flags"])
        direct["destination_stop"]="Interlaken Ost"
        r = join_segments(source,SCOPE,DAY)[0]
        self.assertIsNone(r["single_network_alternative"])
        self.assertNotIn("better_single_network_sample",r["quality_flags"])

    def test_quality_flags_long_wait_and_return_to_passed_hub(self):
        r = join_segments(scans(),SCOPE,DAY)[0]
        r["legs"][0]["reviewed_hub_path"]=["strasbourg","basel"]
        r["legs"][1]["reviewed_hub_path"]=["basel","strasbourg"]
        r["connections"][0]["wait_seconds"]=121*60
        self.assertEqual(quality_flags(r),["long_transfer_wait","reviewed_hub_revisited"])
        r["legs"][1]["reviewed_hub_path"]=["basel"]
        r["connections"][0]["wait_seconds"]=120*60
        self.assertEqual(quality_flags(r),[])


    def test_swiss_timetable_edition_boundary(self):
        from tools.data37_crossfeed_candidates import dated_feed_source, SWISS_2027
        from tools.data37_gtfs_candidates import FEEDS
        self.assertEqual(dated_feed_source("swiss", dt.date(2026,12,8)), FEEDS["swiss"])
        self.assertEqual(dated_feed_source("swiss", dt.date(2026,12,12)), FEEDS["swiss"])
        self.assertEqual(dated_feed_source("swiss", dt.date(2026,12,13)), SWISS_2027)
        self.assertEqual(dated_feed_source("swiss", dt.date(2027,12,11)), SWISS_2027)
        self.assertEqual(dated_feed_source("sncf", dt.date(2026,12,13)), FEEDS["sncf"])
        with self.assertRaises(ValueError):
            dated_feed_source("swiss",dt.date(2027,12,12))

    def test_calendar_coverage_and_sanitized_url(self):
        from tools.data37_crossfeed_candidates import calendar_metadata, stable_final_url
        with fixture("swiss") as z:
            self.assertTrue(calendar_metadata(z, DAY)["date_covered"])
            self.assertFalse(calendar_metadata(z, dt.date(2027,1,1))["date_covered"])
        source = scans(exception="s,20261205,2\n")
        self.assertEqual(source[1]["scan_status"], "inconclusive_calendar")
        self.assertEqual(source[1]["calendar"]["active_services"], 0)
        self.assertEqual(stable_final_url("https://example.org/file.zip?signature=secret#x"),
                         "https://example.org/file.zip")
        with self.assertRaises(ValueError):
            stable_final_url("http://example.org/file.zip")

    def test_reject_incorrect_edition_and_inconclusive_sample(self):
        from tools.data37_crossfeed_candidates import dated_feed_source, final_url_matches_source, sample_days
        from tools.data37_crossfeed_review import review
        from tools.data37_gtfs_candidates import FEEDS
        source = scans()
        for s in source:
            s.update(sha256="a"*64, source_url=FEEDS[s["feed"]][1],
                     requested_download_url=FEEDS[s["feed"]][0],
                     download_url=FEEDS[s["feed"]][0],
                     retrieved_at="2026-11-30T12:00:00+00:00")
        def report_for(items, day=DAY):
            candidates = join_segments(items,SCOPE,day)
            return {"service_date":day.isoformat(),"promotion_count":0,
                    "scope_size":1,"rail_scope_size":1,"candidate_pairs":len(candidates),
                    "candidates":candidates,
                    "feeds":[{k:v for k,v in s.items() if k!="segments"} for s in items]}
        self.assertEqual(review(report_for(source),source,SCOPE,DAY)["collection_status"],
                         "complete_sample_read")
        for field,value in (("requested_download_url",dated_feed_source("swiss",dt.date(2026,12,13))[0]),
                            ("download_url","https://wrong.example/feed.zip")):
            bad=deepcopy(source)
            bad[1][field]=value
            with self.assertRaises(ValueError):
                review(report_for(bad),bad,SCOPE,DAY)
        missing=deepcopy(source)
        day=dt.date(2026,12,13)
        for s in missing:
            s["service_date"]=day.isoformat()
            s["source_url"]=dated_feed_source(s["feed"],day)[1]
        del missing[1]["requested_download_url"]
        with self.assertRaises(ValueError):
            review(report_for(missing,day),missing,SCOPE,day)
        empty=deepcopy(source)
        empty[1]["segments"]=[]
        empty[1]["active_trips"]=0
        empty[1]["calendar"]["active_services"]=0
        empty[1]["scan_status"]="inconclusive_calendar"
        self.assertEqual(review(report_for(empty),empty,SCOPE,DAY)["collection_status"],
                         "inconclusive_feed_sample")
        self.assertEqual(sample_days("2026-12-08,2026-12-13"),["2026-12-08","2026-12-13"])
        for invalid in ("2026-12-08,2026-12-08","2027-12-12","2026-12-08; echo x",""):
            with self.assertRaises(ValueError):
                sample_days(invalid)
        self.assertTrue(final_url_matches_source("swiss",day,
            "https://83025b28472d6aa2bf5ae59f3724aa78.eu.r2.cloudflarestorage.com/dx-omd-prod/resources/022b4fd0-9f4a-47cb-aa88-af4d71f5ce94/gtfs_fp2027_20261129.zip"))
