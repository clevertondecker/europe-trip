"""DATA45B: targeted advisory checks and live audit; no network."""
import copy
import json
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from rec06_base_research_model import load_rec06
from tools.audit_data40a_catalog import main, measure, priority_gap_inventory
from tools.research_opportunities import (_blocks, _endpoint_stations, _join,
                                           _missing_segment, _multimodal_context, research_report)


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
        self.assertNotIn("reims", _endpoint_stations([], origin=True))
        detail = {**block(leg("a", "fr:reims-central", "fr:champagne-ardenne-tgv", "08:00", "08:15"),
                          leg("b", "fr:champagne-ardenne-tgv", "fr:strasbourg-central", "08:30", "10:00")),
                  "base_id": "reims", "destination_id": "strasbourg"}
        self.assertEqual(_endpoint_stations([detail], origin=True)["reims"], "fr:reims-central")
        self.assertNotIn("reims", _endpoint_stations([detail], origin=False))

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
        by_corridor = {(g["from_station_id"], g["to_station_id"], g["service_date"]): g
                       for g in groups}
        # The other date also exposes two distinct missing feeder hypotheses.
        # They are not additional affected pairs.
        expected = {(hub, final, "2026-12-03"),
                    *((origin, hub, "2026-12-02") for _, origin in origins)}
        self.assertEqual(set(by_corridor), expected)
        self.assertEqual(by_corridor[hub, final, "2026-12-03"]["potential_pairs"], 2)
        self.assertEqual(sum(g["potential_pairs"] for g in groups), 4)
        self.assertEqual(report["summary"]["potential_unique_pairs"], 2)
        self.assertEqual(report["summary"]["confirmed_gains"], 0)
        self.assertTrue(all(g["best_plausible_join"] is None for g in report["gaps"]))

    def test_context_preserves_provenance_without_claiming_transfer(self):
        prefix = {"destination_station": "Colmar city", "service_date": "2026-12-02",
                  "notes": "Urban endpoint unresolved", "checked_at": "2026-12-01"}
        tail = {"origin_station": "Colmar Gare SNCF", "service_date": None,
                "notes": "Seasonal calendar", "service_sample": {"date": None}}
        context = _multimodal_context(prefix, tail)
        self.assertEqual(context["prefix"], prefix)
        self.assertEqual(context["tail"], tail)
        self.assertFalse(context["endpoint_labels_match"])
        self.assertFalse(context["same_explicit_service_date"])
        self.assertFalse(context["connection_verified"])
        matching = _multimodal_context(prefix, {**tail, "origin_station": prefix["destination_station"],
                                               "service_date": prefix["service_date"]})
        self.assertTrue(matching["same_explicit_service_date"])
        self.assertFalse(matching["connection_verified"])

    def test_evidence_independent_of_preferences_and_pending_reviews(self):
        gap = {"base_id": "belfort", "destination_id": "vianden", "outcome": "unknown", "usable": False}
        prefix = {"kind": "secondary_complete_option", "mode": "multimodal",
                  "base_id": "belfort", "destination_id": "luxembourg_city",
                  "origin_station": "Belfort", "destination_station": "Luxembourg Gare",
                  "service_date": None, "notes": "Complete option"}
        tail = {"kind": "secondary_complete_option", "mode": "multimodal",
                "base_id": "luxembourg_city", "destination_id": "vianden",
                "origin_station": "Luxembourg Gare", "destination_station": "Vianden, Gemeng",
                "service_date": None, "notes": "Check bus calendar"}
        catalog = {("belfort", "luxembourg_city"): prefix, ("luxembourg_city", "vianden"): tail}
        inv = {"gaps": [gap], "preferred_bases": [], "preferred_destinations": []}
        first = research_report(inv, catalog)
        second = research_report({**inv, "preferred_bases": ["belfort"]}, catalog)
        self.assertEqual(first["multimodal_context_groups"], second["multimodal_context_groups"])
        self.assertEqual(first["gaps"][0]["multimodal_contexts"], second["gaps"][0]["multimodal_contexts"])
        self.assertEqual(second["next_actions"][0]["strategy"], "research_complete_pair")
        self.assertTrue(second["gaps"][0]["multimodal_contexts"])
        self.assertEqual(first["nonrail_destination_references"], second["nonrail_destination_references"])
        only_tail = research_report(inv, {("luxembourg_city", "vianden"): tail})
        self.assertFalse(only_tail["multimodal_context_groups"])
        self.assertEqual(only_tail["nonrail_destination_references"]["vianden"], [tail])
        pending = {**tail, "source_crosscheck": {"status": "disputed"}}
        report = research_report(inv, {**catalog, ("luxembourg_city", "vianden"): pending})
        self.assertFalse(report["multimodal_context_groups"])
        self.assertFalse(report["gaps"][0]["multimodal_contexts"])
        self.assertNotIn("vianden", report["nonrail_destination_references"])

    def test_preferred_quality_includes_fully_covered_destinations(self):
        inv = {"gaps": [], "preferred_bases": ["mulhouse"], "preferred_destinations": []}
        rows = [{"base_id": "mulhouse", "destination_id": "paris", "usable": True, "minutes": 180},
                {"base_id": "colmar", "destination_id": "paris", "usable": True}]
        advice = research_report(inv, {}, priority_pairs=rows)
        self.assertEqual(len(advice["preferred_base_reference_review"]), 1)
        self.assertEqual(advice["preferred_base_reference_review"][0]["destination_id"], "paris")
        self.assertIsNone(advice["preferred_base_reference_review"][0]["existing_rec06"])

    def test_cli_opt_in_preserves_default_and_measures_once(self):
        report = {"destinations": [{"id": "paris", "priority": True}],
                  "bases": [], "pairs": [], "global": {}}
        inv = {"gaps": [], "preferred_bases": [], "preferred_destinations": []}
        with TemporaryDirectory() as directory, patch("tools.audit_data40a_catalog.Path",
                side_effect=lambda filename: Path(directory) / filename), \
                patch("tools.audit_data40a_catalog.measure", return_value=report) as measure_mock, \
                patch("tools.audit_data40a_catalog.priority_gap_inventory", return_value=inv), \
                patch("rec06_base_research_model.load_rec06", return_value={"by_pair": {}}), \
                redirect_stdout(StringIO()):
            main([])
            measure_mock.assert_called_once_with(include_diagnostics=True)
            coverage = Path(directory) / "data40a-catalog-coverage.json"
            result = Path(directory) / "data45b-research-opportunities.json"
            original = coverage.read_text()
            self.assertFalse(result.exists())
            measure_mock.reset_mock()
            main(["--research-opportunities"])
            measure_mock.assert_called_once_with(include_diagnostics=True)
            self.assertEqual(coverage.read_text(), original)
            self.assertEqual(json.loads(result.read_text())["next_actions"], [])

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
        priority = {d["id"] for d in measured["destinations"] if d["priority"]}
        rows = [row for row in measured["pairs"] if row["destination_id"] in priority]
        advice = research_report(inv, catalog, priority_pairs=rows)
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
        self.assertEqual(advice, research_report(inv, catalog, priority_pairs=rows))
        self.assertLessEqual(len(advice["next_actions"]), 5)
        preferred_gaps = [g for g in inv["gaps"] if g["base_id"] in inv["preferred_bases"]][:5]
        self.assertEqual([tuple(a["pair"]) for a in advice["next_actions"][:len(preferred_gaps)]],
                         [(g["base_id"], g["destination_id"]) for g in preferred_gaps])
        self.assertEqual({keys for keys in [(g["base_id"], g["destination_id"]) for g in advice["preferred_base_reference_review"]]},
                         {(row["base_id"], row["destination_id"]) for row in rows
                          if row["base_id"] in inv["preferred_bases"] and row["usable"]})
        print("DATA45B_NEXT_ACTIONS", json.dumps([{k: a[k] for k in ("pair", "strategy", "reason")}
              for a in advice["next_actions"]], ensure_ascii=False))
        print("DATA45B_RESEARCH", json.dumps(advice["summary"], ensure_ascii=False))
        print("DATA45B_OPPORTUNITIES", json.dumps([
            {"from": g["from"], "to": g["to"], "date": g["service_date"],
             "pairs": [p["pair"] for p in g["pairs"]]}
            for g in advice["missing_segment_opportunities"]], ensure_ascii=False))
        print("DATA45B_LOCAL_CONTEXT", json.dumps([
            {"hub": g["tail"]["base_id"], "destination": g["tail"]["destination_id"], "pairs": g["pairs"]}
            for g in advice["multimodal_context_groups"]], ensure_ascii=False))
