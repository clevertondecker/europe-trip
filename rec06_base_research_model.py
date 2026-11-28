"""Additive 2026 research for the live REC comparison, not historical audits or budget."""
from copy import deepcopy
from functools import lru_cache
from pathlib import Path
import json
from evidence_validation import is_https_url, parse_iso_date

DATA = Path(__file__).resolve().parent / "data" / "rec06_base_research_2026_11.json"
KINDS = {
    "rail": {"official_dated_rail", "secondary_rail_summary"},
    "multimodal": {"official_bus_timetable", "secondary_complete_option"},
    "noncomparable": {"secondary_route_summary"},
}

def validate_research(data):
    if data.get("schema_version") != 1 or data.get("scope") != "rec06_directional_base_research":
        raise ValueError("Invalid REC06 research schema")
    parse_iso_date(data["checked_at"])
    from base_research_expanded_model import load_research
    from trip01_supplemental_discovery import build_exploration_discovery
    bases = {r["id"] for r in load_research(include_candidates=True)["cities"]}
    destinations = {r["id"] for r in build_exploration_discovery()["destinations"]}
    def source(row):
        if not is_https_url(row.get("source_url")) or row["base_id"] not in bases:
            raise ValueError("Invalid REC06 evidence source/base")
        parse_iso_date(row["checked_at"])
    pairs = {}
    for row in data["routes"]:
        source(row)
        key = row["base_id"], row["destination_id"]
        if (key in pairs or key[0] == key[1] or key[1] not in destinations
                or row["kind"] not in KINDS.get(row["mode"], set())
                or type(row["duration_min"]) is not int or not 1 <= row["duration_min"] <= 1440
                or row["valid_for_2027"] is not False or row["return_verified"] is not False
                or not all(isinstance(row.get(k), str) and row[k].strip()
                           for k in ("origin_station", "destination_station", "notes"))):
            raise ValueError("Invalid REC06 route")
        avg = row["average_min"]
        if avg is not None and (type(avg) is not int or avg < row["duration_min"]):
            raise ValueError("Invalid average")
        if row["service_date"] is not None:
            parse_iso_date(row["service_date"])
        if row["kind"] == "official_dated_rail" and not row["service_date"]:
            raise ValueError("Dated sample requires date")
        price = row["price_range_eur"]
        if price is not None and (len(price) != 2 or not all(type(x) in (int,float) for x in price)
                                  or not 0 <= price[0] <= price[1]
                                  or row["price_scope"] != "outbound_estimate_unit_unverified"):
            raise ValueError("Invalid indicative price")
        pairs[key] = deepcopy(row)
    seen = set()
    for row in data["housing"]:
        source(row)
        key = row["base_id"], row["source_url"]
        if (key in seen or not 0 < row["monthly_eur_incl_charges"] < 15000
                or not 0 < row["size_m2"] < 1000 or row["advertised_capacity"] < 2
                or row["availability_2027_confirmed"] is not False
                or row["internet_verified"] is not False or row["all_fees_verified"] is not False
                or row["quote_total_eur"] is not None):
            raise ValueError("Invalid REC06 housing observation")
        seen.add(key)
    for row in data["urban"]:
        source(row)
        if (row["kind"] not in ("monthly_pass", "monthly_bus_cap") or not 0 < row["amount_eur"] < 1000
                or row["valid_for_2027"] is not False or row["eligibility_confirmed"] is not False):
            raise ValueError("Invalid REC06 urban reference")
    return {"by_pair": pairs, "housing": deepcopy(data["housing"]), "urban": deepcopy(data["urban"])}

@lru_cache(maxsize=1)
def _cached():
    return validate_research(json.loads(DATA.read_text(encoding="utf-8")))

def load_rec06():
    return deepcopy(_cached())

def living_for_base(base_id):
    data = _cached()
    return {k: [deepcopy(r) for r in data[k] if r["base_id"] == base_id]
            for k in ("housing", "urban")}
