"""DATA43D: composed schedule contract and real-catalog gain (pilot only)."""
import copy
import json
import unittest
from pathlib import Path
from unittest.mock import patch

from rec06_base_research_model import DATA, load_rec06, validate_research, rec06_duration_label
from rec06_composed_rail import COMPOSED_KIND, COMPOSED_DURATION, validate_composed_rail
from recommendation_metrics import comparison_time_eligible
from tools.audit_data40a_catalog import measure

KEYS = {("luxembourg_city","belfort"),("thionville","belfort")}


class Data43dCompositionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(DATA.read_text(encoding="utf-8"))
        cls.evidence = json.loads(DATA.with_name("rec06_composed_rail_evidence_2026_12.json").read_text(encoding="utf-8"))
        cls.rows = [r for r in cls.data["routes"] if r["kind"]==COMPOSED_KIND]

    def test_pilot_rows_and_label(self):
        self.assertEqual({(r["base_id"],r["destination_id"]) for r in self.rows},KEYS)
        self.assertEqual(len(self.rows),len(KEYS))
        for row in self.rows:
            validate_composed_rail(row,self.evidence)
            self.assertEqual(row["duration_kind"],COMPOSED_DURATION)
            self.assertIn("não é mínimo",rec06_duration_label(row))
            self.assertIn("conexão não garantida",rec06_duration_label(row))

    def test_rejects_bad_evidence_and_false_claims(self):
        row = next(r for r in self.rows if r["base_id"]=="luxembourg_city")
        def journey(e):
            return next(j for j in e["journeys"] if j["base_id"]=="luxembourg_city")
        mutations = [
            lambda r,e:r.update(duration_min=200),
            lambda r,e:r.update(duration_kind="published_day_minimum"),
            lambda r,e:r.update(average_min=223),
            lambda r,e:r.update(valid_for_2027=True),
            lambda r,e:r.update(return_verified=True),
            lambda r,e:r.update(source_crosscheck={}),
            lambda r,e:r.update(destination_station="Belfort - Montbeliard Tgv"),
            lambda r,e:r["service_sample"].update(transfers=0),
            lambda r,e:journey(e)["legs"][0].update(arrival="09:52"),
            lambda r,e:journey(e)["legs"][1].update(from_="Other", **{"from":"Other"}),
            lambda r,e:journey(e)["connections"][0].update(wait_min=15),
            lambda r,e:journey(e).update(independent_crosscheck=True),
            lambda r,e:e["captures"][0].update(service_date="2026-12-01"),
            lambda r,e:e["captures"][0].update(date_heading="le Mercredi 3 décembre 2026 ?"),
            lambda r,e:e["captures"][0].update(source_url="https://www.sncf-connect.com.evil.test/train/horaires/luxembourg/belfort"),
            lambda r,e:e["captures"][0]["stops"][-1].update(station="Mulhouse-Dornach"),
            lambda r,e:e["stations"][-1].update(place_id="mulhouse"),
            lambda r,e:e["journeys"].append(copy.deepcopy(journey(e))),
        ]
        for i,mutate in enumerate(mutations):
            with self.subTest(i=i):
                r,e=copy.deepcopy(row),copy.deepcopy(self.evidence)
                mutate(r,e)
                with self.assertRaises(ValueError):
                    validate_composed_rail(r,e)

    def test_live_catalog_before_after_no_other_pair_changes(self):
        # Frozen baseline is reconstructed by removing only the new rows;
        # all other inputs and policies are identical.
        after_overlay = load_rec06()
        before_overlay = copy.deepcopy(after_overlay)
        for k in KEYS:
            del before_overlay["by_pair"][k]
        with patch("tools.audit_data40a_catalog.current_projection_options",
                   return_value={"rec06_overlay":before_overlay}):
            before = measure()
        with patch("tools.audit_data40a_catalog.current_projection_options",
                   return_value={"rec06_overlay":after_overlay}):
            after = measure()
        b={(r["base_id"],r["destination_id"]):r for r in before["pairs"]}
        a={(r["base_id"],r["destination_id"]):r for r in after["pairs"]}
        self.assertEqual(set(a),set(b))
        self.assertEqual({k for k in a if a[k]["usable"]!=b[k]["usable"]},KEYS)
        for k in KEYS:
            self.assertFalse(b[k]["usable"])
            self.assertTrue(a[k]["usable"])
            self.assertEqual(a[k]["level"],"C")
        self.assertEqual(after["priority_destinations"]["usable"]-before["priority_destinations"]["usable"],len(KEYS))
        self.assertEqual(after["global"]["usable"]-before["global"]["usable"],len(KEYS))
        print("DATA43D_COVERAGE",json.dumps({"priority_before":before["priority_destinations"],
              "priority_after":after["priority_destinations"],"global_before":before["global"],
              "global_after":after["global"],"gains":sorted(KEYS)},ensure_ascii=False))

    def test_composed_reference_excluded_from_minimum_arithmetic(self):
        self.assertFalse(comparison_time_eligible({"category":"reference_only","status":"published_reference",
                                                  "comparison_minimum_eligible":False}))
        self.assertTrue(comparison_time_eligible({"category":"reference_only","status":"published_reference"}))
