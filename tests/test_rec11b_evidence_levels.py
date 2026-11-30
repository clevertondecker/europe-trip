"""REC11B contract and shadow inventory: no new production eligibility."""
import json
import unittest
from collections import Counter
from copy import deepcopy
from time import perf_counter
from unittest.mock import patch
from base_recommendation_model import recommend_bases
from recommendation_scope_model import confirm_scope
from ux502_destination_interests_model import empty_interests, set_interest

from rec06_base_research_model import load_rec06
from rec11_evidence_model import LEVELS, classify_evidence, evidence_purposes, candidate_evidence_quality
from test_rec11a_qualification_audit import frozen_overlay, read
from test_data37_reconciliation import projection_context
from test_data39_documentary_recovery import pair_sets


class Rec11bEvidenceTest(unittest.TestCase):
    def test_shadow_inventory_reconciles_with_rec10(self):
        ids = read("data39a_documentary_recovery_2026_11.json")["scope"]
        calculate, *_ = projection_context(ids)
        for name, overlay in (("data39a", frozen_overlay()), ("live", load_rec06())):
            cities = calculate(overlay)
            before = deepcopy(cities)
            sets = pair_sets(cities, ids)
            counts, assessed_levels, relations, scopes = Counter(), Counter(), Counter(), Counter()
            outcomes, dimensions = Counter(), Counter()
            for base, candidate in sorted(cities.items()):
                for dest in sorted(ids):
                    item = classify_evidence(candidate["evidence"][dest],
                                             candidate["qualification"], dest)
                    level = item["level"]
                    self.assertIn(level, LEVELS)
                    self.assertFalse(item["operationally_confirmed"])
                    self.assertFalse(item["return_verified"])
                    self.assertFalse(item["valid_for_2027"])
                    counts[level] += 1
                    if (base, dest) in sets["assessed"]:
                        assessed_levels[level] += 1
                        relations[item["crosscheck_relation"]] += 1
                        scopes[item["scope"]] += 1
                    else:
                        self.assertEqual(level, "D")
                    if level == "A":
                        self.assertEqual(item["crosscheck_relation"], "independent")
                    if level in ("A", "B"):
                        self.assertEqual(item["dimensions"]["integrity"], "verified_direct_service")
                        self.assertTrue(item["dated_service"])
                    if level == "D":
                        outcomes[item["legacy_outcome"]] += 1
                        self.assertTrue(item["diagnostic_flags"])
                    for key, value in item["dimensions"].items():
                        dimensions[(key, value)] += 1
                    print("REC11B_PAIR", json.dumps({"projection": name, "base": base,
                        "destination": dest, "legacy_assessed": (base, dest) in sets["assessed"],
                        **item}, sort_keys=True))
            self.assertEqual(sum(counts.values()), len(cities) * len(ids))
            self.assertEqual(sum(assessed_levels.values()), len(sets["assessed"]))
            self.assertEqual(cities, before)
            self.assertEqual(pair_sets(cities, ids), sets)
            if name == "data39a":
                self.assertEqual(len(sets["assessed"]), 238)
                self.assertEqual(len(sets["documented"]), 249)
                self.assertEqual({k: counts[k] for k in LEVELS},
                                 {"A": 0, "B": 5, "C": 229, "D": 136, "local": 4})
                self.assertEqual(dict(outcomes), {"unknown": 113, "disputed": 11,
                                                  "inconclusive": 10, "partial": 2})
            print("REC11B_INVENTORY", json.dumps({"projection": name,
                "levels": {k: counts[k] for k in LEVELS},
                "legacy_assessed_levels": {k: assessed_levels[k] for k in LEVELS},
                "relations": dict(relations), "scopes": dict(scopes),
                "unusable_outcomes": dict(outcomes),
                "dimensions": {key: {value: count for (dim, value), count in dimensions.items()
                                      if dim == key} for key in ("provenance", "integrity", "temporality")},
                "legacy_assessed": len(sets["assessed"]),
                "legacy_documented": len(sets["documented"]),
                "production_eligibility_changed": False}, sort_keys=True))

    def test_same_feed_not_independent_and_exact_not_minimum(self):
        overlay = frozen_overlay()
        row = next(r for r in overlay["by_pair"].values()
                   if r["kind"] == "official_dated_rail_service")
        d = row["destination_id"]
        cell = {"display_basis": "rec06_rail_reference", "display_min": row["duration_min"],
                "source_url": row["source_url"], "rec06_reference": row}
        q = {"local_ids": [], "rail_ids": [d], "integral_other_minutes": {}}
        self.assertEqual(classify_evidence(cell, q, d)["level"], "B")
        independent = deepcopy(cell)
        review = independent["rec06_reference"]["source_crosscheck"]
        review["concordance"] = "same_duration_independent_source"
        # A label without corroborating observation must fail closed.
        self.assertEqual(classify_evidence(independent, q, d)["level"], "D")
        review["observations"][1]["feed_relation"] = "independent"
        self.assertEqual(classify_evidence(independent, q, d)["level"], "A")
        self.assertEqual(classify_evidence({**cell, "display_min": row["duration_min"] + 1},
                                           q, d)["level"], "D")
        minimum = next(r for r in overlay["by_pair"].values()
                       if r["kind"] == "official_dated_rail"
                       and (r.get("source_crosscheck") or {}).get("status") == "corroborated")
        min_cell = {**cell, "rec06_reference": minimum, "display_min": minimum["duration_min"],
                    "source_url": minimum["source_url"]}
        self.assertEqual(classify_evidence(min_cell, q, d)["level"], "C")

    def test_attachment_not_selected_and_local_not_zero_minute_rail(self):
        cell = {"category": "reference_only", "display_basis": "data13_reference",
                "display_min": 90, "source_url": "https://example.org/rail",
                "source_kind": "official_operator_minimum",
                "rec06_reference": {"source_crosscheck": {"status": "pending"}}}
        q = {"local_ids": [], "rail_ids": ["d"], "integral_other_minutes": {}}
        result = classify_evidence(cell, q, "d")
        self.assertEqual(result["level"], "C")
        self.assertEqual(result["crosscheck_relation"], "outside_rec06_contract")
        self.assertEqual(classify_evidence({**cell, "source_url": "http://example.org"}, q, "d")["level"], "D")
        q["rail_ids"] = []
        self.assertEqual(classify_evidence(cell, q, "d")["level"], "D")
        q["local_ids"] = ["d"]
        result = classify_evidence(cell, q, "d")
        self.assertEqual(result["level"], "local")
        self.assertIsNone(result["selected"]["minutes"])


    def test_purpose_admission_and_production_metadata(self):
        ids = read("data39a_documentary_recovery_2026_11.json")["scope"]
        calculate, *_ = projection_context(ids)
        cities = calculate(frozen_overlay())
        before = deepcopy(cities)
        counts = Counter()
        for candidate in cities.values():
            quality = candidate["evidence_quality"]
            self.assertEqual(quality, candidate_evidence_quality(candidate))
            self.assertEqual(set(quality["by_destination"]), set(ids))
            self.assertFalse(quality["legacy_eligibility_changed"])
            self.assertFalse(quality["global_ranking"])
            for purpose, coverage in quality["purpose_coverage"].items():
                expected_ids = sorted(d for d, item in quality["by_destination"].items()
                                      if item["purposes"][purpose]["eligible"])
                self.assertEqual(coverage["eligible_ids"], expected_ids)
                self.assertEqual(coverage["numerator"], len(expected_ids))
                self.assertEqual(coverage["denominator"], len(ids))
                counts[purpose] += coverage["numerator"]
            for item in quality["by_destination"].values():
                purposes = item["purposes"]
                strict = purposes["rail_service_sample"]
                self.assertFalse(purposes["strict_rail_comparison"]["eligible"])
                self.assertFalse(strict["eligible_as_published_minimum"])
                self.assertFalse(strict["cross_base_comparability_confirmed"])
                self.assertFalse(purposes["operational_confirmation"]["eligible"])
                if strict["eligible"]:
                    self.assertEqual(item["selected"]["family"], "rec06_rail")
                    self.assertIn(item["level"], ("A", "B"))
                    self.assertEqual(strict["metric"], "dated_service_duration")
                if item["level"] == "local":
                    self.assertTrue(purposes["indicative_planning"]["eligible"])
                    self.assertFalse(strict["eligible"])
        self.assertEqual(cities, before)
        self.assertEqual(dict(counts), {"indicative_planning": 238,
                         "rail_service_sample": 5, "strict_rail_comparison": 0, "operational_confirmation": 0})
        self.assertEqual(len(pair_sets(cities, ids)["assessed"]), 238)
        print("REC11C_PURPOSE_COVERAGE", json.dumps(dict(counts), sort_keys=True))

    def test_purpose_does_not_treat_nonrail_or_minimum_as_exact_service(self):
        for level, family, scope in (
            ("C", "rec06_rail", "published_or_historical_rail_reference"),
            ("C", "rec06_nonrail", "published_complete_option"),
            ("C", "village_integral", "published_complete_option"),
            ("local", "local", "same_city"),
            ("D", None, "unverified"),
        ):
            item = {"level": level, "selected": {"family": family} if family else None,
                    "scope": scope, "agreement_kind": None}
            purposes = evidence_purposes(item)
            self.assertEqual(purposes["indicative_planning"]["eligible"], level != "D")
            self.assertFalse(purposes["rail_service_sample"]["eligible"])
            self.assertFalse(purposes["strict_rail_comparison"]["eligible"])
            self.assertFalse(purposes["operational_confirmation"]["eligible"])


    def test_official_bus_sample_without_second_source(self):
        # Synthetic contract example, not research data or promotion of the pilot.
        row = {"kind": "official_bus_timetable", "mode": "multimodal",
               "duration_kind": "service_duration", "duration_min": 30,
               "source_url": "https://example.org/timetable", "origin_station": "Origin",
               "destination_station": "Destination", "notes": "Dated direct sample",
               "service_date": "2026-12-05",
               "service_sample": {"date": "2026-12-05", "service_id": "BUS-42",
                                  "departure_local": "09:25", "arrival_local": "09:55",
                                  "duration_min": 30, "transfers": 0}}
        cell = {"category": "no_time", "rec06_reference": row}
        q = {"local_ids": [], "rail_ids": [], "integral_other_minutes": {"d": 30}}
        result = classify_evidence(cell, q, "d")
        self.assertEqual(result["level"], "B")
        self.assertEqual(result["crosscheck_relation"], "not_recorded")
        self.assertEqual(result["dimensions"]["provenance"], "official")
        self.assertEqual(result["dated_service"]["mode"], "bus")
        purposes = evidence_purposes(result)
        self.assertTrue(purposes["indicative_planning"]["eligible"])
        self.assertFalse(purposes["rail_service_sample"]["eligible"])
        self.assertFalse(purposes["strict_rail_comparison"]["eligible"])
        for change in ({"date": None}, {"service_id": None}, {"transfers": 1},
                       {"arrival_local": "10:00"}):
            altered = {**row, "service_sample": {**row["service_sample"], **change}}
            self.assertEqual(classify_evidence({**cell, "rec06_reference": altered},
                                               q, "d")["level"], "C")
        undated = {**row, "service_date": None}
        self.assertEqual(classify_evidence({**cell, "rec06_reference": undated},
                                           q, "d")["level"], "C")

    def test_full_output_parity_with_metadata_disabled(self):
        ids = read("data39a_documentary_recovery_2026_11.json")["scope"]
        _, _, _, discovery, research = projection_context(ids)
        overlay = frozen_overlay()
        # Compare the exact same engine and inputs with the REC11 extension
        # disabled. All legacy keys, ordering, cells and calculations must match.
        for scope_ids in (ids, ["paris", "interlaken", "haut_koenigsbourg"], ["paris"]):
            for mandatory in (False, True):
                wishes = empty_interests()
                for d in scope_ids:
                    wishes = set_interest(wishes, d, "must_visit" if mandatory and d == "paris"
                                          else "interested", discovery)
                scope = confirm_scope(wishes, scope_ids, discovery)
                def run():
                    return recommend_bases(wishes, scope, discovery=discovery, research=research,
                                           projection_options={"rec06_overlay": overlay})
                started = perf_counter()
                with patch("rec11_evidence_model.candidate_evidence_quality", return_value=None):
                    baseline = run()
                baseline_seconds = perf_counter() - started
                started = perf_counter()
                actual = run()
                active_seconds = perf_counter() - started
                for result in (baseline, actual):
                    for candidate in result["candidates"]:
                        self.assertIn("evidence_quality", candidate)
                        candidate.pop("evidence_quality")
                self.assertEqual(actual, baseline)
                print("REC11C_PARITY", json.dumps({"scope": scope_ids, "paris_mandatory": mandatory,
                    "equal": True, "baseline_seconds": round(baseline_seconds, 4),
                    "active_seconds": round(active_seconds, 4)}, sort_keys=True))
