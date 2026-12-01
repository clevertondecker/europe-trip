"""DATA43C first research increment: preserve scope and distinction between observations."""
import json
import unittest
from datetime import date, time
from urllib.parse import urlsplit
from tools.transitous_batch import ROOT

AUDITS = ROOT / "docs/audits"

def read(name):
    return json.loads((AUDITS / name).read_text(encoding="utf-8"))

def key(r):
    return r["base_id"], r["destination_id"]

def minute(value):
    t = time.fromisoformat(value)
    return t.hour * 60 + t.minute

class Data43cDocumentaryTest(unittest.TestCase):
    def test_scope_and_no_admission(self):
        prior = read("data43b_documentary_recheck_2026_12.json")
        report = read("data43c_documentary_corroboration_2026_12.json")
        expected = {key(r) for r in prior["operator_candidates"] + prior["remaining_candidates"]}
        queue = {key(r): r for r in report["queue"]}
        checks = {key(r): r for r in report["checks"]}
        self.assertEqual(len(queue),len(report["queue"]))
        self.assertEqual(len(checks),len(report["checks"]))
        self.assertEqual(set(queue),expected)
        self.assertTrue(set(checks) <= expected)
        for k, r in queue.items():
            self.assertIs(r["admission"],False)
            self.assertEqual(r["status"],checks[k]["status"] if k in checks else "pending_full_option_research")
        self.assertEqual(report["summary"],{"total":len(queue),"researched":len(checks),
                        "remaining_unresearched":len(queue)-len(checks),"admitted":0})
        for r in checks.values():
            self.assertEqual(urlsplit(r["source_url"]).scheme,"https")
            self.assertTrue(r["notes"])
            for flag in ("admission","independently_confirmed","return_verified","valid_for_2027","raw_source_archived"):
                self.assertIs(r[flag],False)
            if "service_date" in r:
                date.fromisoformat(r["service_date"])
            if "duration_min" in r:
                self.assertEqual(minute(r["arrival"])-minute(r["departure"]),r["duration_min"])
            if r["status"]=="operator_partial_wrong_endpoint":
                self.assertEqual(r["destination_station"],"Belfort - Montbeliard Tgv")
            if r["status"]=="dated_secondary_direct_candidate":
                self.assertEqual(r["transfers"],0)
                self.assertEqual(r["destination_station"],"Interlaken West")
                self.assertEqual(r["source_relation"],"secondary_declares_operator_open_data")

    def test_review_decisions_cover_all_pairs_without_promotion(self):
        report = read("data43c_documentary_corroboration_2026_12.json")
        queue = {key(r):r for r in report["queue"]}
        checks = {key(r):r for r in report["checks"]}
        decisions = {key(r):r for r in report["eligibility"]}
        self.assertEqual(len(decisions),len(report["eligibility"]))
        self.assertEqual(set(queue),set(checks))
        self.assertEqual(set(queue),set(decisions))
        self.assertEqual(report["summary"]["remaining_unresearched"],0)
        for k,r in decisions.items():
            self.assertIs(r["eligible_now"],False)
            self.assertTrue(r["reason"])
            self.assertTrue(r["next_action"])
            self.assertNotEqual(queue[k]["status"],"pending_full_option_research")
        for r in checks.values():
            for source in r.get("supporting_sources",[]):
                self.assertEqual(urlsplit(source["url"]).scheme,"https")
                self.assertTrue(source["scope"])
                self.assertTrue(source["locator"])
                if "service_date" in source:
                    date.fromisoformat(source["service_date"])
            if r["status"]=="undated_secondary_option_endpoint_pending":
                self.assertNotIn("service_date",r)
                self.assertNotIn("duration_min",r)
                self.assertGreater(r["published_option_duration_min"],0)
        caveat, = report["operational_caveats"]
        self.assertEqual(set(caveat["affected_pairs"]),{b for b,d in queue if d=="interlaken"})
        self.assertLessEqual(date.fromisoformat(caveat["from_date"]),date(2026,12,2))
        self.assertGreaterEqual(date.fromisoformat(caveat["through_date"]),date(2026,12,5))
        self.assertEqual(caveat["status"],"construction_notice_not_specific_service_cancellation")
        self.assertEqual(urlsplit(caveat["source_url"]).hostname,"news.sbb.ch")

    def test_belfort_connection_evidence_and_alternatives(self):
        prior = read("data43b_priority_acquisition_2026_12.json")
        report = read("data43c_belfort_connections_2026_12.json")
        originals = {key(r):r for r in prior["new_operator_candidates"] + prior["round2_operator_candidates"]
                     if r["destination_id"]=="belfort"}
        alternatives = report["alternative_samples"]
        connections = report["original_connections"]
        self.assertEqual(len(alternatives),len(originals))
        self.assertEqual(len(connections),len(originals))
        self.assertEqual({key(r) for r in alternatives},set(originals))
        self.assertEqual({key(r) for r in connections},set(originals))
        for r in connections:
            old = originals[key(r)]
            self.assertEqual(r["original_service_date"],old["service_date"])
            self.assertEqual(r["local_service"],old["legs"][-1]["service"])
            self.assertEqual(r["nominal_wait_min"],next(c["wait_min"] for c in old["connections"]
                             if c["relation"]=="same_site_not_same_stop"))
            self.assertIs(r["admission"],False)
        physical = report["physical_transfer_evidence"]
        self.assertIsNone(physical["official_minimum_transfer_min"])
        self.assertIs(physical["operational_transfer_verified"],False)
        self.assertEqual({urlsplit(s["url"]).hostname for s in physical["sources"]},
                         {"www.jura.ch","www.ter.sncf.com","ter-fiches-horaires.sncf.fr"})
        for r in alternatives:
            self.assertEqual(r["status"],"alternative_composed_same_named_stations_not_admitted")
            self.assertEqual(r["metric"],"constructed_station_to_station_elapsed")
            self.assertEqual(r["service_date"],"2026-12-02")
            legs = r["legs"]
            self.assertEqual(legs[0]["from"],originals[key(r)]["legs"][0]["from"])
            self.assertEqual(legs[-1]["to"],"Belfort-Ville")
            self.assertEqual(legs[-1]["from"],"Mulhouse")
            self.assertEqual(r["duration_min"],minute(legs[-1]["arrival"])-minute(legs[0]["departure"]))
            self.assertEqual(r["rail_service_changes"],len(legs)-1)
            self.assertEqual(len(r["connections"]),len(legs)-1)
            for leg in legs:
                self.assertEqual(leg["service_date"],r["service_date"])
                self.assertGreater(minute(leg["arrival"]),minute(leg["departure"]))
                self.assertEqual(urlsplit(leg["source_url"]).hostname,"www.sncf-connect.com")
                self.assertTrue(leg["locator"])
            for a,b,c in zip(legs,legs[1:],r["connections"]):
                self.assertEqual(a["to"],b["from"])
                self.assertEqual(c["station"],a["to"])
                self.assertEqual(c["wait_min"],minute(b["departure"])-minute(a["arrival"]))
                self.assertGreaterEqual(c["wait_min"],15)
                self.assertEqual(c["feasibility"],"unverified")
            for flag in ("admission","independently_confirmed","return_verified","valid_for_2027","raw_source_archived"):
                self.assertIs(r[flag],False)
        history = report["historical_complete_options"]
        self.assertEqual(len(history),len({key(r) for r in history}))
        self.assertTrue({key(r) for r in history} <= set(originals))
        for r in history:
            self.assertLess(date.fromisoformat(r["service_date"]),date(2026,12,1))
            self.assertEqual(r["duration_min"],minute(r["arrival"])-minute(r["departure"]))
            self.assertEqual(r["status"],"historical_published_complete_option_not_current_corroboration")
            self.assertIs(r["admission"],False)
            self.assertIs(r["raw_source_archived"],False)
        self.assertEqual(report["summary"],{"pairs_reviewed":len(originals),
            "physical_connections_supported":len(connections),"same_named_station_alternatives":len(alternatives),
            "historical_complete_options":len(history),"eligible_now":0,"promotions":0})
