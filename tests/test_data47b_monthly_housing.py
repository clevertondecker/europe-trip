"""DATA47B: monthly asking prices are not dated all-inclusive quotes."""
import unittest
from copy import deepcopy
from unittest.mock import patch

from base_research_expanded_model import load_research
from data26a_housing_evidence_model import (
    load_housing_observations, project_housing_evidence, validate_housing_observations,
)
from ux132c2_living_coverage_model import build_living_view
from ux132c2_living_coverage_ui import _render_monthly_housing_offers


class MonthlyHousingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.research = load_research(include_candidates=True)
        cls.public = load_housing_observations(research=cls.research)

    def fixture(self):
        return {"schema_version": 1, "quotes": [],
                "monthly_offers": [deepcopy(self.public["monthly_offers"][0])]}

    def test_production_and_statistics(self):
        projection = project_housing_evidence(self.public, research=self.research)
        monthly = projection["monthly_offers"]
        self.assertEqual(monthly["documented"], len(self.public["monthly_offers"]))
        self.assertEqual(monthly["complete_quotes_from_monthly_offers"], 0)
        self.assertFalse(monthly["official_plan_modified"])
        self.assertEqual(projection["quotes"]["documented"], len(self.public["quotes"]))
        self.assertEqual(projection["market_indicators"]["covered"], len(self.public["market_indicators"]))
        for groups in monthly["by_base"].values():
            for group in groups:
                values = sorted(r["advertised_monthly"] for r in group["records"])
                self.assertEqual(group["stats"]["min"], min(values))
                self.assertEqual(group["stats"]["max"], max(values))
                self.assertEqual(group["stats"]["mean"], round(sum(values)/len(values), 2))
                self.assertTrue(all(r["utility_scope"] == group["utility_scope"] for r in group["records"]))
        self.assertEqual(project_housing_evidence({"schema_version": 1, "quotes": []},
                                                research=self.research)["monthly_offers"]["covered"], 0)

    def test_invalid_conditions(self):
        for field, value in (("capacity", 1), ("bedrooms", 2), ("min_stay_months", 3),
                             ("max_stay_months", 1), ("furnished", False),
                             ("available_on_dates", True), ("mandatory_fees_complete", True),
                             ("internet_verified", True), ("charges_monthly", -1),
                             ("advertised_monthly", 1), ("currency", "USD"),
                             ("listing_id", "123"), ("source_url", "https://example.org/"),
                             ("utility_scope", "free"), ("size_m2", float("nan"))):
            with self.subTest(field=field):
                data = self.fixture()
                data["monthly_offers"][0][field] = value
                with self.assertRaises(ValueError):
                    validate_housing_observations(data, research=self.research)
        data = self.fixture()
        data["monthly_offers"].append(deepcopy(data["monthly_offers"][0]))
        with self.assertRaises(ValueError):
            validate_housing_observations(data, research=self.research)

    def test_scope_and_view(self):
        historical = load_research()
        full = project_housing_evidence(research=self.research)["monthly_offers"]
        scoped = project_housing_evidence(research=historical)["monthly_offers"]
        ids = {r["id"] for r in historical["cities"]}
        self.assertEqual(scoped["by_base"], {k: v for k, v in full["by_base"].items() if k in ids})
        self.assertEqual(scoped["total"], len(ids))
        data = self.fixture()
        before = deepcopy(data)
        view = build_living_view(research=self.research, housing_observations=data)
        self.assertEqual(view["housing_monthly_offers"]["documented"], 1)
        self.assertTrue(all(r["housing_observations"] is None for r in view["rows"]))
        with patch("ux132c2_living_coverage_ui.st") as st:
            _render_monthly_housing_offers(view)
            summary, details = [call.args[0] for call in st.dataframe.call_args_list]
            self.assertEqual(len(summary), len(self.research["cities"]))
            self.assertEqual(len(details), 1)
            self.assertEqual(details[0]["EUR/mês anunciado"],
                             data["monthly_offers"][0]["advertised_monthly"])
        self.assertEqual(data, before)

    def test_undecomposed_monthly_totals_keep_unknown_components(self):
        german = next(r for r in self.public["monthly_offers"] if r["platform"] == "immowelt")
        data = {"schema_version": 1, "quotes": [], "monthly_offers": [deepcopy(german)]}
        validate_housing_observations(data, research=self.research)
        for field, value in (("rent_monthly", 0), ("charges_monthly", 0),
                             ("price_basis", "advertised_calendar_month_with_listed_charges"),
                             ("source_url", "https://www.immowelt.de/expose/invalid"),
                             ("max_stay_months", 1)):
            invalid = deepcopy(data)
            invalid["monthly_offers"][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_housing_observations(invalid, research=self.research)
        group = project_housing_evidence(data, research=self.research)["monthly_offers"]["by_base"][german["base_id"]][0]
        self.assertIsNone(group["records"][0]["rent_monthly"])
        self.assertIsNone(group["records"][0]["charges_monthly"])
        self.assertEqual(group["stats"]["median"], german["advertised_monthly"])

    def test_rentmovo_identity_and_documentary_duration(self):
        row = next(r for r in self.public["monthly_offers"] if r["platform"] == "rentmovo")
        data = {"schema_version": 1, "quotes": [], "monthly_offers": [deepcopy(row)]}
        validate_housing_observations(data, research=self.research)
        for field, value in (
            ("source_url", "https://www.rentmovo.com/apartments/"),
            ("listing_id", "another-apartment"), ("max_stay_months", "extension_by_arrangement"),
            ("charges_monthly", 0), ("available_on_dates", True),
        ):
            invalid = deepcopy(data)
            invalid["monthly_offers"][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_housing_observations(invalid, research=self.research)
        projected = project_housing_evidence(data, research=self.research)
        self.assertEqual(projected["monthly_offers"]["documented"], 1)
        self.assertEqual(projected["quotes"]["documented"], 0)

    def test_belgian_sources_preserve_price_components_and_unknown_area(self):
        for platform, amount in (("immoweb", 1000), ("le_cocoon", 1100)):
            row = next(r for r in self.public["monthly_offers"] if r["platform"] == platform)
            data = {"schema_version": 1, "quotes": [], "monthly_offers": [deepcopy(row)]}
            validate_housing_observations(data, research=self.research)
            result = project_housing_evidence(data, research=self.research)
            group = result["monthly_offers"]["by_base"][row["base_id"]][0]
            self.assertEqual(group["stats"]["median"], amount)
            self.assertEqual(result["quotes"]["documented"], 0)
            invalid = deepcopy(data)
            invalid["monthly_offers"][0]["listing_id"] = "another-listing"
            with self.assertRaises(ValueError):
                validate_housing_observations(invalid, research=self.research)
            if platform == "immoweb":
                self.assertEqual(row["rent_monthly"] + row["charges_monthly"], amount)
            else:
                self.assertIsNone(row["size_m2"])
                self.assertIsNone(row["charges_monthly"])
                invalid = deepcopy(data)
                invalid["monthly_offers"][0]["base_id"] = "liege"
                with self.assertRaises(ValueError):
                    validate_housing_observations(invalid, research=self.research)

    def test_jupas_numbered_offer_is_not_a_dated_quote(self):
        row = next(r for r in self.public["monthly_offers"] if r["platform"] == "jupas")
        data = {"schema_version": 1, "quotes": [], "monthly_offers": [deepcopy(row)]}
        result = project_housing_evidence(data, research=self.research)
        self.assertEqual(result["monthly_offers"]["by_base"]["trier"][0]["stats"]["median"], 1500)
        self.assertEqual(result["quotes"]["documented"], 0)
        for field, value in (("listing_id", "mm-plus-no-2"), ("base_id", "freiburg"),
                             ("source_url", "https://jupas.eu/trier"), ("max_stay_months", 1)):
            invalid = deepcopy(data)
            invalid["monthly_offers"][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_housing_observations(invalid, research=self.research)

    def test_stats_keep_utility_scopes_separate(self):
        data = self.fixture()
        row = deepcopy(data["monthly_offers"][0])
        row.update(listing_id="123456", source_url="https://www.morningcroissant.fr/appartement/test-123456",
                   utility_scope="partial", rent_monthly=500, charges_monthly=50, advertised_monthly=550)
        data["monthly_offers"].append(row)
        grouped = project_housing_evidence(data, research=self.research)["monthly_offers"]["by_base"]
        groups = grouped[row["base_id"]]
        self.assertEqual(len(groups), 2)
        self.assertEqual({g["count"] for g in groups}, {1})
