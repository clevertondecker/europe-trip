"""Explicit REC11 audit; never runs as part of recommendations.

Run: python -m tools.audit_rec11_evidence [--pairs]
"""
import argparse
import json
from collections import Counter
from pathlib import Path

from base_recommendation_model import recommend_bases
from rec06_base_research_model import load_rec06, validate_research
from rec11_evidence_model import LEVELS, classify_evidence, evidence_purposes
from recommendation_scope_model import confirm_scope
from trip01_supplemental_discovery import build_exploration_discovery
from base_research_expanded_model import load_research
from ux502_destination_interests_model import empty_interests, set_interest

ROOT = Path(__file__).resolve().parents[1]
AUDITS = ROOT / "docs/audits"


def read(name):
    return json.loads((AUDITS / name).read_text(encoding="utf-8"))


def frozen_overlay():
    """Reconstruct the DATA39A baseline, preserving its historical snapshot."""
    raw = read("data37_rec06_snapshot_2026_11.json")
    audit = read("data39a_documentary_recovery_2026_11.json")
    rows = {(r["base_id"], r["destination_id"]): r for r in raw["routes"]}
    if len(rows) != len(raw["routes"]):
        raise ValueError("duplicate historical pairs")
    for item in audit["promotions"]:
        key = item["base_id"], item["destination_id"]
        if rows.get(key) != item["original_record"]:
            raise ValueError("DATA39A baseline mismatch")
        rows[key] = item["record"]
    raw["routes"] = list(rows.values())
    return validate_research(raw)


def inventory(cities):
    for base, candidate in sorted(cities.items()):
        for destination, cell in sorted(candidate["evidence"].items()):
            item = classify_evidence(cell, candidate["qualification"], destination)
            yield {"base_id": base, "destination_id": destination,
                   **item, "purposes": evidence_purposes(item)}


def summarize(rows):
    counts = Counter(r["level"] for r in rows)
    return {
        "denominator": len(rows),
        "levels": {k: counts[k] for k in LEVELS},
        "purposes": {k: sum(r["purposes"][k] for r in rows)
                     for k in ("indicative_planning", "rail_service_sample")},
        "unusable_outcomes": dict(Counter(r["legacy_outcome"] for r in rows if r["level"] == "D")),
        "unusable_flags": dict(Counter(f for r in rows if r["level"] == "D"
                                       for f in r["diagnostic_flags"])),
        "crosscheck_relations": dict(Counter(r["crosscheck_relation"] or "not_applicable"
                                            for r in rows if r["selected"] is not None)),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pairs", action="store_true", help="Include per-pair diagnostics")
    args = parser.parse_args()
    ids = read("data39a_documentary_recovery_2026_11.json")["scope"]
    discovery = build_exploration_discovery()
    research = load_research(include_candidates=True)
    wishes = empty_interests()
    for d in ids:
        wishes = set_interest(wishes, d, "interested", discovery)
    scope = confirm_scope(wishes, ids, discovery)
    for name, overlay in (("data39a_overlay_on_current_engine", frozen_overlay()), ("live", load_rec06())):
        result = recommend_bases(wishes, scope, discovery=discovery, research=research,
                                 projection_options={"rec06_overlay": overlay,
                                                     "include_selected_duration": name == "live"})
        cities = {c["base_id"]: c for c in result["candidates"]}
        rows = list(inventory(cities))
        report = {"projection": name, **summarize(rows),
                  "legacy_assessed": sum(c["qualification"]["assessed"]["numerator"] for c in cities.values()),
                  "legacy_documented": sum(c["qualification"]["documented"]["numerator"] for c in cities.values())}
        if args.pairs:
            report["pairs"] = rows
        print(json.dumps(report, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
