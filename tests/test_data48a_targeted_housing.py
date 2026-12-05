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
        self.assertEqual(a["qualified"] - b["qualified"], 2)
        self.assertEqual(a["preliminary"] - b["preliminary"], 1)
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
            self.assertEqual(row["evidence_state"], "preliminary" if ident=="45245" else "qualified")
            self.assertEqual(monthly_reference_terms(row, window)["applicable"], ident!="45245")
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


    def test_two_bedroom_real_financial_and_decision_projection(self):
        from rec09_base_fit_model import compose_base_decision
        from base_recommendation_model import recommend_bases
        from trip01_supplemental_discovery import build_exploration_discovery
        from tools.audit_rec12_recommendations import example_scope
        from rec06_base_research_model import current_projection_options
        from city_research_round2 import load_round2
        research=load_research(include_candidates=True)
        discovery=build_exploration_discovery()
        interests,scope=example_scope(discovery)
        rec=recommend_bases(interests,scope,discovery=discovery,research=research,
                           projection_options=current_projection_options())
        bases=["mulhouse","strasbourg"]
        ids=[d["id"] for d in rec["destinations"]]
        local={c["base_id"]:c["local_destination_ids"] for c in rec["candidates"] if c["base_id"] in bases}
        eco=project_economics(bases,ids,research=research,local_by_base=local)
        refs=planning_references(eco["cities"]["mulhouse"],eco["basket"])
        ciconia=[r for r in refs if "37559" in r["source_url"]]
        self.assertEqual(len(ciconia),1)
        self.assertEqual(ciconia[0]["bedrooms"],2)
        self.assertEqual(ciconia[0]["monthly_eur"],1500)
        self.assertTrue(ciconia[0]["requires_confirmation"])
        self.assertFalse(any("44473" in r["source_url"] for r in refs))
        live=load_housing_observations(research=research)
        monthly=project_housing_evidence(live,research=research)["monthly_offers"]
        coton=next(r for r in monthly["records_by_base"]["mulhouse"] if r["listing_id"]=="44473")
        self.assertEqual(coton["evidence_state"],"preliminary")
        self.assertTrue(coton["remote_work_signal"]["workspace_advertised"])
        self.assertIsNone(coton["workspace_verified"])
        self.assertIsNone(coton["utilities"]["electricity"])
        self.assertFalse(monthly_reference_terms(coton,eco["basket"])["applicable"])
        original=deepcopy((rec,eco))
        decision=compose_base_decision(rec,eco,load_round2())
        self.assertTrue(any("37559" in r["source_url"]
                            for r in decision["cities"]["mulhouse"]["economics"]["housing_references"]))
        self.assertFalse(decision["cities"]["mulhouse"]["stay"]["two_person_remote_work_verified"])
        self.assertIsNone(decision["recommended_base"])
        self.assertEqual((rec,eco),original)
