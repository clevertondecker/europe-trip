import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from urllib.parse import urlencode

from tools.audit_transitous_quality import audit
from tools.transitous_batch import prepare, prepare_catalog, request_url, summarize, inspect_batch, load_captures
from tools.transitous_pilot import SOURCE
from tools.transitous_quality import diagnose_pair


def meta(url, raw):
    return {"request_url": url, "http_status": 200, "captured_at": "2026-12-01T12:00:00Z",
            "sha256": hashlib.sha256(raw).hexdigest()}


class TransitousQualityTest(unittest.TestCase):
    def setUp(self):
        self.a = {"lat": 48, "lon": 8}
        self.b = {"lat": 47, "lon": 7}
        self.plan = prepare([{"id":"a"}], [{"id":"b"}], {"a":self.a, "b":self.b},
                            "2026-12-05T08:00:00+01:00")
        self.req = self.plan["requests"][0]
        self.key = self.req["request_id"]

    def capture(self, options, street=None):
        raw = json.dumps({"street_durations":[street or {}],
                          "transit_durations":[options]}).encode()
        return {self.key:raw}, {self.key:meta(request_url(self.req),raw)}

    def test_all_alternatives_screened_without_admission(self):
        raw, ctx = self.capture([{"duration":1,"transfers":0},{"duration":7200,"transfers":6},
                                 {"duration":7200,"transfers":6},{"duration":90000,"transfers":7}])
        report = summarize(self.plan,raw,ctx)
        q = report["pairs"][0]["quality"]
        self.assertEqual(q["status"],"review_required")
        self.assertTrue({"high_surface_speed_lower_bound","duplicate_alternative","dominated_alternative",
                         "many_transfers","long_aggregate_duration"} <= set(q["flags"]))
        self.assertEqual(report["quality"]["alternatives_screened"],4)
        self.assertEqual(report["quality"]["admitted_pairs"],0)
        self.assertFalse(report["admission"])

    def test_plausible_is_not_confirmed(self):
        raw, ctx = self.capture([{"duration":7200,"transfers":0}])
        q = summarize(self.plan,raw,ctx)["pairs"][0]["quality"]
        self.assertEqual(q["status"],"plausible_unconfirmed")
        self.assertFalse(q["independently_confirmed"])
        self.assertTrue(q["coordinate_review_required"])

    def test_empty_walk_and_zero(self):
        raw, ctx = self.capture([])
        self.assertEqual(summarize(self.plan,raw,ctx)["pairs"][0]["quality"]["status"],"inconclusive")
        raw, ctx = self.capture([], {"duration":1})
        self.assertIn("high_walk_speed_lower_bound",summarize(self.plan,raw,ctx)["pairs"][0]["quality"]["flags"])
        raw, ctx = self.capture([{"duration":0,"transfers":0}])
        self.assertIn("zero_transit_duration",summarize(self.plan,raw,ctx)["pairs"][0]["quality"]["flags"])

    def test_invalid_metadata_and_duplicate_json(self):
        raw, ctx = self.capture([{"duration":7200,"transfers":0}])
        ctx[self.key]["request_url"] = None
        self.assertEqual(summarize(self.plan,raw,ctx)["pairs"][0]["quality"]["status"],"invalid_capture")
        with self.assertRaisesRegex(ValueError,"duplicate JSON key"):
            inspect_batch(self.req,b'{"street_durations":[{}],"street_durations":[{}],"transit_durations":[[]]}')

    def test_false_local_and_nonexperimental_rejected(self):
        plan = copy.deepcopy(self.plan)
        plan["pairs"][0]["status"] = "local"
        plan["pairs"][0].pop("request_id")
        plan["requests"] = []
        with self.assertRaisesRegex(ValueError,"planned pair status"):
            summarize(plan,{})
        plan = copy.deepcopy(self.plan)
        plan["admission"] = True
        with self.assertRaisesRegex(ValueError,"nonexperimental"):
            summarize(plan,{})

    def test_full_denominator_including_missing_and_local(self):
        plan = prepare_catalog(self.plan["query_time"],11)
        report = summarize(plan,{})
        self.assertEqual(report["quality"]["planned_pairs"],374)
        self.assertEqual(report["quality"]["classified_pairs"],374)
        self.assertEqual(report["quality"]["audited_pairs"],0)
        self.assertEqual(report["quality"]["structurally_valid_pairs"],0)
        self.assertEqual(report["quality"]["control_pairs_compared"],0)
        self.assertEqual(report["quality"]["status_counts"],{"awaiting_capture":370,"local":4})
        self.assertEqual(report["quality"]["returned_pairs_screened"],0)

    def detail_control(self):
        a = {**self.a,"stopId":"a","pickupType":"NORMAL"}
        b = {**self.b,"stopId":"b","dropoffType":"NORMAL"}
        leg = {"from":a,"to":b,"mode":"REGIONAL_RAIL","startTime":"2026-12-05T07:20:00Z",
               "endTime":"2026-12-05T08:20:00Z","duration":3600,"agencyName":"synthetic",
               "tripId":"synthetic","source":"synthetic.zip","scheduled":True,"cancelled":False}
        detail = json.dumps({"from":a,"to":b,"itineraries":[{"legs":[leg],"transfers":0,
                              "startTime":leg["startTime"],"endTime":leg["endTime"],"duration":3600}]}).encode()
        params = dict(self.req["parameters"])
        params["directModes"] = params.pop("directMode")
        url = SOURCE+"?"+urlencode({"fromPlace":"48,8","toPlace":"47,7","time":self.req["query_time"],**params})
        return (self.key,"b",detail,meta(url,detail),180)

    def test_raw_control_and_context_not_admission(self):
        raw, ctx = self.capture([{"duration":4800,"transfers":0}])
        control = self.detail_control()
        detail = control[2]
        ref = {"base_id":"a","destination_id":"b","usable":True,"level":"C","minutes":60,"outcome":"rail"}
        report = audit(self.plan,raw,ctx,[control],[ref])
        row = report["pairs"][0]
        self.assertEqual(row["quality"]["control_status"],"within_5min_exploratory")
        self.assertEqual(row["control"]["source_relation"],"same_router_not_independent")
        self.assertEqual(row["catalog_context"]["comparison"],"not_comparable_without_equivalent_metric_date_and_endpoints")
        self.assertFalse(row["quality"]["independently_confirmed"])
        self.assertFalse(row["quality"]["admission"])
        self.assertEqual(row["control"]["capture_metadata"],control[3])
        self.assertEqual(row["control"]["itineraries"][0]["legs"][0]["tripId"],"synthetic")
        self.assertEqual(row["control"]["window_minutes"],180)
        self.assertEqual(report["quality"]["control_pairs_compared"],1)
        self.assertEqual(report["quality"]["control_pairs_with_correspondence"],1)
        corrupt = (self.key,"b",detail+b" ",control[3],180)
        invalid = audit(self.plan,raw,ctx,[corrupt])
        self.assertEqual(invalid["pairs"][0]["quality"]["control_status"],"inconclusive_control")
        self.assertEqual(invalid["quality"]["status_counts"],{"review_required":1})

    def test_historical_pilots_without_invented_metadata(self):
        from tools.transitous_batch import ROOT
        plan = prepare_catalog(self.plan["query_time"],11)
        req = next(r for r in plan["requests"] if r["base_id"]=="baden_baden")
        for name in ("data42_pilot_baden_baden_11_raw.json","data42_pilot_baden_baden_11_explicit_raw.json"):
            raw = (ROOT/"docs/audits"/name).read_bytes()
            batch = inspect_batch(req,raw)
            self.assertEqual(len(batch["results"]),11)
            self.assertEqual(sum(len(r["transit_options"]) for r in batch["results"]),24)
            # Historical caller association only: run plausibility checks without
            # inventing metadata or passing these results to the canonical matrix.
            targets = {d["id"]:d for d in req["destinations"]}
            quality = [diagnose_pair({**r, "origin":req["origin"],
                                     "destination":targets[r["destination_id"]]},
                                    req["parameters"]) for r in batch["results"]]
            self.assertEqual(sum(len(q["alternatives"]) for q in quality),24)
            self.assertTrue(all("missing_capture_metadata" in q["flags"] for q in quality))
            self.assertTrue(all(not q["admission"] for q in quality))
            vianden = next(q for r,q in zip(batch["results"],quality)
                           if r["destination_id"]=="vianden")
            self.assertIn("many_transfers",vianden["flags"])
            report = summarize(plan,{req["request_id"]:raw})
            self.assertEqual(report["counts"]["invalid_capture"],11)
            self.assertEqual(report["quality"]["admitted_pairs"],0)


    def test_corrupt_metadata_isolated_and_orphan_reported(self):
        plan = prepare([{"id":"a"},{"id":"c"},{"id":"d"}], [{"id":"b"}],
                       {"a":self.a,"b":self.b,"c":{"lat":49,"lon":8},"d":{"lat":48,"lon":9}},
                       self.plan["query_time"])
        a,c,d = plan["requests"]
        raw = b'{"street_durations":[{}],"transit_durations":[[{"duration":7200,"transfers":0}]]}'
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            for r in (a,c):
                (folder/(r["request_id"]+".json")).write_bytes(raw)
            (folder/(a["request_id"]+".meta.json")).write_text("{broken")
            (folder/(c["request_id"]+".meta.json")).write_text(json.dumps(meta(request_url(c),raw)))
            (folder/(d["request_id"]+".meta.json")).write_text(json.dumps(meta(request_url(d),raw)))
            errors = {}
            bodies, contexts = load_captures(folder,errors=errors)
            report = audit(plan,bodies,contexts,load_errors=errors)
            self.assertEqual(report["counts"],{"invalid_capture":2,"transit_returned":1})
            self.assertIn("metadata read error",report["invalid_captures"][a["request_id"]])
            self.assertIn("metadata without capture",report["invalid_captures"][d["request_id"]])
            self.assertEqual(report["quality"]["audited_pairs"],1)
            self.assertEqual(report["quality"]["pairs_with_capture_or_read_error"],3)

    def test_detail_transit_batch_empty_is_review_required(self):
        raw, ctx = self.capture([])
        report = audit(self.plan,raw,ctx,[self.detail_control()])
        row = report["pairs"][0]
        self.assertEqual(row["status"],"no_result")
        self.assertEqual(row["quality"]["status"],"review_required")
        self.assertEqual(row["quality"]["control_status"],"detail_transit_batch_empty")
        self.assertIn("control_detail_transit_batch_empty",row["quality"]["flags"])
        # No capture at all is not the same as a valid empty batch.
        row = audit(self.plan,{}, {},[self.detail_control()])["pairs"][0]
        self.assertEqual(row["quality"]["status"],"awaiting_capture")
        self.assertEqual(row["quality"]["control_status"],"inconclusive_control")

    def test_every_alternative_has_explicit_control_outcome(self):
        raw, ctx = self.capture([{"duration":4800,"transfers":1},
                                 {"duration":5400,"transfers":0},
                                 {"duration":4800,"transfers":0}])
        report = audit(self.plan,raw,ctx,[self.detail_control()])
        q = report["pairs"][0]["quality"]
        cmp = report["pairs"][0]["control"]["comparison"]
        self.assertEqual(cmp["alternatives_with_correspondence"],1)
        self.assertEqual(cmp["alternatives_without_correspondence"],2)
        self.assertEqual([a["status"] for a in cmp["alternative_comparisons"]],
                         ["no_correspondence_in_window","no_correspondence_in_window","within_5min_exploratory"])
        self.assertEqual(q["control_status"],"review_partial_alternatives")
        self.assertFalse(cmp["window_equivalence_confirmed"])
        self.assertEqual(report["quality"]["control_alternatives_with_correspondence"],1)
        self.assertFalse(report["admission"])

    def test_reverse_empty_and_ineligible_window_distinguished(self):
        raw, ctx = self.capture([{"duration":4800,"transfers":0}])
        key, dest, detail, context, window = self.detail_control()
        empty = json.loads(detail)
        empty["itineraries"] = []
        body = json.dumps(empty).encode()
        report = audit(self.plan,raw,ctx,[(key,dest,body,meta(context["request_url"],body),window)])
        self.assertEqual(report["pairs"][0]["quality"]["control_status"],"batch_transit_detail_empty")
        report = audit(self.plan,raw,ctx,[(key,dest,detail,context,10)])
        self.assertEqual(report["pairs"][0]["quality"]["control_status"],"no_matched_result")
