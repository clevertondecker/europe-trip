"""DATA56 source-backed additions and exact directional consumption."""
import copy
import json
import unittest

from rec06_base_research_model import DATA, load_rec06, validate_research, composed_rail_detail
from rec06_data56_gtfs import CHAINS, CAPTURES
from rec12c_grouped_outings_model import recover_directed_references
from directed_outing_evidence_model import pair as canonical_pair


class Data56ReviewedGTFSTests(unittest.TestCase):
    def test_registry_and_catalog_agree(self):
        rows = load_rec06()["by_pair"]
        self.assertEqual(len(CHAINS), 46)
        self.assertEqual(len(CAPTURES), 98)
        self.assertEqual({key for key, row in rows.items()
                          if row.get("composition_id", "").startswith("data56-gtfs-")}, set(CHAINS))
        for key in CHAINS:
            row = rows[key]
            detail = composed_rail_detail(row)
            self.assertEqual(len(detail["legs"]), len(CHAINS[key]))
            self.assertFalse(detail["operation_verified"])
            self.assertFalse(detail["independent_crosscheck"])
            self.assertFalse(row["valid_for_2027"])
            self.assertFalse(row["return_verified"])
            self.assertIsNone(row["price_range_eur"])
            for patch in ({"duration_min": row["duration_min"] + 1},
                          {"checked_at": "2026-12-10"},
                          {"origin_station": "wrong"},
                          {"return_verified": True}):
                altered = {**row, **patch}
                with self.assertRaises(ValueError):
                    composed_rail_detail(altered)

    def test_historical_cohort_excludes_only_registered_rows(self):
        from tools.data52_test_cohort import without_data56
        raw = load_rec06()["by_pair"]
        expected = {key: row for key, row in raw.items() if key not in CHAINS}
        self.assertEqual(without_data56(raw), expected)
        # Some older audits index selected rows by canonical destination identity.
        canonical = {canonical_pair(*key): row for key, row in raw.items()}
        self.assertEqual(without_data56(canonical),
                         {canonical_pair(*key): row for key, row in expected.items()})
        key = next(iter(CHAINS))
        unrelated = {**raw[key], "composition_id": "unrelated"}
        self.assertEqual(without_data56({key: unrelated}), {key: unrelated})

    def test_same_projection_before_after(self):
        raw = json.loads(DATA.read_text(encoding="utf-8"))
        before = copy.deepcopy(raw)
        before["routes"] = [r for r in raw["routes"]
                            if not r.get("composition_id", "").startswith("data56-gtfs-")]
        old = recover_directed_references(CHAINS, projection_options={"rec06_overlay": validate_research(before)})
        new = recover_directed_references(CHAINS, projection_options={"rec06_overlay": validate_research(raw)})
        for key in CHAINS:
            canonical = canonical_pair(*key)
            self.assertFalse(old[canonical]["projection_qualified"], key)
            self.assertTrue(new[canonical]["projection_qualified"], key)
            self.assertEqual(new[canonical]["minutes"], load_rec06()["by_pair"][key]["duration_min"])
            self.assertFalse(new[canonical]["return_verified"])
            self.assertFalse(new[canonical]["valid_for_2027"])


class Data56CoverageReconciliationTests(unittest.TestCase):
    def test_public_coverage_same_universe(self):
        from ux132_research_coverage_model import build_coverage_view, research_baseline
        raw = json.loads(DATA.read_text(encoding="utf-8"))
        before = copy.deepcopy(raw)
        before["routes"] = [r for r in raw["routes"]
                            if not r.get("composition_id", "").startswith("data56-gtfs-")]
        old = build_coverage_view(projection_options={"rec06_overlay": validate_research(before)})
        new = build_coverage_view(projection_options={"rec06_overlay": validate_research(raw)})
        self.assertEqual(old["global"]["eligible"], new["global"]["eligible"])
        def index(view):
            return {(r["base_id"], r["destination_id"]): r for r in research_baseline(view)}
        first, last = index(old), index(new)
        self.assertEqual(first.keys(), last.keys())
        for key in first:
            for field in ("state", "return_state"):
                if first[key][field].startswith("usable"):
                    self.assertTrue(last[key][field].startswith("usable"), (key, field))
        print("DATA56_PUBLIC_COVERAGE", json.dumps({
            "before": {"global": old["global"], "integral": old["integral_global"], "directions": old["direction_global"]},
            "after": {"global": new["global"], "integral": new["integral_global"], "directions": new["direction_global"]},
            "changed": [{"base": key[0], "destination": key[1],
                         "before": first[key]["state"], "after": last[key]["state"],
                         "return_before": first[key]["return_state"], "return_after": last[key]["return_state"]}
                        for key in first if any(first[key][f] != last[key][f] for f in ("state", "return_state"))],
        }, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    unittest.main()
