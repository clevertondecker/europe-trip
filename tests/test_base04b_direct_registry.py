import unittest
from copy import deepcopy

from rec06_base04b_direct import candidate_research, validate_review, _registry
from rec06_base_research_model import load_rec06, validate_research, _validate_source_crosscheck


class Base04BDirectRegistryTest(unittest.TestCase):
    def test_scoped_admission_does_not_change_production(self):
        before=load_rec06()
        scoped=candidate_research()
        self.assertEqual(len(scoped["by_pair"]),21)
        self.assertEqual(len(_registry()["records"]),221)
        self.assertFalse(set(before["by_pair"]) & set(scoped["by_pair"]))
        self.assertEqual(load_rec06(),before)
        self.assertEqual(scoped["housing"],[])
        self.assertEqual(scoped["urban"],[])
        self.assertTrue(any(r["direction_scope"]=="destination_to_base" for r in scoped["by_pair"].values()))
        for r in scoped["by_pair"].values():
            self.assertFalse(r["valid_for_2027"])
            self.assertFalse(r["return_verified"])
            self.assertEqual(r["duration_kind"],"service_duration")
            self.assertEqual(r["source_crosscheck"]["concordance"],"same_duration_shared_operator_feed")
            with self.assertRaises(ValueError):
                _validate_source_crosscheck(r)
        with self.assertRaises(ValueError):
            validate_research(dict(schema_version=1,scope="rec06_directional_base_research",
                checked_at="2026-12-15",routes=list(scoped["by_pair"].values()),housing=[],urban=[]))

    def test_exact_registry_fails_closed(self):
        row=next(iter(candidate_research()["by_pair"].values()))
        for key,value in (("duration_min",row["duration_min"]+1),
                          ("return_verified",True),("destination_id","paris")):
            changed=deepcopy(row);changed[key]=value
            with self.assertRaises(ValueError):
                validate_review(changed)
        changed=deepcopy(row)
        changed["source_crosscheck"]["observations"][0]["gtfs_capture"]["trip_id"]="wrong"
        with self.assertRaises(ValueError):
            _validate_source_crosscheck(changed,base04b_candidate_scope=True)


if __name__=="__main__":
    unittest.main()
