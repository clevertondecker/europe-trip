"""DATA43B: evidence acquisition only, with DATA43A diagnostics and live scope."""
import hashlib
import json
import unittest
from pathlib import Path
from datetime import date, time

from tools.audit_data40a_catalog import measure
from tools.transitous_batch import ROOT, prepare_catalog, inspect_batch, make_request, summarize
from tools.transitous_quality import diagnose_pair

AUDITS = ROOT / "docs/audits"


def load(name):
    return json.loads((AUDITS / name).read_text(encoding="utf-8"))


def minute(value):
    t = time.fromisoformat(value)
    return t.hour * 60 + t.minute


class Data43bAcquisitionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = load("data43b_priority_acquisition_2026_12.json")

    def test_operator_compositions(self):
        rows = self.manifest["new_operator_candidates"]
        self.assertEqual(len(rows), 6)
        self.assertEqual(len({(r["base_id"],r["destination_id"]) for r in rows}),len(rows))
        for r in rows:
            with self.subTest(base=r["base_id"]):
                legs = r["legs"]
                self.assertEqual(r["destination_id"],"belfort")
                self.assertEqual(legs[-1]["to"],"Belfort Ville")
                self.assertEqual(r["station_sample_minutes"],minute(legs[-2]["arrival"])-minute(legs[0]["departure"]))
                self.assertEqual(r["duration_min"],minute(legs[-1]["arrival"])-minute(legs[0]["departure"]))
                self.assertEqual(r["transfers"],len(legs)-1)
                self.assertTrue(all(minute(l["arrival"])>minute(l["departure"]) for l in legs))
                waits = [minute(b["departure"])-minute(a["arrival"]) for a,b in zip(legs,legs[1:])]
                self.assertEqual(waits,r["connection_waits_min"])
                self.assertTrue(all(w >= 0 for w in waits))
                self.assertEqual(waits[-1],r["last_mile"]["nominal_wait_min"])
                self.assertGreaterEqual(waits[-1],20)
                self.assertEqual(r["last_mile"]["endpoint_relation"],"same_site_not_same_stop")
                self.assertTrue(r["last_mile"]["visual_review"])
                self.assertLessEqual(date.fromisoformat(r["last_mile"]["valid_from"]),date.fromisoformat(r["service_date"]))
                self.assertLessEqual(date.fromisoformat(r["service_date"]),date.fromisoformat(r["last_mile"]["valid_until"]))
                self.assertFalse(r["admission"] or r["valid_for_2027"] or r["return_verified"])

    def test_transitous_existing_bytes_not_promoted(self):
        record = self.manifest["transitous"]
        plan = prepare_catalog(record["query_time"],11)
        req = next(r for r in plan["requests"] if r["base_id"]==record["base_id"])
        targets = {d["id"]:d for d in req["destinations"]}
        for c in record["captures"]:
            raw = (AUDITS/c["file"]).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),c["sha256"])
            request = req if c["profile"]=="explicit_DATA42" else make_request(
                req["base_id"],req["origin"],req["destinations"],req["query_time"],
                {"transitModes":"TRANSIT","preTransitModes":"WALK","postTransitModes":"WALK"},req["scope"])
            result = inspect_batch(request,raw)
            diagnostics = [diagnose_pair({**r,"origin":request["origin"],"destination":targets[r["destination_id"]]},
                                        request["parameters"]) for r in result["results"]]
            self.assertEqual(len(diagnostics),record["destination_count"])
            self.assertEqual(sum(len(q["alternatives"]) for q in diagnostics),record["alternatives_per_capture"])
            self.assertTrue(all("missing_capture_metadata" in q["flags"] and not q["admission"] for q in diagnostics))
            # Never pretend missing HTTP/capture metadata has been supplied.
            self.assertEqual(summarize(plan,{req["request_id"]:raw})["counts"]["invalid_capture"],11)
        self.assertEqual(self.manifest["provider_policy"]["new_requests"],0)
        self.assertEqual(self.manifest["promotion_count"],0)

    def test_reused_candidates_reference_original_scans(self):
        previous = load("data41a_candidates_2026_12.json")
        for r in self.manifest["recovered_historical_candidates"]:
            found = [c for s in previous["scans"] if s["feed"]==r["feed"]
                     and s["service_date"]==r["service_date"] and s["sha256"]==r["sha256"]
                     for c in s["candidates"] if (c["base_id"],c["destination_id"]) ==
                     (r["base_id"],r["destination_id"])]
            self.assertEqual(len(found),1)
            self.assertEqual(found[0]["duration_seconds"],r["duration_seconds"])
            self.assertFalse(r["admission"])

    def test_round2_same_date_complete_station_compositions(self):
        rows = self.manifest["round2_operator_candidates"]
        previous = {(r["base_id"],r["destination_id"]) for r in self.manifest["new_operator_candidates"]}
        keys = {(r["base_id"],r["destination_id"]) for r in rows}
        self.assertEqual(len(keys),len(rows))
        self.assertFalse(keys & previous)
        self.assertEqual(len(rows),self.manifest["round2_research"]["new_candidate_pairs"])
        for r in rows:
            with self.subTest(pair=(r["base_id"],r["destination_id"])):
                self.assertEqual(r["service_date"],"2026-12-02")
                legs = r["legs"]
                self.assertEqual(legs[-1]["to"],{"belfort":"Belfort Ville","colmar":"Colmar","obernai":"Obernai"}[r["destination_id"]])
                contexts = {c["url"]:c for c in r["source_contexts"]}
                self.assertEqual(set(contexts),{l["source_url"] for l in legs})
                for c in contexts.values():
                    if c["kind"] == "operator_dated_table":
                        self.assertEqual(c["table_date"],r["service_date"])
                    else:
                        self.assertEqual(c["calendar"],"daily")
                        self.assertTrue(c["visual_review"])
                        self.assertLessEqual(c["valid_from"],r["service_date"])
                        self.assertLessEqual(r["service_date"],c["valid_until"])
                self.assertTrue(all(minute(l["arrival"])>minute(l["departure"]) for l in legs))
                waits = [minute(b["departure"])-minute(a["arrival"]) for a,b in zip(legs,legs[1:])]
                self.assertEqual(waits,r["connection_waits_min"])
                self.assertTrue(all(w >= 15 for w in waits))
                self.assertEqual(r["duration_min"],minute(legs[-1]["arrival"])-minute(legs[0]["departure"]))
                self.assertEqual(r["transfers"],len(legs)-1)
                self.assertEqual(len(r["connections"]),len(waits))
                for a,b,w,c in zip(legs,legs[1:],waits,r["connections"]):
                    self.assertEqual((c["from"],c["to"],c["wait_min"]),(a["to"],b["from"],w))
                    if a["to"]==b["from"]:
                        self.assertEqual(c["relation"],"same_named_station")
                    else:
                        self.assertIn(c["relation"],{"cross_station_not_timed","same_site_not_same_stop"})
                self.assertFalse(r["admission"] or r["valid_for_2027"] or r["return_verified"])
        self.assertEqual(self.manifest["round2_research"]["new_transitous_requests"],0)

    def test_current_priority_queue_and_candidate_scope(self):
        report = measure()
        priority = {d["id"] for d in report["destinations"] if d["priority"]}
        pairs = {(r["base_id"],r["destination_id"]):r for r in report["pairs"] if r["destination_id"] in priority}
        bases = {b["id"]:b for b in report["bases"]}
        queue = sorted((k for k,r in pairs.items() if not r["usable"]),
                       key=lambda k:(bases[k[0]]["usable"]/bases[k[0]]["total"],k))
        candidate_keys = {(r["base_id"],r["destination_id"]) for r in
                          self.manifest["new_operator_candidates"]+self.manifest["round2_operator_candidates"]+self.manifest["recovered_historical_candidates"]}
        self.assertTrue(candidate_keys <= set(pairs))
        self.assertEqual(len(queue),report["priority_destinations"]["total"]-report["priority_destinations"]["usable"])
        print("DATA43B_QUEUE",json.dumps({"pending":len(queue),"queue":queue,
              "candidate_pairs_still_missing":sorted(candidate_keys & set(queue)),
              "below_40_percent":[{"base_id":b["id"],"usable":b["usable"],"total":b["total"],
                                   "priority_usable":b["priority_usable"]} for b in sorted(bases.values(),key=lambda b:(b["usable"],b["id"]))
                                  if b["usable"]/b["total"]<.4],
              "baseline":report["priority_destinations"],"promotion_count":0},ensure_ascii=False))
