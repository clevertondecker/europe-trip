"""FIN18 fixed-scope documentary directional fare audit (read-only)."""
import json
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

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
    return {
        "coverage": summarize(rows),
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
