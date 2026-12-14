"""Read-only supplemental trip candidates, isolated from frozen 30x46 rail research."""
from __future__ import annotations
from commons_client import is_image_url

from copy import deepcopy
import json
from math import isfinite
from datetime import date, datetime, timezone
from urllib.parse import urlsplit, parse_qs
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data" / "trip01_supplemental_destinations_2027.json"
# Approximate research points used in the recorded queries, not station coordinates.
JOURNEY_BASE_POINTS = {"colmar": (48.077, 7.358), "selestat": (48.259, 7.454),
                       "strasbourg": (48.583, 7.745), "mulhouse": (47.750, 7.335)}


def validate_supplemental_ticket(attraction: dict) -> None:
    """Optional fixed, scoped adult admission observation; not a booking."""
    if "ticket" not in attraction:
        return
    ticket = attraction["ticket"]
    if (not isinstance(ticket, dict) or set(ticket) !=
            {"status", "amount", "currency", "per", "validity", "notes"}
            or ticket["status"] != "operator_published"
            or type(ticket["amount"]) not in (int, float)
            or not isfinite(ticket["amount"]) or ticket["amount"] < 0
            or ticket["currency"] not in ("EUR", "CHF")
            or ticket["per"] != "adult"
            or any(not isinstance(ticket[k], str) or not ticket[k].strip()
                   for k in ("validity", "notes"))):
        raise ValueError("Invalid supplemental admission observation")
    checked = attraction.get("checked_at")
    if not isinstance(checked, str) or date.fromisoformat(checked).isoformat() != checked:
        raise ValueError("Supplemental admission requires observation date")


def validate_seasonal_tickets(attraction: dict) -> None:
    """Validate scoped published fares separately from announced operation."""
    rows = attraction.get("seasonal_tickets", [])
    if not isinstance(rows, list):
        raise ValueError("Invalid seasonal tickets")
    seen = set()
    for row in rows:
        if (set(row) != {"id", "amount", "currency", "unit", "valid_from", "valid_until",
                         "operation_from", "operation_until", "source_url",
                         "operation_source_url", "notes"}
                or not row["id"] or row["id"] in seen
                or type(row["amount"]) not in (int, float) or not isfinite(row["amount"])
                or row["amount"] <= 0 or row["currency"] not in ("EUR", "CHF")
                or row["unit"] != "person" or not row["notes"]
                or not all(row[k] in attraction.get("source_urls", [])
                           and row[k].startswith("https://")
                           for k in ("source_url", "operation_source_url"))):
            raise ValueError("Invalid seasonal admission evidence")
        seen.add(row["id"])
        start, end, opening, closing = (date.fromisoformat(row[key]) for key in
            ("valid_from", "valid_until", "operation_from", "operation_until"))
        if start > end or opening > closing or max(start, opening) > min(end, closing):
            raise ValueError("Invalid seasonal admission window")
        date.fromisoformat(attraction["checked_at"])


def journey_observation_metrics(row: dict) -> dict:
    """Arithmetic on a paired sample; the gap is not attraction opening time."""
    outbound, inbound = row["outbound"], row["inbound"]
    arrival = datetime.strptime(outbound["end_utc"], "%H:%M")
    departure = datetime.strptime(inbound["start_utc"], "%H:%M")
    return {
        "travel_minutes": outbound["duration_min"] + inbound["duration_min"],
        "visit_window_minutes": int((departure - arrival).total_seconds() / 60),
        "transfers": outbound["transfers"] + inbound["transfers"],
    }


def validate_journey_observations(entry: dict) -> None:
    """Dated point-to-point samples, never eligible timetable or fare claims.

    valid_for_2027 denotes the planned autumn season, not the sample's year.
    Pre-season 2027 observations remain documentary, just like 2026 samples.
    """
    seen = set()
    for row in entry.get("journey_observations", []):
        day = date.fromisoformat(row["service_date"])
        checked = date.fromisoformat(row["checked_at"])
        key = row["base_id"], day, row["selection"]
        if (key in seen or row["base_id"] not in {"colmar", "selestat", "strasbourg", "mulhouse"}
                or day.weekday() not in (5, 6) or checked > day
                or not date(2026, 1, 1) <= day < date(2027, 9, 23)
                or row["selection"] not in {"first_same_day", "shortest_returned_same_day"}
                or row["qualified"] is not False or row["valid_for_2027"] is not False
                or not row["corridor"].strip() or not row["notes"].strip()):
            raise ValueError("Invalid supplemental journey observation")
        seen.add(key)
        endpoints = []
        for direction in ("outbound", "inbound"):
            leg = row[direction]
            start = datetime.strptime(leg["start_utc"], "%H:%M")
            end = datetime.strptime(leg["end_utc"], "%H:%M")
            url = urlsplit(leg["source_url"])
            query = parse_qs(url.query)
            if (type(leg["duration_min"]) is not int or leg["duration_min"] <= 0
                    or (end - start).total_seconds() != 60 * leg["duration_min"]
                    or type(leg["transfers"]) is not int or leg["transfers"] < 0
                    or url.scheme != "https" or url.netloc != "api.transitous.org"
                    or url.path != "/api/v6/plan" or url.fragment
                    or query.get("realtimeMode") != ["OFF"]
                    or len(query.get("time", [])) != 1
                    or not query["time"][0].startswith(day.isoformat() + "T")
                    or any(len(query.get(k, [])) != 1 for k in ("fromPlace", "toPlace"))):
                raise ValueError("Invalid directional itinerary evidence")
            request_time = datetime.fromisoformat(query["time"][0].replace("Z", "+00:00"))
            departure = datetime.combine(day, start.time(), tzinfo=timezone.utc)
            if request_time.utcoffset() != timezone.utc.utcoffset(None) or departure < request_time:
                raise ValueError("Departure predates directional query")
            origin, target = (tuple(map(float, query[k][0].split(",")))
                              for k in ("fromPlace", "toPlace"))
            endpoints.append((origin, target))
        expected = (JOURNEY_BASE_POINTS[row["base_id"]], (entry["lat"], entry["lon"]))
        if endpoints[0] != expected or endpoints[1] != expected[::-1]:
            raise ValueError("Supplemental journey endpoints differ by direction")
        if journey_observation_metrics(row)["visit_window_minutes"] <= 0:
            raise ValueError("Supplemental return must follow arrival")


def append_trip01_candidates(discovery: dict, path: Path = DATA, *, include_regional=True) -> dict:
    """Add sourced trip candidates to browse/wishlist, without editing TripPlan.

    Deliberately NOT added to canonical attractions, historical rail projection
    or the four-base outing matrix: there is no validated 2027 return/cost.
    """
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if payload.get("schema_version") != 1:
        raise ValueError("Supplemental trip candidate schema not supported")
    output = deepcopy(discovery)
    by_id = {item["id"]: item for item in output["destinations"]}
    existing_attractions = {a["id"] for item in by_id.values() for a in item["attractions"]}
    for entry in payload["destinations"]:
        if not include_regional and entry["id"] not in ("obernai", "lucerne"):
            continue
        if entry["id"] in by_id or not entry["source_url"].startswith("https://"):
            raise ValueError("Supplemental destination duplicated or missing source")
        if not (-90 <= entry["lat"] <= 90 and -180 <= entry["lon"] <= 180):
            raise ValueError("Supplemental destination has invalid coordinates")
        photo = entry.get("photo")
        if photo and (not is_image_url(photo.get("url"))
                      or not photo.get("source_page", "").startswith("https://commons.wikimedia.org/")
                      or not photo.get("author") or not photo.get("license")
                      or not photo.get("license_url", "").startswith("https://")):
            raise ValueError("Supplemental destination photo lacks Commons source or license")
        validate_journey_observations(entry)
        attrs = entry.get("attractions", [])
        if not attrs or any(not a["source_url"].startswith("https://") for a in attrs):
            raise ValueError("Supplemental attraction missing source")
        if (len({a["id"] for a in attrs}) != len(attrs)
                or any(a["id"] in existing_attractions for a in attrs)):
            raise ValueError("Supplemental attraction IDs duplicated")
        existing_attractions.update(a["id"] for a in attrs)
        for attr in attrs:
            validate_supplemental_ticket(attr)
            validate_seasonal_tickets(attr)
        selected = [
            {"id": a["id"], "name": a["name"], "category": a["category"],
             "source_url": a["source_url"], "kind": "supplemental_exploratory",
             "reconciled_source_ids": [], "additional_sources": [],
             "alias_names": [],
             # Preserve the exact supplementary record for DATA24. A catalog
             # snapshot date is general provenance, not a field-specific date.
             "documentary_record": {**deepcopy(a), "checked_at": a.get("checked_at", payload.get("checked_at"))}}
            for a in attrs
        ]
        by_id[entry["id"]] = {
            "id": entry["id"], "name": entry["name"], "country": entry["country"],
            "sources": ["trip01_supplemental_2027"], "attractions": selected,
            "attraction_count": len(selected),
            "categories": sorted({a["category"] for a in attrs}),
            "photo": entry.get("photo"), "source_url": entry["source_url"],
            "research_status": "supplemental_attractions_documented",
            "feasible_from_base": None, "verified_weekend_return": False,
            "officially_selected": False,
            **({"journey_observations": deepcopy(entry["journey_observations"])}
               if entry.get("journey_observations") else {}),
        }
    output["destinations"] = sorted(
        by_id.values(), key=lambda item: (item["country"], item["name"], item["id"])
    )
    output["destination_count"] = len(output["destinations"])
    output["unique_attractions_count"] = sum(
        d["attraction_count"] for d in output["destinations"]
    )
    output["countries"] = sorted({d["country"] for d in output["destinations"]})
    output["categories"] = sorted({
        category for d in output["destinations"] for category in d["categories"]
    })
    return output


def build_exploration_discovery(*, catalog=None, include_regional=True) -> dict:
    """European-season discovery and research inventory; excludes honeymoon.

    The historical core inventory remains unchanged; supplemental entries
    belong only to this user-facing exploratory projection.
    """
    from ux501_destination_discovery_model import build_destination_discovery
    from data23_discovery_overlay_model import append_data23_destinations
    from destination_identity import canonical_destination_id
    output = append_data23_destinations(append_trip01_candidates(build_destination_discovery(catalog=catalog), include_regional=include_regional))
    for row in output["destinations"]:
        row["id"] = canonical_destination_id(row["id"])
    return output

def build_trip_discovery(*, european=None) -> dict:
    """Global discovery projection; never use it as a rail research universe."""
    from itinerary_flow_model import FRANCE_STAGE, ITALY_STAGE
    from ux501_destination_discovery_model import build_italy_discovery
    from destination_identity import outing_destination_id

    output = deepcopy(european if european is not None else build_exploration_discovery())
    rows = output["destinations"]
    identities = {outing_destination_id(row["id"]) for row in rows}
    for row in rows:
        row.setdefault("stage", FRANCE_STAGE)
    for row in build_italy_discovery()["destinations"]:
        identity = outing_destination_id(row["id"])
        if identity in identities:
            existing = next(r for r in rows if outing_destination_id(r["id"]) == identity)
            if existing.get("stage") != ITALY_STAGE:
                raise ValueError("Identidade de destino conflitante entre etapas")
            continue
        rows.append(row)
        identities.add(identity)
    output["destinations"] = sorted(rows, key=lambda r: (r["country"], r["name"], r["id"]))
    output["destination_count"] = len(rows)
    output["unique_attractions_count"] = len({a["id"] for r in rows for a in r["attractions"]})
    output["countries"] = sorted({r["country"] for r in rows})
    output["categories"] = sorted({c for r in rows for c in r["categories"]})
    return output
