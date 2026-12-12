"""Exact alternate-Sunday admissions, immutable dates and historic isolation."""
import unittest
from rec06_base_research_model import load_rec06, composed_rail_detail
from rec06_data63_nominal import CHAINS, build_row, DAY
from rec06_data62_direct import exact_equal
from tools.data52_test_cohort import without_data63

EXPECTED = {
    "selestat:offenburg": 83,
    "offenburg:selestat": 71,
    "selestat:baden_baden": 133,
    "baden_baden:selestat": 75,
    "selestat:karlsruhe": 117,
    "karlsruhe:selestat": 88,
    "saverne:offenburg": 91,
    "offenburg:saverne": 92,
    "saverne:baden_baden": 157,
    "baden_baden:saverne": 77,
    "saverne:karlsruhe": 92,
    "karlsruhe:saverne": 90
}

class NominalCorridor(unittest.TestCase):
    def test_live(self):
        rows = load_rec06()["by_pair"]
        self.assertEqual(set(CHAINS), {tuple(k.split(":")) for k in EXPECTED})
        for key in CHAINS:
            row = rows[key]
            self.assertTrue(exact_equal(row,build_row(key)))
            self.assertEqual(row["duration_min"],EXPECTED[":".join(key)])
            self.assertEqual(row["service_date"],DAY)
            self.assertEqual(row["direction_scope"],"base_to_destination")
            detail = composed_rail_detail(row)
            self.assertEqual(detail["service_date"],DAY)
            self.assertTrue(all(c["wait_min"]>=20 for c in detail["connections"]))
            self.assertFalse(detail["operation_verified"])
            self.assertFalse(detail["independent_crosscheck"])
            self.assertFalse(row["valid_for_2027"])
            self.assertFalse(row["return_verified"])
            self.assertNotIn(key,without_data63(rows))

    def test_date_and_scope_mutations(self):
        row = build_row(("selestat","offenburg"))
        for field,value in (("service_date","2026-12-20"),("valid_for_2027",True),
                            ("duration_min",83.0),("direction_scope","destination_to_base"),
                            ("composition_id","data63-gtfs-selestat-offenburg-2026-12-20")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                composed_rail_detail({**row,field:value})
