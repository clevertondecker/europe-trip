"""DATA43B: evidence acquisition only, with DATA43A diagnostics and live scope."""
import copy
import hashlib
import json
import unittest
from datetime import date, time
from urllib.parse import urlsplit

from tools.audit_data40a_catalog import measure
from tools.transitous_batch import ROOT, prepare_catalog, inspect_batch, make_request, summarize
from tools.transitous_quality import diagnose_pair

AUDITS = ROOT / "docs/audits"


def load(name):
    return json.loads((AUDITS / name).read_text(encoding="utf-8"))


def minute(value):
    t = time.fromisoformat(value)
    if t.isoformat(timespec="minutes") != value or t.tzinfo is not None:
        raise ValueError("expected HH:MM")
    return t.hour * 60 + t.minute


ORIGINS = {"angers":"Angers Saint-Laud", "annecy":"Annecy", "le_mans":"Le Mans",
           "rennes":"Rennes", "luxembourg_city":"Luxembourg", "thionville":"Thionville",
           "baden_baden":"Baden-Baden", "saarbrucken":"Saarbrucken Hbf"}
DESTINATIONS = {"belfort":"Belfort Ville", "colmar":"Colmar", "obernai":"Obernai"}
MEROUX = ("Belfort - Montbeliard Tgv", "Meroux - Belfort-Montbéliard TGV")
PARIS_CONNECTIONS = {
    ("Paris - Montparnasse - Hall 1 & 2", "Paris - Gare De Lyon - Hall 1 & 2"),
    ("Paris - Montparnasse - Hall 1 & 2", "Paris Est"),
}


def key(row):
    return row["base_id"], row["destination_id"]


def acquisition_report(report, new, historical, transitous):
    """Classify acquisition against live catalog; cohorts may overlap, never add them."""
    priority = {d["id"] for d in report["destinations"] if d["priority"]}
    pairs = {key(r): r for r in report["pairs"] if r["destination_id"] in priority}
    bases = {b["id"]: b for b in report["bases"]}
    missing = {k for k, r in pairs.items() if not r["usable"]}
    cohorts = {"new_operator": set(new), "historical_recovered": set(historical),
               "transitous_unqualified": set(transitous)}
    if not set.union(*cohorts.values()) <= set(pairs):
        raise ValueError("candidate outside live priority scope")
    def split(keys):
        return {"total":len(keys), "missing_count":len(keys & missing),
                "already_usable_count":len(keys - missing),
                "missing_pairs":sorted(keys & missing),
                "already_usable_pairs":sorted(keys - missing)}
    queue = sorted(missing, key=lambda k:(bases[k[0]]["usable"]/bases[k[0]]["total"], k))
    union = set.union(*cohorts.values())
    return {"pending":len(missing), "queue":queue, "baseline":report["priority_destinations"],
            "cohorts":{name:split(keys) for name, keys in cohorts.items()},
            "unique_all_cohorts":split(union),
            "missing_without_new_operator_candidate":len(missing - cohorts["new_operator"]),
            "per_base":[{"base_id":b, "global_usable":bases[b]["usable"], "global_total":bases[b]["total"],
                         "priority_missing":sum(k[0]==b for k in missing),
                         "new_operator":split({k for k in cohorts["new_operator"] if k[0]==b}),
                         "historical_recovered":split({k for k in cohorts["historical_recovered"] if k[0]==b}),
                         "transitous_unqualified":split({k for k in cohorts["transitous_unqualified"] if k[0]==b})}
                        for b in sorted(bases,key=lambda b:(bases[b]["usable"]/bases[b]["total"],b))],
            "promotion_count":0}


class Data43bAcquisitionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = load("data43b_priority_acquisition_2026_12.json")

    def operator_rows(self):
        return self.manifest["new_operator_candidates"] + self.manifest["round2_operator_candidates"]

    def assert_candidate(self, r):
        contract = self.manifest["review_contract"]
        self.assertEqual(r["status"],"candidate_composite_not_admitted")
        self.assertEqual(r["metric"],"constructed_station_to_station_elapsed")
        self.assertEqual(r["transfer_metric"],"rail_service_changes_not_multimodal_transfers")
        self.assertEqual(r["connection_verification"],"unverified")
        for flag in ("admission","valid_for_2027","return_verified"):
            self.assertIs(r[flag],False)
        service_date = date.fromisoformat(r["service_date"])
        self.assertEqual(service_date.isoformat(),r["service_date"])
        checked = date.fromisoformat(r["checked_at"])
        self.assertEqual(checked.isoformat(),r["checked_at"])
        self.assertGreaterEqual(service_date,checked)
        self.assertEqual(r["capture_origin"],"indexed_dated_table_same_day" if service_date==checked else "indexed_dated_table_future_day")
        legs = r["legs"]
        self.assertGreaterEqual(len(legs),2)
        self.assertEqual(legs[0]["from"],ORIGINS[r["base_id"]])
        self.assertEqual(legs[-1]["to"],DESTINATIONS[r["destination_id"]])
        contexts = {c["url"]:c for c in r["source_contexts"]}
        self.assertEqual(len(contexts),len(r["source_contexts"]))
        self.assertEqual(set(contexts),{l["source_url"] for l in legs})
        self.assertIn(r["source_url"],contexts)
        for c in contexts.values():
            u = urlsplit(c["url"])
            self.assertEqual(u.scheme,"https")
            self.assertIn(u.hostname,{"www.sncf-connect.com","ter-fiches-horaires.sncf.fr"})
            self.assertEqual(c["checked_at"],r["checked_at"])
            self.assertEqual(c["evidence_status"],"reported_observation_no_archived_source_snapshot")
            self.assertIsNone(c["archived_snapshot"])
            self.assertIsNone(c["snapshot_sha256"])
            if c["kind"]=="operator_dated_table":
                self.assertEqual(c["table_date"],r["service_date"])
                self.assertEqual(u.hostname,"www.sncf-connect.com")
            else:
                self.assertEqual(c["kind"],"official_published_timetable")
                self.assertEqual(u.hostname,"ter-fiches-horaires.sncf.fr")
                self.assertEqual(c["calendar"],"daily")
                self.assertIs(c["visual_review"],True)
                self.assertIn(c["page"],(1,2))
                self.assertLessEqual(date.fromisoformat(c["valid_from"]),service_date)
                self.assertLessEqual(service_date,date.fromisoformat(c["valid_until"]))
        for l in legs:
            self.assertTrue(all(isinstance(l[k],str) and l[k].strip() for k in ("service","from","to")))
            self.assertNotEqual(l["from"],l["to"])
            self.assertGreater(minute(l["arrival"]),minute(l["departure"]))
        waits = [minute(b["departure"])-minute(a["arrival"]) for a,b in zip(legs,legs[1:])]
        self.assertEqual(waits,r["connection_waits_min"])
        self.assertEqual(r["duration_min"],minute(legs[-1]["arrival"])-minute(legs[0]["departure"]))
        self.assertEqual(r["transfers"],len(legs)-1)
        self.assertEqual(len(r["connections"]),len(waits))
        for a,b,w,c in zip(legs,legs[1:],waits,r["connections"]):
            endpoints = (a["to"],b["from"])
            self.assertEqual((c["from"],c["to"],c["wait_min"]),(*endpoints,w))
            self.assertEqual(c["feasibility"],"unverified")
            self.assertGreaterEqual(w,contract["connection_minimum_minutes"])
            if endpoints[0]==endpoints[1]:
                self.assertEqual(c["relation"],"same_named_station")
            elif endpoints==MEROUX:
                self.assertEqual(c["relation"],"same_site_not_same_stop")
                self.assertGreaterEqual(w,contract["meroux_minimum_minutes"])
            else:
                self.assertIn(endpoints,PARIS_CONNECTIONS)
                self.assertEqual(c["relation"],"cross_station_not_timed")
        if "last_mile" in r:
            last = r["last_mile"]
            self.assertEqual(r["station_sample_minutes"],minute(legs[-2]["arrival"])-minute(legs[0]["departure"]))
            self.assertEqual(waits[-1],last["nominal_wait_min"])
            self.assertEqual(r["connections"][-1]["relation"],last["endpoint_relation"])
            self.assertEqual(legs[-1]["source_url"],last["source_url"])
            ctx = contexts[last["source_url"]]
            for field in ("page","calendar","valid_from","valid_until","visual_review"):
                self.assertEqual(ctx[field],last[field])

    def test_operator_compositions(self):
        self.assertEqual(self.manifest["schema_version"],2)
        contract = self.manifest["review_contract"]
        self.assertEqual(contract["connection_minimum_minutes"],15)
        self.assertEqual(contract["meroux_minimum_minutes"],20)
        self.assertEqual(contract["threshold_semantics"],"review_heuristic_not_verified_connection")
        rows = self.operator_rows()
        self.assertEqual(len(rows),len({key(r) for r in rows}))
        self.assertEqual(len(self.manifest["round2_operator_candidates"]),self.manifest["round2_research"]["new_candidate_pairs"])
        self.assertEqual(self.manifest["round2_research"]["new_transitous_requests"],0)
        self.assertEqual(self.manifest["round2_research"]["promotion_count"],0)
        for r in rows:
            with self.subTest(pair=key(r)):
                self.assert_candidate(r)

    def test_invalid_compositions_are_rejected(self):
        row = next(r for r in self.operator_rows() if r["base_id"]=="angers")
        mutations = [
            lambda r:r["legs"][0].update(from_="fake", **{"from":"wrong origin"}),
            lambda r:r["source_contexts"][0].update(table_date="2026-11-30"),
            lambda r:r["source_contexts"][0].update(snapshot_sha256="fake"),
            lambda r:r["connections"][0].update(relation="same_named_station"),
            lambda r:r["connections"][0].update(feasibility="verified"),
            lambda r:r.update(admission=True),
            lambda r:r["legs"][1].update(departure="13:23"),
        ]
        for mutate in mutations:
            bad = copy.deepcopy(row)
            mutate(bad)
            with self.assertRaises(AssertionError):
                self.assert_candidate(bad)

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

    def test_current_priority_queue_and_candidate_scope(self):
        report = measure()
        record = self.manifest["transitous"]
        plan = prepare_catalog(record["query_time"],11)
        req = next(r for r in plan["requests"] if r["base_id"]==record["base_id"])
        transitous = {(record["base_id"],d["id"]) for d in req["destinations"]}
        self.assertEqual(len(transitous),record["destination_count"])
        new = {key(r) for r in self.operator_rows()}
        recovered = {key(r) for r in self.manifest["recovered_historical_candidates"]}
        result = acquisition_report(report,new,recovered,transitous)
        self.assertEqual(result["pending"],report["priority_destinations"]["total"]-report["priority_destinations"]["usable"])
        self.assertEqual(len(result["queue"]),result["pending"])
        self.assertEqual(sum(b["priority_missing"] for b in result["per_base"]),result["pending"])
        for cohort in result["cohorts"].values():
            self.assertEqual(cohort["total"],cohort["missing_count"]+cohort["already_usable_count"])
            self.assertFalse(set(map(tuple,cohort["missing_pairs"])) & set(map(tuple,cohort["already_usable_pairs"])))
        self.assertEqual(sum(b["new_operator"]["missing_count"] for b in result["per_base"]),result["cohorts"]["new_operator"]["missing_count"])
        self.assertEqual(result["promotion_count"],0)
        print("DATA43B_QUEUE",json.dumps(result,ensure_ascii=False))

    def test_acquisition_scope_distinguishes_overlap_and_existing(self):
        a,b,c = ("a","x"),("a","y"),("b","x")
        report = {"destinations":[{"id":"x","priority":True},{"id":"y","priority":True}],
                  "pairs":[{"base_id":k[0],"destination_id":k[1],"usable":k==b} for k in (a,b,c)],
                  "bases":[{"id":"a","usable":1,"total":3},{"id":"b","usable":0,"total":3}],
                  "priority_destinations":{"total":3,"usable":1}}
        result = acquisition_report(report,{a,b},{a},{a,c})
        self.assertEqual(result["queue"],[c,a])
        self.assertEqual(result["cohorts"]["new_operator"]["missing_count"],1)
        self.assertEqual(result["cohorts"]["new_operator"]["already_usable_count"],1)
        self.assertEqual(result["unique_all_cohorts"]["total"],3)
        self.assertEqual(result["unique_all_cohorts"]["missing_count"],2)
        self.assertEqual(result["missing_without_new_operator_candidate"],1)
        with self.assertRaisesRegex(ValueError,"outside live priority scope"):
            acquisition_report(report,{("b","y")},set(),set())

    def test_documentary_recheck_preserves_candidate_dates_and_scope(self):
        audit = load("data43b_documentary_recheck_2026_12.json")
        originals = {key(r):r for r in self.operator_rows()}
        observed = audit["operator_candidates"]
        self.assertEqual(len(observed),len(originals))
        self.assertEqual({key(r) for r in observed},set(originals))
        for r in observed:
            original = originals[key(r)]
            self.assertEqual(r["original_service_date"],original["service_date"])
            self.assertEqual(r["duration_min"],original["duration_min"])
            self.assertEqual(r["observed_service_date"],"2026-12-02")
            expected = "scheduled_legs_reobserved_same_date" if r["original_service_date"]==r["observed_service_date"] else "matching_schedule_on_different_date"
            self.assertEqual(r["status"],expected)
            self.assertEqual(len(r["legs"]),len(original["legs"]))
            for leg, old in zip(r["legs"],original["legs"]):
                for field in ("service","from","to","departure","arrival","source_url"):
                    self.assertEqual(leg[field],old[field])
                self.assertEqual(leg["observed_date"],r["observed_service_date"])
                self.assertIs(leg["source_snapshot_archived"],False)
            self.assertEqual(len(r["connections"]),len(original["connections"]))
            for connection, old in zip(r["connections"],original["connections"]):
                for field in ("from","to","wait_min","relation"):
                    self.assertEqual(connection[field],old[field])
                self.assertEqual(connection["feasibility"],"unverified")
                if connection["metro_approx_min"] is not None:
                    self.assertEqual(connection["nominal_residual_min"],connection["wait_min"]-connection["metro_approx_min"])
        remaining = audit["remaining_candidates"]
        self.assertEqual(len(remaining),len({key(r) for r in remaining}))
        self.assertFalse(set(originals) & {key(r) for r in remaining})
        self.assertTrue({key(r) for r in self.manifest["recovered_historical_candidates"]} <= {key(r) for r in remaining})
        summary = audit["summary"]
        self.assertEqual(summary["missing_pairs_reviewed"],len(observed)+len(remaining))
        self.assertEqual(summary["exact_date_scheduled_legs"],sum(r["original_service_date"]==r["observed_service_date"] for r in observed))
        self.assertEqual(summary["different_date_matching_scheduled_legs"],sum(r["original_service_date"]!=r["observed_service_date"] for r in observed))
        self.assertEqual(summary["partial_corridor_only"],len(remaining))
        for r in observed+remaining:
            for flag in ("admission","independently_confirmed","return_verified","valid_for_2027"):
                self.assertIs(r[flag],False)
        self.assertEqual(summary["full_independently_confirmed"],0)
        self.assertEqual(summary["promotion_count"],0)

    def test_followup_alternatives_and_eligibility_no_promotion(self):
        followup = load("data43b_followup_eligibility_2026_12.json")
        previous = load("data43b_documentary_recheck_2026_12.json")
        alternatives = followup["alternative_samples"]
        partial = followup["remaining_partial"]
        expected = {key(r) for r in previous["remaining_candidates"]}
        keys = [key(r) for r in alternatives+partial]
        self.assertEqual(len(keys),len(set(keys)))
        self.assertEqual(set(keys),expected)
        originals = {key(r):r for r in previous["operator_candidates"]}
        eligibility = followup["eligibility_review"]
        self.assertEqual(len(eligibility),len(originals))
        self.assertEqual({key(r) for r in eligibility},set(originals))
        self.assertTrue(all(r["eligible_now"] is False and r["reasons"] for r in eligibility))
        for r in alternatives:
            self.assertEqual(r["service_date"],"2026-12-02")
            self.assertEqual(r["status"],"alternative_composed_scheduled_legs_not_admitted")
            legs = r["legs"]
            self.assertEqual(legs[-1]["to"],"Interlaken West")
            self.assertEqual(r["duration_min"],minute(legs[-1]["arrival"])-minute(legs[0]["departure"]))
            self.assertEqual(r["rail_service_changes"],len(legs)-1)
            self.assertEqual(len(r["connections"]),len(legs)-1)
            for l in legs:
                self.assertGreater(minute(l["arrival"]),minute(l["departure"]))
                self.assertTrue(l["sources"])
                for source in l["sources"]:
                    self.assertEqual(urlsplit(source["url"]).scheme,"https")
                    if source["kind"]=="dated_operator_table":
                        self.assertEqual(source["service_date"],r["service_date"])
                    else:
                        self.assertEqual(source["kind"],"annual_timetable_2026")
                        self.assertIs(source["visual_review"],True)
            for a,b,c in zip(legs,legs[1:],r["connections"]):
                self.assertEqual(a["to"],b["from"])
                self.assertEqual(c["station"],a["to"])
                self.assertEqual(c["wait_min"],minute(b["departure"])-minute(a["arrival"]))
                self.assertGreaterEqual(c["wait_min"],15)
                self.assertEqual(c["feasibility"],"unverified")
            for flag in ("admission","independently_confirmed","return_verified","valid_for_2027"):
                self.assertIs(r[flag],False)
        self.assertTrue(all(r["admission"] is False for r in partial))
        summary = followup["summary"]
        self.assertEqual(summary["partial_pairs_reviewed"],len(keys))
        self.assertEqual(summary["alternative_compositions"],len(alternatives))
        self.assertEqual(summary["remaining_without_complete_composition"],len(partial))
        self.assertEqual(summary["operator_candidates_reviewed"],len(eligibility))
        self.assertEqual(summary["eligible_now"],0)
        self.assertEqual(summary["promotions"],0)
