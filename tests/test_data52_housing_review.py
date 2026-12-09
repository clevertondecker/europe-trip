from unittest import TestCase
from data26a_housing_evidence_model import load_housing_observations, project_housing_evidence
from base_research_expanded_model import load_research


class Data52HousingReviewTest(TestCase):
    def test_qualified_and_preliminary_are_distinct(self):
        research = load_research(include_candidates=True)
        data = load_housing_observations(research=research)
        projected = project_housing_evidence(data, research=research)["monthly_offers"]["records_by_base"]
        a = next(r for r in projected["strasbourg"] if r["listing_id"] == "44711")
        b = next(r for r in projected["mulhouse"] if r["listing_id"] == "44996")
        self.assertEqual((a["bedrooms"], a["advertised_monthly"], a["evidence_state"]), (2, 1800, "qualified"))
        self.assertEqual((b["bedrooms"], b["advertised_monthly"], b["evidence_state"]), (1, 1250, "preliminary"))
        self.assertIn("conflicting_versions", b["evidence_issues"])
        for row in (a,b):
            self.assertIsNone(row["available_on_dates"])
            self.assertIsNone(row["workspace_verified"])
