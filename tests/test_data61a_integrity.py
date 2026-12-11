"""DATA61A: preserve habitual connectivity while validating source evidence."""
import json
import re
import unittest
from pathlib import Path

from rec06_base_research_model import load_rec06, composed_rail_detail
from rec06_data60_gtfs import _validate_chain_shape
from tools.data61a_replay_artifacts import archive_manifest, MULTI_HASHES

ROOT = Path(__file__).resolve().parents[1]


class Data61AIntegrityTests(unittest.TestCase):
    def test_temporary_restriction_does_not_remove_nominal_connectivity(self):
        rows = load_rec06()["by_pair"]
        row = rows[("kehl", "lorrach")]
        self.assertEqual(row["composition_id"], "data56-gtfs-kehl-lorrach-2026-12-20")
        self.assertEqual(row["duration_min"], 229)
        self.assertEqual(row["service_date"], "2026-12-20")
        self.assertFalse(row["valid_for_2027"])
        self.assertFalse(row["return_verified"])
        self.assertFalse(composed_rail_detail(row)["operation_verified"])
        self.assertIn("não representa circulação efetiva", row["notes"])
        self.assertEqual(len(rows), 524)

    def test_data60_chain_validation(self):
        args = ("a", "b", "base_to_destination", ["one", "two"], [None], {})
        _validate_chain_shape(*args)
        invalid = [
            ("a", "b", "base_to_destination", ["one", "two"], [None], {("a", "b"): []}),
            ("a", "b", "base_to_destination", ["one", "two"], [], {}),
            ("a", "b", "base_to_destination", ["one", "one"], [None], {}),
            ("a", "b", "base_to_destination", ["one"], [], {}),
            ("a", "b", "invalid", ["one", "two"], [None], {}),
            ("a", "b", "base_to_destination", ["one", "two"], [-1], {}),
            ("a", "b", "base_to_destination", ["one", "two"], [True], {}),
        ]
        for bad in invalid:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                _validate_chain_shape(*bad)

    def test_source_extract_hashes(self):
        manifest = archive_manifest()
        self.assertEqual(len(manifest), 29)
        self.assertEqual(len(set(manifest) | set(MULTI_HASHES)), 32)
        for artifact, (source, digest, run, checksum) in manifest.items():
            self.assertTrue(source.startswith("https://"))
            self.assertGreater(artifact, 0)
            self.assertGreater(run, 0)
            self.assertRegex(digest, r"^[0-9a-f]{64}$")
            self.assertRegex(checksum, r"^[0-9a-f]{64}$")
        for checksum in MULTI_HASHES.values():
            self.assertRegex(checksum, r"^[0-9a-f]{64}$")
