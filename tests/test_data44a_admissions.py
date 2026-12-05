"""DATA44A batch: actual REC06/REC10/REC11 coverage delta, no unrelated changes."""
import copy
import json
import unittest
from rec06_base_research_model import DATA, load_rec06
from rec06_composed_rail import validate_composed_rail
from composed_admission_assertions import (
    assert_priority_delta_and_preservation, assert_minimum_comparison_and_projection_parity,
)

KEYS = {
    ("luxembourg_city", "obernai"),
    ("thionville", "obernai"),
    ("saarbrucken", "obernai"),
    ("saarbrucken", "colmar"),
    ("saarbrucken", "belfort"),
    ("annecy", "obernai"),
    ("annecy", "belfort"),
    ("angers", "belfort"),
    ("le_mans", "belfort"),
    ("le_mans", "obernai"),
    ("rennes", "belfort"),
    ("rennes", "obernai"),
    ("baden_baden", "belfort"),
    ("baden_baden", "obernai"),
    ("karlsruhe", "belfort"),
}


class Data44aAdmissionsTest(unittest.TestCase):
    def test_priority_delta_and_preservation(self):
        assert_priority_delta_and_preservation(self, KEYS, set(), "DATA44A_COVERAGE")

    def test_real_minimum_comparison_and_projection_parity(self):
        assert_minimum_comparison_and_projection_parity(self, KEYS, set())

    def test_reviewed_regional_rail_and_context_reject_false_claims(self):
        evidence=json.loads(DATA.with_name("rec06_composed_rail_evidence_2026_12.json").read_text(encoding="utf-8"))
        live=load_rec06()["by_pair"]
        for destination in ("belfort","colmar","obernai"):
            row=live["saarbrucken",destination]
            detail=validate_composed_rail(row,evidence)
            self.assertEqual(detail["legs"][0]["service"],"TER 86381")
            self.assertEqual(detail["legs"][0]["to"],"Strasbourg")
        row=live["saarbrucken","obernai"]
        for patch_values in ({"line":"S1"},{"kind":"tram_train"},{"service_number":"87159"},
                             {"source_url":"https://example.org/not-a-timetable.pdf"}):
            bad=copy.deepcopy(evidence)
            cap=next(c for c in bad["captures"] if c["id"]=="saar-str-86381")
            cap["rail_mode_evidence"].update(patch_values)
            with self.assertRaises(ValueError):
                validate_composed_rail(row,bad)
        row=live["annecy","belfort"]
        for patch_values in ({"service_date":"2026-12-03"},{"service":"TER 0000"},
                             {"source_url":"https://example.org/forged"},
                             {"scope":"independent_confirmed"},{"relation":"independent"}):
            bad=copy.deepcopy(evidence)
            cap=next(c for c in bad["captures"] if c["id"]=="lyon-mul-9898")
            cap["supporting_observations"][0].update(patch_values)
            with self.assertRaises(ValueError):
                validate_composed_rail(row,bad)
