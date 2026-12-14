import copy
import hashlib
import json
import unittest

from tools.transitous_batch import (PARAMETERS, compare_control, inspect_batch, make_request,
                                   prepare, prepare_catalog, request_url, summarize)


def metadata(req, raw):
    return {"request_url": request_url(req), "http_status": 200,
            "captured_at": "2026-12-01T12:00:00+01:00",
            "sha256": hashlib.sha256(raw).hexdigest()}

# Exact numeric content supplied by user, 2026-12-01; station-based prototype.
REAL = b'{"street_durations":[{},{},{}],"transit_durations":[[{"duration":1.806E4,"transfers":0}],[{"duration":7.68E3,"transfers":0}],[{"duration":1.176E4,"transfers":0},{"duration":5.16E3,"transfers":1}]]}'


class TransitousBatchTest(unittest.TestCase):
    def setUp(self):
        self.a = {"lat": 48.7902, "lon": 8.190713}
        self.targets = [{"id": "lyon", "lat": 45.760596, "lon": 4.859409},
                        {"id": "mulhouse", "lat": 47.742691, "lon": 7.34316},
                        {"id": "kehl", "lat": 48.57671, "lon": 7.806908}]
        self.time = "2026-12-05T15:00:00+01:00"
        self.params = {"transitModes": "TRANSIT", "preTransitModes": "WALK",
                       "postTransitModes": "WALK"}
        self.req = make_request("baden_baden", self.a, self.targets, self.time,
                                self.params, "station_to_station")

    def test_real_batch(self):
        r = inspect_batch(self.req, REAL)
        self.assertEqual([x["destination_id"] for x in r["results"]], ["lyon","mulhouse","kehl"])
        self.assertEqual([[o["duration_seconds"] for o in x["transit_options"]]
                          for x in r["results"]], [[18060],[7680],[11760,5160]])
        self.assertTrue(all(x["walking_seconds"] is None for x in r["results"]))
        self.assertEqual(r["duration_semantics"], "router_aggregate_unconfirmed")

    def test_shape_and_values(self):
        for value in (-1, True, "123", 1.5, float("inf"), float("nan")):
            data = json.loads(REAL)
            data["transit_durations"][0][0]["duration"] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                inspect_batch(self.req, json.dumps(data).encode())
        data = json.loads(REAL)
        data["transit_durations"].pop()
        with self.assertRaisesRegex(ValueError, "cardinality"):
            inspect_batch(self.req, json.dumps(data).encode())

    def test_fingerprint(self):
        req = copy.deepcopy(self.req)
        req["destinations"].reverse()
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            inspect_batch(req, REAL)

    def test_empty_and_walk_only(self):
        data = {"street_durations": [{}, {"duration": 300}, {}],
                "transit_durations": [[], [], []]}
        r = inspect_batch(self.req, json.dumps(data).encode())
        self.assertEqual([x["status"] for x in r["results"]], ["no_result","walking_only","no_result"])

    def test_invalid_transfers(self):
        data = json.loads(REAL)
        data["transit_durations"][0][0]["transfers"] = True
        with self.assertRaisesRegex(ValueError, "transfers"):
            inspect_batch(self.req, json.dumps(data).encode())

    def test_full_denominator_and_missing(self):
        bases = [{"id": "luxembourg_city"}, {"id": "missing"}]
        dests = [{"id": "luxembourg"}, {"id": "lyon"}]
        coord = {"luxembourg": self.a, "lyon": self.targets[0]}
        plan = prepare(bases, dests, coord, self.time)
        self.assertEqual(len(plan["pairs"]), 4)
        self.assertEqual(summarize(plan, {})["counts"],
                         {"awaiting_capture": 1, "local": 1, "missing_coordinate": 2})
        req = plan["requests"][0]
        self.assertIn("arriveBy=false", request_url(req))
        self.assertNotIn("AIRPLANE", PARAMETERS["transitModes"])
        capture = b'{"street_durations":[{}],"transit_durations":[[{"duration":60,"transfers":0}]]}'
        result = summarize(plan, {req["request_id"]: capture},
                           {req["request_id"]: metadata(req, capture)})
        self.assertEqual(result["counts"]["transit_returned"], 1)
        self.assertFalse(result["admission"])
        self.assertEqual(summarize(plan, {req["request_id"]: REAL},
                         {req["request_id"]: metadata(req, REAL)})["counts"]["invalid_capture"],1)
        with self.assertRaisesRegex(ValueError, "unknown request"):
            summarize(plan, {"other": capture})

    def test_reject_mismatched_pair_and_mixed_methodology(self):
        plan = prepare([{"id":"a"}], [{"id":"b"}], {"a":self.a,"b":self.targets[0]}, self.time)
        edited = copy.deepcopy(plan)
        edited["pairs"][0]["destination"] = self.targets[1]
        with self.assertRaisesRegex(ValueError, "request/pair mismatch"):
            summarize(edited, {})
        edited = copy.deepcopy(plan)
        edited["query_time"] = "2026-12-05T08:00:00+01:00"
        with self.assertRaisesRegex(ValueError, "mixed query methodology"):
            summarize(edited, {})
        edited = copy.deepcopy(plan)
        edited["requests"] = []
        with self.assertRaisesRegex(ValueError, "unassigned pair"):
            summarize(edited, {})

    def test_catalog_scope(self):
        plan = prepare_catalog(self.time)
        self.assertEqual((plan["base_count"], plan["destination_count"], len(plan["pairs"])), (34,11,374))
        self.assertTrue(all(len(r["destinations"]) <= 3 for r in plan["requests"]))
        # Invariants, not a fixed count of coordinates that should improve.
        counts = summarize(plan, {})["counts"]
        self.assertEqual(sum(counts.values()), len(plan["pairs"]))
        self.assertEqual(counts.get("awaiting_capture",0), sum(len(r["destinations"]) for r in plan["requests"]))
        self.assertTrue(set(counts) <= {"awaiting_capture","missing_coordinate","local"})
        full = prepare_catalog(self.time, 11, True)
        from pathlib import Path
        historical = set(json.loads((Path(__file__).resolve().parents[1] /
            "docs/audits/pre_regional_destination_scope_2026_12.json").read_text())["destination_ids"])
        from trip01_supplemental_discovery import build_exploration_discovery
        current = {d["id"] for d in build_exploration_discovery()["destinations"]}
        added = {"eguisheim", "gengenbach", "titisee", "kaysersberg", "triberg",
                 "heidelberg", "thun", "rhine_falls", "grindelwald"}
        self.assertTrue(historical | added <= current)
        self.assertEqual({r["destination_id"] for r in full["pairs"]}, current)
        self.assertEqual(sum(r["destination_id"] in historical for r in full["pairs"]), 2006)
        self.assertEqual(sum(r["destination_id"] in added for r in full["pairs"]), 306)
        self.assertEqual(len(full["pairs"]), 34 * len(current))
        self.assertEqual(full["base_count"],34)

    def test_control_context_and_duration_semantics(self):
        req = make_request("baden_baden", self.a, self.targets, self.time,
                           dict(PARAMETERS), "station_to_station")
        # Synthetic metadata and minimal detailed report, not a new live capture.
        params = dict(PARAMETERS)
        params["directModes"] = params.pop("directMode")
        report = {"base_id":"baden_baden","destination_id":"lyon","origin":self.a,
                  "destination":self.targets[0],"scope":"station_to_station","query_time":self.time,
                  "capture_sha256":"synthetic-test-control", "capture_metadata":{"synthetic":True},
                  "query_parameters":params,
                  "itineraries":[{"in_window":True,"arrival_from_query_seconds":17940,
                                  "elapsed_seconds":15900,"transfers":0}]}
        batch = inspect_batch(req, REAL, metadata(req, REAL))
        result = compare_control(req,batch,"lyon",report)
        self.assertEqual(result["difference_seconds"],120)
        self.assertFalse(result["duration_semantics_confirmed"])
        self.assertTrue(result["transfers_match"])
        report["itineraries"][0]["transfers"] = 2
        result = compare_control(req,batch,"lyon",report)
        self.assertEqual(result["status"], "review_difference")
        self.assertTrue(result["duration_within_5min"])
        self.assertFalse(result["transfers_match"])
        report["query_parameters"] = dict(PARAMETERS)
        with self.assertRaisesRegex(ValueError, "incomparable"):
            compare_control(req,batch,"lyon",report)
        report["query_parameters"] = params
        report["scope"] = "centre_to_destination"
        with self.assertRaisesRegex(ValueError, "incomparable"):
            compare_control(req,batch,"lyon",report)

    def test_capture_context_mismatch_and_duplicates(self):
        plan = prepare([{"id":"a"}, {"id":"c"}], [{"id":"b"}],
                       {"a":self.a,"c":self.targets[1],"b":self.targets[0]}, self.time)
        a,c = plan["requests"]
        raw = b'{"street_durations":[{}],"transit_durations":[[{"duration":60,"transfers":0}]]}'
        capture = {a["request_id"]:raw,c["request_id"]:raw}
        context = {a["request_id"]:metadata(a,raw),c["request_id"]:metadata(c,raw)}
        report = summarize(plan,capture,context)
        self.assertEqual(report["counts"]["transit_returned"],2)
        self.assertEqual(len(report["duplicate_capture_hashes_review"]),1)
        self.assertTrue(all(r["duplicate_capture_review"] for r in report["pairs"]))
        context[c["request_id"]] = metadata(a,raw)
        self.assertEqual(summarize(plan,capture,context)["counts"]["invalid_capture"],1)
        self.assertEqual(summarize(plan,capture)["counts"]["invalid_capture"],2)
        bad = metadata(a,raw)
        bad["sha256"] = "wrong"
        with self.assertRaisesRegex(ValueError,"hash mismatch"):
            inspect_batch(a,raw,bad)
        bad = metadata(a,raw)
        bad["http_status"] = 429
        with self.assertRaisesRegex(ValueError,"HTTP status"):
            inspect_batch(a,raw,bad)

    def test_coordinate_id_never_overwrites_destination(self):
        plan = prepare([{"id":"a"}],[{"id":"b"}],
                       {"a":self.a,"b":self.targets[0]}, self.time, walk_minutes=30)
        req = plan["requests"][0]
        self.assertEqual(req["destinations"][0]["id"],"b")
        self.assertEqual(req["parameters"]["maxPostTransitTime"],"1800")
        self.assertEqual(summarize(plan,{})["counts"],{"awaiting_capture":1})
        self.assertNotEqual(req["request_id"],prepare([{"id":"a"}],[{"id":"b"}],
                            {"a":self.a,"b":self.targets[0]},self.time)["requests"][0]["request_id"])

    def test_priority_geographic_preparation(self):
        plan = prepare_catalog(self.time, batch_size=11)
        report = summarize(plan, {})
        self.assertEqual(report["counts"].get("missing_coordinate", 0), 0)
        self.assertEqual(sum(report["counts"].values()), len(plan["pairs"]))
        self.assertEqual(len(plan["requests"]), plan["base_count"])
        self.assertTrue(all(len(r["destinations"]) <= 11 for r in plan["requests"]))
        belfort = next(r for r in plan["pairs"] if r["base_id"] == "baden_baden"
                       and r["destination_id"] == "belfort")
        self.assertEqual(belfort["destination"]["source_id"], "belfort")
        self.assertFalse(belfort["destination"]["routing_point_verified"])
        self.assertTrue(belfort["destination"]["source_url"].startswith("https://"))
        self.assertFalse(report["admission"])

    def test_duplicate_identity(self):
        with self.assertRaisesRegex(ValueError,"duplicate"):
            prepare([{"id":"luxembourg"},{"id":"luxembourg_city"}],[],{},self.time)
