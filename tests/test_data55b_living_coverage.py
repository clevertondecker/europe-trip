"""DATA55B: assert actual coverage availability, not merely absence of exceptions."""
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest
from tests.nav_helpers import open_public
from ux132c2_living_coverage_model import build_living_view
from ux133a_coverage_model import scope_living, base_rows
from city_research_round2 import load_round2, coworking_alternatives

ROOT = Path(__file__).resolve().parents[1]


class LivingCoverageRegression(unittest.TestCase):
    def assert_living_available(self, app, expected):
        total = len(expected["base_names"])
        self.assertFalse(app.exception, [e.message for e in app.exception])
        self.assertFalse(any("Morar e trabalhar: informações indisponíveis" in w.value
                             for w in app.warning))
        self.assertFalse(any("Detalhamento indisponível nesta consulta" in w.value
                             for w in app.info))
        metrics = {m.label: m.value for m in app.metric}
        self.assertIn("Bases com moradia mensal qualificada", metrics)
        qualified = expected["housing_monthly_offers"]["qualified_covered"]
        self.assertEqual(metrics["Bases com moradia mensal qualificada"], f"{qualified}/{total}")
        self.assertIn("Internet residencial confirmada para 2027", metrics)
        table = next(d.value for d in app.dataframe if "Cidade-base" in d.value.columns)
        self.assertEqual(len(table), total)
        self.assertEqual(set(table["Cidade-base"]), set(expected["base_names"].values()))
        return table

    def test_full_real_app_and_targeted_cities(self):
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120).run()
        open_public(app, "Explorar", "Cobertura dos dados")
        original = deepcopy(app.session_state["advisor_plan"])
        full = build_living_view()
        scoped = scope_living(full, ["selestat", "saverne"])
        table = self.assert_living_available(app, full)
        self.assertTrue({"Sélestat", "Saverne"} <= set(table["Cidade-base"]))
        app.selectbox(key="ux133a_base_scope").select("Personalizada").run()
        app.multiselect(key="ux133a_base_scope_ids").set_value(["selestat", "saverne"]).run()
        table = self.assert_living_available(app, scoped)
        self.assertEqual(set(table["Cidade-base"]), {"Sélestat", "Saverne"})
        for base in ("selestat", "saverne"):
            app.selectbox(key="ux133a_city").select(base).run()
            if not app.checkbox(key="ux133a_housing_context").value:
                app.checkbox(key="ux133a_housing_context").check().run()
            self.assert_living_available(app, scoped)
        app.segmented_control(key="ux133a_mode").set_value("Pendências").run()
        self.assertFalse(any("Morar e trabalhar: informações indisponíveis" in w.value
                             for w in app.warning))
        app.segmented_control(key="ux133a_mode").set_value("Diagnóstico").run()
        self.assert_living_available(app, scoped)
        self.assertEqual(app.session_state["advisor_plan"], original)

    def test_current_catalog_contract(self):
        full = build_living_view()
        selected = {"selestat", "saverne"}
        view = scope_living(full, list(selected))
        self.assertEqual(set(view["base_names"]), selected)
        self.assertEqual(len(base_rows(view)), len(selected))
        inventory = view["housing_candidate_inventory"]
        by_base = inventory["by_base"]
        self.assertEqual(by_base, {k: v for k, v in full["housing_candidate_inventory"]["by_base"].items() if k in selected})
        for base in selected:
            self.assertTrue(by_base.get(base), base)
        self.assertEqual(inventory["documentary_candidates"], sum(map(len, by_base.values())))
        monthly = view["housing_monthly_offers"]
        for key in ("by_base", "records_by_base"):
            self.assertEqual(monthly[key], {k: v for k, v in full["housing_monthly_offers"][key].items() if k in selected})
        self.assertEqual(monthly["total"], len(selected))
        self.assertEqual(monthly["qualified"], sum(g["count"] for groups in monthly["by_base"].values() for g in groups))
        work = coworking_alternatives(load_round2(), "selestat")
        self.assertTrue(work)
        self.assertTrue(all(type(row["late_work_compatible"]) is bool for row in work))

    def test_partial_failure_is_visible_and_does_not_erase_other_domains(self):
        full = build_living_view()
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120).run()
        original = deepcopy(app.session_state["advisor_plan"])
        with patch("ux132_coverage_page.build_living_view",
                   side_effect=ValueError("DATA55B synthetic living failure")):
            open_public(app, "Explorar", "Cobertura dos dados")
            self.assertFalse(app.exception)
            self.assertTrue(any("Morar e trabalhar: informações indisponíveis" in w.value
                                for w in app.warning))
            self.assertTrue(any("Detalhamento indisponível nesta consulta" in w.value
                                for w in app.info))
            metrics = {m.label: m.value for m in app.metric}
            self.assertIn("Conexões com referência de ida", metrics)
            self.assertIn("Destinos com atrações catalogadas", metrics)
        app.run()
        self.assert_living_available(app, full)
        self.assertEqual(app.session_state["advisor_plan"], original)
