"""QA01 artifact contract tests; no browser or production state required."""
import copy
from pathlib import Path
import tempfile
import unittest

from PIL import Image
from tools.visual_qa.contract import BASES, CASES, HEADINGS, case_key, case_base_count
from tools.visual_qa.report import validate


class VisualEvidenceTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.report = {"sha": "a" * 40, "cases": [], "errors": []}
        for case, width, height, theme, sidebar in CASES:
            key = case_key(case, width, theme, sidebar)
            folder = self.root / "baseline" / key
            folder.mkdir(parents=True)
            images = []
            for i in range(1, 5):
                name = f"{i:02d}-01.png"
                Image.new("RGB", (width, height)).save(folder / name)
                images.append(f"{key}/{name}")
            bases = BASES[:case_base_count(case)]
            self.report["cases"].append({
                "case": key, "viewport": [width, height], "theme": theme,
                "sidebar": sidebar, "errors": [], "images": images,
                "sections": dict.fromkeys(HEADINGS, 300),
                "cards": [{"base": b} for b in bases],
                "expected_fields": dict.fromkeys(bases, {"name": "synthetic"}),
                "contrast": {"measured": 100, "unsupported": 0, "minimum": 6.0, "issues": []},
                "section_framing": {h: {"heading_y":84,"header_bottom":60} for h in HEADINGS},
                "rail_highlights": [{"role": "Ida"}, {"role": "Retorno"}] if case == "rail" else [],
            })

    def check(self, report=None, sha=None):
        return validate(self.root, "baseline", report or self.report, sha)

    def test_complete_evidence(self):
        self.assertEqual(self.check(sha="a" * 40), [])

    def test_wrong_sha(self):
        self.assertTrue(self.check(sha="b" * 40))

    def test_missing_or_duplicate_case(self):
        report = copy.deepcopy(self.report)
        report["cases"].pop()
        self.assertTrue(self.check(report))
        report["cases"].append(report["cases"][0])
        self.assertTrue(self.check(report))

    def test_missing_image_or_section(self):
        row = self.report["cases"][0]
        image = row["images"].pop()
        self.assertTrue(self.check())
        row["images"].append(image)
        (self.root / "baseline" / image).unlink()
        self.assertTrue(self.check())

    def test_corrupt_or_wrong_dimensions(self):
        path = self.root / "baseline" / self.report["cases"][0]["images"][0]
        path.write_bytes(b"not a PNG")
        self.assertTrue(self.check())
        Image.new("RGB", (1, 1)).save(path)
        self.assertTrue(self.check())

    def test_wrong_city_association(self):
        self.report["cases"][0]["cards"].reverse()
        self.assertTrue(self.check())

    def test_missing_rail_evidence(self):
        row = next(c for c in self.report["cases"] if c["case"].startswith("rail-"))
        row["rail_highlights"] = []
        self.assertTrue(self.check())

    def test_candidate_contrast_gate_and_baseline_evidence(self):
        import shutil
        shutil.copytree(self.root / "baseline", self.root / "candidate")
        row = self.report["cases"][0]
        row["contrast"]["issues"] = [{"scope":"summary","text":"example","ratio":1.2,"required":4.5}]
        self.assertEqual(self.check(), [])
        self.assertTrue(validate(self.root, "candidate", self.report))

    def test_framing_gate(self):
        row = self.report["cases"][0]
        row["section_framing"][HEADINGS[0]]["heading_y"] = 20
        self.assertTrue(self.check())

    def test_contrast_formula(self):
        from tools.visual_qa.contrast import contrast_ratio, composite
        self.assertAlmostEqual(contrast_ratio([0,0,0], [255,255,255]), 21)
        self.assertAlmostEqual(contrast_ratio([255,255,255], [255,255,255]), 1)
        self.assertEqual(composite([0,0,0,.5], [200,200,200]), [100,100,100])

    def test_browser_error(self):
        self.report["cases"][0]["errors"].append("render failed")
        self.assertTrue(self.check())


if __name__ == "__main__":
    unittest.main()
