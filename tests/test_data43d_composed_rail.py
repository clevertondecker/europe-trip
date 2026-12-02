"""DATA43D: composed schedule contract and real-catalog gain (pilot only)."""
import copy
import json
import unittest
from unittest.mock import patch

from rec06_base_research_model import DATA, load_rec06, rec06_duration_label, composed_rail_detail
from rec06_composed_rail import COMPOSED_KIND, COMPOSED_DURATION, validate_composed_rail
from recommendation_metrics import comparison_time_eligible, planning_time_present
from base_recommendation_model import evaluate_matrix
from rec11_evidence_model import classify_evidence, evidence_purposes
from rec03a_suggestions_ui import _overview_cell
from tools.audit_data40a_catalog import measure

KEYS = {("luxembourg_city","belfort"),("thionville","belfort")}


class Data43dCompositionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(DATA.read_text(encoding="utf-8"))
        cls.evidence = json.loads(DATA.with_name("rec06_composed_rail_evidence_2026_12.json").read_text(encoding="utf-8"))
        cls.rows = [r for r in cls.data["routes"] if r["kind"]==COMPOSED_KIND and (r["base_id"],r["destination_id"]) in KEYS]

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
            return next(j for j in e["journeys"] if j["id"]==row["composition_id"])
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
            lambda r,e:next(s for s in e["stations"] if s["station"]=="Belfort-Ville").update(place_id="mulhouse"),
            lambda r,e:e["journeys"].append(copy.deepcopy(journey(e))),
            lambda r,e:e["captures"][0]["stops"][0].update(role="published_arrival"),
            lambda r,e:e["captures"][0]["stops"][-1].update(role="intermediate_clock_unspecified"),
            lambda r,e:e["captures"][0].update(page_destination="Belfort-Ville"),
            lambda r,e:next(s for s in e["stations"] if s["station"]=="Mulhouse").update(station_id="fr:mulhouse-dornach"),
            lambda r,e:journey(e)["connections"][0].update(station_id="fr:mulhouse-dornach"),
            lambda r,e:e["captures"][0].update(opened_table_date="2026-12-02"),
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
        self.assertEqual({k for k in a if a[k]!=b[k]},KEYS)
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

    def test_consistent_mutation_cannot_repurpose_intermediate_clock(self):
        r = copy.deepcopy(next(r for r in self.rows if r["base_id"]=="thionville"))
        e = copy.deepcopy(self.evidence)
        j = next(j for j in e["journeys"] if j["id"]==r["composition_id"])
        c = next(c for c in e["captures"] if c["id"]==j["legs"][0]["capture_id"])
        c["stops"][0].update(clock="07:38",role="intermediate_clock_unspecified")
        c["direct_option"].update(departure="07:38",duration_min=135)
        j["legs"][0]["departure"]="07:38"
        r["duration_min"]=198
        r["service_sample"].update(departure_local="07:38",duration_min=198)
        with self.assertRaises(ValueError):
            validate_composed_rail(r,e)

    def test_presence_comparison_qualification_and_view(self):
        row = next(r for r in self.rows if r["base_id"]=="luxembourg_city")
        bases=["luxembourg_city","thionville"]
        destinations=[{"id":"belfort","priority":"must_visit"},{"id":"paris","priority":"interested"}]
        def cell(b,d,category,minutes=None,**extra):
            return {"base_id":b,"destination_id":d,"category":category,"display_min":minutes,
                    "status":"published_reference" if minutes else "missing",
                    "source_url":"https://example.org/rail" if minutes else None,**extra}
        cells={(b,d["id"]):cell(b,d["id"],"reference_only",90) for b in bases for d in destinations}
        k=("luxembourg_city","belfort")
        cells[k]=cell(*k,"no_time")
        raw={"base_ids":bases,"destinations":destinations}
        before=evaluate_matrix({"comparison":raw,"evidence":{"cells":cells}})
        cells[k]=cell(*k,"reference_only",row["duration_min"],comparison_minimum_eligible=False,
                      fastest_min=None,fastest_provenance="composed_schedule_not_minimum",
                      display_basis="rec06_rail_reference",rec06_reference=row)
        cells[k]["source_url"]=row["source_url"]
        after=evaluate_matrix({"comparison":raw,"evidence":{"cells":cells}})
        c=next(c for c in after["candidates"] if c["base_id"]==k[0])
        prev=next(c for c in before["candidates"] if c["base_id"]==k[0])
        self.assertIn("belfort",c["known_destination_ids"])
        self.assertNotIn("belfort",c["missing_destination_ids"])
        self.assertNotIn("belfort",c["must_visit"]["missing"])
        self.assertIn("belfort",c["qualification"]["rail_ids"])
        self.assertNotIn("belfort",c["qualification"]["must_pending_ids"])
        self.assertEqual(c["planning_only_destination_ids"],["belfort"])
        self.assertEqual(c["weighted_minimum_oneway"],prev["weighted_minimum_oneway"])
        self.assertEqual(after["complete_groups"],before["complete_groups"])
        self.assertEqual(after["conditional_comparisons"],before["conditional_comparisons"])
        self.assertTrue(planning_time_present(cells[k]))
        self.assertFalse(comparison_time_eligible(cells[k]))
        self.assertIn("não é mínimo",_overview_cell(cells[k]))
        classified=classify_evidence(c["evidence"]["belfort"],c["qualification"],"belfort")
        self.assertEqual(classified["level"],"C")
        self.assertEqual(evidence_purposes(classified),{"indicative_planning":True,"rail_service_sample":False})
        detail=composed_rail_detail(row)
        self.assertEqual(len(detail["legs"]),2)
        self.assertEqual(detail["legs"][1]["source_url"],"https://www.sncf-connect.com/train/horaires/mulhouse/belfort")
        self.assertEqual(detail["connections"][0]["wait_min"],30)
