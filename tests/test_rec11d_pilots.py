"""REC11D: exercise retained evidence and actual REC10 projection."""
import json
import unittest
from copy import deepcopy
from datetime import time

from rec06_base_research_model import load_rec06, validate_official_multimodal, _multimodal_evidence
from rec11_evidence_model import classify_evidence, evidence_purposes
from tools.audit_rec11_evidence import frozen_overlay, read
from test_data37_reconciliation import projection_context, totals
from test_data39_documentary_recovery import pair_sets
from base_recommendation_model import recommend_bases
from recommendation_scope_model import confirm_scope
from ux502_destination_interests_model import empty_interests, set_interest

KEYS = {("offenburg", "haut_koenigsbourg"): 140,
        ("saint_louis", "haut_koenigsbourg"): 113,
        ("saverne", "haut_koenigsbourg"): 131}


class Rec11dPilotTest(unittest.TestCase):
    def test_recovered_samples_match_canonical_historical_manifest(self):
        historical = read("data39b_fifth_scan_2026_11.json")
        proof = _multimodal_evidence()
        self.assertEqual(proof["unresolved_pairs"], [])
        self.assertEqual(proof["historical_artifact_id"], historical["castle_reviews"][0]["artifact_id"])
        self.assertEqual({(j["base_id"],j["destination_id"]) for j in proof["journeys"]}, set(KEYS))
        by_trip = {l["trip_id"]:l for l in proof["legs"]}
        def seconds(clock):
            t = time.fromisoformat(clock)
            return t.hour * 3600 + t.minute * 60 + t.second
        for old in historical["castle_reviews"]:
            key = old["base_id"], old["destination_id"]
            row = next(j for j in proof["journeys"] if (j["base_id"],j["destination_id"]) == key)
            self.assertEqual(row["trip_ids"], [l["trip_id"] for l in old["legs"]])
            self.assertEqual([c["wait_seconds"] for c in row["connections"]], old["transfer_wait_seconds"])
            for original in old["legs"]:
                leg = by_trip[original["trip_id"]]
                self.assertEqual({k:leg[k] for k in ("route_id","service_id","route_short_name")},
                                 {k:original[k] for k in ("route_id","service_id","route_short_name")})
                for side, clock in (("origin","departure"),("destination","arrival")):
                    self.assertEqual(leg[side]["stop_id"], original[side+"_stop_id"])
                    self.assertEqual(leg[side]["stop_sequence"], original[side+"_stop_sequence"])
                    self.assertEqual(seconds(leg[side][clock+"_time"]), original[clock+"_seconds"])

    def test_evidence_contract_and_invalid_variants(self):
        overlay = load_rec06()
        proof = _multimodal_evidence()
        for key, duration in KEYS.items():
            row = overlay["by_pair"][key]
            self.assertEqual(row["duration_min"], duration)
            validate_official_multimodal(row, proof)
            self.assertFalse(row["return_verified"] or row["valid_for_2027"])
        row = overlay["by_pair"]["offenburg", "haut_koenigsbourg"]
        for change in ("cancel", "pickup", "dropoff", "time", "identity", "reverse",
                       "forbidden", "short_wait", "endpoint", "missing_journey"):
            with self.subTest(change=change):
                bad = deepcopy(proof)
                journey = next(j for j in bad["journeys"] if j["base_id"] == row["base_id"])
                leg = next(l for l in bad["legs"] if l["trip_id"] == journey["trip_ids"][0])
                if change == "cancel":
                    bad["service_exceptions"].append({"service_id": leg["service_id"],
                        "date": "20261205", "exception_type": "2"})
                elif change == "pickup":
                    leg["origin"]["pickup_type"] = "1"
                elif change == "dropoff":
                    leg["destination"]["drop_off_type"] = "1"
                elif change == "time":
                    leg["origin"]["departure_time"] = "10:36:00"
                elif change == "identity":
                    leg["service_id"] = "unlisted-service"
                elif change == "reverse":
                    rule = bad["transfer_rules"][0]
                    rule["from_stop_id"], rule["to_stop_id"] = rule["to_stop_id"], rule["from_stop_id"]
                elif change == "forbidden":
                    bad["transfer_rules"][0]["transfer_type"] = "3"
                elif change == "short_wait":
                    journey["connections"][-1]["minimum_seconds"] = 1800
                elif change == "endpoint":
                    next(s for s in bad["stops"] if s["stop_id"] == leg["origin"]["stop_id"])["label"] = "other"
                else:
                    bad["journeys"].remove(journey)
                with self.assertRaises(ValueError):
                    validate_official_multimodal(row, bad)

    def test_live_delta_and_recommendation_impact(self):
        ids = read("data39a_documentary_recovery_2026_11.json")["scope"]
        calculate, _, _, discovery, research = projection_context(ids)
        old = frozen_overlay()
        live = load_rec06()
        # Measure REC11D alone; later research rounds have their own live delta tests.
        new = deepcopy(old)
        new["by_pair"].update({key: live["by_pair"][key] for key in KEYS})
        self.assertEqual({k:v for k,v in old["by_pair"].items() if k not in KEYS},
                         {k:v for k,v in new["by_pair"].items() if k not in KEYS})
        self.assertEqual(old["housing"], new["housing"])
        self.assertEqual(old["urban"], new["urban"])
        for mandatory in (False, True):
            if mandatory:
                wishes = empty_interests()
                for d in ids:
                    wishes = set_interest(wishes, d, "must_visit" if d == "paris" else "interested", discovery)
                scope = confirm_scope(wishes, ids, discovery)
                def project(overlay):
                    result = recommend_bases(wishes, scope, discovery=discovery, research=research,
                                               projection_options={"rec06_overlay":overlay})
                    return {c["base_id"]:c for c in result["candidates"]}
            else:
                project = calculate
            before, after = project(old), project(new)
            self.assertEqual(totals(before), {"documented":249, "assessed":238})
            self.assertEqual(totals(after), {"documented":252, "assessed":241})
            a,b = pair_sets(before, ids), pair_sets(after, ids)
            for metric in ("documented","assessed"):
                self.assertEqual(b[metric]-a[metric], set(KEYS))
                self.assertFalse(a[metric]-b[metric])
            impact = {}
            for base, city in after.items():
                prior = before[base]
                for d, cell in city["evidence"].items():
                    if (base,d) not in KEYS:
                        self.assertEqual(cell, prior["evidence"][d])
                q, old_q = city["qualification"], prior["qualification"]
                if (base,"haut_koenigsbourg") not in KEYS:
                    self.assertEqual(q, old_q)
                    continue
                d = "haut_koenigsbourg"
                self.assertEqual(q["integral_other_minutes"][d], KEYS[base,d])
                self.assertNotIn(d, q["rail_ids"])
                self.assertIsNone(city["evidence"][d]["fastest_min"])
                item = classify_evidence(city["evidence"][d], q, d)
                self.assertEqual(item["level"], "B")
                self.assertEqual(evidence_purposes(item), {"indicative_planning":True, "rail_service_sample":False})
                impact[base] = {k:[old_q[k],q[k]] for k in ("category","assessed","assessed_weighted","near_scope","must_pending_ids")}
            print("REC11D_IMPACT", json.dumps({"paris_mandatory":mandatory,"before":totals(before),
                  "after":totals(after),"cities":impact}, sort_keys=True))
