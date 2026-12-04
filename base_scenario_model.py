"""Shared, read-only selection of exploratory home bases.

The hypothetical base is intentionally independent of TripPlan.base_city.
Never treat missing quotations as zero or market rent as a furnished short stay.
"""
from __future__ import annotations

from base_explorer_model import load_exploration
from base_research_expanded_model import load_research,load_rail
from trip_plan_model import BASES
from destination_identity import canonical_destination_id
from pathlib import Path
import json


def _data23_ids():
    from data23_france_candidates_model import REQUIRED_IDS
    return REQUIRED_IDS


def _base_coordinate_rows():
    """Additive city-center references; frozen research snapshots are unchanged."""
    path = Path(__file__).resolve().parent / "data" / "base03a_city_centers_2026_12.json"
    international = path.with_name("base03b_city_centers_2026_12.json")
    return (json.loads(path.read_text(encoding="utf-8"))["cities"] +
            json.loads(international.read_text(encoding="utf-8"))["cities"])


def base_country(base_id: str, *, research=None) -> str:
    """Resolve country from the canonical research catalogue."""
    research = load_research(include_candidates=True) if research is None else research
    row = next((x for x in research["cities"] if x["id"] == base_id), None)
    if row is None:
        raise ValueError("Cidade-base desconhecida")
    return row["country"]


def base_place(base_id: str, *, catalog=None, exploration=None, research=None) -> dict:
    """Official base identity, independent of whether it is a visit destination.

    Coordinates come only from catalogued records or sourced city-center
    references, never from nearby destinations or guessed points.
    """
    if base_id not in BASES:
        raise ValueError("Cidade-base inválida")
    research = research if research is not None else load_research(include_candidates=True)
    city = next((x for x in research["cities"] if x["id"] == base_id), None)
    if city is None:
        raise ValueError("Identidade da cidade-base ausente")
    exploration = exploration if exploration is not None else load_exploration()
    candidates = [*(catalog or {}).get("destinations", []), *exploration["bases"],
                  *exploration["destinations"], city, *_base_coordinate_rows()]
    point = next((x for x in candidates if canonical_destination_id(x["id"]) == canonical_destination_id(base_id)
                  and x.get("country") == city["country"]
                  and type(x.get("lat")) in (int,float) and -90 <= x["lat"] <= 90
                  and type(x.get("lon")) in (int,float) and -180 <= x["lon"] <= 180), None)
    return {"id": base_id, "name": city["name"], "country": city["country"],
            "lat": point["lat"] if point else None, "lon": point["lon"] if point else None,
            "coordinate_source_url": point.get("source_url") if point else None}


def base_options(data: dict | None = None, *, include_candidates:bool=False) -> list[dict]:
    """One source for researched bases; labels reflect evidence coverage."""
    source = data if data is not None else load_exploration()
    routes = source["routes"]
    output = []
    for item in source["bases"]:
        rows = [r for r in routes if r["base_id"] == item["id"]]
        with_time = sum(r["train_minutes_oneway_min"] is not None for r in rows)
        with_fare = sum(r["fare_from_eur_person_oneway"] is not None for r in rows)
        output.append({
            "id": item["id"], "name": item["name"], "country": item["country"],
            "official_supported": item["id"] in BASES,
            "routes": len(rows), "time_coverage": with_time,
            "fare_coverage": with_fare,
            # These are research coverage labels, never booking readiness.
            "research_status": ("Rotas pesquisadas" if rows and
                                with_time == len(rows) and with_fare == len(rows)
                                else "Pesquisa parcial" if rows else "Sem rotas pesquisadas"),
        })
    seen={row["id"] for row in output}
    rail=load_rail()
    # DATA23 French candidates are now officially supported even on the
    # default planning surface. Preserve the historical research loader's scope.
    for item in load_research(include_candidates=True)["cities"]:
        if not include_candidates and item["id"] not in BASES and item["id"] in _data23_ids():
            continue
        if item["id"] in seen:
            continue
        segments=[line for line in rail["segments"] if line["from"]==item["id"]]
        from data23_france_candidates_model import base_routes as candidate_base_routes
        historical_destinations={line["to"] for line in segments}
        additional=[r for r in candidate_base_routes(item["id"])
                    if r["destination_id"] not in historical_destinations]
        output.append({
            "id":item["id"],"name":item["name"],"country":item["country"],
            "official_supported":item["id"] in BASES,
            "routes":len(segments)+len(additional),
            "time_coverage":sum(x.get("fastest_minutes") is not None for x in segments)+len(additional),
            "fare_coverage":sum(x.get("advertised_fare_from_eur_person_oneway") is not None for x in segments),
            "research_status":("Amostra ferroviária parcial" if segments
                               else "Referências indicativas de ida" if additional
                               else "Pesquisa ampliada · rotas não catalogadas"),
        })
    return output


def choose_exploratory_base(candidate: str, options: list[dict]) -> str:
    """Validate selection without touching an official plan."""
    if candidate not in {item["id"] for item in options}:
        raise ValueError("Cidade-base exploratória inválida")
    return candidate


def hypothetical_city_name(base_id: str, options: list[dict]) -> str:
    return next(item["name"] for item in options if item["id"] == choose_exploratory_base(base_id, options))

def expanded_rail_routes(city_id:str)->list[dict]:
    """Verified source excerpts only; never infer a connection or a return fare."""
    choose_exploratory_base(city_id,base_options(include_candidates=True))
    from data23_france_candidates_model import base_routes as candidate_base_routes
    candidate_rows=candidate_base_routes(city_id)
    if candidate_rows:
        return [{
            "destination_id":r["destination_id"],
            "destination_name":r["destination_id"].replace("_"," ").title(),
            "oneway_minutes":r["minimum_oneway_min"],
            "fare_eur_person_oneway":None,
            "source_url":r["source_url"],
            "fare_source_url":None,
            "basis_date":r["checked_at"],
            "return_verified_2027":False,
            "notes":r["notes"],
        } for r in candidate_rows]
    return [
        {
            "destination_id":x["to"],
            "destination_name":x["destination"],
            "oneway_minutes":x["fastest_minutes"],
            "fare_eur_person_oneway":x["advertised_fare_from_eur_person_oneway"],
            "source_url":x["source_url"],
            "fare_source_url":x.get("fare_source_url"),
            "basis_date":load_rail()["basis_date"],
            "return_verified_2027":False,
            "notes":x["notes"],
        }
        for x in load_rail()["segments"] if x["from"]==city_id
    ]
