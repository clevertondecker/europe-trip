import unittest
from copy import deepcopy

from rec06_base04e_weekly import (candidate_research, validate_review, validate_observation,
                                 _registry, _expanded_registry, build_row, review_id)
from rec06_base_research_model import validate_research, load_rec06, composed_rail_detail
from base04b_research_comparison_model import scoped_overlay
from base04d_evaluation_model import evaluation_projection_options


class Base04EWeeklyIntegrationTests(unittest.TestCase):
    def test_preserve_old_scope(self):
        old = scoped_overlay()
        global_rows = load_rec06()
        weekly = candidate_research()["by_pair"]
        self.assertEqual(len(weekly),177)
        self.assertFalse(set(weekly) & set(old["by_pair"]))
        projected = evaluation_projection_options()["rec06_overlay"]
        self.assertEqual(len(projected["by_pair"]),len(old["by_pair"])+177)
        self.assertEqual(old["by_pair"],{k:projected["by_pair"][k] for k in old["by_pair"]})
        self.assertEqual(global_rows,load_rec06())
        self.assertEqual(old,scoped_overlay())

    def test_fail_closed_row_and_observation(self):
        rows = list(candidate_research()["by_pair"].values())
        direct = next(r for r in rows if r["kind"]=="official_dated_rail_service")
        composed = next(r for r in rows if r["kind"]=="official_composed_rail_schedule")
        for row in (direct,composed):
            for key,value in (("duration_min",row["duration_min"]+1),("return_verified",True),
                              ("valid_for_2027",True),("service_date","2027-01-18")):
                bad=deepcopy(row); bad[key]=value
                with self.assertRaises(ValueError):
                    validate_review(bad)
            data=dict(schema_version=1,scope="rec06_directional_base_research",checked_at="2026-12-16",
                      routes=[row],housing=[],urban=[])
            with self.assertRaises(ValueError):
                validate_research(data)
        o=deepcopy(direct["source_crosscheck"]["observations"][0])
        o["gtfs_capture"]["artifact_id"]+=1
        with self.assertRaises(ValueError):
            validate_observation(o)
        detail=composed_rail_detail(composed)
        self.assertFalse(detail["operation_verified"])
        self.assertFalse(detail["independent_crosscheck"])
        self.assertEqual(len(detail["connections"]),composed["service_sample"]["transfers"])
        self.assertTrue(all(c["wait_min"]>=20 for c in detail["connections"]))

    def test_raw_registry_counts(self):
        records=_registry()["records"]
        self.assertEqual(len(records),57)
        self.assertEqual(sum(len(r["legs"])==1 for r in records),2)
        self.assertEqual(sum(r["direction"]=="outbound" for r in records),26)
        self.assertEqual(sum(r["direction"]=="inbound" for r in records),31)

    def test_expanded_registry_preserves_first_lot_and_provenance(self):
        from tools.base04e_expanded_registry import FEEDS, prior_keys, direction_key
        expanded=_expanded_registry()["records"]
        self.assertEqual(len(expanded),30)
        self.assertEqual(sum(r["direction"]=="outbound" for r in expanded),15)
        self.assertEqual(sum(r["direction"]=="inbound" for r in expanded),15)
        self.assertFalse({direction_key(r) for r in expanded}&prior_keys())
        rows={r["base04e_week_review_id"]:r for r in candidate_research()["by_pair"].values()
              if "base04e_week_review_id" in r}
        for r in _registry()["records"]:
            self.assertEqual(rows[review_id(r)],build_row(r))
        for r in expanded:
            row=rows[review_id(r)]
            self.assertEqual(row,build_row(r,feeds=FEEDS))
            self.assertFalse(row["return_verified"])
            self.assertFalse(row["valid_for_2027"])
            if len(r["legs"])==1:
                for o in row["source_crosscheck"]["observations"]:
                    cap=o["gtfs_capture"]
                    self.assertEqual(cap["artifact_id"],FEEDS[cap["feed"]][3])
                    self.assertEqual(cap["run_id"],FEEDS[cap["feed"]][2])
                    self.assertEqual(cap["run_id"],49844464293)
                    validate_observation(o)
            else:
                self.assertFalse(composed_rail_detail(row)["operation_verified"])
            bad=deepcopy(row);bad["duration_min"]+=1
            with self.assertRaises(ValueError):
                validate_review(bad)
