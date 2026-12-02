"""DATA45B: targeted advisory checks and live audit; no network."""
import copy
import json
import unittest

from rec06_base_research_model import load_rec06
from tools.audit_data40a_catalog import measure, priority_gap_inventory
from tools.research_opportunities import (_blocks, _endpoint_stations, _join,
                                           _missing_segment, research_report)


def leg(capture, origin, destination, departure, arrival, service=None):
    return {"capture_id": capture, "from_station_id": origin, "to_station_id": destination,
            "departure": departure, "arrival": arrival, "service": service or capture}


def block(*legs, date="2026-12-03"):
    return {"service_date": date, "legs": list(legs)}


class ResearchOpportunityTest(unittest.TestCase):
    def test_join_is_only_temporal_and_station_diagnostic(self):
        left = block(leg("a", "A", "B", "08:00", "09:00"))
        right = block(leg("b", "B", "C", "09:15", "10:00"))
        self.assertEqual(_join(left, right)["join_wait_min"], 15)
        for changed in (
            block(leg("b", "B", "C", "09:14", "10:00")),
            block(leg("b", "B", "C", "08:55", "10:00")),
            block(leg("b", "other-B", "C", "09:30", "10:00")),
            block(leg("b", "B", "C", "09:30", "10:00"), date="2026-12-02"),
            block(leg("b", "B", "C", "09:30", "10:00", service="a")),
            block(leg("b", "B", "A", "09:30", "10:00")),
        ):
            with self.subTest(changed=changed):
                self.assertIsNone(_join(left, changed))
        self.assertIsNone(_join(right, left))
        self.assertIsNone(_join(block(leg("a", "A", "B", "06:00", "06:30"),
                                      leg("b", "B", "C", "07:00", "07:30"),
                                      leg("c", "C", "D", "08:00", "08:30")),
                                block(leg("d", "D", "E", "09:00", "09:30"),
                                      leg("e", "E", "F", "10:00", "10:30"))))

    def test_blocks_only_contiguous_and_deduplicated(self):
        j = block(leg("a", "A", "B", "08:00", "09:00"),
                  leg("b", "B", "C", "09:15", "10:00"),
                  leg("c", "C", "D", "10:15", "11:00"))
        result = _blocks([j, copy.deepcopy(j)])
        self.assertEqual(len(result), 6)
        self.assertNotIn(["a", "c"], [[l["capture_id"] for l in b["legs"]] for b in result])
        altered = copy.deepcopy(j)
        altered["legs"][0]["departure"] = "07:55"
        with self.assertRaises(ValueError):
            _blocks([j, altered])

    def test_ambiguous_station_requires_unique_outer_endpoint(self):
        self.assertNotIn("reims", _endpoint_stations([]))
        detail = {**block(leg("a", "fr:reims-central", "fr:champagne-ardenne-tgv", "08:00", "08:15"),
                          leg("b", "fr:champagne-ardenne-tgv", "fr:strasbourg-central", "08:30", "10:00")),
                  "base_id": "reims", "destination_id": "strasbourg"}
        self.assertEqual(_endpoint_stations([detail])["reims"], "fr:reims-central")

    def test_missing_segment_respects_date_clock_and_direction(self):
        left = block(leg("a", "A", "B", "08:00", "09:00"))
        candidate = block(leg("b", "B", "C", "09:14", "10:00"))
        result = _missing_segment(left, ("B", "C"), "after", [candidate])
        self.assertEqual(result["clock"], "09:15")
        self.assertEqual(result["condition"], "departure_at_or_after")
        valid = block(leg("b", "B", "C", "09:15", "10:00"))
        self.assertIsNone(_missing_segment(left, ("B", "C"), "after", [valid]))
        self.assertIsNotNone(_missing_segment(left, ("B", "C"), "after",
                             [{**valid, "service_date": "2026-12-02"}]))
        self.assertIsNone(_missing_segment(left, ("B", "A"), "after", []))
        self.assertEqual(_missing_segment(valid, ("A", "B"), "before", [])["clock"], "09:00")

    def test_groups_share_one_missing_segment_without_double_counting(self):
        origins = [("angers", "fr:angers-saint-laud"), ("thionville", "fr:thionville-central")]
        hub, final = "fr:strasbourg-central", "de:freiburg-breisgau-hbf"
        from rec06_composed_rail import COMPOSED_KIND
        details = {}
        catalog = {}
        for base, origin in origins:
            key = (base, "obernai")
            catalog[key] = {"kind": COMPOSED_KIND, "mode": "rail", "base_id": base,
                            "destination_id": "obernai"}
            details[key] = {**block(leg(base, origin, hub, "08:00", "09:00"),
                                     leg("tail", hub, "fr:obernai-central", "09:30", "10:00")),
                            "base_id": base, "destination_id": "obernai"}
        key = ("haguenau", "freiburg")
        catalog[key] = {"kind": COMPOSED_KIND, "mode": "rail", "base_id": key[0], "destination_id": key[1]}
        details[key] = {**block(leg("hag", "fr:haguenau-central", hub, "07:00", "07:30"),
                                 leg("anchor", hub, final, "08:00", "09:00"), date="2026-12-02"),
                        "base_id": key[0], "destination_id": key[1]}
        inv = {"gaps": [{"base_id": base, "destination_id": "freiburg", "usable": False,
                         "outcome": "unknown"} for base, _ in origins],
               "preferred_bases": [], "preferred_destinations": []}
        report = research_report(inv, catalog, detail=lambda row: details[(row["base_id"], row["destination_id"])])
        groups = report["missing_segment_opportunities"]
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0]["potential_pairs"], 2)
        self.assertEqual(groups[0]["service_date"], "2026-12-03")
        self.assertEqual(report["summary"]["potential_unique_pairs"], 2)
        self.assertEqual(report["summary"]["confirmed_gains"], 0)
        self.assertTrue(all(g["best_plausible_join"] is None for g in report["gaps"]))

    def test_empty_and_invalid_gap_inventory(self):
        inv = {"gaps": [], "preferred_bases": [], "preferred_destinations": []}
        self.assertEqual(research_report(inv, {})["summary"]["confirmed_gains"], 0)
        bad = {"base_id": "a", "destination_id": "b", "usable": True}
        with self.assertRaises(ValueError):
            research_report({**inv, "gaps": [bad]}, {})


class LiveResearchOpportunityTest(unittest.TestCase):
    def test_live_report_preserves_inventory_and_production_data(self):
        measured = measure(include_diagnostics=True)
        inv = priority_gap_inventory(measured, preferred_bases=("mulhouse", "colmar", "freiburg", "belfort"))
        catalog = load_rec06()["by_pair"]
        baseline = copy.deepcopy(catalog)
        advice = research_report(inv, catalog)
        self.assertEqual(catalog, baseline)
        self.assertEqual(load_rec06()["by_pair"], baseline)
        keys = lambda rows: [(g["base_id"], g["destination_id"]) for g in rows]
        self.assertEqual(keys(advice["gaps"]), keys(inv["gaps"]))
        for old, new in zip(inv["gaps"], advice["gaps"]):
            self.assertEqual({k: new[k] for k in old}, old)
            if old["outcome"] == "disputed":
                self.assertEqual(new["strategy"], "reconcile_existing_reference")
        known = set(keys(inv["gaps"]))
        affected = set()
        for group in advice["missing_segment_opportunities"]:
            self.assertTrue(group["anchors"])
            pairs = [tuple(item["pair"]) for item in group["pairs"]]
            self.assertEqual(len(pairs), len(set(pairs)))
            self.assertTrue(set(pairs) <= known)
            affected.update(pairs)
            for item in group["pairs"]:
                for constraint in item["constraints"]:
                    self.assertEqual(constraint["block"]["service_date"], group["service_date"])
        self.assertEqual(advice["summary"]["potential_unique_pairs"], len(affected))
        self.assertEqual(advice["summary"]["gaps"], inv["missing"])
        self.assertEqual(advice["summary"]["confirmed_gains"], 0)
        # Exactly the capture references present in validated compositions.
        from rec06_base_research_model import composed_rail_detail
        from rec06_composed_rail import COMPOSED_KIND
        used = {leg["capture_id"] for row in catalog.values() if row["kind"] == COMPOSED_KIND
                for leg in composed_rail_detail(row)["legs"]}
        self.assertEqual(advice["summary"]["referenced_captures"], len(used))
        self.assertEqual(advice, research_report(inv, catalog))
        print("DATA45B_RESEARCH", json.dumps(advice["summary"], ensure_ascii=False))
        print("DATA45B_OPPORTUNITIES", json.dumps([
            {"from": g["from"], "to": g["to"], "date": g["service_date"],
             "pairs": [p["pair"] for p in g["pairs"]]}
            for g in advice["missing_segment_opportunities"]], ensure_ascii=False))
        print("DATA45B_LOCAL_CONTEXT", json.dumps([
            {"hub": g["tail"]["base_id"], "destination": g["tail"]["destination_id"], "pairs": g["pairs"]}
            for g in advice["multimodal_context_groups"]], ensure_ascii=False))
