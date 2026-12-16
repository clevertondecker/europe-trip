import json
import unittest
from copy import deepcopy
from unittest.mock import patch

from fin16_housing_context_model import INDEX, load_fin16_context, project_fin16_context


class Fin16HousingContextTest(unittest.TestCase):
    def setUp(self):
        self.index = json.loads(INDEX.read_text(encoding="utf-8"))

    def test_documentary_snapshot_and_no_mutation(self):
        before = deepcopy(self.index)
        result = project_fin16_context(self.index)
        self.assertEqual(self.index, before)
        self.assertEqual(result, load_fin16_context())
        self.assertEqual(sum(v["documentary_records"] for v in result.values()), 81)
        self.assertEqual(sum(v["wifi_and_explicit_workspace"] for v in result.values()), 24)
        self.assertEqual(sum(v["wifi_and_dining_table_needing_adequacy_confirmation"] for v in result.values()), 10)
        self.assertEqual(sum(v["qualified"] for v in result.values()), 0)
        self.assertEqual(result["chatenois"]["wifi_and_explicit_workspace"], 9)

    def test_reject_scope_duplicate_and_admission(self):
        mutations = (
            lambda d: d.update(scope="production"),
            lambda d: d["bases"]["benfeld"]["documentary_ids"].append(d["bases"]["brumath"]["documentary_ids"][0]),
            lambda d: d["bases"]["benfeld"]["wifi_and_explicit_workspace"].append("missing"),
            lambda d: d["bases"]["benfeld"].update(qualified=1),
            lambda d: d["checks"].update(target_total_count=1),
            lambda d: d["checks"].update(physical_identity_count_certified=True),
        )
        for mutate in mutations:
            with self.subTest(mutate=mutate):
                data = deepcopy(self.index)
                mutate(data)
                with self.assertRaises(ValueError):
                    project_fin16_context(data)

    def test_ui_only_selected_and_existing_evidence_preserved(self):
        from streamlit.testing.v1 import AppTest
        script = """
from base04b_research_comparison_model import research_catalog
from base04b_research_comparison_ui import render_candidate_housing_references
render_candidate_housing_references(research_catalog(), ["benfeld", "colmar"], {"benfeld": "Benfeld", "colmar": "Colmar"})
"""
        app = AppTest.from_string(script, default_timeout=30).run()
        self.assertFalse(app.exception)
        captions = "\n".join(c.value for c in app.caption)
        self.assertIn("12 registros documentais", captions)
        self.assertIn("3 com Wi-Fi", captions)
        self.assertIn("0 novas cotações integrais qualificadas", captions)
        self.assertNotIn("22 registros documentais", captions)
        self.assertIn("Le Rohan", "\n".join(m.value for m in app.markdown))
        self.assertFalse(app.button)
        with patch("fin16_housing_context_model.load_fin16_context", side_effect=ValueError("invalid")):
            app = AppTest.from_string(script, default_timeout=30).run()
            self.assertFalse(app.exception)
            self.assertIn("Resumo FIN16 indisponível", "\n".join(c.value for c in app.caption))
            self.assertIn("Le Rohan", "\n".join(m.value for m in app.markdown))
