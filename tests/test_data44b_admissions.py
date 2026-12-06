"""DATA44B batch: actual REC06/REC10/REC11 coverage delta, no unrelated changes."""
import copy
import json
import unittest
from rec06_base_research_model import DATA, load_rec06, composed_rail_detail
from rec06_composed_rail import validate_composed_rail, _validate_annual_reference
from composed_admission_assertions import (
    assert_priority_delta_and_preservation, assert_minimum_comparison_and_projection_parity,
    data46a_historical_pairs, rec12a_historical_pairs, data50b1_historical_pairs, data50b1a_historical_pairs,
    data50b2_arlon_historical_pairs,
)

RAIL_KEYS = {
    ("lorrach", "interlaken"),
    ("lorrach", "belfort"),
    ("lorrach", "obernai"),
    ("luxembourg_city", "interlaken"),
    ("thionville", "interlaken"),
    ("saarbrucken", "interlaken"),
    ("saverne", "interlaken"),
    ("angers", "interlaken"),
    ("le_mans", "interlaken"),
    ("rennes", "interlaken"),
    ("annecy", "interlaken"),
}
SECONDARY_KEYS = {
    ("dijon", "riquewihr"),
    ("besancon", "riquewihr"),
    ("luxembourg_city", "riquewihr"),
    ("saarbrucken", "riquewihr"),
    ("annecy", "riquewihr"),
    ("liege", "riquewihr"),
    ("karlsruhe", "vianden"),
    ("mulhouse", "vianden"),
}
KEYS = RAIL_KEYS | SECONDARY_KEYS


class Data44bAdmissionsTest(unittest.TestCase):
    def test_historical_routes_preserved(self):
        raw = json.loads(DATA.read_text(encoding="utf-8"))
        historical = [row for row in raw["routes"] if (row["base_id"], row["destination_id"]) not in KEYS]
        # Independent snapshot of DATA44A main; allow subsequent additive rounds.
        baseline = json.loads(DATA.with_name("data44b_historical_routes.json").read_text(encoding="utf-8"))
        actual = data46a_historical_pairs(self, {
            (row["base_id"], row["destination_id"]): row for row in historical})
        actual = rec12a_historical_pairs(self, data50b1_historical_pairs(self, data50b1a_historical_pairs(self, actual)))
        actual = data50b2_arlon_historical_pairs(self, actual)
        for row in baseline["routes"]:
            self.assertEqual(actual.get((row["base_id"], row["destination_id"])), row)

    def test_priority_delta_and_preservation(self):
        assert_priority_delta_and_preservation(self, RAIL_KEYS, SECONDARY_KEYS, "DATA44B_COVERAGE", unchanged_keys=(("nancy","interlaken"),("nancy","riquewihr")))

    def test_real_minimum_comparison_and_projection_parity(self):
        assert_minimum_comparison_and_projection_parity(self, RAIL_KEYS, SECONDARY_KEYS)

    def test_annual_registry_rejects_malformed_data(self):
        reference = json.loads(DATA.with_name("rec06_reviewed_annual_rail_2026_12.json").read_text(encoding="utf-8"))
        _validate_annual_reference(reference)
        mutations = [
            lambda ref: ref.pop("calendar"),
            lambda ref: ref.update(schema_version=True),
            lambda ref: ref["calendar"].update(weekday=True),
            lambda ref: ref.update(services={}),
            lambda ref: ref["services"]["IC61 615"].update(sections=[]),
            lambda ref: ref["services"]["IC61 615"]["sections"][0].update(page=True),
        ]
        for mutate in mutations:
            bad = copy.deepcopy(reference)
            mutate(bad)
            with self.assertRaises(ValueError):
                _validate_annual_reference(bad)

    def test_annual_capture_is_date_and_cell_specific(self):
        evidence=json.loads(DATA.with_name("rec06_composed_rail_evidence_2026_12.json").read_text(encoding="utf-8"))
        row=load_rec06()["by_pair"]["lorrach","interlaken"]
        detail=composed_rail_detail(row)
        self.assertEqual(len(detail["legs"]),2)
        self.assertEqual(detail["legs"][1]["annual_sections"][0]["to"],"Bern")
        self.assertEqual(detail["legs"][1]["annual_sections"][1]["from"],"Bern")
        self.assertEqual(detail["legs"][1]["to"],"Interlaken West")
        self.assertIsNone(detail["legs"][1]["opened_table_date"])
        self.assertTrue(detail["legs"][1]["operation_notice_url"].startswith("https://www.bls.ch/"))
        mutations=[
            lambda cap: cap.update(service="UNKNOWN"),
            lambda cap: cap["annual_calendar"].update(reviewed_service_date="2026-12-04"),
            lambda cap: cap["annual_calendar"].update(valid_until="2027-12-31"),
            lambda cap: cap["annual_sections"][1].update(service="IC61 619"),
            lambda cap: cap["annual_sections"][1].update(page=99),
            lambda cap: cap["annual_sections"][1].update(to="Interlaken Ost"),
            lambda cap: cap["annual_sections"][1].update(departure="10:20"),
            lambda cap: cap.update(opened_table_date="2026-12-03"),
            lambda cap: cap.update(raw_source_archived=True),
            lambda cap: cap.update(source_relation="independent_confirmed"),
            lambda cap: cap.update(operation_notice_url="https://example.org/fake"),
        ]
        for mutate in mutations:
            bad=copy.deepcopy(evidence)
            capture=next(c for c in bad["captures"] if c["id"]=="data44b-ic61-615")
            mutate(capture)
            with self.assertRaises(ValueError):
                validate_composed_rail(row,bad)
        bad=copy.deepcopy(evidence)
        capture=next(c for c in bad["captures"] if c["id"]=="data44b-s6-87813")
        capture["annual_sections"][0]["departure"]="08:29"
        with self.assertRaises(ValueError):
            validate_composed_rail(row,bad)

    def test_second_batch_published_options_match_review_manifest(self):
        from pathlib import Path
        manifest=json.loads((Path(__file__).resolve().parents[1]/"docs/audits/data44b_corridor_admissions_2026_12.json").read_text(encoding="utf-8"))
        live=load_rec06()["by_pair"]
        refs=manifest["secondary_admissions"]
        self.assertEqual({(r["base_id"],r["destination_id"]) for r in refs},SECONDARY_KEYS)
        self.assertEqual(len(refs),len(SECONDARY_KEYS))
        # DATA50B1A recovers this explicitly deferred DATA44B pair.
        self.assertEqual(live["nancy","interlaken"]["composition_id"], "nancy-interlaken-2026-12-07")
        self.assertNotIn(("nancy","riquewihr"),live)
        self.assertNotIn(("thionville","vianden"),live)
        for entry in refs:
            row=live[entry["base_id"],entry["destination_id"]]
            for field in ("source_url","duration_min","origin_station","destination_station","service_date","kind"):
                self.assertEqual(row[field],entry[field])
            self.assertEqual(manifest["official_contexts"][entry["official_context_id"]]["scope"],"last_leg_corridor_context_only")
            self.assertFalse(entry["independent_duration_confirmed"])
            self.assertFalse(entry["operation_verified"])
