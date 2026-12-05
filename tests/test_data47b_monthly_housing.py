"""DATA47B: documentary qualification, never a dated stay quote."""
import unittest
from copy import deepcopy
from statistics import mean, median
from unittest.mock import patch

from base_research_expanded_model import load_research
from data26a_housing_evidence_model import (
    load_housing_observations, project_housing_evidence, validate_housing_observations,
)
from ux132c2_living_coverage_model import build_living_view
from ux132c2_living_coverage_ui import _render_monthly_housing_offers


def offer(ident="900001", price=1000):
    # Synthetic test input, not a production listing or external observation.
    return {"base_id": "metz", "platform": "morningcroissant", "listing_id": ident,
            "name": "Test apartment", "source_url": f"https://www.morningcroissant.fr/appartement/test-{ident}",
            "checked_at": "2026-12-03", "source_locator": "Test source", "snapshot_age": "today",
            "price_basis": "advertised_calendar_month_with_listed_charges", "currency": "EUR",
            "private_entire_unit": True, "furnished": True, "private_bathroom": True, "kitchen": True,
            "capacity": 2, "size_m2": 40, "bedrooms": 1, "min_stay_months": 1, "max_stay_months": 12,
            "rent_monthly": price - 100, "charges_monthly": 100, "advertised_monthly": price,
            "refundable_deposit": None, "cleaning_fee": None, "other_fee": None, "utility_scope": "all",
            "available_on_dates": None, "mandatory_fees_complete": None, "internet_verified": None,
            "workspace_verified": None, "notes": "Synthetic test evidence",
            "location": {"municipality": "Metz", "country": "França", "basis": "Test locality"},
            "utilities": {"water": True, "electricity": True, "heating": True, "internet": True},
            "source_status": "indexed_snapshot", "source_rechecked_at": None,
            "evidence_issues": [], "seasonal_surcharges": []}


def payload(*rows):
    return {"schema_version": 1, "quotes": [], "monthly_offers": list(rows)}


class MonthlyHousingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.research = load_research(include_candidates=True)
        cls.public = load_housing_observations(research=cls.research)

    def project(self, *rows):
        return project_housing_evidence(payload(*rows), research=self.research)["monthly_offers"]

    def test_production_and_statistics(self):
        p = project_housing_evidence(self.public, research=self.research)
        monthly = p["monthly_offers"]
        self.assertEqual(monthly["documented"], len(self.public["monthly_offers"]))
        self.assertEqual(monthly["qualified"] + monthly["preliminary"], monthly["documented"])
        self.assertEqual(monthly["covered"], len(monthly["records_by_base"]))
        self.assertEqual(monthly["qualified_covered"], len(monthly["by_base"]))
        self.assertEqual(monthly["complete_quotes_from_monthly_offers"], 0)
        self.assertFalse(monthly["official_plan_modified"])
        self.assertEqual(p["quotes"]["documented"], len(self.public["quotes"]))
        self.assertEqual(p["market_indicators"]["covered"], len(self.public["market_indicators"]))
        for groups in monthly["by_base"].values():
            for g in groups:
                values = [r["advertised_monthly"] for r in g["records"]]
                self.assertEqual(g["stats"], {"min": min(values), "max": max(values),
                                             "mean": round(mean(values), 2), "median": round(median(values), 2)})
                self.assertTrue(all(r["evidence_state"] == "qualified" and
                                    r["utilities"] == g["utilities"] for r in g["records"]))
        self.assertEqual(self.project()["covered"], 0)

    def test_fixed_statistics_and_preliminary_exclusion(self):
        a, b, c, d = offer("900001", 800), offer("900002", 1100), offer("900003", 1500), offer("900004", 9000)
        d["evidence_issues"] = ["capacity_conflict"]
        result = self.project(a, b, c, d)
        self.assertEqual(result["documented"], 4)
        self.assertEqual(result["qualified"], 3)
        self.assertEqual(result["preliminary"], 1)
        self.assertEqual(result["with_three_same_scope"], 1)
        self.assertEqual(result["by_base"]["metz"][0]["stats"],
                         {"min": 800, "mean": 1133.33, "median": 1100, "max": 1500})
        self.assertEqual(result["records_by_base"]["metz"][-1]["evidence_state"], "preliminary")
        only = self.project(d)
        self.assertEqual((only["covered"], only["qualified_covered"]), (1, 0))
        self.assertNotIn("metz", only["by_base"])

    def test_price_scope_and_remote_signal_guards(self):
        for ident, issue in (("108576607", "maximum_stay_unknown"),
                             ("115372129", "maximum_stay_unknown"),
                             ("3564246769", "published_window_outside_trip")):
            row = deepcopy(next(r for r in self.public["monthly_offers"] if r["listing_id"] == ident))
            row["max_stay_months"] = 3
            row["evidence_issues"].remove(issue)
            self.assertEqual(self.project(row)["qualified"], 0)
            row["evidence_issues"] = []
            with self.assertRaises(ValueError):
                self.project(row)
        row = offer()
        row["remote_work_signal"] = {"download_mbps": 1, "upload_mbps": None, "workspace_advertised": False}
        self.assertEqual(self.project(row)["qualified"], 1)
        row["remote_work_signal"]["download_mbps"] = True
        with self.assertRaises(ValueError):
            self.project(row)

    def test_invalid_conditions(self):
        for field, value in (("capacity", 1), ("bedrooms", 3), ("bedrooms", -1), ("bedrooms", True), ("min_stay_months", 3),
                             ("max_stay_months", 1), ("furnished", False),
                             ("available_on_dates", True), ("mandatory_fees_complete", True),
                             ("internet_verified", True), ("charges_monthly", -1),
                             ("advertised_monthly", 1), ("currency", "USD"),
                             ("listing_id", "123"), ("source_url", "https://example.org/"),
                             ("utility_scope", "free"), ("size_m2", float("nan")),
                             ("base_id", "nancy"), ("source_status", "redirected"),
                             ("source_rechecked_at", "2026-12-03"),
                             ("evidence_issues", ["not_a_reason"])):
            with self.subTest(field=field):
                row = offer()
                row[field] = value
                with self.assertRaises(ValueError):
                    self.project(row)
        with self.assertRaises(ValueError):
            self.project(offer(), offer())
        row = offer()
        row["location"]["municipality"] = "Nancy"
        with self.assertRaises(ValueError):
            self.project(row)
        row = offer()
        row["utilities"]["electricity"] = False
        with self.assertRaises(ValueError):
            self.project(row)

    def test_two_bedrooms_eligible_but_not_pooled_with_compact_units(self):
        from housing_finance_model import monthly_finance_rows
        from rec08_economic_comparison_model import housing_window
        studio, one, two = [offer(str(900001+i),800+i*200) for i in range(3)]
        studio["bedrooms"] = 0
        two["bedrooms"] = 2
        result = self.project(studio,one,two)
        self.assertEqual(result["qualified"],3)
        self.assertEqual(result["with_three_same_scope"],0)
        self.assertEqual(sorted(g["count"] for g in result["by_base"]["metz"]),[1,2])
        options = monthly_finance_rows(result["records_by_base"]["metz"],housing_window(),set())
        self.assertEqual(len(options),3)
        self.assertTrue(any(o["monthly_reference"]["bedrooms"]==2 for o in options))
        self.assertTrue(all(not o["complete_expense"] for o in options))
        two["private_entire_unit"] = False
        with self.assertRaises(ValueError):
            self.project(two)

    def test_utility_profiles_and_unknowns_never_pool(self):
        a, b, c, d = [offer(str(900001 + i)) for i in range(4)]
        a["utilities"]["heating"] = False
        b["utilities"]["electricity"] = False
        c["utilities"]["water"] = None
        d["utilities"]["water"] = None
        for row in (a, b, c, d):
            row["utility_scope"] = "partial"
        groups = self.project(a, b, c, d)["by_base"]["metz"]
        self.assertEqual(len(groups), 4)
        self.assertEqual({g["count"] for g in groups}, {1})

    def test_seasonal_schedule_preserves_advertised_price(self):
        a, b = offer("900001", 1100), offer("900002", 1100)
        b["seasonal_surcharges"] = [{"amount": 100, "months": [1, 2, 3, 10, 11, 12],
                                    "basis": "mandatory_per_calendar_month", "description": "Synthetic heating fee"}]
        groups = self.project(a, b)["by_base"]["metz"]
        self.assertEqual(len(groups), 2)
        seasonal = next(g for g in groups if g["seasonal_surcharges"])
        self.assertEqual(seasonal["stats"]["median"], 1100)
        self.assertEqual(seasonal["seasonal_surcharges"][0]["amount"], 100)
        b["seasonal_surcharges"][0]["months"] = [0, 10]
        with self.assertRaises(ValueError):
            self.project(b)

    def test_source_redirect_and_negotiated_duration(self):
        row = offer()
        row.update(source_status="redirected", source_rechecked_at="2026-12-03",
                   evidence_issues=["source_redirected"])
        self.assertEqual(self.project(row)["qualified"], 0)
        row["evidence_issues"] = []
        with self.assertRaises(ValueError):
            self.project(row)
        row = offer()
        row.update(platform="immowelt", listing_id="11111111-1111-1111-1111-111111111111",
                   source_url="https://www.immowelt.de/expose/11111111-1111-1111-1111-111111111111",
                   price_basis="advertised_monthly_total_undecomposed", rent_monthly=None, charges_monthly=None,
                   max_stay_months="extension_by_arrangement", evidence_issues=["duration_by_arrangement"])
        self.assertEqual(self.project(row)["qualified"], 0)
        row["evidence_issues"] = []
        with self.assertRaises(ValueError):
            self.project(row)

    def test_undecomposed_monthly_totals_keep_unknown_components(self):
        row = offer()
        row.update(platform="immowelt", listing_id="11111111-1111-1111-1111-111111111111",
                   source_url="https://www.immowelt.de/expose/11111111-1111-1111-1111-111111111111",
                   price_basis="advertised_monthly_total_undecomposed", rent_monthly=None, charges_monthly=None)
        group = self.project(row)["by_base"]["metz"][0]
        self.assertIsNone(group["records"][0]["rent_monthly"])
        self.assertIsNone(group["records"][0]["charges_monthly"])
        self.assertEqual(group["stats"]["median"], 1000)
        row["charges_monthly"] = 0
        with self.assertRaises(ValueError):
            self.project(row)

    def test_incomplete_price_context_never_satisfies_stay_gate(self):
        from housing_finance_model import monthly_reference_terms
        from rec08_economic_comparison_model import housing_window
        row = offer()
        row.update(platform="pap", listing_id="r991001",
                   source_url="https://www.pap.fr/annonces/appartement-metz-r991001",
                   price_basis="advertised_monthly_total_undecomposed",
                   rent_monthly=None, charges_monthly=None,
                   min_stay_months=None, max_stay_months=None,
                   capacity=None,
                   evidence_issues=["minimum_stay_unknown", "maximum_stay_unknown",
                                    "occupancy_uncertain"])
        result = self.project(row)
        self.assertEqual(result["qualified"], 0)
        self.assertEqual(result["preliminary"], 1)
        self.assertEqual(result["by_base"], {})
        terms = monthly_reference_terms(result["records_by_base"]["metz"][0], housing_window())
        self.assertIsNone(terms["minimum_met"])
        self.assertIsNone(terms["maximum_met"])
        self.assertFalse(terms["applicable"])
        self.assertFalse(terms["complete_expense"])
        for issue in row["evidence_issues"]:
            with self.subTest(issue=issue), self.assertRaises(ValueError):
                self.project({**row, "evidence_issues": [i for i in row["evidence_issues"] if i != issue]})
        incompatible = {**row, "platform": "hc24", "listing_id": "aa991002",
                        "source_url": "https://www.hc24.de/de/expose/aa991002/",
                        "capacity": 2, "min_stay_days": 90,
                        "evidence_issues": ["minimum_stay_incompatible", "maximum_stay_unknown"]}
        result = self.project(incompatible)
        self.assertEqual(result["qualified"], 0)
        self.assertFalse(monthly_reference_terms(
            result["records_by_base"]["metz"][0], housing_window())["minimum_met"])
        with self.assertRaises(ValueError):
            self.project({**incompatible, "min_stay_days": 30})
        for platform, ident, url in (
            ("clevacances", "991003", "https://www.clevacances.com/fr/hebergement/991003-test"),
            ("leboncoin", "991004", "https://www.leboncoin.fr/ad/locations/991004"),
            ("kleinanzeigen", "991005", "https://www.kleinanzeigen.de/s-anzeige/test/991005-203-9360"),
        ):
            with self.subTest(platform=platform):
                self.assertEqual(self.project({**row, "platform": platform,
                    "listing_id": ident, "source_url": url})["preliminary"], 1)

    def test_tourism_reference_with_conflicting_versions_stays_preliminary(self):
        row = offer()
        row.update(base_id="haguenau", platform="explore_grand_est",
                   listing_id="chez-xavier-moder",
                   source_url="https://www.explore-grandest.com/offres/hebergements/locations-vacances/gite-2-pieces-dans-une-maison-au-bord-de-la-moder-a-haguenau/",
                   price_basis="advertised_monthly_total_undecomposed",
                   rent_monthly=None, charges_monthly=None,
                   location={"municipality": "Haguenau", "country": "França", "basis": "Test locality"},
                   min_stay_months=None, min_stay_days=3, max_stay_months=None,
                   evidence_issues=["maximum_stay_unknown", "conflicting_versions"])
        result = self.project(row)
        self.assertEqual(result["qualified"], 0)
        self.assertEqual(result["preliminary"], 1)
        self.assertEqual(result["by_base"], {})
        for changes in ({"evidence_issues": ["maximum_stay_unknown"]},
                        {"max_stay_months": 3},
                        {"source_url": "https://www.explore-grandest.com/"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.project({**row, **changes})

    def test_unknown_maximum_is_preliminary_not_unlimited(self):
        from housing_finance_model import monthly_reference_terms
        from rec08_economic_comparison_model import housing_window
        row = offer()
        row.update(platform="roomlala", listing_id="991003",
                   source_url="https://www.roomlala.be/listing/test-991003",
                   price_basis="advertised_monthly_total_undecomposed",
                   rent_monthly=None, charges_monthly=None,
                   max_stay_months=None, evidence_issues=["maximum_stay_unknown"])
        result = self.project(row)
        self.assertEqual(result["qualified"], 0)
        self.assertEqual(result["preliminary"], 1)
        record = result["records_by_base"]["metz"][0]
        terms = monthly_reference_terms(record, housing_window())
        self.assertIsNone(terms["maximum_met"])
        self.assertFalse(terms["applicable"])
        for changes in ({"evidence_issues": []}, {"max_stay_months": "unlimited"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.project({**row, **changes})

    def test_roomlala_unresolved_couple_surcharge_is_preliminary(self):
        row = offer()
        row.update(platform="roomlala", listing_id="991001",
                   source_url="https://www.roomlala.fr/listing/test-991001",
                   price_basis="advertised_monthly_total_undecomposed",
                   rent_monthly=None, charges_monthly=None,
                   evidence_issues=["couple_price_uncertain"],
                   min_stay_months=None, min_stay_days=3, max_stay_months=3)
        result = self.project(row)
        self.assertEqual(result["qualified"], 0)
        self.assertEqual(result["preliminary"], 1)
        self.assertEqual(result["by_base"], {})
        for changes in ({"evidence_issues": []},
                        {"min_stay_days": True},
                        {"min_stay_months": 1},
                        {"max_stay_months": "unlimited"},
                        {"source_url": "https://www.roomlala.fr/listing/test-991002"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.project({**row, **changes})
        monthly = {**row, "min_stay_months": 1}
        del monthly["min_stay_days"]
        self.assertEqual(self.project(monthly)["preliminary"], 1)

    def test_flatio_price_and_minimum_in_days_are_not_calendar_months(self):
        from housing_finance_model import monthly_reference_terms
        from rec08_economic_comparison_model import housing_window
        row = offer()
        row.update(platform="flatio", listing_id="991001",
                   source_url="https://www.flatio.com/rent/apartment/991001-metz",
                   price_basis="advertised_average_per_30_days",
                   rent_monthly=None, charges_monthly=None, min_stay_months=None,
                   min_stay_days=30, max_stay_months="unlimited")
        result = self.project(row)
        self.assertEqual(result["qualified"], 1)
        record = result["records_by_base"]["metz"][0]
        terms = monthly_reference_terms(record, housing_window())
        self.assertTrue(terms["applicable"])
        self.assertFalse(terms["complete_expense"])
        self.assertFalse(monthly_reference_terms(record, {
            "checkin": "2027-09-29", "checkout": "2027-10-28"})["applicable"])
        self.assertTrue(monthly_reference_terms(record, {
            "checkin": "2027-09-29", "checkout": "2027-10-29"})["applicable"])
        self.assertEqual(result["by_base"]["metz"][0]["price_basis"], "advertised_average_per_30_days")
        self.assertEqual(len(self.project(offer(), row)["by_base"]["metz"]), 2)
        for changes in ({"price_basis": "advertised_monthly_total_undecomposed"},
                        {"min_stay_days": True}, {"min_stay_months": 1},
                        {"max_stay_months": 2},
                        {"source_url": "https://www.flatio.com/rent/apartment/991002-metz"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.project({**row, **changes})

    def test_rented_hc24_history_is_not_a_qualified_offer(self):
        from housing_finance_model import monthly_reference_terms
        from rec08_economic_comparison_model import housing_window
        row = offer()
        row.update(platform="hc24", listing_id="we991001",
                   source_url="https://www.hc24.de/de/expose/we991001/",
                   price_basis="advertised_monthly_total_undecomposed",
                   rent_monthly=None, charges_monthly=None, min_stay_months=None,
                   min_stay_days=30, max_stay_months=None,
                   evidence_issues=["already_rented"], historical_rented_since="2026-11-01")
        result = self.project(row)
        self.assertEqual(result["historical_rented"], 1)
        self.assertEqual(result["historical_rented_covered"], 1)
        self.assertEqual(result["qualified"], 0)
        self.assertEqual(result["preliminary"], 1)
        self.assertEqual(result["by_base"], {})
        record = result["records_by_base"]["metz"][0]
        terms = monthly_reference_terms(record, housing_window())
        self.assertTrue(terms["minimum_met"])
        self.assertFalse(terms["applicable"])
        self.assertIsNone(terms["maximum_met"])
        self.assertEqual(terms["basis"], "historical_rented_reference")
        for changes in ({"historical_rented_since": None},
                        {"historical_rented_since": "2027-01-01"},
                        {"min_stay_days": True}, {"min_stay_months": 1},
                        {"evidence_issues": []},
                        {"source_url": "https://www.hc24.de/de/expose/we991002/"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.project({**row, **changes})
        self.assertEqual(self.project(offer(), row)["qualified"], 1)

    def test_immoscout_individual_monthly_reference(self):
        row = offer()
        row.update(platform="immoscout24", listing_id="170000001",
                   source_url="https://www.immobilienscout24.de/expose/170000001",
                   price_basis="advertised_monthly_total_undecomposed",
                   rent_monthly=None, charges_monthly=None)
        record = self.project(row)["records_by_base"]["metz"][0]
        self.assertEqual(record["evidence_state"], "qualified")
        self.assertIsNone(record["available_on_dates"])
        self.assertIsNone(record["mandatory_fees_complete"])
        for url in ("https://www.immobilienscout24.de/expose/170000002",
                    "https://www.immobilienscout24.de/Suche/170000001",
                    "https://example.org/expose/170000001",
                    "https://www.immobilienscout24.de/expose/170000001?other=1"):
            broken = deepcopy(row)
            broken["source_url"] = url
            with self.assertRaises(ValueError):
                self.project(broken)

    def test_platform_identity_rejects_changed_listing(self):
        # Use real inventory only as schema/identity smoke tests, not fixed price fixtures.
        for row in self.public["monthly_offers"]:
            with self.subTest(platform=row["platform"], listing_id=row["listing_id"]):
                invalid = deepcopy(row)
                invalid["listing_id"] = "not-the-published-id"
                with self.assertRaises(ValueError):
                    self.project(invalid)

    def test_scope_and_view(self):
        historical = load_research()
        full = project_housing_evidence(research=self.research)["monthly_offers"]
        scoped = project_housing_evidence(research=historical)["monthly_offers"]
        ids = {r["id"] for r in historical["cities"]}
        self.assertEqual(scoped["by_base"], {k: v for k, v in full["by_base"].items() if k in ids})
        self.assertEqual(scoped["records_by_base"], {k: v for k, v in full["records_by_base"].items() if k in ids})
        self.assertEqual(scoped["total"], len(ids))
        a, b = offer(), offer("900002")
        b["evidence_issues"] = ["capacity_conflict"]
        data = payload(a, b)
        before = deepcopy(data)
        view = build_living_view(research=self.research, housing_observations=data)
        self.assertEqual(view["housing_monthly_offers"]["documented"], 2)
        self.assertTrue(all(r["housing_observations"] is None for r in view["rows"]))
        with patch("ux132c2_living_coverage_ui.st") as st:
            _render_monthly_housing_offers(view)
            summary, details = [call.args[0] for call in st.dataframe.call_args_list]
            self.assertEqual(len(summary), len(self.research["cities"]))
            self.assertEqual(len(details), 2)
            self.assertEqual({r["Qualidade"] for r in details}, {"Qualificado", "Preliminar"})
        self.assertEqual(data, before)
