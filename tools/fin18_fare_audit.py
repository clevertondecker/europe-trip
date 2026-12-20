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
    return {
        "nonlocal_relationships": len(pairs),
        "directional_slots": 2 * len(pairs),
        "unique_directional_pairs": len(directions),
        "rows": [{"base": b, "destination": d,
                  "outbound": refs.get((b, d)),
                  "inbound": refs.get((d, b))} for b, d in pairs],
    }


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2, ensure_ascii=False))
