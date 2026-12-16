import unittest
from copy import deepcopy
from rec06_base04e_chatenois import candidate_rows, validate_review, validate_multimodal, _registry
from rec06_base_research_model import validate_research, load_rec06
from base04d_evaluation_model import evaluation_projection_options
from rec10_recommendation_policy import select_integral_option

class ChatenoisIntegrationTests(unittest.TestCase):
    def test_exact_scope_and_integral_option(self):
        rows=candidate_rows()
        self.assertEqual(len(rows),10)
        self.assertEqual(sum(r["kind"]=="official_bus_timetable" for r in rows),2)
        before=load_rec06()
        actual=evaluation_projection_options()["rec06_overlay"]["by_pair"]
        for r in rows:
            self.assertEqual(actual[r["base_id"],r["destination_id"]],r)
            self.assertNotIn((r["base_id"],r["destination_id"]),before["by_pair"])
            self.assertFalse(r["valid_for_2027"])
            self.assertFalse(r["return_verified"])
            self.assertEqual(select_integral_option({"category":"no_time","rec06_reference":r}),
                             ("rec06_nonrail",r))
            if r["kind"]=="official_composed_multimodal_schedule":
                detail=validate_multimodal(r)
                self.assertFalse(detail["operation_verified"])
                self.assertFalse(detail["independent_crosscheck"])
                self.assertEqual(len(detail["connections"]),1)
                c=detail["connections"][0]
                self.assertEqual(bool(c["directed_rules"]),r["direction_scope"]=="base_to_destination")
                self.assertIsNone(c["published_minimum_seconds"])
            for key,val in (("duration_min",r["duration_min"]+1),("return_verified",True),("source_url","https://example.com")):
                bad=deepcopy(r);bad[key]=val
                with self.assertRaises(ValueError):
                    validate_review(bad)
            with self.assertRaises(ValueError):
                validate_research(dict(schema_version=1,scope="rec06_directional_base_research",
                    checked_at="2026-12-16",routes=[r],housing=[],urban=[]))
        self.assertEqual(before,load_rec06())

    def test_same_day_paired_registry(self):
        data=_registry()
        self.assertEqual(len(data["pairs"]),5)
        for p in data["pairs"]:
            self.assertEqual(p["outbound"]["service_date"],p["inbound"]["service_date"])
            self.assertGreaterEqual(p["stay_seconds"],14400)
