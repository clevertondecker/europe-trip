"""Read-only evidence for the four researched destinations; no inferred schedules or fares."""
from copy import deepcopy
from functools import lru_cache
from pathlib import Path
import json

from evidence_validation import is_https_url

DATA = Path(__file__).resolve().parent / "data" / "wengen_riquewihr_research_2026_11.json"
BASE_IDS = ("mulhouse", "strasbourg", "metz", "nancy", "lille")
DESTINATION_IDS = ("wengen", "riquewihr", "haut_koenigsbourg", "vianden")

def _read_village_research(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    rows = data["connections"]
    pairs = {(r["base_id"], r["destination_id"]) for r in rows}
    if len(rows) != len(pairs) or pairs != {(b, d) for b in BASE_IDS for d in DESTINATION_IDS}:
        raise ValueError("Incomplete village research matrix")
    for r in rows:
        if r["valid_for_2027"] is not False or r["weekend_return_verified"] is not False or r["full_route_fare_couple"] is not None:
            raise ValueError("Unverified future journey or fare")
        if r["kind"] == "separate_segments_not_timetable":
            if r["minimum_oneway_min"] is not None or r["typical_oneway_min"] is not None or r["segment_sum_min"] != sum(s["minimum_min"] for s in r["segments"]):
                raise ValueError("Segment sum is not an end-to-end timetable")
        elif r["kind"] != "published_full_route" or r["mode"] != "rail" or r["segment_sum_min"] is not None or not r["minimum_oneway_min"]:
            raise ValueError("Invalid full journey reference")
        elif (not isinstance(r.get("destination_station"), str)
              or not r["destination_station"].strip()
              or (r.get("origin_station") is not None
                  and (not isinstance(r["origin_station"], str) or not r["origin_station"].strip()))):
            raise ValueError("Full rail journey lacks valid station evidence")
        review = r.get("full_journey_review")
        if review is not None:
            if (review["source_kind"] != "secondary_route_page" or type(review["duration_min"]) is not int
                    or review["duration_min"] <= 0 or review["valid_for_2027"] is not False
                    or review["return_verified"] is not False or not is_https_url(review.get("source_url"))
                    or review["accepted_for_display"] != (review["endpoint_status"] == "destination_explicit_in_option")):
                raise ValueError("Invalid secondary full journey review")
            price = review.get("estimated_price_range")
            if price and (price["bookable"] is not False or price["minimum"] < 0 or price["maximum"] < price["minimum"]):
                raise ValueError("Invalid indicative price range")
        if not r["segments"] or not all(is_https_url(s.get("source_url")) for s in r["segments"]):
            raise ValueError("Missing source")
    for entries in data.get("local_costs", {}).values():
        if not all(is_https_url(entry.get("source_url")) for entry in entries):
            raise ValueError("Invalid local cost source")
    for entry in data.get("seasonal_evidence", {}).values():
        if not is_https_url(entry.get("source_url")) or (
                "visit_duration_source_url" in entry
                and not is_https_url(entry["visit_duration_source_url"])):
            raise ValueError("Invalid seasonal source")
    return data


@lru_cache(maxsize=1)
def _cached_village_research():
    data = _read_village_research(DATA)
    return data, {(r["base_id"], r["destination_id"]): r for r in data["connections"]}


def load_village_research(path=None):
    """Cache the immutable versioned input; explicit fixture paths are read fresh."""
    if path is not None:
        return _read_village_research(path)
    return deepcopy(_cached_village_research()[0])


def connection_for(base_id, destination_id):
    if base_id not in BASE_IDS or destination_id not in DESTINATION_IDS:
        return None
    return deepcopy(_cached_village_research()[1].get((base_id, destination_id)))
