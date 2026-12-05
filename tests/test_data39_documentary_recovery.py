import json
import unittest
from collections import Counter
from pathlib import Path
from copy import deepcopy
from datetime import time

from rec06_base_research_model import validate_research, _validate_source_crosscheck
from tools.audit_rec11_evidence import frozen_overlay
from test_data37_reconciliation import projection_context, totals
from ux87_inline_base_comparison_ui import project_inline_comparison

AUDITS = Path(__file__).resolve().parents[1] / "docs/audits"


def pair_sets(candidates, destination_ids):
    assessed, documented = set(), set()
    for b, city in candidates.items():
        q = city["qualification"]
        assessed.update((b, d) for d in set(q["rail_ids"]) | set(q["local_ids"]) | set(q["integral_other_minutes"]))
        documented.update((b, d) for d in set(destination_ids) - set(q["gap_ids"]))
    return {"assessed": assessed, "documented": documented}


class Data39DocumentaryRecoveryTest(unittest.TestCase):
    def test_frozen_data39a_delta_and_no_regression(self):
        audit = json.loads((AUDITS / "data39a_documentary_recovery_2026_11.json").read_text())
        snapshot = validate_research(json.loads((AUDITS / "data37_rec06_snapshot_2026_11.json").read_text()))
        live = frozen_overlay()
        changes = {(p["base_id"], p["destination_id"]): p for p in audit["promotions"]}
        self.assertEqual(len(changes), len(audit["promotions"]))
        self.assertEqual(set(live["by_pair"]), set(snapshot["by_pair"]) | set(changes))
        self.assertEqual({k:v for k,v in live["by_pair"].items() if k not in changes},
                         {k:v for k,v in snapshot["by_pair"].items() if k not in changes})
        self.assertEqual(live["housing"], snapshot["housing"])
        self.assertEqual(live["urban"], snapshot["urban"])
        calculate, wishes, scope, discovery, research = projection_context(audit["scope"])
        before, after = calculate(snapshot), calculate(live)
        self.assertEqual(set(before), set(after))
        self.assertEqual(len(after)*len(audit["scope"]), audit["baseline"]["denominator"])
        self.assertEqual(totals(before), {k:audit["baseline"][k] for k in ("documented","assessed")})
        self.assertEqual(totals(after), {k:audit["expected_totals"][k] for k in ("documented","assessed")})
        old_sets, new_sets = (pair_sets(x, audit["scope"]) for x in (before, after))
        for metric in ("documented", "assessed"):
            self.assertEqual(len(old_sets[metric]), totals(before)[metric])
            self.assertEqual(len(new_sets[metric]), totals(after)[metric])
            expected_gains = {key for key, item in changes.items() if item["expected_"+metric+"_gain"] == 1}
            self.assertEqual(new_sets[metric] - old_sets[metric], expected_gains)
            self.assertEqual(old_sets[metric] - new_sets[metric], set())
            self.assertTrue(all(item["expected_"+metric+"_gain"] in (0,1) for item in changes.values()))
        for b, city in before.items():
            for d, cell in city["evidence"].items():
                if (b,d) not in changes:
                    self.assertEqual(cell, after[b]["evidence"][d], (b,d))
            if not any(key[0] == b for key in changes):
                self.assertEqual(city["qualification"], after[b]["qualification"], b)
        for (b,d), change in changes.items():
            self.assertEqual(snapshot["by_pair"].get((b,d)), change["original_record"])
            row = live["by_pair"][b,d]
            self.assertEqual(row, change["record"])
            cell = after[b]["evidence"][d]
            q = after[b]["qualification"]
            self.assertEqual(cell["rec06_reference"], row)
            self.assertIs(row["valid_for_2027"], False)
            self.assertIs(row["return_verified"], False)
            if row["mode"] == "multimodal":
                self.assertNotIn(d, q["rail_ids"])
                self.assertEqual(q["integral_other_minutes"][d], row["duration_min"])
                self.assertIsNone(cell["fastest_min"])
            elif row["mode"] == "rail":
                self.assertIn(d, q["rail_ids"])
                self.assertNotIn(d, q["integral_other_minutes"])
                self.assertEqual(cell["display_min"], row["duration_min"])
                if row["kind"] == "official_dated_rail_service":
                    self.assertIsNone(cell["fastest_min"])
            else:
                self.fail("Inconclusive evidence cannot be promoted")
            # Pending crosscheck must never create a usable option.
            pending = deepcopy(live)
            pending["by_pair"][b,d]["source_crosscheck"]["status"] = "pending"
            pending_q = calculate(pending)[b]["qualification"]
            self.assertNotIn(d, pending_q["integral_other_minutes"])
            if change["expected_assessed_gain"] == 1:
                self.assertNotIn(d, pending_q["rail_ids"])
            comparison_base = next(base for base in sorted(after) if base != b)
            p = project_inline_comparison(wishes,scope,[b, comparison_base],
                                          discovery=discovery,research=research,rec06_overlay=live)
            self.assertEqual(p["cells"][b,d], cell)
        print("DATA39_FROZEN_RESULT", json.dumps({"denominator":374,**totals(after)}))
        gained = new_sets["assessed"] - old_sets["assessed"]
        print("DATA39_GAIN", json.dumps({"pairs":sorted(gained),
            "by_base":dict(Counter(b for b,d in gained)), "by_destination":dict(Counter(d for b,d in gained))}))

    def test_inventory_and_negative_crosscheck(self):
        audit = json.loads((AUDITS / "data39a_documentary_recovery_2026_11.json").read_text())
        prior = json.loads((AUDITS / "data38_sample_comparison_2026_11.json").read_text())
        old = {tuple(x["pair"]):x for x in prior["deltas"]}
        inventory = {(r["base_id"],r["destination_id"]):r for r in audit["inventory"]}
        self.assertEqual(set(inventory), set(old))
        self.assertEqual(len(inventory), len(audit["inventory"]))
        changes = {(r["base_id"],r["destination_id"]):r for r in audit["promotions"]}
        self.assertEqual(len(changes),len(audit["promotions"]))
        self.assertEqual({k for k,r in inventory.items() if r["status"].startswith("promoted_")}, set(changes))
        self.assertEqual(sum(r["reviewed_pairs"] for r in audit["rounds"]), len(inventory))
        self.assertEqual(sum(r["promotion_count"] for r in audit["rounds"]), len(changes))
        self.assertFalse(any(r["status"] == "awaiting_new_external_review" for r in inventory.values()))
        self.assertEqual(sum(r.get("review_round") == 2 for r in inventory.values()), 19)
        for key, item in inventory.items():
            self.assertTrue(item["sources"], key)
            self.assertEqual(item["previous_samples"],old[key]["samples"])
            self.assertEqual(item["previous_05_dec_min"],old[key]["original_min"])
        for item in audit["promotions"]:
            row = item["record"]
            _validate_source_crosscheck(row)
            for updates in ({"capture_origin":"historical_cache"},{"destination_station":"Freiburg airport"},
                            {"duration_min":row["duration_min"]-1},{"feed_relation":"unknown"},
                            {"mode":"rail" if row["mode"]=="multimodal" else "multimodal"}):
                bad = deepcopy(row)
                for observation in bad["source_crosscheck"]["observations"][1:]:
                    observation.update(updates)
                with self.assertRaises(ValueError):
                    _validate_source_crosscheck(bad)
            bad = deepcopy(row)
            bad["source_crosscheck"]["concordance"] = "same_duration_independent_source"
            for observation in bad["source_crosscheck"]["observations"][1:]:
                observation["feed_relation"]="same_operator_feed"
            with self.assertRaises(ValueError):
                _validate_source_crosscheck(bad)

    def test_luxembourg_coach_provenance(self):
        audit = json.loads((AUDITS / "data39a_documentary_recovery_2026_11.json").read_text())
        item = next(r for r in audit["inventory"] if (r["base_id"],r["destination_id"]) == ("luxembourg_city","freiburg"))
        row = next(r["record"] for r in audit["promotions"] if (r["base_id"],r["destination_id"]) == ("luxembourg_city","freiburg"))
        evidence = item["structured_evidence"]
        bus = evidence["busmaps"]
        other = row["source_crosscheck"]["observations"][1]
        def minutes(s):
            t = time.fromisoformat(s)
            return t.hour*60+t.minute
        self.assertEqual(bus["selected_service_date"], other["service_date"])
        self.assertEqual(bus["last_updated"], bus["checked_at"])
        self.assertEqual(bus["source_url"],other["source_url"])
        self.assertEqual(bus["route_id"],other["service_id"])
        self.assertEqual(bus["feed_attribution"],"flix-bus-eu")
        self.assertEqual(other["feed_relation"],"same_operator_feed")
        stops = bus["stops"]
        self.assertEqual(stops[0]["name"],row["origin_station"])
        self.assertEqual(stops[-1]["name"],row["destination_station"])
        self.assertEqual(stops[0]["departure_local"],other["departure_local"])
        self.assertEqual(stops[-1]["arrival_local"],other["arrival_local"])
        self.assertEqual(minutes(stops[-1]["arrival_local"])-minutes(stops[0]["departure_local"]),row["duration_min"])
        for left,right in zip(stops,stops[1:]):
            self.assertLess(minutes(left["departure_local"]),minutes(right["arrival_local"]))
        self.assertEqual(bus["transfers"],other["transfers"])
        self.assertEqual(other["transfers"],0)
        gtfs = evidence["gtfs_export"]["candidate"]
        self.assertEqual(len(gtfs["legs"]),1)
        leg=gtfs["legs"][0]
        self.assertEqual(leg["route_id"],bus["route_id"])
        self.assertEqual(leg["route_type"],"3")
        self.assertEqual((leg["origin_stop"],leg["destination_stop"]),(row["origin_station"],row["destination_station"]))
        self.assertEqual(leg["arrival_seconds"]-leg["departure_seconds"],gtfs["duration_seconds"])
        self.assertEqual(gtfs["duration_seconds"],row["duration_min"]*60)
        self.assertEqual(gtfs["transfers"],0)
        self.assertNotEqual(gtfs["service_date"],other["service_date"])
        self.assertIsNone(evidence["munich_zob"]["service_date"])
        self.assertFalse(item["previous_unreproduced_observation"]["eligible_for_crosscheck"])
        self.assertNotIn(item["previous_unreproduced_observation"]["observation"]["source_url"],
                         {o["source_url"] for o in row["source_crosscheck"]["observations"]})
        bad=deepcopy(row)
        bad["source_crosscheck"]["observations"][1]["arrival_local"]="16:11"
        with self.assertRaises(ValueError):
            _validate_source_crosscheck(bad)

    def test_kehl_coach_calendar_and_station_evidence(self):
        from datetime import date, timedelta
        audit = json.loads((AUDITS / "data39a_documentary_recovery_2026_11.json").read_text())
        key = ("kehl", "belfort")
        item = next(r for r in audit["inventory"] if (r["base_id"], r["destination_id"]) == key)
        row = next(r["record"] for r in audit["promotions"] if (r["base_id"], r["destination_id"]) == key)
        e = item["structured_evidence"]
        pdf, publisher = e["official_timetable"], e["dated_publisher"]
        start = date.fromisoformat(pdf["sample_route_start_date"])
        self.assertGreaterEqual(start, date.fromisoformat(pdf["effective_from"]))
        self.assertIn(start.strftime("%A").lower(), pdf["origin_weekdays"])
        self.assertEqual((start + timedelta(days=pdf["day_offset_at_boarding"])).isoformat(), publisher["date"])
        self.assertEqual(pdf["sample_local_date"], publisher["date"])
        self.assertEqual(pdf["source_url"], row["source_url"])
        self.assertEqual(publisher["source_url"], row["source_crosscheck"]["observations"][1]["source_url"])
        self.assertEqual(pdf["stops"][0]["departure"], publisher["departure"])
        self.assertEqual(pdf["stops"][-1]["arrival"], publisher["arrival"])
        def minutes(value):
            t = time.fromisoformat(value)
            return t.hour*60 + t.minute
        self.assertEqual(minutes(publisher["arrival"])-minutes(publisher["departure"]), row["duration_min"])
        self.assertEqual(pdf["duration_min"], row["duration_min"])
        self.assertEqual(publisher["duration_min"], row["duration_min"])
        self.assertEqual(pdf["transfers"], publisher["transfers"])
        self.assertEqual(publisher["transfers"], 0)
        self.assertEqual(e["station_mapping"]["origin_stop_count"], 1)
        self.assertEqual(e["station_mapping"]["destination_stop_count"], 1)
        self.assertEqual(row["source_crosscheck"]["observations"][1]["service_date"], publisher["date"])
        self.assertEqual(row["source_crosscheck"]["observations"][1]["feed_relation"], "same_operator_feed")
        self.assertIsNone(row["service_date"])
        self.assertIsNone(row["average_min"])
