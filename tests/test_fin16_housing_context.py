import json
import unittest
from copy import deepcopy
from unittest.mock import patch

from fin16_housing_context_model import INDEX, load_fin16_context, project_fin16_context, shortlisted_references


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

    def test_shortlist_reconciles_to_original_records(self):
        seen = set()
        for base, row in self.index["bases"].items():
            references = shortlisted_references(base)
            self.assertTrue(references)
            for ident, name, url, batch, description in references:
                self.assertIn(ident, row["documentary_ids"])
                self.assertNotIn(ident, seen)
                seen.add(ident)
                records = json.loads(INDEX.with_name(
                    f"fin16_round{batch}_2026_12.json").read_text(encoding="utf-8"))["records"]
                source = next(r for r in records if r["record_id"] == ident)
                self.assertEqual((source["base_id"], source["name"], source["source_url"]), (base, name, url))
                self.assertIs(source["qualified"], False)
                self.assertTrue(url.startswith("https://"))
                self.assertTrue(description)
        self.assertEqual(len(seen), 9)
        self.assertEqual(shortlisted_references("colmar"), ())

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
        self.assertNotIn("Maison de Rosita", "\n".join(m.value for m in app.markdown))
        app.checkbox(key="fin16_show_housing_leads").set_value(True).run()
        self.assertFalse(app.exception)
        rendered = "\n".join(m.value for m in app.markdown)
        self.assertIn("Maison de Rosita", rendered)
        self.assertNotIn("Studio meublé entrée indépendante", rendered)
        self.assertFalse(app.button)
        with patch("fin16_housing_context_model.load_fin16_context", side_effect=ValueError("invalid")):
            app = AppTest.from_string(script, default_timeout=30).run()
            self.assertFalse(app.exception)
            self.assertIn("Resumo FIN16 indisponível", "\n".join(c.value for c in app.caption))
            self.assertIn("Le Rohan", "\n".join(m.value for m in app.markdown))
