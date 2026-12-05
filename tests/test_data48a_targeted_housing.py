"""DATA48A: real monthly admissions and historical REC06 alias conservation."""
import unittest
from copy import deepcopy

from base_research_expanded_model import load_research
from data26a_housing_evidence_model import load_housing_observations, project_housing_evidence
from housing_finance_model import listing_key, monthly_reference_terms
from rec08_economic_comparison_model import load_economic_sources, project_economics, planning_references


class Data48aHousingResearchTest(unittest.TestCase):
    def test_first_round_documentary_admissions(self):
        research = load_research(include_candidates=True)
        live = load_housing_observations(research=research)
        original = deepcopy(live)
        expected = {"41303": ("strasbourg", 1190, 6), "45245": ("colmar", 800, 10),
                    "15603": ("strasbourg", 805, "unlimited")}
        prior = deepcopy(live)
        rows = [r for r in live["monthly_offers"] if r["platform"] == "morningcroissant"
                and r["listing_id"] in expected]
        self.assertEqual(len(rows), len(expected))
        prior["monthly_offers"] = [r for r in prior["monthly_offers"] if not
            (r["platform"] == "morningcroissant" and r["listing_id"] in expected)]
        before = project_housing_evidence(prior, research=research)
        after = project_housing_evidence(live, research=research)
        b, a = before["monthly_offers"], after["monthly_offers"]
        self.assertEqual(a["documented"] - b["documented"], 3)
        self.assertEqual(a["qualified"] - b["qualified"], 3)
        self.assertEqual(a["preliminary"], b["preliminary"])
        self.assertEqual(a["qualified_covered"], b["qualified_covered"])
        self.assertEqual(a["complete_quotes_from_monthly_offers"], 0)
        self.assertEqual(before["quotes"], after["quotes"])
        self.assertEqual(before["market_indicators"], after["market_indicators"])
        for base in set(a["records_by_base"]) - {"colmar", "strasbourg"}:
            self.assertEqual(a["records_by_base"][base], b["records_by_base"][base])
        window = {**live["hypothetical_window"], "nights": 59}
        for ident, (base, price, maximum) in expected.items():
            row = next(r for r in a["records_by_base"][base]
                       if r["platform"] == "morningcroissant" and r["listing_id"] == ident)
            self.assertEqual((row["advertised_monthly"], row["max_stay_months"]), (price, maximum))
            self.assertEqual(row["evidence_state"], "qualified")
            self.assertTrue(monthly_reference_terms(row, window)["applicable"])
            self.assertFalse(monthly_reference_terms(row, window)["complete_expense"])
            for field in ("available_on_dates", "mandatory_fees_complete", "internet_verified", "workspace_verified"):
                self.assertIsNone(row[field])
        sources = load_economic_sources(research)
        snapshot = deepcopy(sources)
        econ = project_economics(["colmar", "strasbourg"], ["paris"], research=research, sources=sources)
        # The consumer must expose Strasbourg's new prices and deduplicate
        # the French/English Colmar aliases rather than count two properties.
        for ident, (base, price, _) in expected.items():
            refs = planning_references(econ["cities"][base], econ["basket"])
            key = listing_key(next(r["source_url"] for r in rows if r["listing_id"] == ident))
            matches = [r for r in refs if listing_key(r["source_url"]) == key]
            self.assertEqual(len(matches), 1, (base, ident))
            self.assertEqual(matches[0]["monthly_eur"], price)
            self.assertEqual(matches[0]["basis"], "planning_estimate")
        self.assertEqual(sources, snapshot)
        self.assertEqual(live, original)
