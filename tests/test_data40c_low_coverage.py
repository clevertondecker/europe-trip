"""DATA40C: dated evidence, preservation and real full-catalog coverage delta."""
import json
import unittest
from datetime import date, time

from rec06_base_research_model import load_rec06, validate_research
from tools.audit_rec11_evidence import read
from test_data37_reconciliation import projection_context, totals
from test_data39_documentary_recovery import pair_sets
from trip01_supplemental_discovery import build_exploration_discovery


def minute(clock):
    t = time.fromisoformat(clock)
    return t.hour * 60 + t.minute


class Data40cLowCoverageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.audit = read("data40c_low_coverage_2026_12.json")
        cls.old = validate_research(read(cls.audit["baseline_snapshot"]))
        cls.live = load_rec06()
        cls.additions = {(a["row"]["base_id"], a["row"]["destination_id"]): a
                         for a in cls.audit["additions"]}

    def test_evidence_and_preservation(self):
        self.assertEqual(len(self.additions), len(self.audit["additions"]))
        self.assertFalse(set(self.additions) & set(self.old["by_pair"]))
        self.assertEqual(set(self.live["by_pair"]) - set(self.old["by_pair"]), set(self.additions))
        self.assertEqual({k: v for k, v in self.live["by_pair"].items() if k not in self.additions},
                         self.old["by_pair"])
        for field in ("housing", "urban"):
            self.assertEqual(self.live[field], self.old[field])
        for key, evidence in self.additions.items():
            with self.subTest(pair=key):
                row = self.live["by_pair"][key]
                self.assertEqual(row, evidence["row"])
                self.assertIn(key[0], self.audit["target_bases"])
                self.assertIn(row["kind"], ("official_dated_rail", "official_dated_rail_service"))
                self.assertEqual(row["mode"], "rail")
                if row["kind"] == "official_dated_rail_service":
                    self.assertEqual(row["duration_kind"], "service_duration")
                    self.assertEqual(row["source_crosscheck"]["agreement_kind"], "exact_dated_service")
                    self.assertEqual(row["source_crosscheck"]["concordance"], "same_duration_shared_operator_feed")
                    self.assertIsNone(row["average_min"])
                else:
                    self.assertEqual(row["duration_kind"], "published_day_minimum")
                self.assertGreaterEqual(date.fromisoformat(row["service_date"]),
                                        date.fromisoformat(row["checked_at"]))
                self.assertFalse(row["return_verified"] or row["valid_for_2027"])
                self.assertIsNone(row["price_range_eur"])
                legs, sample = evidence["legs"], row["service_sample"]
                self.assertEqual(sample["date"], row["service_date"])
                self.assertEqual(sample["transfers"], len(legs)-1)
                self.assertEqual((legs[0][1], legs[-1][3]), (row["origin_station"], row["destination_station"]))
                self.assertEqual((legs[0][2], legs[-1][4]), (sample["departure_local"], sample["arrival_local"]))
                self.assertTrue(all(l[0] and minute(l[4]) > minute(l[2]) for l in legs))
                self.assertTrue(all(a[3] == b[1] for a,b in zip(legs, legs[1:])))
                waits = [minute(b[2])-minute(a[4]) for a,b in zip(legs,legs[1:])]
                self.assertEqual(waits, evidence["transfer_wait_min"])
                self.assertTrue(all(w > 0 for w in waits))
                self.assertEqual(minute(legs[-1][4])-minute(legs[0][2]), row["duration_min"])
        for pending in self.audit["pending"]:
            self.assertNotIn((pending["base_id"],pending["destination_id"]), self.additions)

    def test_catalog_delta(self):
        ids = [d["id"] for d in build_exploration_discovery()["destinations"]]
        calculate, *_ = projection_context(ids)
        before, after = calculate(self.old), calculate(self.live)
        self.assertEqual(set(before), set(after))
        a, b = pair_sets(before, ids), pair_sets(after, ids)
        for metric in ("documented", "assessed"):
            self.assertEqual(len(a[metric]), self.audit["baseline"][metric])
            self.assertEqual(len(b[metric]), self.audit["expected"][metric])
            self.assertFalse(set(self.additions) & a[metric])
            self.assertEqual(b[metric]-a[metric], set(self.additions))
            self.assertFalse(a[metric]-b[metric])
        self.assertEqual(len(ids)*len(before), self.audit["baseline"]["total"])
        impact = {}
        for base, city in after.items():
            prior = before[base]
            added = {d for b_id,d in self.additions if b_id == base}
            for d, cell in city["evidence"].items():
                if d not in added:
                    self.assertEqual(cell, prior["evidence"][d], (base,d))
                else:
                    self.assertEqual(cell["display_min"], self.additions[base,d]["row"]["duration_min"])
                    self.assertIn(d, city["qualification"]["rail_ids"])
            if not added:
                self.assertEqual(city["qualification"], prior["qualification"], base)
            old_count = prior["qualification"]["assessed"]["numerator"]
            new_count = city["qualification"]["assessed"]["numerator"]
            self.assertEqual(new_count-old_count, len(added), base)
            if base in self.audit["target_bases"]:
                self.assertEqual(old_count, self.audit["target_bases"][base])
                impact[base] = [old_count,new_count]
        print("DATA40C_IMPACT", json.dumps({"before":totals(before),"after":totals(after),
                                           "pairs":sorted(self.additions),"cities":impact}))
