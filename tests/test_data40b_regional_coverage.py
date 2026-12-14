"""DATA40B: validate evidence and measure actual full-catalog projection separately."""
import json
import unittest
from datetime import time

from rec06_base_research_model import validate_research
from evidence_validation import is_https_url
from tools.audit_rec11_evidence import read
from test_data37_reconciliation import projection_context, totals
from test_data39_documentary_recovery import pair_sets
from trip01_supplemental_discovery import build_exploration_discovery


def minutes(clock):
    value = time.fromisoformat(clock)
    return value.hour * 60 + value.minute


def pair(row):
    return row["base_id"], row["destination_id"]


class Data40bTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.audit = read("data40b_regional_research_2026_11.json")
        cls.old = validate_research(read(cls.audit["baseline_snapshot"]))
        cls.live = validate_research(read("data40b_rec06_snapshot_2026_12.json"))
        cls.additions = {pair(row): row for row in cls.audit["additions"]}

    def test_overlay_preserves_all_previous_records(self):
        # Compare actual live data to independent frozen snapshot. No reconstruction
        # using live values, which could conceal mutations of historical records.
        self.assertEqual(len(self.additions), len(self.audit["additions"]))
        self.assertFalse(set(self.additions) & set(self.old["by_pair"]))
        self.assertEqual(set(self.live["by_pair"]) - set(self.old["by_pair"]), set(self.additions))
        self.assertEqual({k: v for k, v in self.live["by_pair"].items() if k not in self.additions},
                         self.old["by_pair"])
        for field in ("housing", "urban"):
            self.assertEqual(self.live[field], self.old[field])
        for item in self.audit["excluded_already_covered"]:
            self.assertNotIn(pair(item), self.additions)
            self.assertNotIn(pair(item), self.live["by_pair"])

    def test_manifest_evidence(self):
        for key, item in self.additions.items():
            with self.subTest(pair=key):
                row = self.live["by_pair"][key]
                for field in ("source_url", "duration_min", "average_min", "service_date"):
                    self.assertEqual(row[field], item[field])
                self.assertEqual(row["mode"], "rail")
                self.assertFalse(row["return_verified"] or row["valid_for_2027"])
                if item.get("kind") == "secondary_rail_summary":
                    self.check_secondary(row, item)
                else:
                    self.check_dated(row, item)

    def check_secondary(self, row, item):
        self.assertEqual(row["kind"], item["kind"])
        self.assertEqual(row["duration_kind"], "published_route_minimum")
        self.assertIsNone(row["service_date"])
        self.assertEqual(row["service_sample"], item["service_sample"])
        self.assertEqual(row["origin_station"], item["origin_station"])
        self.assertEqual(row["destination_station"], item["destination_station"])
        support = item["official_support"]
        self.assertTrue(is_https_url(support["source_url"]))
        self.assertNotEqual(support["source_url"], row["source_url"])
        if "published_route_minimum" in support:
            self.assertEqual(support["published_route_minimum"], row["duration_min"])
        else:
            self.assertEqual(support["duration_min"], row["duration_min"])
            self.assertIsNone(row["service_sample"]["date"])
            self.assertLessEqual(support["valid_from"], row["checked_at"])
            self.assertLessEqual(row["checked_at"], support["valid_to"])
            self.assertTrue(support["service_id"] and support["pdf_page"])
        for sample in (row["service_sample"], support):
            self.assertEqual(minutes(sample["arrival_local"]) - minutes(sample["departure_local"]),
                             row["duration_min"])
            self.assertEqual(sample["transfers"], 0)

    def check_dated(self, row, item):
        self.assertEqual(row["kind"], "official_dated_rail")
        self.assertEqual(row["duration_kind"], "published_day_minimum")
        self.assertEqual(row["capture_origin"], "live")
        self.assertEqual(row["capture_review"], "current_table")
        legs = item["legs"]
        sample = row["service_sample"]
        self.assertEqual(sample["date"], row["service_date"])
        self.assertEqual(sample["transfers"], len(legs)-1)
        self.assertEqual(sample["departure_local"], legs[0][2])
        self.assertEqual(sample["arrival_local"], legs[-1][4])
        self.assertEqual(row["origin_station"], legs[0][1])
        self.assertEqual(row["destination_station"], legs[-1][3])
        self.assertTrue(all(leg[0] and minutes(leg[4]) > minutes(leg[2]) for leg in legs))
        self.assertEqual(minutes(legs[-1][4])-minutes(legs[0][2]), row["duration_min"])
        self.assertTrue(all(a[3]==b[1] for a,b in zip(legs,legs[1:])))
        self.assertEqual([minutes(b[2])-minutes(a[4]) for a,b in zip(legs,legs[1:])],
                         item["transfer_wait_min"])
        self.assertTrue(all(wait>0 for wait in item["transfer_wait_min"]))

    def test_catalog_delta(self):
        ids = read("pre_regional_destination_scope_2026_12.json")["destination_ids"]
        self.assertTrue(set(ids) <= {r["id"] for r in build_exploration_discovery()["destinations"]})
        calculate, *_ = projection_context(ids)
        before, after = calculate(self.old), calculate(self.live)
        self.assertEqual(set(before), set(after))
        expected = self.audit["expected"]
        baseline = self.audit["baseline"]
        self.assertEqual(len(ids)*len(before), baseline["total"])
        self.assertEqual(len(ids)*len(after), expected["total"])
        a, b = pair_sets(before, ids), pair_sets(after, ids)
        for metric in ("documented", "assessed"):
            self.assertEqual(totals(before)[metric], baseline[metric])
            self.assertEqual(totals(after)[metric], expected[metric])
            self.assertEqual(len(a[metric]), baseline[metric])
            self.assertEqual(len(b[metric]), expected[metric])
            self.assertFalse(set(self.additions) & a[metric], "Addition already covered")
            self.assertEqual(b[metric]-a[metric], set(self.additions))
            self.assertFalse(a[metric]-b[metric])
        for item in self.audit["excluded_already_covered"]:
            self.assertIn(pair(item), a["assessed"])
        impact = {}
        for base, city in after.items():
            added = {d for b_id,d in self.additions if b_id==base}
            prior = before[base]
            for d, cell in city["evidence"].items():
                if d not in added:
                    self.assertEqual(cell, prior["evidence"][d], (base,d))
                else:
                    self.assertEqual(cell["display_min"], self.additions[base,d]["duration_min"])
                    self.assertIn(d, city["qualification"]["rail_ids"])
            if not added:
                self.assertEqual(city["qualification"], prior["qualification"], base)
            old_count = prior["qualification"]["assessed"]["numerator"]
            new_count = city["qualification"]["assessed"]["numerator"]
            self.assertEqual(new_count-old_count, len(added), base)
            if added:
                impact[base] = [old_count,new_count]
        print("DATA40B_IMPACT",json.dumps({"before":totals(before),"after":totals(after),
            "pairs":sorted(self.additions),"cities":impact}))
