"""FIN18 fixed-scope documentary directional fare audit (read-only)."""
import json
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from data26b1_fare_reference_model import load_fare_references
from destination_identity import outing_destination_id
from log01d_fare_planning_model import directed_fare_references

BASES = ("colmar", "selestat", "strasbourg", "mulhouse", "metz", "saverne",
         "saint_louis", "benfeld", "brumath", "rouffach", "barr", "chatenois",
         "haguenau", "thionville", "belfort")
DESTINATIONS = ("amsterdam", "basel", "belfort", "colmar", "freiburg",
                "haut_koenigsbourg", "interlaken", "lauterbrunnen", "obernai",
                "paris", "riquewihr", "strasbourg", "vianden")


def summarize(rows, *, evidence_key="references"):
    counts = {"bilateral": 0, "unilateral": 0, "missing": 0, "priced_slots": 0}
    for row in rows:
        n = sum(bool((row.get(k) or {}).get(evidence_key))
                for k in ("outbound", "inbound"))
        counts[("missing", "unilateral", "bilateral")[n]] += 1
        counts["priced_slots"] += n
    counts["relationships"] = len(rows)
    return counts


def regional_candidate_presence(rows, corridors):
    """Count only explicit FIN18 candidate mappings, not proven trip costs."""
    index = {(r["base_id"], r["destination_id"]): r["product_ids"] for r in corridors}
    counts = {"relationships_with_candidates": 0, "without_scalar_prices": 0,
              "without_scalar_or_published_range": 0}
    for row in rows:
        products = index.get((row["base"], row["destination"]), [])
        row["fin18_regional_candidate_ids"] = list(products)
        if not products:
            continue
        counts["relationships_with_candidates"] += 1
        directions = [row.get(k) or {} for k in ("outbound", "inbound")]
        if not any(d.get("references") for d in directions):
            counts["without_scalar_prices"] += 1
            if not any(d.get("published_normal_ranges") for d in directions):
                counts["without_scalar_or_published_range"] += 1
    return counts


DOCUMENTARY_KEYS = {
    "rail_scalar": "references",
    "rail_range": "published_normal_ranges",
    "direct_surface": "published_surface_fares",
    "surface_connection": "published_surface_connections",
}
DOCUMENTARY_STATUSES = ("rail_bilateral", "alternative_bilateral",
                        "partial_documentary", "pass_only", "no_evidence")


def classify_documentary(rows):
    """Disjoint relationship statuses; never combine unlike one-way products."""
    for row in rows:
        directions = {k: row.get(k) or {} for k in ("outbound", "inbound")}
        present = {kind: [k for k, data in directions.items() if data.get(key)]
                   for kind, key in DOCUMENTARY_KEYS.items()}
        bilateral = [kind for kind, slots in present.items() if len(slots) == 2]
        if "rail_scalar" in bilateral:
            status = "rail_bilateral"
        elif bilateral:
            status = "alternative_bilateral"
        elif any(present.values()):
            status = "partial_documentary"
        elif row.get("fin18_regional_candidate_ids"):
            status = "pass_only"
        else:
            status = "no_evidence"
        row["documentary_status"] = status
        row["bilateral_evidence_types"] = bilateral
        row["directional_evidence_types"] = {
            k: [kind for kind, slots in present.items() if k in slots]
            for k in directions}
        row["missing_rail_scalar_directions"] = [
            k for k in directions if k not in present["rail_scalar"]]


def summarize_documentary(rows):
    counts = {status: 0 for status in DOCUMENTARY_STATUSES}
    for row in rows:
        counts[row["documentary_status"]] += 1
    counts["relationships"] = len(rows)
    counts["any_bilateral_documentary"] = (counts["rail_bilateral"]
                                          + counts["alternative_bilateral"])
    return counts


def rail_gap_queue(rows):
    """Directional gaps, not a claim about why the source has no price."""
    queue = [{"base": row["base"], "destination": row["destination"],
              "missing_directions": row["missing_rail_scalar_directions"],
              "documentary_status": row["documentary_status"],
              "directional_evidence_types": row["directional_evidence_types"]}
             for row in rows if row["missing_rail_scalar_directions"]]
    return sorted(queue, key=lambda row: (
        row["destination"] != "paris",
        {"no_evidence": 0, "pass_only": 1, "partial_documentary": 2,
         "alternative_bilateral": 3}[row["documentary_status"]],
        row["base"], row["destination"]))


def measure():
    bases = tuple(map(outing_destination_id, BASES))
    destinations = tuple(map(outing_destination_id, DESTINATIONS))
    assert len(set(bases)) == 15 and len(set(destinations)) == 13
    pairs = [(b, d) for b in bases for d in destinations if b != d]
    assert len(pairs) == 192
    directions = set(pairs) | {(d, b) for b, d in pairs}
    refs = directed_fare_references(directions)
    # Raw producer output is retained for inspection; do not infer a return,
    # service compatibility or commercial availability from its presence.
    rows = [{"base": b, "destination": d,
             "outbound": refs.get((b, d)),
             "inbound": refs.get((d, b))} for b, d in pairs]
    candidates = regional_candidate_presence(rows, load_fare_references().get(
        "fin18_regional_corridors", []))
    classify_documentary(rows)
    return {
        "coverage": summarize(rows),
        "documentary_coverage": summarize_documentary(rows),
        "documentary_by_base": {b: summarize_documentary([r for r in rows if r["base"] == b])
                                for b in bases},
        "documentary_by_destination": {d: summarize_documentary([r for r in rows if r["destination"] == d])
                                       for d in destinations},
        "rail_scalar_gap_queue": rail_gap_queue(rows),
        "fin18_regional_candidate_presence": candidates,
        # Bus/tram alternatives remain independent of rail price coverage.
        "published_surface_presence": summarize(rows, evidence_key="published_surface_fares"),
        "published_connection_presence": summarize(rows, evidence_key="published_surface_connections"),
        # Range-table presence is not a calendar price or service match.
        "published_range_presence": summarize(rows, evidence_key="published_normal_ranges"),
        "published_range_by_base": {b: summarize([r for r in rows if r["base"] == b],
            evidence_key="published_normal_ranges") for b in bases},
        "published_range_by_destination": {d: summarize([r for r in rows if r["destination"] == d],
            evidence_key="published_normal_ranges") for d in destinations},
        "by_base": {b: summarize([r for r in rows if r["base"] == b]) for b in bases},
        "by_destination": {d: summarize([r for r in rows if r["destination"] == d])
                           for d in destinations},
        "nonlocal_relationships": len(pairs),
        "directional_slots": 2 * len(pairs),
        "unique_directional_pairs": len(directions),
        "rows": rows,
    }


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2, ensure_ascii=False))
