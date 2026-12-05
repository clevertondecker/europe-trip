"""REC11E: bounded recovery against the actual REC10 projection."""
import json
import unittest
from datetime import time

from rec06_base_research_model import validate_research
from tools.audit_rec11_evidence import read, frozen_overlay
from test_data37_reconciliation import projection_context, totals
from test_data39_documentary_recovery import pair_sets
from test_rec11d_pilots import KEYS as REC11D_KEYS
from base_recommendation_model import recommend_bases
from recommendation_scope_model import confirm_scope
from ux502_destination_interests_model import empty_interests, set_interest


class Rec11eRecoveryTest(unittest.TestCase):
    def test_actual_delta(self):
        manifest = read("rec11e_blocked_recovery_2026_11.json")
        ids = read("data39a_documentary_recovery_2026_11.json")["scope"]
        calculate, _, _, discovery, research = projection_context(ids)
        # DATA40A froze the exact post-REC11E catalog before DATA40B/C.
        # Historical deltas must not depend on future live additions.
        old = frozen_overlay()
        live = validate_research(read("data40a_rec06_snapshot_2026_11.json"))
        old["by_pair"].update({key: live["by_pair"][key] for key in REC11D_KEYS})
        decisions = {(r["base_id"], r["destination_id"]): r for r in manifest["decisions"]}
        self.assertEqual(len(decisions), len(manifest["decisions"]))
        self.assertEqual(len(decisions), 22)
        self.assertTrue(all(r["status"] in ("reviewed_pending", "promoted_new_dated_minimum", "promoted_published_integral_option")
                            and r["reason"] and r["source_url"] and r["access"]
                            for r in decisions.values()))
        changes = {k:r for k,r in decisions.items() if r["status"].startswith("promoted_")}
        self.assertEqual(set(changes), {("annecy","basel"),("annecy","strasbourg"),("freiburg","obernai")})
        # REC11E measures its historical 11-destination basket, not live expansions.
        self.assertEqual({k:v for k,v in live["by_pair"].items() if k not in changes and k[1] in ids},
                         {k:v for k,v in old["by_pair"].items() if k not in changes and k[1] in ids})
        self.assertEqual(live["housing"], old["housing"])
        self.assertEqual(live["urban"], old["urban"])
        for key, decision in changes.items():
            prior, row = old["by_pair"][key], live["by_pair"][key]
            if decision["status"] == "promoted_new_dated_minimum":
                self.assertEqual(prior["capture_origin"], "cache")
                self.assertEqual(prior["capture_review"], "not_reproduced")
                self.assertEqual(row["capture_origin"], "live")
                self.assertEqual(row["capture_review"], "current_table")
                self.assertNotEqual(row["service_date"], prior["service_date"])
                self.assertEqual(row["kind"], "official_dated_rail")
            else:
                self.assertEqual(prior["mode"], "noncomparable")
                self.assertEqual(row["kind"], "secondary_complete_option")
                self.assertEqual(row["mode"], "multimodal")
                self.assertIsNone(row["service_date"])
                self.assertIsNone(row["average_min"])
            self.assertFalse(row.get("source_crosscheck"))
            self.assertFalse(row["return_verified"] or row["valid_for_2027"])
            self.assertEqual((row["source_url"],row["service_date"],row["duration_min"],row["average_min"]),
                (decision["source_url"],decision["service_date"],decision["duration_min"],decision["average_min"]))
            legs = decision["legs"]
            sample = row["service_sample"]
            self.assertEqual((legs[0][2],legs[-1][4]),(sample["departure_local"],sample["arrival_local"]))
            self.assertEqual(len(legs)-1,sample["transfers"])
            self.assertEqual(legs[0][1], row["origin_station"])
            self.assertEqual(legs[-1][3], row["destination_station"])
            self.assertTrue(all(leg[0] for leg in legs))
            def minute(clock):
                t = time.fromisoformat(clock)
                return t.hour*60+t.minute
            self.assertEqual(minute(legs[-1][4])-minute(legs[0][2]),row["duration_min"])
            self.assertTrue(all(minute(leg[4]) > minute(leg[2]) for leg in legs))
            # Named station complexes in the VCD table; do not equate arbitrary city stops.
            aliases = {"Breisach ZOB":"Breisach Bahnhof", "Colmar Gare SNCF":"Colmar"}
            self.assertTrue(all(aliases.get(a[3],a[3]) == aliases.get(b[1],b[1])
                                for a,b in zip(legs,legs[1:])))
            self.assertEqual([minute(b[2])-minute(a[4]) for a,b in zip(legs,legs[1:])],
                             decision["transfer_wait_min"])
        for mandatory in (False, True):
            if mandatory:
                wishes = empty_interests()
                for d in ids:
                    wishes = set_interest(wishes,d,"must_visit" if d=="paris" else "interested",discovery)
                scope = confirm_scope(wishes,ids,discovery)
                def project(overlay):
                    result = recommend_bases(wishes,scope,discovery=discovery,research=research,
                                             projection_options={"rec06_overlay":overlay})
                    return {c["base_id"]:c for c in result["candidates"]}
            else:
                project = calculate
            before, after = project(old), project(live)
            self.assertEqual(totals(before), {"documented":252,"assessed":241})
            self.assertEqual(totals(after), manifest["expected_totals"])
            a,b = pair_sets(before,ids),pair_sets(after,ids)
            blocked = {(base,d): band for base,city in before.items()
                       for band in ("disputed", "inconclusive", "partial")
                       for d in city["qualification"]["practical_bands"][band]}
            self.assertEqual(blocked, {key:r["previous_outcome"] for key,r in decisions.items()})
            self.assertEqual(b["assessed"]-a["assessed"],set(changes))
            self.assertFalse(a["assessed"]-b["assessed"])
            self.assertEqual(b["documented"]-a["documented"],{("freiburg","obernai")})
            self.assertFalse(a["documented"]-b["documented"])
            for base, city in after.items():
                for d, cell in city["evidence"].items():
                    if (base,d) not in changes:
                        self.assertEqual(cell,before[base]["evidence"][d])
                if base not in {k[0] for k in changes}:
                    self.assertEqual(city["qualification"],before[base]["qualification"])
            for base,d in changes:
                q = after[base]["qualification"]
                cell = after[base]["evidence"][d]
                if changes[base,d]["status"] == "promoted_new_dated_minimum":
                    self.assertIn(d,q["rail_ids"])
                    self.assertEqual(cell["display_min"],changes[base,d]["duration_min"])
                else:
                    self.assertNotIn(d,q["rail_ids"])
                    self.assertEqual(q["integral_other_minutes"][d],changes[base,d]["duration_min"])
                    self.assertIsNone(cell["fastest_min"])
            impact = {}
            for base in sorted({k[0] for k in changes}):
                q0,q1 = before[base]["qualification"],after[base]["qualification"]
                impact[base] = {k:[q0[k],q1[k]] for k in
                          ("category","assessed","assessed_weighted","near_scope","must_pending_ids")}
            print("REC11E_IMPACT",json.dumps({"paris_mandatory":mandatory,"before":totals(before),
                "after":totals(after),"cities":impact},sort_keys=True))
