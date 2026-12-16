import unittest
from copy import deepcopy

from rec06_base04e_villages import candidate_rows, validate_review, validate_multimodal, _registry
from rec06_base_research_model import validate_research, load_rec06
from base04d_evaluation_model import evaluation_projection_options
from rec10_recommendation_policy import select_integral_option


class VillageIntegrationTests(unittest.TestCase):
    def test_isolated_documentary_pairs(self):
        rows=candidate_rows()
        self.assertEqual(len(rows),30)
        self.assertEqual(len(_registry()["pairs"]),15)
        before=load_rec06()
        overlay=evaluation_projection_options()["rec06_overlay"]["by_pair"]
        for row in rows:
            key=row["base_id"],row["destination_id"]
            self.assertNotIn(key,before["by_pair"])
            self.assertEqual(overlay[key],row)
            self.assertFalse(row["valid_for_2027"])
            self.assertFalse(row["return_verified"])
            self.assertEqual(select_integral_option({"category":"no_time","rec06_reference":row}),("rec06_nonrail",row))
            detail=validate_multimodal(row)
            self.assertFalse(detail["operation_verified"])
            self.assertFalse(detail["independent_crosscheck"])
            self.assertEqual(len(detail["connections"]),row["service_sample"]["transfers"])
            for k,v in (("duration_min",row["duration_min"]+1),("return_verified",True),("source_url","https://example.com")):
                bad=deepcopy(row);bad[k]=v
                with self.assertRaises(ValueError):
                    validate_review(bad)
            with self.assertRaises(ValueError):
                validate_research(dict(schema_version=1,scope="rec06_directional_base_research",
                    checked_at="2026-12-16",routes=[row],housing=[],urban=[]))
        self.assertEqual(before,load_rec06())
