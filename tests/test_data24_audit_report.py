"""DATA24A: public audit parity, provenance, deterministic report and stale detection."""
import json
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from data24_audit_model import build_audit, attributed_photo
from tools.historical_catalog_snapshot import historical_audit_inputs
from data24_coverage_model import rail_coverage
from tools.data24_research_coverage import input_manifest, render_report, render_annex, render_legacy_annex, main


class AuditReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch("data24_audit_model.rail_coverage", wraps=rail_coverage) as resolver:
            cls.audit = build_audit()
        assert resolver.call_count == 1

    def test_separate_universes_and_exclusive_status(self):
        v = self.audit
        a = v["attractions"]
        counts = a["counts"]
        self.assertEqual(v["rail_counts"]["total"],
                         len(v["base_ids"]) * len(v["destination_ids"]))
        self.assertEqual(len(v["rail_pairs"]), v["rail_counts"]["total"])
        self.assertEqual(counts["destinations"], len(v["destination_ids"]))
        self.assertEqual(counts["attractions"], len(a["rows"]))
        self.assertEqual(counts["attractions"], sum(x["attractions"] for x in a["destinations"]))
        self.assertEqual(counts["attractions"], sum(counts[key] for key in
                         ("ticket_published", "ticket_unknown", "ticket_not_applicable")))
        for field in ("total", "eligible", "timed", "historical", "indicative", "local", "missing"):
            self.assertEqual(v["rail_counts"][field],
                             sum(row[field] for row in v["rail_by_destination"].values()))
        self.assertTrue(all(not p["return_2027_verified"] and
                            p["full_door_to_door_min"] is None for p in v["rail_pairs"]))
        self.assertFalse(v["official_plan_modified"])

    def test_source_contracts_and_no_inferred_photos_or_access(self):
        for row in self.audit["attractions"]["rows"]:
            if row["ticket_status"] == "operator_published":
                self.assertIsNotNone(row["ticket"]["amount"])
                self.assertTrue(row["ticket"]["per"])
                self.assertTrue(row["ticket"]["currency"])
            self.assertEqual(row["photo_attributed"], attributed_photo(row["photo"]))
            for access in row["station_access"]:
                self.assertIsNotNone(access["duration_min"])
                self.assertTrue(access["source_url"])
        for pair in self.audit["rail_pairs"]:
            if pair["category"] in ("historical", "reference_only"):
                self.assertIsNotNone(pair["display_min"])
                self.assertTrue(pair["source_url"])
            for fare in pair["fare_observations"]:
                self.assertTrue(fare["source_url"])
                self.assertIsNotNone(fare["fare_from_eur_person_oneway"])
        self.assertFalse(attributed_photo({"url": "https://example.com"}))

    def test_preserve_legacy_evidence_and_dq31_basket(self):
        v = self.audit
        self.assertEqual(len(v["legacy_evidence"]), v["legacy_summary"]["cities"])
        self.assertEqual({row["id"] for row in v["legacy_evidence"]},
                         {row["id"] for row in v["legacy_dq31"]["rows"]})
        self.assertTrue(v["legacy_dq31"]["basket"]["ids"])
        for row in v["legacy_evidence"]:
            self.assertIn("housing", row)
            self.assertIn("international_countries_with_time", row)
            for criterion in row["criteria"].values():
                self.assertIn("checks", criterion)
                self.assertIn("scoring_gap", criterion)
            for evidence in row["evidence"]:
                self.assertTrue({"indicator", "value", "unit", "observed_at", "scope",
                                 "kind", "source_url", "limitation"}.issubset(evidence))

    def test_deterministic_rendering_and_stale_check(self):
        manifest = input_manifest(self.audit)
        before = deepcopy(self.audit)
        report = render_report(self.audit, manifest)
        annex = render_annex(self.audit, manifest)
        self.assertEqual(report, render_report(self.audit, manifest))
        self.assertEqual(annex, render_annex(self.audit, manifest))
        self.assertEqual(json.loads(annex)["inputs"], manifest)
        self.assertEqual(self.audit, before)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.md"
            with patch("tools.data24_research_coverage.build_audit", return_value=self.audit):
                self.assertEqual(main(["--output", str(path)]), 0)
                self.assertEqual(main(["--output", str(path), "--check-annex"]), 0)
                path.with_suffix(".json").unlink()
                self.assertEqual(main(["--output", str(path), "--check"]), 0)
                self.assertEqual(main(["--output", str(path), "--check-annex"]), 1)
                path.write_text("stale", encoding="utf-8")
                self.assertEqual(main(["--output", str(path), "--check"]), 1)

    def test_committed_report_reproduces_historical_snapshot(self):
        root = Path(__file__).resolve().parents[1]
        report = root / "docs/audits/data24_research_coverage.md"
        self.assertEqual(report.read_text(encoding="utf-8"),
                         render_report(build_audit(projection_options={"data26c_overlay": {"by_pair": {}}}, **historical_audit_inputs())))

    def test_current_audit_matches_live_coverage(self):
        from rec06_base_research_model import current_projection_options
        options = current_projection_options()
        current = build_audit(projection_options=options)
        self.assertEqual(current["rail_counts"], rail_coverage(projection_options=options)["global"])
        historical = build_audit(projection_options={"data26c_overlay": {"by_pair": {}}})
        self.assertEqual(historical["rail_counts"]["eligible"], current["rail_counts"]["eligible"])
        self.assertGreater(current["rail_counts"]["timed"], historical["rail_counts"]["timed"])
        self.assertEqual(render_legacy_annex(historical), render_legacy_annex(current))
        self.assertEqual(self.audit["rail_counts"], rail_coverage()["global"])
        self.assertEqual(current["rail_counts"]["eligible"], self.audit["rail_counts"]["eligible"])
        self.assertGreaterEqual(current["rail_counts"]["timed"], self.audit["rail_counts"]["timed"])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "current.md"
            self.assertEqual(main(["--current", "--output", str(path)]), 0)
            self.assertEqual(path.read_text(encoding="utf-8"), render_report(current))
            self.assertEqual(main(["--current", "--output", str(path), "--check"]), 0)
    
    def test_removed_inventory_is_not_imported_by_app(self):
        root = Path(__file__).resolve().parents[1]
        app = (root / "app.py").read_text(encoding="utf-8")
        self.assertNotIn("render_weight_coverage", app)
        self.assertIn('preserved_modes = ["Estudos de troca","Referências históricas"]', app)
        self.assertIn('"Evidências e lacunas":"Referências históricas"', app)
        self.assertIn('"Pesos das 30 cidades":"Referências históricas"', app)
        self.assertIn('"Comparar mesmas viagens":"Referências históricas"', app)
        self.assertIn("render_city_decision(", app)

    def test_retired_inventory_renderers_have_no_python_consumers(self):
        import ast
        root = Path(__file__).resolve().parents[1]
        retired = {"base_weight_coverage_ui", "city_profiles_ui"}
        for module in retired:
            self.assertFalse((root / (module + ".py")).exists())
        consumers = []
        for path in root.rglob("*.py"):
            relative = path.relative_to(root)
            if any(part.startswith(".") or part in ("venv", "__pycache__", "site-packages")
                   for part in relative.parts):
                continue
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(relative))
            for node in ast.walk(tree):
                names = []
                if isinstance(node, ast.Import):
                    names = [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom) and node.module:
                    names = [node.module]
                elif isinstance(node, ast.Call) and node.args:
                    function = node.func
                    if ((isinstance(function, ast.Name) and function.id in ("__import__", "import_module"))
                            or (isinstance(function, ast.Attribute) and function.attr == "import_module")):
                        argument = node.args[0]
                        if isinstance(argument, ast.Constant) and isinstance(argument.value, str):
                            names = [argument.value]
                if any(name.split(".")[-1] in retired for name in names):
                    consumers.append(f"{relative}:{node.lineno}")
        self.assertEqual(consumers, [], "Retired UI renderers must have no consumers")

    def test_content_fingerprint_and_legacy_artifact(self):
        changed = deepcopy(self.audit)
        changed["rail_pairs"][0]["source_url"] = "https://example.org/reviewed"
        self.assertNotEqual(input_manifest(self.audit), input_manifest(changed))
        self.assertEqual(render_report(self.audit, {"unrelated": "a"}),
                         render_report(self.audit, {"unrelated": "b"}))
        legacy = render_legacy_annex(self.audit)
        decoded = json.loads(legacy)
        for key in ("legacy_evidence", "legacy_dq31", "legacy_summary"):
            self.assertEqual(decoded[key], json.loads(json.dumps(self.audit[key])))
        path = Path(__file__).resolve().parents[1] / "docs/audits/data24_legacy_evidence.json"
        self.assertEqual(path.read_text(encoding="utf-8"), legacy)
