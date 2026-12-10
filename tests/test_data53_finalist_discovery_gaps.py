"""DATA53: indicative directional additions, not operational promises."""
from unittest import TestCase
import json
from rec06_base_research_model import load_rec06
from tools.log01a_logistics_audit import build_audit

EXPECTED = {
    ("colmar", "wengen"): (227, 227),
    ("metz", "lauterbrunnen"): (310, 316),
    ("colmar", "bruges_be"): (344, 344),
    ("metz", "bruges_be"): (269, 269),
    ("mulhouse", "oeschinen"): (150, 171),
    ("strasbourg", "oeschinen"): (205, 229),
    ("colmar", "oeschinen"): (197, 197),
    ("metz", "oeschinen"): (294, 330),
}


class Data53FinalistsTest(TestCase):
    def test_data53_secondary_outbounds_preserve_uncertainty(self):
        rows = load_rec06()["by_pair"]
        for pair, (minimum, sample) in EXPECTED.items():
            row = rows[pair]
            assert row["kind"] == "secondary_rail_summary"
            assert row["duration_kind"] == "published_route_minimum"
            assert row["duration_min"] == minimum
            assert row["service_sample"]["duration_min"] == sample
            assert sample >= minimum
            assert row["service_date"] is None
            assert row["price_range_eur"] is None
            assert row["return_verified"] is False
            assert row["valid_for_2027"] is False
            assert row["notes"].startswith("DATA53:")
            reverse = rows.get(pair[::-1], {})
            if reverse.get("notes", "").startswith("DATA53:"):
                self.assertEqual(reverse["direction_scope"], "destination_to_base")
                self.assertEqual(reverse["kind"], "official_composed_rail_schedule")
                self.assertNotEqual(reverse["source_url"], row["source_url"])
            if pair[1] == "oeschinen":
                assert row["destination_station"] == "Kandersteg"
                assert "não até o lago" in row["notes"]


    def test_live_consumer_projection_and_public_gap_inventory(self):
        audit = build_audit()
        rows = {(r["base_id"], r["destination_id"]): r for r in audit["pairs"]}
        for pair, (minimum, _) in EXPECTED.items():
            with self.subTest(pair=pair):
                row = rows[pair]
                self.assertEqual(row["evidence"], "qualified_rail")
                self.assertEqual(row["reference_minutes"], minimum)
                self.assertIsNone(row["primary_minutes"])
                self.assertFalse(row["comparison_projection_differs"])
                self.assertEqual(row["catalog_kind"], "overnight")
        # Public catalog, not the user's private 16-destination selection.
        bases = ("colmar", "metz", "mulhouse", "strasbourg")
        gaps = {b: sorted(r["destination_id"] for r in rows.values()
                         if r["base_id"] == b and r["evidence"] in ("unresolved", "disputed"))
                for b in bases}
        print("DATA53_PUBLIC_GAPS " + json.dumps(gaps, ensure_ascii=False), flush=True)
