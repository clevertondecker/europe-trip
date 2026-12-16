"""DATA47A: public STR market indicators never qualify a stay."""
import unittest
from copy import deepcopy
from unittest.mock import patch

from base_research_expanded_model import load_research
from data26a_housing_evidence_model import (
    load_housing_observations, project_housing_evidence,
    validate_housing_observations,
)
from ux132c2_living_coverage_model import build_living_view
from ux132c2_living_coverage_ui import _render_housing_market_indicators


class HousingMarketIndicatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.research = load_research(include_candidates=True)

    def fixture(self):
        return {"schema_version": 1, "quotes": [], "market_indicators": [{
            "base_id": "metz", "provider": "airdna", "market_name": "Metz",
            "geography": "provider_named_market",
            "source_url": "https://www.airdna.co/vacation-rental-data/app/fr/grand-est/metz/overview",
            "source_locator": "Short-term rental market summary — Metz — market summary paragraph",
            "checked_at": "2026-12-03", "source_updated_at": "2026-11-24",
            "period_end_month": "2026-10", "period_months": 12, "currency": "USD",
            "adr": 86, "active_listings": 862, "occupancy_pct": 63,
            "population": "mixed_short_term_rental_types_and_channels",
            "limitations": "Unfiltered host revenue, not a guest quote.",
        }]}

    def test_production_and_legacy_contract(self):
        data = load_housing_observations(research=self.research)
        result = project_housing_evidence(data, research=self.research)
        self.assertEqual(result["market_indicators"]["covered"], len(data["market_indicators"]))
        self.assertEqual(result["market_indicators"]["total"], len(self.research["cities"]))
        self.assertEqual(result["market_indicators"]["complete_quotes_from_indicators"], 0)
        self.assertEqual(result["quotes"]["documented"], len(data["quotes"]))
        scope = {row["id"] for row in self.research["cities"]}
        visible = [row for row in data["candidates"] if row["base_id"] in scope]
        excluded = [row for row in data["candidates"] if row["base_id"] not in scope]
        self.assertEqual(result["candidates"]["documentary_candidates"], len(visible))
        self.assertEqual(set(result["candidates"]["by_base"]), {row["base_id"] for row in visible})
        from base04b_research_comparison_model import CANDIDATES
        self.assertTrue(all(row["base_id"] in CANDIDATES and row["quote_total"] is None
                            for row in excluded))
        legacy = project_housing_evidence({"schema_version": 1, "quotes": []}, research=self.research)
        self.assertEqual(legacy["market_indicators"]["covered"], 0)

    def test_public_inventory_projects_historical_scope_without_losing_validation(self):
        historical = load_research()
        ids = {row["id"] for row in historical["cities"]}
        full = project_housing_evidence(research=self.research)
        scoped = project_housing_evidence(research=historical)
        expected = {key: value for key, value in full["market_indicators"]["by_base"].items()
                    if key in ids}
        self.assertLess(len(expected), full["market_indicators"]["covered"])
        self.assertEqual(scoped["market_indicators"]["by_base"], expected)
        self.assertEqual(scoped["market_indicators"]["total"], len(ids))
        self.assertEqual(scoped["market_indicators"]["covered"], len(expected))
        self.assertEqual(scoped["market_indicators"]["missing_base_ids"], sorted(ids - set(expected)))
        self.assertEqual(scoped["quotes"]["by_base"],
                         {k: v for k, v in full["quotes"]["by_base"].items() if k in ids})
        self.assertEqual(scoped["candidates"]["by_base"],
                         {k: v for k, v in full["candidates"]["by_base"].items() if k in ids})
        view = build_living_view(research=historical)
        self.assertEqual(view["housing_market_indicators"], scoped["market_indicators"])
        self.assertEqual(set(view["base_names"]), ids)

    def test_explicit_payload_still_requires_supplied_scope(self):
        historical = load_research()
        ids = {row["id"] for row in historical["cities"]}
        data = load_housing_observations(research=self.research)
        extra = next(row for row in data["market_indicators"] if row["base_id"] not in ids)
        fixture = {"schema_version": 1, "quotes": [], "market_indicators": [deepcopy(extra)]}
        with self.assertRaises(ValueError):
            project_housing_evidence(fixture, research=historical)

    def test_invalid_indicators(self):
        for field, value in (
            ("base_id", "unknown"), ("adr", 0), ("adr", True), ("adr", float("nan")),
            ("active_listings", 0), ("active_listings", 1.5), ("occupancy_pct", 101),
            ("currency", "EUR"), ("period_months", 1), ("period_end_month", "2026-12"),
            ("source_url", "https://example.org/"), ("population", "entire_unit_only"),
            ("source_url", "https://www.airdna.co/vacation-rental-data/app/fr/grand-est/nancy/overview"),
            ("market_name", "Nancy"), ("source_locator", "line 15"),
            ("source_updated_at", "2026-12-04"), ("source_updated_at", "2026-10-01"),
            ("geography", "confirmed_municipality"),
        ):
            with self.subTest(field=field, value=value):
                data = self.fixture()
                data["market_indicators"][0][field] = value
                with self.assertRaises(ValueError):
                    validate_housing_observations(data, research=self.research)
        data = self.fixture()
        data["market_indicators"].append(deepcopy(data["market_indicators"][0]))
        with self.assertRaises(ValueError):
            validate_housing_observations(data, research=self.research)

    def test_regional_row_requires_specific_market(self):
        data = load_housing_observations(research=self.research)
        regional = next(r for r in data["market_indicators"] if r["base_id"] == "dijon")
        fixture = {"schema_version": 1, "quotes": [], "market_indicators": [deepcopy(regional)]}
        validate_housing_observations(fixture, research=self.research)
        fixture["market_indicators"][0]["source_locator"] = "Largest markets — Besancon — named market table row"
        with self.assertRaises(ValueError):
            validate_housing_observations(fixture, research=self.research)

    def test_separation_and_ui(self):
        data = self.fixture()
        before = deepcopy(data)
        view = build_living_view(research=self.research, housing_observations=data)
        market = view["housing_market_indicators"]
        self.assertEqual(market["covered"], 1)
        self.assertEqual(market["by_base"]["metz"]["adr"], 86)
        self.assertFalse(market["official_plan_modified"])
        self.assertTrue(all(r["housing_observations"] is None for r in view["rows"]))
        with patch("ux132c2_living_coverage_ui.st") as st:
            _render_housing_market_indicators(view)
            rows = st.dataframe.call_args.args[0]
            self.assertEqual(len(rows), len(self.research["cities"]))
            metz = next(r for r in rows if r["Cidade-base"] == "Metz")
            self.assertEqual(metz["ADR (USD/noite reservada)"], 86)
            self.assertEqual(metz["12 meses até"], "2026-10")
            self.assertEqual(metz["Atualização da fonte"], "2026-11-24")
            self.assertEqual(sum(r["Estado"] == "Pesquisa pendente" for r in rows),
                             len(self.research["cities"]) - 1)
        self.assertEqual(data, before)
