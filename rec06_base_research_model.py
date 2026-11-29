"""Additive 2026 research for the live REC comparison, not historical audits or budget."""
from copy import deepcopy
from functools import lru_cache
from pathlib import Path
from datetime import date, time
import json
from evidence_validation import is_https_url, parse_iso_date

DATA = Path(__file__).resolve().parent / "data" / "rec06_base_research_2026_11.json"
KINDS = {
    "rail": {"official_dated_rail", "secondary_rail_summary"},
    "multimodal": {"official_bus_timetable", "secondary_complete_option"},
    "noncomparable": {"secondary_route_summary"},
}

def _validate_quality_review(row):
    """Optional audit of an updated reference; keep provenance and fail closed."""
    review = row.get("quality_review")
    if review is None:
        return
    if not isinstance(review, dict) or review.get("status") not in ("revised", "inconclusive"):
        raise ValueError("Invalid REC06 quality review")
    parse_iso_date(review["checked_at"])
    if review["source_url"] != row["source_url"] or not review.get("notes"):
        raise ValueError("Invalid REC06 quality review source")
    original, rechecked = review["original"], review["rechecked"]
    if (type(original["duration_min"]) is not int or original["duration_min"] <= 0
            or original["kind"] not in KINDS.get(original["mode"], set())
            or not original.get("notes")):
        raise ValueError("Invalid REC06 original observation")
    parse_iso_date(original["checked_at"])
    if review["status"] == "revised":
        if (row["mode"] not in ("rail", "multimodal")
                or any(row[k] != rechecked[k] for k in ("duration_min", "average_min", "mode"))):
            raise ValueError("REC06 revised observation must match recheck")
    elif (row["mode"] != "noncomparable" or row["duration_min"] != original["duration_min"]
          or rechecked["duration_min"] is not None or rechecked["average_min"] is not None):
        raise ValueError("REC06 inconclusive review cannot be used as journey duration")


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
        expected_kind = {"official_dated_rail":"published_day_minimum",
                         "secondary_rail_summary":"published_route_minimum",
                         "official_bus_timetable":"service_duration",
                         "secondary_complete_option":"published_option_duration",
                         "secondary_route_summary":"inconclusive_summary"}[row["kind"]]
        if row["duration_kind"] != expected_kind:
            raise ValueError("Invalid REC06 duration provenance")
        sample = row.get("service_sample")
        if sample is not None:
            if sample["date"] is not None:
                parse_iso_date(sample["date"])
            start, end = (time.fromisoformat(sample[k]) for k in ("departure_local","arrival_local"))
            elapsed = (end.hour*60+end.minute-start.hour*60-start.minute)%1440
            if (type(sample["duration_min"]) is not int or sample["duration_min"] != elapsed
                    or type(sample["transfers"]) is not int or sample["transfers"] < 0
                    or (row["service_date"] is not None and sample["date"] != row["service_date"])
                    or (row["mode"] == "rail" and sample["duration_min"] < row["duration_min"])):
                raise ValueError("Invalid REC06 service sample")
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
        if "capture_origin" in row or "weekday_sample" in row:
            service = row.get("service_date")
            capture = row.get("capture_origin")
            review = row.get("capture_review")
            if (row["kind"] != "official_dated_rail" or not service
                    or capture not in ("live", "cache")
                    or row.get("weekday_sample") != ("monday", "tuesday", "wednesday", "thursday",
                                                     "friday", "saturday", "sunday")[date.fromisoformat(service).weekday()]
                    or review not in (("not_reproduced", "cache_reread") if capture == "cache"
                                      else ("current_table",))):
                raise ValueError("Invalid REC06 dated capture provenance")
        _validate_quality_review(row)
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
        if (row["advertised_internet"] not in ("included","excluded","unknown")
                or row["internet_speed_mbps"] is not None
                or row["remote_work_suitability"] != "unverified"
                or set(row["utilities_included"]) & set(row["utilities_excluded"])
                or not row["remote_work_note"] or type(row["minimum_months"]) is not int
                or row["minimum_months"] < 1
                or (row["short_stay_surcharge_eur_month"] is not None
                    and (row["short_stay_surcharge_eur_month"] <= 0
                         or row["short_stay_threshold_months"] <= row["minimum_months"]))):
            raise ValueError("Invalid REC06 housing conditions")
        seen.add(key)
    for row in data["urban"]:
        source(row)
        if (row["kind"] not in ("monthly_pass", "monthly_bus_cap") or not 0 < row["amount_eur"] < 1000
                or row["valid_for_2027"] is not False or row["eligibility_confirmed"] is not False
                or not all(is_https_url(url) for url in row.get("additional_source_urls", []))):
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


def current_projection_options():
    """Explicit live-only overlay: historical audit callers retain their frozen inputs."""
    return {"rec06_overlay": load_rec06()}


def complete_nonrail_reference(cell):
    """Only a complete published nonrail option, never a sum or ambiguous mode."""
    if cell.get("category") != "no_time":
        return False
    extra = cell.get("rec06_reference") or {}
    village = (cell.get("village_connection") or {}).get("full_journey_review") or {}
    return extra.get("mode") == "multimodal" or village.get("accepted_for_display") is True


def rec06_duration_label(row):
    weekday = row.get("weekday_sample") in ("monday","tuesday","wednesday","thursday","friday")
    if row.get("capture_origin") == "cache":
        return ("captura histórica em cache · sem reprodução ao vivo"
                + (" · dia útil, fim de semana não confirmado" if weekday else ""))
    if weekday:
        return "mínimo publicado · dia útil, fim de semana não confirmado"
    return {"published_day_minimum":"mínimo publicado no dia da amostra",
            "published_route_minimum":"mínimo publicado na página",
            "service_duration":"duração de um serviço",
            "published_option_duration":"duração de uma opção integral",
            "inconclusive_summary":"resumo não comparável"}[row["duration_kind"]]
