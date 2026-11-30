"""DATA37 cross-feed audit is advisory: inventory, not automatic promotion."""
import json
import unittest
from collections import Counter
from pathlib import Path
from rec06_base_research_model import load_rec06

AUDITS=Path(__file__).resolve().parents[1]/"docs/audits"

class Data37CrossfeedReviewTest(unittest.TestCase):
    def test_inventory_and_advisory_boundary(self):
        a=json.loads((AUDITS/"data37_crossfeed_review_2026_11.json").read_text())
        rows=a["pairs"]
        counts=Counter(o["feed"] for r in rows for o in r["options"])
        self.assertEqual(len(rows),50)
        self.assertEqual(len({(r["base_id"],r["destination_id"]) for r in rows}),50)
        self.assertEqual(sum(counts.values()),77)
        self.assertEqual(counts["swiss"],26)
        for f in a["source_artifacts"]:
            self.assertEqual(counts[f["feed"]],f["candidate_count"])
            self.assertEqual(len(f["sha256"]),64)
        self.assertEqual(Counter(r["raw_match"] for r in rows),{
            "single_feed":30,"different_options":10,"same_duration_different_signature":5,"exact":5})
        self.assertEqual(sum(r["after_station_review"] in (
            "matching_leg_times_station_alias_reconciled","matching_leg_times_and_labels") for r in rows),9)
        self.assertEqual(sum(r["live_status"]=="already_reconciled" for r in rows),5)
        overlay=load_rec06()["by_pair"]
        for r in rows:
            if r["live_status"]=="already_reconciled":
                self.assertEqual(overlay[r["base_id"],r["destination_id"]]["source_crosscheck"]["agreement_kind"],"exact_dated_service")
        for r in a["connection_reviews"]:
            self.assertTrue(any(p["base_id"]==r["base_id"] and p["destination_id"]==r["destination_id"]
                                and p["live_status"]=="not_promoted" for p in rows))
        self.assertEqual(a["summary"]["new_promotions"],0)
