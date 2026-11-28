import unittest
from copy import deepcopy
from data26a_housing_evidence_model import (
    load_housing_observations, project_housing_candidates, project_housing_observations,
    validate_housing_observations,
)
from ux132c2_living_coverage_model import build_living_view, scope_rows, documented_housing_counts


class HousingCandidateTests(unittest.TestCase):
    def test_candidates_do_not_count_as_quotes(self):
        data = load_housing_observations()
        result = project_housing_candidates(data)
        self.assertEqual(result["documentary_candidates"], 15)
        self.assertEqual(len(result["by_base"]), 5)
        self.assertTrue(all(len(rows) == 3 for rows in result["by_base"].values()))
        self.assertEqual(result["complete_quotes_from_candidates"], 0)
        self.assertEqual(project_housing_observations(data)["documented"], len(data["quotes"]))
        rows = scope_rows(build_living_view())
        self.assertEqual(sum(len(r["housing_candidates"]) for r in rows), 15)
        self.assertEqual(documented_housing_counts(rows)["with_documented_quotes"], 0)
        self.assertTrue(all(r["remote_work"]["residential_internet_2027"] is None for r in rows))
        self.assertEqual(sum(c["status"] == "preliminary" for c in data["candidates"]), 1)

    def test_cannot_promote_candidates_to_confirmations(self):
        data = load_housing_observations()
        for field, value in (("availability", True), ("verified_internet", True),
                             ("quote_total", 2000), ("travelers", True),
                             ("source_url", "http://example.com"), ("checkout", "2027-10-01")):
            bad = deepcopy(data)
            bad["candidates"][0][field] = value
            with self.assertRaises(ValueError):
                validate_housing_observations(bad)
        bad = deepcopy(data)
        bad["candidates"].append(deepcopy(bad["candidates"][0]))
        with self.assertRaises(ValueError):
            validate_housing_observations(bad)
