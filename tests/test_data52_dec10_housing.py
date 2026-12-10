from unittest import TestCase
from data26a_housing_evidence_model import load_housing_observations, project_housing_evidence
from base_research_expanded_model import load_research


class Data52December10HousingTest(TestCase):
    def test_new_price_references_preserve_limits(self):
        research = load_research(include_candidates=True)
        data = load_housing_observations(research=research)
        projected = project_housing_evidence(data, research=research)["monthly_offers"]["records_by_base"]["strasbourg"]
        for ident, price in (("45991", 970), ("19210", 999)):
            row = next(r for r in projected if r["listing_id"] == ident)
            self.assertEqual((row["bedrooms"], row["advertised_monthly"], row["evidence_state"]), (1, price, "qualified"))
            self.assertIsNone(row["available_on_dates"])
            self.assertIsNone(row["workspace_verified"])
