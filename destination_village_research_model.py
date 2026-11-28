"""Read-only evidence for Wengen and Riquewihr; no inferred schedules or fares."""
from pathlib import Path
import json

DATA = Path(__file__).resolve().parent / "data" / "wengen_riquewihr_research_2026_11.json"
BASE_IDS = ("mulhouse", "strasbourg", "metz", "nancy", "lille")
DESTINATION_IDS = ("wengen", "riquewihr", "haut_koenigsbourg", "vianden")

def load_village_research(path=DATA):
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
        review = r.get("full_journey_review")
        if review is not None:
            if (review["source_kind"] != "secondary_route_page" or type(review["duration_min"]) is not int
                    or review["duration_min"] <= 0 or review["valid_for_2027"] is not False
                    or review["return_verified"] is not False or not review["source_url"].startswith("https://")
                    or review["accepted_for_display"] != (review["endpoint_status"] == "destination_explicit_in_option")):
                raise ValueError("Invalid secondary full journey review")
            price = review.get("estimated_price_range")
            if price and (price["bookable"] is not False or price["minimum"] < 0 or price["maximum"] < price["minimum"]):
                raise ValueError("Invalid indicative price range")
        if not all(s["source_url"].startswith("https://") for s in r["segments"]):
            raise ValueError("Missing source")
    return data


def connection_for(base_id, destination_id):
    if base_id not in BASE_IDS or destination_id not in DESTINATION_IDS:
        return None
    return next((r for r in load_village_research()["connections"] if r["base_id"] == base_id and r["destination_id"] == destination_id), None)
