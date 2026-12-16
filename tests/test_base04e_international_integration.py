import unittest
from copy import deepcopy

from rec06_base04e_international import (
    candidate_rows, validate_review, validate_multimodal, validate_composition, _registry,
)
from rec06_base_research_model import validate_research, load_rec06, composed_rail_detail
from base04d_evaluation_model import evaluation_projection_options
from rec10_recommendation_policy import select_integral_option


class InternationalIntegrationTests(unittest.TestCase):
    def test_isolated_documentary_pairs(self):
        rows=candidate_rows()
        self.assertEqual(len(rows),50)
        self.assertEqual(len(_registry()["pairs"]),25)
        self.assertEqual(sum(r["mode"]=="rail" for r in rows),42)
        before=load_rec06()
        overlay=evaluation_projection_options()["rec06_overlay"]["by_pair"]
        for row in rows:
            key=row["base_id"],row["destination_id"]
            self.assertNotIn(key,before["by_pair"])
            self.assertEqual(overlay[key],row)
            self.assertFalse(row["valid_for_2027"])
            self.assertFalse(row["return_verified"])
            if row["mode"]=="rail":
                detail=validate_composition(row)
                self.assertEqual(detail,composed_rail_detail(row))
                with self.assertRaises(ValueError):
                    validate_multimodal(row)
            else:
                detail=validate_multimodal(row)
                self.assertEqual(select_integral_option({"category":"no_time","rec06_reference":row}),("rec06_nonrail",row))
                with self.assertRaises(ValueError):
                    validate_composition(row)
            self.assertFalse(detail["operation_verified"])
            self.assertFalse(detail["independent_crosscheck"])
            self.assertEqual(len(detail["connections"]),row["service_sample"]["transfers"])
            for k,v in (("duration_min",row["duration_min"]+1),("return_verified",True),
                        ("source_url","https://example.com"),("mode","bus")):
                bad=deepcopy(row);bad[k]=v
                with self.assertRaises(ValueError):
                    validate_review(bad)
            with self.assertRaises(ValueError):
                validate_research(dict(schema_version=1,scope="rec06_directional_base_research",
                    checked_at="2026-12-16",routes=[row],housing=[],urban=[]))
        self.assertEqual(before,load_rec06())
