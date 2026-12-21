"""DATA52 admissions: exact source identities, historical comparison and no quote."""
from copy import deepcopy
from unittest import TestCase
from base_research_expanded_model import load_research
from rec08_economic_comparison_model import project_economics, load_economic_sources
from log01d_fare_planning_model import project_fare_planning, common_fare_scope
from data26b1_fare_reference_model import load_fare_references
from tools.audit_data52_finalists import BASES, STAY
from tools.audit_rec12_recommendations import MUST, INTERESTED
from data26a_housing_evidence_model import load_housing_observations, project_housing_evidence


class Data52RoundOneTest(TestCase):
    def test_belfort_new_fares_and_common_scope(self):
        research = load_research(include_candidates=True)
        after = deepcopy(load_economic_sources(research))
        # Isolate the DATA52 incremental experiment from later FIN18 research.
        # The live comparison intentionally consumes both evidence layers.
        after["fares"].pop("fin18_calendar_references", None)
        before = deepcopy(after)
        rows = after["fares"]["additional_directional_references"]
        batch = [r for r in rows if r["evidence_note"].startswith("DATA52:")]
        self.assertEqual({(r["origin_id"], r["destination_id"], r["travel_date"], r["amount_minor"]) for r in batch}, {
            ("strasbourg","belfort","2026-12-12",2200),
            ("strasbourg","belfort","2026-12-19",3400),
            ("belfort","strasbourg","2026-12-13",1700),
            ("belfort","strasbourg","2026-12-20",1400)})
        self.assertTrue(all(r["valid_for_2027"] is False and r["availability"] is None for r in batch))
        before["fares"]["additional_directional_references"] = [r for r in rows if r not in batch]
        def run(sources):
            return project_fare_planning(project_economics(BASES, list(MUST+INTERESTED),
                                        research=research, plan=STAY, sources=sources))
        a,b = run(after),run(before)
        self.assertEqual(a["cities"]["strasbourg"]["visits"]["belfort"]["two_direction_eur"], [72,102])
        self.assertEqual(a["cities"]["mulhouse"], b["cities"]["mulhouse"])
        self.assertEqual(set(common_fare_scope(a["cities"])["destination_ids"]) -
                         set(common_fare_scope(b["cities"])["destination_ids"]), {"belfort"})
        self.assertFalse(a["applied_to_official_budget"])

    def test_new_monthly_reference_not_a_quote(self):
        research = load_research(include_candidates=True)
        data = load_housing_observations(research=research)
        prior = deepcopy(data)
        prior["monthly_offers"] = [r for r in prior["monthly_offers"] if not
            (r["platform"]=="morningcroissant" and r["listing_id"]=="40332")]
        a = project_housing_evidence(data, research=research)
        b = project_housing_evidence(prior, research=research)
        self.assertEqual(a["monthly_offers"]["qualified"]-b["monthly_offers"]["qualified"], 1)
        self.assertEqual(a["quotes"], b["quotes"])
        row = next(r for r in a["monthly_offers"]["records_by_base"]["strasbourg"] if r["listing_id"]=="40332")
        self.assertEqual(row["advertised_monthly"],1195)
        self.assertEqual(row["evidence_state"],"qualified")
        self.assertIsNone(row["available_on_dates"])
