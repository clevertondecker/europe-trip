"""Shared assertions for additive REC06 admission rounds; not production policy."""
import copy
import json
from unittest.mock import patch
from rec06_base_research_model import load_rec06, composed_rail_detail
from base_recommendation_model import recommend_bases
from test_data37_reconciliation import projection_context
from tools.audit_rec11_evidence import read
from rec06_composed_rail import COMPOSED_KIND, COMPOSED_DURATION
from tools.audit_data40a_catalog import measure


def data46a_historical_pairs(test, live_pairs):
    """Restore only the explicitly reviewed DATA46A replacement."""
    entries = read("data46a_decision_research_2026_12.json")["admissions"]
    test.assertEqual(len(entries), 1)
    entry = entries[0]
    key = ("belfort", "interlaken")
    original, record = entry["original"], entry["record"]
    for row in (original, record):
        test.assertEqual((row["base_id"], row["destination_id"]), key)
    test.assertEqual(original["kind"], "secondary_route_summary")
    test.assertEqual(original["mode"], "noncomparable")
    test.assertEqual(record["kind"], COMPOSED_KIND)
    test.assertEqual(live_pairs[key], record)
    return {**live_pairs, key: original}


def assert_priority_delta_and_preservation(self, rail_keys, secondary_keys, label, unchanged_keys=()):
    self.assertFalse(rail_keys & secondary_keys)
    keys = rail_keys | secondary_keys
    after_overlay=load_rec06()
    before_overlay=copy.deepcopy(after_overlay)
    for k in keys:
        r=before_overlay["by_pair"].pop(k)
        if k in rail_keys:
            self.assertEqual(r["kind"],COMPOSED_KIND)
            self.assertEqual(r["duration_kind"],COMPOSED_DURATION)
            detail=composed_rail_detail(r)
            self.assertEqual(len(detail["legs"])-1,r["service_sample"]["transfers"])
            self.assertTrue(all(c["wait_min"]>=15 and not c["operation_verified"] for c in detail["connections"]))
        else:
            self.assertEqual(r["kind"],"secondary_complete_option")
            self.assertEqual(r["mode"],"multimodal")
            self.assertEqual(r["duration_kind"],"published_option_duration")
            self.assertIsNone(r["service_date"])
            self.assertIsNone(r["service_sample"])
            self.assertFalse(r["return_verified"])
            self.assertFalse(r["valid_for_2027"])
    with patch("tools.audit_data40a_catalog.current_projection_options",return_value={"rec06_overlay":before_overlay}):
        before=measure()
    with patch("tools.audit_data40a_catalog.current_projection_options",return_value={"rec06_overlay":after_overlay}):
        after=measure()
    b={(r["base_id"],r["destination_id"]):r for r in before["pairs"]}
    a={(r["base_id"],r["destination_id"]):r for r in after["pairs"]}
    self.assertEqual(set(a),set(b))
    for key in unchanged_keys:
        self.assertEqual(a[key], b[key], key)
    self.assertEqual({k for k in a if a[k]!=b[k]},keys)
    for k in keys:
        self.assertFalse(b[k]["usable"])
        self.assertTrue(a[k]["usable"])
        self.assertEqual(a[k]["level"],"C")
    for scope in ("priority_destinations","global"):
        self.assertEqual(after[scope]["usable"]-before[scope]["usable"],len(keys))
    print(label,json.dumps({"priority_before":before["priority_destinations"],
          "priority_after":after["priority_destinations"],"global_before":before["global"],
          "global_after":after["global"],"gains":sorted(keys)},ensure_ascii=False))
    return before, after

def assert_minimum_comparison_and_projection_parity(self, rail_keys, secondary_keys, *, impact_label=None, original_rows=None):
    self.assertFalse(rail_keys & secondary_keys)
    keys = rail_keys | secondary_keys
    live=load_rec06()
    before=copy.deepcopy(live)
    original_rows = original_rows or {}
    self.assertTrue(set(original_rows) <= keys)
    for k in keys:
        if k in original_rows:
            self.assertEqual(k, (original_rows[k]["base_id"], original_rows[k]["destination_id"]))
            before["by_pair"][k] = original_rows[k]
        else:
            del before["by_pair"][k]
    ids=read("data39a_documentary_recovery_2026_11.json")["scope"]
    _, wishes, scope, discovery, research=projection_context(ids)
    def project(overlay):
        return recommend_bases(wishes,scope,discovery=discovery,research=research,
                               projection_options={"rec06_overlay":overlay})
    old,new=project(before),project(live)
    # Group membership, comparison scopes and numeric minima must not change.
    for field in ("complete_groups","conditional_comparisons"):
        def arithmetic(result):
            return [{k:g[k] for k in ("base_ids","destination_ids","weighted_minimum_oneway")}
                    for g in result[field]]
        self.assertEqual(arithmetic(old),arithmetic(new),field)
    b={c["base_id"]:c for c in old["candidates"]}
    a={c["base_id"]:c for c in new["candidates"]}
    self.assertEqual(set(a),set(b))
    impact = []
    for base,c in a.items():
        prev=b[base]
        q=c["qualification"]
        self.assertIs(q["operationally_confirmed"], False)
        if not any(k[0] == base for k in keys):
            self.assertEqual(q,prev["qualification"])
        elif impact_label:
            def describe(qualification):
                return {
                    "category": qualification["category"],
                    "reason": qualification["reason"],
                    "assessed": qualification["assessed"],
                    "assessed_weighted": qualification["assessed_weighted"],
                    "near_scope": qualification["near_scope"],
                    "long_ids": qualification["long_ids"],
                    "very_long_ids": qualification["very_long_ids"],
                    "must_pending_ids": qualification["must_pending_ids"],
                    "favorable_signal": qualification["favorable_signal"],
                    "unfavorable_signal": qualification["unfavorable_signal"],
                }
            impact.append({"base_id": base,
                           "before": describe(prev["qualification"]),
                           "after": describe(q),
                           "added_minutes": {d: live["by_pair"][base,d]["duration_min"]
                                             for b_id,d in sorted(keys) if b_id == base}})
        if q["category"] == "recommended":
            self.assertGreaterEqual(q["assessed"]["value"],0.8)
            self.assertGreaterEqual(q["assessed_weighted"]["value"],0.8)
            self.assertFalse(q["must_pending_ids"])
            self.assertTrue(q["favorable_signal"])
            self.assertFalse(q["unfavorable_signal"])
            # REC12B uses the gradual contribution, not the factual <=120 min count.
            self.assertGreaterEqual(q["proximity_scope"]["value"],0.5)
        for field in ("weighted_minimum_oneway","minimum_comparable_destination_ids",
                      "raw_rail_evidence"):
            self.assertEqual(c[field],prev[field],(base,field))
        for d,cell in c["evidence"].items():
            if (base,d) not in keys:
                self.assertEqual(cell,prev["evidence"][d],(base,d))
                continue
            row=live["by_pair"][base,d]
            self.assertEqual(cell["rec06_reference"],row)
            self.assertIsNone(cell["fastest_min"])
            if (base,d) in rail_keys:
                self.assertEqual(cell["display_min"],row["duration_min"])
                self.assertIs(cell["comparison_minimum_eligible"],False)
                self.assertIn(d,c["planning_only_destination_ids"])
                self.assertNotIn(d,c["missing_destination_ids"])
                self.assertIn(d,c["qualification"]["rail_ids"])
            else:
                self.assertEqual(cell["category"],"no_time")
                self.assertEqual(cell["display_min"],prev["evidence"][d]["display_min"])
                self.assertEqual(c["qualification"]["integral_other_minutes"][d],row["duration_min"])
                self.assertNotIn(d,c["qualification"]["rail_ids"])
    if impact_label:
        print(impact_label, json.dumps(sorted(impact, key=lambda row: row["base_id"]), ensure_ascii=False))


def rec12a_historical_pairs(test, live_pairs):
    """Restore only REC12A's explicitly documented replacements, not arbitrary drift."""
    replacements = {
        ("dijon", "obernai"),
        ("selestat", "interlaken"),
        ("saint_louis", "interlaken"),
        ("saint_louis", "freiburg"),
    }
    result = dict(live_pairs)
    found = set()
    for manifest in ("rec12a_priority_recovery_2026_12.json",
                     "rec12a_fourth_round_2026_12.json"):
        for entry in read(manifest)["admissions"]:
            original = entry.get("original")
            if original is None:
                continue
            record = entry["record"]
            key = (record["base_id"], record["destination_id"])
            test.assertIn(key, replacements)
            test.assertNotIn(key, found)
            test.assertEqual((original["base_id"], original["destination_id"]), key)
            test.assertEqual(live_pairs[key], record)
            test.assertFalse(record["valid_for_2027"] or record["return_verified"])
            if original["mode"] != "noncomparable":
                test.assertEqual(original["source_crosscheck"]["status"], "pending")
            found.add(key)
            result[key] = original
    test.assertEqual(found, replacements)
    return result


def data50b1_historical_pairs(test, live_pairs):
    """Reverse exactly the two explicitly reviewed DATA50B1 replacements."""
    expected = {("reims", "obernai"), ("kehl", "interlaken")}
    result = dict(live_pairs)
    found = set()
    for entry in read("data50b1_rail_admissions_2026_12.json")["admissions"]:
        record, original = entry["record"], entry["original"]
        key = (record["base_id"], record["destination_id"])
        test.assertIn(key, expected)
        test.assertNotIn(key, found)
        test.assertEqual((original["base_id"], original["destination_id"]), key)
        test.assertEqual(original["source_crosscheck"]["status"], "pending")
        test.assertEqual(live_pairs[key], record)
        test.assertEqual(record["kind"], COMPOSED_KIND)
        found.add(key)
        result[key] = original
    test.assertEqual(found, expected)
    return result


def data50b1a_historical_pairs(test, live_pairs):
    """Restore only the two reviewed DATA50B1A replacements."""
    result = dict(live_pairs)
    for base in ("dijon", "baden_baden"):
        entry = read(f"data50b1a_{base}_admission_2026_12.json")
        key = (base, "interlaken")
        test.assertEqual(live_pairs[key], entry["record"])
        test.assertEqual((entry["original"]["base_id"], entry["original"]["destination_id"]), key)
        test.assertEqual(entry["original"]["source_crosscheck"]["status"], "pending")
        result[key] = entry["original"]
    return result


def data50b2_historical_pairs(test, live_pairs):
    """Restore the two superseded DATA44C bus options for historical tests."""
    result = dict(live_pairs)
    entries = read("data50b2_esch_rail_admissions_2026_12.json")["admissions"]
    expected = {("esch", "basel"), ("esch", "colmar")}
    test.assertEqual(len(entries), len(expected))
    found = set()
    for entry in entries:
        original, record = entry["original"], entry["record"]
        key = (record["base_id"], record["destination_id"])
        test.assertIn(key, expected)
        test.assertNotIn(key, found)
        test.assertEqual(live_pairs[key], record)
        test.assertEqual((original["base_id"], original["destination_id"]), key)
        test.assertEqual(original["kind"], "secondary_complete_option")
        test.assertEqual(original["mode"], "multimodal")
        test.assertEqual(record["kind"], COMPOSED_KIND)
        result[key] = original
        found.add(key)
    test.assertEqual(found, expected)
    return result


def data50b2_arlon_historical_pairs(test, live_pairs):
    """Restore exactly the three superseded Arlon DATA33 rows."""
    result = dict(live_pairs)
    expected = {("arlon", d) for d in ("obernai", "belfort", "interlaken")}
    found = set()
    for entry in read("data50b2_arlon_admissions_2026_12.json")["admissions"]:
        original, record = entry["original"], entry["record"]
        key = (record["base_id"], record["destination_id"])
        test.assertIn(key, expected)
        test.assertNotIn(key, found)
        test.assertEqual(live_pairs[key], record)
        test.assertEqual((original["base_id"], original["destination_id"]), key)
        test.assertEqual(original["kind"], "secondary_complete_option" if key[1] == "obernai" else "secondary_route_summary")
        result[key] = original
        found.add(key)
    test.assertEqual(found, expected)
    return result
