"""DATA52 composed multimodal returns are documentary, not verified services."""
from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch

from rec06_base_research_model import load_rec06, rec06_duration_label
from rec06_data52_multimodal import CAPTURES, CONNECTIONS, validate_multimodal_composition
from tools.audit_data52_finalists import run


class Data52MultimodalCompositionTest(TestCase):
    def test_exact_durations_and_waits(self):
        expected = {
            ("haut_koenigsbourg", "mulhouse"): (5940, 99, [2160]),
            ("haut_koenigsbourg", "strasbourg"): (7440, 124, [4440]),
            ("vianden", "strasbourg"): (20130, 336, [1470, 1860, 4380]),
            ("vianden", "mulhouse"): (25650, 428, [1470, 1860, 4380, 2340]),
        }
        rows = load_rec06()["by_pair"]
        for key, (seconds, minutes, waits) in expected.items():
            with self.subTest(key=key):
                row = rows[key]
                proof = validate_multimodal_composition(row)
                self.assertEqual(row["duration_min"], minutes)
                self.assertEqual(proof["duration_seconds"], seconds)
                self.assertEqual([c["wait_seconds"] for c in proof["connections"]], waits)
                self.assertTrue(all(c["published_minimum_seconds"] is None for c in proof["connections"]))
                self.assertFalse(proof["operation_verified"] or proof["independent_crosscheck"])
                self.assertFalse(row["valid_for_2027"] or row["return_verified"])
                self.assertIn("conexão não garantida", rec06_duration_label(row))

    def test_reject_false_precision_and_guarantees(self):
        row = load_rec06()["by_pair"][("vianden", "mulhouse")]
        for field, value in (("duration_min", 427), ("duration_seconds", 25680),
                             ("valid_for_2027", True), ("return_verified", True),
                             ("service_date", "2027-12-20"), ("price_range_eur", [1, 2]),
                             ("direction_scope", "base_to_destination"),
                             ("composition_id", "unknown"), ("origin_station", "Vianden Castle")):
            with self.subTest(field=field):
                bad = deepcopy(row)
                bad[field] = value
                with self.assertRaises(ValueError):
                    validate_multimodal_composition(bad)

    def test_reject_invalid_source_or_transfer(self):
        row = load_rec06()["by_pair"][("vianden", "mulhouse")]
        for field, value in (
            ("calendar", ("519", "20261209", "20270702", "0000010", ())),
            ("calendar", ("519", "20261209", "20270702", "0000011", (("20261220", "2"),))),
            ("frequency_templates", ["invalid"]), ("artifact_id", 0), ("route_type", "2"),
            ("origin", ("000130301006", 12, "16:36:30", "1", "0")),
            ("destination", ("000140701053", 32, "17:03:30", "0", "1")),
            ("destination", ("000200405060", 32, "17:03:30", "0", "0")),
            ("destination", ("000140701053", 32, "17:15:00", "0", "0")),
        ):
            with self.subTest(field=field, value=value):
                capture = deepcopy(CAPTURES["181"])
                capture[field] = value
                with patch.dict(CAPTURES, {"181": capture}):
                    with self.assertRaises(ValueError):
                        validate_multimodal_composition(row)
        with patch.dict(CONNECTIONS, {("181", "03542"):
                                      ("ettelbruck", 1800, "reviewed_interchange_pole_not_minimum")}):
            with self.assertRaises(ValueError):
                validate_multimodal_composition(row)
        hk = load_rec06()["by_pair"][("haut_koenigsbourg", "mulhouse")]
        capture = deepcopy(CAPTURES["l500"])
        capture["calendar_colour"] = "other"
        with patch.dict(CAPTURES, {"l500": capture}):
            with self.assertRaises(ValueError):
                validate_multimodal_composition(hk)

    def test_canonical_selector_accepts_only_reviewed_compositions(self):
        from rec10_recommendation_policy import select_integral_option
        from rail_pair_projection_model import selected_duration

        row = load_rec06()["by_pair"][("vianden", "mulhouse")]
        cell = {"category": "no_time", "rec06_reference": row}
        self.assertEqual(select_integral_option(cell), ("rec06_nonrail", row))
        selected = selected_duration(cell, {})
        self.assertTrue(selected["qualified"])
        self.assertEqual(selected["minutes"], 428)
        self.assertEqual(selected["mode"], "multimodal")
        self.assertEqual(selected["scope"], "integral_option_not_rail_minimum")
        self.assertEqual(selected["comparability"], "not_comparable_as_rail_minimum")
        for field, value in (("duration_min", 427), ("valid_for_2027", True),
                             ("composition_id", "unreviewed"), ("duration_kind", "service_duration"),
                             ("source_url", "https://example.com")):
            with self.subTest(field=field):
                bad = deepcopy(row)
                bad[field] = value
                self.assertIsNone(select_integral_option({**cell, "rec06_reference": bad}))
        self.assertIsNone(select_integral_option({**cell, "status": "crosscheck_pending"}))

    def test_final_documentary_coverage(self):
        report = run(revision="data52-multimodal")
        self.assertEqual(report["cities"]["strasbourg"]["documentary"]["inbound_qualified"], 12)
        self.assertEqual(report["cities"]["mulhouse"]["documentary"]["inbound_qualified"], 13)
        pending = {(x["origin_id"], x["destination_id"]) for x in report["pending_documentary_pairs"]}
        for origin in ("haut_koenigsbourg", "vianden"):
            for base in ("mulhouse", "strasbourg"):
                self.assertNotIn((origin, base), pending)
        self.assertFalse(report["valid_for_2027"])
