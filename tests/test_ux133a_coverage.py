"""UX133A regressions: population, documentary parity and read-only navigation."""
import unittest
from copy import deepcopy

from streamlit.testing.v1 import AppTest
from base_research_expanded_model import load_research
from trip01_supplemental_discovery import build_exploration_discovery
from rec06_base_research_model import current_projection_options
from ux132_research_coverage_model import build_coverage_view
from ux132c1_attraction_coverage_model import build_attraction_view
from ux132c2_living_coverage_model import build_living_view
from ux133a_coverage_model import select_ids, scope_rail, scope_attractions, scope_living, base_rows, pending_rows, fare_in_scope, rail_pending_state, quote_window_summary, living_summary
from data24_coverage_model import coverage_counts
from data24_audit_model import attraction_counts


class CoverageScopesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.research = load_research(include_candidates=True)
        cls.discovery = build_exploration_discovery()
        cls.rail = build_coverage_view(research=cls.research, discovery=cls.discovery,
                                      projection_options=current_projection_options())
        cls.attractions = build_attraction_view(discovery=cls.discovery)
        cls.living = build_living_view(research=cls.research)

    def test_all_and_empty_populations(self):
        ids = [r["id"] for r in self.rail["bases"]]
        dest = [r["id"] for r in self.rail["destinations"]]
        self.assertEqual(select_ids(ids), ids)
        self.assertEqual(select_ids(ids, []), [])
        self.assertEqual(select_ids(ids, ["not-a-city"]), [])
        self.assertEqual(scope_rail(self.rail, ids, dest)["global"], self.rail["global"])
        self.assertEqual(scope_rail(self.rail, [], dest)["global"]["fraction"], None)
        self.assertEqual(scope_rail(self.rail, ids, [])["global"]["fraction"], None)
        self.assertEqual(scope_attractions(self.attractions, dest)["counts"], self.attractions["counts"])
        self.assertEqual(scope_attractions(self.attractions, [])["counts"]["attractions"], 0)
        full = scope_living(self.living, self.living["base_names"])
        for key in ("housing_monthly_offers", "housing_market_indicators", "housing_quotes", "housing_candidate_inventory"):
            self.assertEqual(full[key], self.living[key])
        self.assertEqual(len(base_rows(full)), len(self.living["base_names"]))
        empty = scope_living(self.living, [])
        self.assertEqual(empty["housing_monthly_offers"]["total"], 0)
        self.assertEqual(empty["housing_monthly_offers"]["documented"], 0)
        self.assertFalse(base_rows(empty))

    def test_independent_directions_and_denominator(self):
        destinations = [r["id"] for r in self.rail["destinations"]]
        selected = scope_rail(self.rail, ["mulhouse"], destinations)
        self.assertEqual({a for a, _ in selected["pairs"]}, {"mulhouse"})
        self.assertEqual({b for _, b in selected["pairs"]}, set(destinations))
        expected = coverage_counts(p["cell"]["category"] for (a, _), p in self.rail["pairs"].items() if a == "mulhouse")
        self.assertEqual(selected["global"], expected)
        subset = scope_attractions(self.attractions, ["colmar", "basel", "strasbourg"])
        self.assertTrue(any(d["id"] == "colmar" for d in subset["destinations"]))
        self.assertEqual(subset["counts"], attraction_counts(
            [d["destination"] for d in subset["destinations"]], [a for d in subset["destinations"] for a in d["rows"]]))
        # The origins are irrelevant to the independent attraction scope.
        self.assertEqual(scope_attractions(self.attractions, destinations)["counts"], self.attractions["counts"])

    def test_monthly_and_historical_scopes_are_not_conflated(self):
        before = deepcopy(self.living)
        ids = ["metz", "arlon", "lille"]
        scoped = scope_living(self.living, ids)
        monthly = scoped["housing_monthly_offers"]
        original = self.living["housing_monthly_offers"]
        self.assertEqual(monthly["total"], len(ids))
        self.assertEqual(monthly["qualified"], sum(g["count"] for k in ids for g in original["by_base"].get(k, [])))
        self.assertEqual(monthly["documented"], sum(len(original["records_by_base"].get(k, [])) for k in ids))
        self.assertEqual(monthly["preliminary"], monthly["documented"] - monthly["qualified"])
        self.assertEqual(monthly["covered"], len(monthly["records_by_base"]))
        self.assertEqual(scoped["counts"]["bases"], sum(r["id"] in ids for r in self.living["rows"]))
        self.assertEqual(self.living, before)

    def test_pending_uses_canonical_gaps_and_separates_negative(self):
        scoped = scope_living(self.living, ["metz", "arlon"])
        rows = pending_rows(scoped)
        self.assertTrue(all(r["id"] in ("metz", "arlon") for r in rows))
        self.assertTrue(any(r["relevance"] == "Para decidir" for r in rows))
        self.assertTrue(any(r["relevance"] == "Não classificada" for r in rows))
        negative = deepcopy(scoped)
        row = next(r for r in negative["rows"] if r["id"] == "metz")
        row["remote_work"]["residential_internet_2027"] = False
        self.assertEqual(next(r for r in base_rows(negative) if r["id"] == "metz")["internet"], "Evidência negativa")
        row["remote_work"]["residential_internet_2027"] = None
        self.assertEqual(next(r for r in base_rows(negative) if r["id"] == "metz")["internet"], "Não confirmada")


    def test_fare_inventory_preserves_research_only_endpoints(self):
        from data26b1_fare_reference_model import load_fare_references
        from rail_evidence_unified_model import canonical_place
        refs = load_fare_references()
        bases = {canonical_place(r["id"]) for r in self.rail["bases"]}
        destinations = {canonical_place(r["id"]) for r in self.rail["destinations"]}
        for rows in (refs["references"], refs["gaps"]):
            self.assertEqual([r for r in rows if fare_in_scope(r, bases, destinations, all_destinations=True)], rows)
        research_only = [r for r in refs["gaps"] if canonical_place(r["destination_id"]) == "bern"]
        self.assertTrue(research_only)
        self.assertTrue(all(fare_in_scope(r, bases, destinations, all_destinations=True) for r in research_only))
        self.assertFalse(any(fare_in_scope(r, bases, [], all_destinations=False) for r in research_only))
        self.assertFalse(any(fare_in_scope(r, [], destinations, all_destinations=True) for r in research_only))
        self.assertTrue(all(fare_in_scope(r, bases, destinations, all_destinations=True, reverse=True)
                            for r in refs.get("return_references", [])))

    def test_rail_pending_canonical_quality_parity(self):
        from rec10_recommendation_policy import usable_time
        clean = {"category": "historical"}
        self.assertIsNone(rail_pending_state(clean))
        for conflict in (
                {"status": "crosscheck_pending"}, {"status": "unreproduced_snapshot"},
                {"legacy_divergent_sources": True}, {"conflict_with_legacy": True},
                {"data26c_quality_review": {"modality_status": "inconclusive"}},
                {"data26c_quality_review": {"selected_summary_reproduced": False}}):
            cell = {**clean, **conflict}
            self.assertFalse(usable_time(cell))
            self.assertEqual(rail_pending_state(cell), "A confirmar")
        self.assertIsNone(rail_pending_state({**clean, "legacy_divergent_sources": True, "legacy_variation_reconciled": True}))
        self.assertEqual(rail_pending_state({"category": "no_time"}), "Sem tempo ferroviário")
        self.assertIsNone(rail_pending_state({"category": "local"}))

    def test_quotes_require_exact_window_and_comparable_currency(self):
        from rec08_economic_comparison_model import housing_window
        window = housing_window()
        same = {"checkin": window["checkin"], "checkout": window["checkout"]}
        wrong = {"checkin": "2027-09-19", "checkout": "2027-11-16"}
        groups = [{**wrong, "currency": "EUR", "documented": 4, "complete_documentation": 4},
                  {**same, "currency": "EUR", "documented": 2, "complete_documentation": 2},
                  {**same, "currency": "CHF", "documented": 2, "complete_documentation": 2}]
        self.assertEqual(quote_window_summary({"groups": groups}, window), {"documented": 4, "complete": 2})
        living = deepcopy(scope_living(self.living, ["metz"]))
        living["housing_quotes"]["by_base"]["metz"] = {"groups": groups, "documented": 8}
        self.assertEqual(living_summary(living, window)["three_complete"], 0)
        self.assertTrue(any("Cotações comparáveis" in r["information"] for r in pending_rows(living, window=window)))
        groups[1]["documented"] = groups[1]["complete_documentation"] = 3
        self.assertEqual(living_summary(living, window)["three_complete"], 1)
        result = pending_rows(living, window=window)
        self.assertFalse(any("Cotações comparáveis" in r["information"] for r in result))
        self.assertTrue(any(r["information"] == "Confirmar cotações documentadas" for r in result))
        self.assertTrue(any("confirmação independente" in r["evidence"] for r in result))


APP = """
import streamlit as st
from trip_plan_model import new_plan
from ux502_destination_interests_model import empty_interests
from ux132_coverage_page import render_research_coverage
if "advisor_plan" not in st.session_state:
    st.session_state["advisor_plan"] = new_plan()
    st.session_state["ux502_interests"] = empty_interests()
render_research_coverage()
"""


class CoveragePageTests(unittest.TestCase):
    def test_base_scope_does_not_change_attractions_and_empty_interest(self):
        app = AppTest.from_string(APP, default_timeout=90).run()
        self.assertFalse(app.exception)
        metrics = lambda: {m.label: m.value for m in app.metric}
        all_attractions = metrics()["Destinos com atrações catalogadas"]
        app.selectbox(key="ux133a_base_scope").select("Personalizada").run()
        app.multiselect(key="ux133a_base_scope_ids").set_value(["mulhouse"]).run()
        self.assertFalse(app.exception)
        self.assertEqual(metrics()["Destinos com atrações catalogadas"], all_attractions)
        app.selectbox(key="ux133a_destination_scope").select("De interesse").run()
        self.assertFalse(app.exception)
        self.assertEqual(metrics()["Destinos com atrações catalogadas"], "N/A")
        self.assertEqual(metrics()["Conexões com referência de ida"], "N/A")
        app.segmented_control(key="ux133a_mode").set_value("Pendências").run()
        self.assertFalse(app.exception)
        app.segmented_control(key="ux133a_mode").set_value("Diagnóstico").run()
        self.assertFalse(app.exception)
        self.assertEqual(app.multiselect(key="ux133a_base_scope_ids").value, ["mulhouse"])
        self.assertEqual(app.selectbox(key="ux133a_destination_scope").value, "De interesse")

    def test_pending_detail_opens_exact_pair_and_preserves_plan(self):
        app = AppTest.from_string(APP, default_timeout=90).run()
        before = deepcopy(app.session_state["advisor_plan"])
        app.segmented_control(key="ux133a_mode").set_value("Pendências").run()
        app.selectbox(key="ux133a_pending_domain").select("Transporte").run()
        app.selectbox(key="ux133a_pending_relevance").select("Não classificada").run()
        self.assertFalse(app.exception)
        selector = app.selectbox(key="ux133a_pending_detail")
        selected = selector.value
        self.assertEqual(selected[0], "Transporte")
        self.assertLessEqual(len(selector.options), 30)
        app.button(key="ux133a_open_pending").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.segmented_control(key="ux133a_mode").value, "Diagnóstico")
        self.assertEqual(app.segmented_control(key="ux133a_area").value, "Transporte")
        self.assertEqual(app.selectbox(key="ux132_detail_Cidades-base").value, selected[1])
        self.assertEqual(app.selectbox(key="ux132_connection_bases").value, selected[2])
        self.assertEqual(app.session_state["advisor_plan"], before)

    def test_consolidated_subject_indicators_are_scoped(self):
        app = AppTest.from_string(APP, default_timeout=90).run()
        app.selectbox(key="ux133a_base_scope").select("Personalizada").run()
        app.multiselect(key="ux133a_base_scope_ids").set_value(["metz"]).run()
        app.checkbox(key="ux133a_subject_summary_visible").check().run()
        self.assertFalse(app.exception)
        table = next(d.value for d in app.dataframe if "Bases no recorte" in d.value.columns)
        self.assertEqual(len(table), 7)
        self.assertTrue(all(str(value).endswith("/1") for value in table["Bases no recorte"]))
