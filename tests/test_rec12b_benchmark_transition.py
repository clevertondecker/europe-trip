"""REC12B benchmark transition: exact legacy projection, strict unrelated parity."""
import unittest
from copy import deepcopy
from test_rec02_recommendation import fixture
from base_recommendation_model import evaluate_matrix
from tools.benchmark_ux135_comparison import (
    BINARY_POLICY, GRADUAL_POLICY, RECOMMENDATION_TARGET,
    binary_recommendation_projection, compare_reports, fingerprint,
)


class Rec12bBenchmarkTest(unittest.TestCase):
    def test_projection_restores_binary_and_preserves_other_fields(self):
        source = evaluate_matrix(fixture({"a": {"x":126,"y":126,"z":210},
                                          "b": {"x":60,"y":60,"z":210}}))
        original = deepcopy(source)
        result = binary_recommendation_projection(source)
        self.assertEqual(source, original)
        by_id = {c["base_id"]: c for c in result["candidates"]}
        self.assertEqual(by_id["a"]["qualification"]["category"], "mixed")
        self.assertEqual(by_id["b"]["qualification"]["category"], "recommended")
        self.assertNotIn("proximity_scope", by_id["a"]["qualification"])
        self.assertEqual(result["qualification_sections"]["mixed"], ["a"])
        self.assertEqual(binary_recommendation_projection(result), result)
        for key in source:
            if key not in ("candidates", "qualification_sections"):
                self.assertEqual(source[key], result[key])
        for old, new in zip(source["candidates"], result["candidates"]):
            self.assertEqual({k:v for k,v in old.items() if k != "qualification"},
                             {k:v for k,v in new.items() if k != "qualification"})
            changed = {"category","label","reason","favorable_signal","proximity_scope","proximity_assessed"}
            self.assertEqual({k:v for k,v in old["qualification"].items() if k not in changed},
                             {k:v for k,v in new["qualification"].items() if k not in changed})

    def test_only_transition_reconciled(self):
        new_value = evaluate_matrix(fixture({"a":{"x":126,"y":126,"z":210}}))
        old_value = binary_recommendation_projection(new_value)
        def report(policy, value):
            sample = {"output_fingerprints": {
                    RECOMMENDATION_TARGET:[fingerprint(value)], "economics":["unchanged"]},
                "binary_recommendation_fingerprints":[fingerprint(binary_recommendation_projection(value))],
                "render_fingerprint":"render"}
            return {"sha":policy,"qualification_policy":policy,"python":"3.11",
                "dependencies":{},"repeats":1,"destination_count":3,"hash_seed":"0",
                "fixtures":{"2":{"first_comparison":{"samples":[sample],
                    "wall_ms":{"median":10},"functions":{}}}}}
        old,new=report(BINARY_POLICY,old_value),report(GRADUAL_POLICY,new_value)
        self.assertTrue(compare_reports(old,new)["parity"])
        for field in ("economics", "render"):
            bad=deepcopy(new)
            sample=bad["fixtures"]["2"]["first_comparison"]["samples"][0]
            if field=="economics":
                sample["output_fingerprints"]["economics"]=["changed"]
            else:
                sample["render_fingerprint"]="changed"
            with self.assertRaises(RuntimeError):
                compare_reports(old,bad)
        changed=deepcopy(new_value)
        changed["official_plan_modified"]=True
        with self.assertRaises(RuntimeError):
            compare_reports(old,report(GRADUAL_POLICY,changed))
        with self.assertRaises(RuntimeError):
            compare_reports(new,report(GRADUAL_POLICY,old_value))
