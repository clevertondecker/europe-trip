"""Read-only BASE04E queue: retained evidence and exact REC10 assessment.

Use the production evaluation path; never change evidence or promote samples.
Run python -m tools.base04e_gap_inventory --output <report.json>.
"""
import argparse
from collections import Counter
from pathlib import Path
import json

from base04b_candidate_evidence_model import load_candidate_evidence, DATES, WINDOWS
from base04b_research_comparison_model import CANDIDATES
from base_recommendation_model import evaluate_matrix
from base_recommendation_evidence_model import build_recommendation_matrix
from destination_identity import canonical_destination_id
from tools.base04b_public_comparison_audit import synthetic_scope, compare_projection
from trip01_supplemental_discovery import build_exploration_discovery

# Shared public research scope; not a saved user's wishlist or ranking.
PRIORITY = (
    "paris", "strasbourg", "colmar", "selestat", "mulhouse", "obernai", "basel",
    "freiburg", "haut_koenigsbourg", "riquewihr", "kaysersberg", "eguisheim",
    "offenburg", "gengenbach", "baden_baden", "karlsruhe", "heidelberg",
    "saverne", "haguenau", "belfort", "nancy", "metz", "luxembourg",
    "interlaken", "lauterbrunnen", "thun", "rhine_falls", "titisee",
    "triberg", "vianden",
)
BASELINE = {"benfeld": 4, "brumath": 4, "rouffach": 3, "barr": 2, "chatenois": 0}


def summarize_directions(pair):
    result = {}
    for role in WINDOWS:
        row = pair["directions"][role]
        samples = [v for v in row["days"].values() if v is not None]
        result[role] = {
            "status": row["status"],
            "sample_dates": [v["service_date"] for v in samples],
            "artifact_ids": sorted({v["artifact_id"] for v in samples}),
            "min_sample_minutes": min((v["duration_seconds"] / 60 for v in samples), default=None),
            "flags": sorted({flag for v in samples for flag in v["flags"]}),
            "modes": sorted({mode for v in samples for mode in v["modes"]}),
            "reviewed_direct_count": len(row["reviewed_direct_services"]),
            "supplements": {k: row.get(k) for k in (
                "daytime_return_status", "swiss_long_chain_status", "documentary_supplement_status")},
            "terminals": sorted({(v["origin_feed"], v["origin_stop_id"],
                                   v["destination_feed"], v["destination_stop_id"])
                                  for v in samples}),
        }
    return result


def gap_kind(directions, assessed, paired_dates):
    if assessed:
        return "already_assessed_review_return_separately"
    a, z = (directions[role] for role in WINDOWS)
    if not a["sample_dates"] or not z["sample_dates"]:
        return "missing_standard_direction"
    if any("physical_interchange_not_published_rule" in d["flags"] or
           "station_interchange_hypothesis" in d["flags"] for d in (a, z)):
        return "resolve_interchange_and_revalidate"
    if any("multimodal_or_road" in d["modes"] for d in (a, z)):
        return "validate_nonrail_or_multimodal_chain"
    if paired_dates:
        return "verify_dated_train_chain_and_sources"
    return "validate_chain_and_return_window"


def report():
    discovery = build_exploration_discovery()
    value, ids = synthetic_scope(discovery)
    matrix = build_recommendation_matrix(value, ids, discovery=discovery)
    evaluation = evaluate_matrix(matrix)
    frozen, frozen_eval = compare_projection(discovery, value, ids)
    if matrix["evidence"]["cells"] != frozen["evidence"]["cells"] or evaluation != frozen_eval:
        raise ValueError("Default BASE04D path differs from reviewed explicit overlay")
    if len(ids) != 68 or len(evaluation["candidates"]) != 39:
        raise ValueError("Unexpected catalog scope")
    canonical = {canonical_destination_id(d): d for d in ids}
    if len(canonical) != 68 or len(set(PRIORITY)) != 30 or not set(PRIORITY) <= canonical.keys():
        raise ValueError("Invalid shared priority basket")
    snapshot = load_candidate_evidence()
    index = {(p["base_id"], p["destination_id"]): p for p in snapshot["pairs"]}
    candidates = {c["base_id"]: c for c in evaluation["candidates"]}
    result = {}
    for base in BASELINE:
        q = candidates[base]["qualification"]
        assessed = {canonical_destination_id(d) for d in (
            set(q["rail_ids"]) | set(q["local_ids"]) | set(q["integral_other_minutes"]))}
        if len(assessed) != q["assessed"]["numerator"]:
            raise ValueError("Assessment mismatch")
        rows = []
        for d in (*PRIORITY, *sorted(set(canonical) - set(PRIORITY))):
            pair = index[base, d]
            directions = summarize_directions(pair)
            paired = [day for day in DATES if pair["paired_days"][day] is not None]
            cell = matrix["evidence"]["cells"][base, canonical[d]]
            rows.append({"destination_id": d, "priority": d in PRIORITY,
                         "assessed": d in assessed, "category": cell["category"],
                         "status": cell["status"], "directions": directions,
                         "paired_dates": paired, "next_action": gap_kind(directions, d in assessed, paired)})
        def stats(selected):
            return {"destinations": len(selected),
                    "assessed": sum(r["assessed"] for r in selected),
                    "outbound_sample": sum(bool(r["directions"]["outbound"]["sample_dates"]) for r in selected),
                    "inbound_sample": sum(bool(r["directions"]["inbound"]["sample_dates"]) for r in selected),
                    "paired_sample": sum(bool(r["paired_dates"]) for r in selected),
                    "next_actions": dict(Counter(r["next_action"] for r in selected))}
        result[base] = {"baseline_assessed": BASELINE[base], "category": q["category"],
                        "full": stats(rows), "priority": stats([r for r in rows if r["priority"]]),
                        "queue": rows}
    return {"schema_version": 1, "source_snapshot_sha256": snapshot["payload_sha256"],
            "public_scope": 68, "priority_ids": list(PRIORITY), "existing_subset_parity": True,
            "rows": result, "new_queries": 0, "new_admissions": 0, "valid_for_2027": False}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", required=True, type=Path)
    args = p.parse_args()
    result = report()
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("BASE04E_INVENTORY", json.dumps({b: {"full": r["full"], "priority": r["priority"]}
          for b, r in result["rows"].items()}, ensure_ascii=False), flush=True)
