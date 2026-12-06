"""Read-only map categories from existing destination wishes and TripPlan.

No new persistence and no implication that a marker is a reservation.
The category is an annotation of the current map projection, not a mutation
of the travel itinerary or source catalog.
"""
from __future__ import annotations

from copy import deepcopy
from destination_identity import canonical_destination_id

# Explicitly reconciled against itinerary_options_2027.json (map geometry)
# and italy_honeymoon_research_2027.json (canonical TripPlan choice IDs).
# The two additional Italian points retain their canonical outing IDs.
ITALY_TO_MAP = {
    "italy_rome": "rome",
    "italy_naples": "naples",
    "italy_salerno": "salerno",
    "italy_maiori": "maiori",
    "italy_minori": "minori",
    "italy_amalfi": "amalfi",
    "italy_positano": "positano",
    "italy_capri": "capri",
}


def map_identity(source_id: str) -> str:
    """Only explicit catalog/Italy aliases; never infer from display names."""
    key = canonical_destination_id(source_id)
    return canonical_destination_id(ITALY_TO_MAP.get(key, key))


def unmapped_wishes(places: list[dict], interests: dict | None) -> set[str]:
    """Read-only set of wished IDs without verified points in this map catalog."""
    mapped = {map_identity(row["id"]) for row in places}
    return {row["destination_id"]
            for row in (interests or {}).get("items", [])
            if row.get("priority") != "discarded"
            and isinstance(row.get("destination_id"), str)
            and map_identity(row["destination_id"]) not in mapped}


def unmapped_planned_places(places: list[dict], plan: dict) -> set[str]:
    """Planned visits without established geometry are never silently hidden."""
    mapped = {map_identity(row["id"]) for row in places}
    selected = {row["destination_id"]
                for row in plan.get("flexible_visits", [])
                if isinstance(row.get("destination_id"), str)}
    selected.update(key for key in plan.get("packages", {}) if isinstance(key,str))
    return {key for key in selected if map_identity(key) not in mapped}


GROUPS = ("Na minha lista", "No roteiro", "Base candidata", "Outros destinos")
STAGES = {"Itália": "italy", "Temporada europeia": "france"}


def annotate_map_places(places: list[dict], interests: dict | None,
                        plan: dict, *, candidate_ids=None) -> list[dict]:
    wishes = {map_identity(row["destination_id"])
              for row in (interests or {}).get("items", [])
              if row.get("priority") != "discarded"
              and isinstance(row.get("destination_id"), str)}
    visits = {map_identity(v["destination_id"])
              for v in plan.get("flexible_visits", [])
              if isinstance(v.get("destination_id"), str)}
    visits.update(map_identity(key) for key in plan.get("packages", {}))
    candidates = (None if candidate_ids is None else
                  {map_identity(key) for key in candidate_ids})
    output = []
    for place in places:
        copy = deepcopy(place)
        destination_id = map_identity(copy["id"])
        groups = []
        if destination_id in visits:
            groups.append("No roteiro")
        if destination_id in wishes:
            groups.append("Na minha lista")
        if (copy.get("status") == "candidata" if candidates is None
                else destination_id in candidates):
            groups.append("Base candidata")
        if not groups:
            groups.append("Outros destinos")
        # Keep the primary label for existing consumers, but filters and
        # counters use independent membership, not a priority bucket.
        copy["ux93_group"] = groups[0]
        copy["ux93_groups"] = groups
        copy["role"] = " · ".join(groups) + " · " + (copy.get("role") or "Referência geográfica")
        output.append(copy)
    return output


def filter_map_places(places: list[dict], *, group: str = "Todos",
                      stage: str = "Todas") -> list[dict]:
    if group not in ("Todos", *GROUPS) or stage not in ("Todas", *STAGES):
        raise ValueError("Filtro do mapa desconhecido")
    phase = STAGES.get(stage)
    return [p for p in places
            if (group == "Todos" or group in p.get("ux93_groups", [p["ux93_group"]]))
            and (phase is None or p.get("phase") == phase)]

def load_map_geometry(exploration=None):
    """Reuse existing geographic research before the small MAP01 gap register.

    File-backed only; no geocoding, railway requests or edits on app reruns.
    """
    import json
    from pathlib import Path
    from base_explorer_model import load_exploration
    from data23_france_candidates_model import load_data23
    from trip01_supplemental_discovery import DATA, append_trip01_candidates

    root = Path(__file__).resolve().parent / "data"
    exploration = load_exploration() if exploration is None else exploration
    append_trip01_candidates({"destinations": []})
    supplemental = json.loads(DATA.read_text(encoding="utf-8"))
    sources = [
        ("exploration_bases_2027.json", exploration["destinations"] + exploration["bases"]),
        (DATA.name, supplemental["destinations"]),
        ("data23_france_base_candidates_2026_11.json", load_data23()["cities"]),
    ]
    for filename in ("base03a_city_centers_2026_12.json",
                     "base03b_city_centers_2026_12.json",
                     "map01_geographic_gaps_2026_12.json"):
        payload = json.loads((root / filename).read_text(encoding="utf-8"))
        if payload.get("schema_version") != 1:
            raise ValueError("Versão de geometria incompatível: " + filename)
        sources.append((filename, payload["cities"]))
    return sources


def extend_map_catalog(places, discovery, sources, *, candidate_ids=()):
    """Extend the historical map with explicit IDs and known geometry only.

    Preserve existing markers, status and coordinates. Discovery determines
    membership and stage; a geometry file alone cannot create a destination.
    """
    from math import isfinite
    from urllib.parse import urlsplit

    output = deepcopy(places)
    mapped = {map_identity(p["id"]) for p in output}
    if len(mapped) != len(output):
        raise ValueError("Identidade geográfica duplicada no mapa histórico")
    candidates = {map_identity(key) for key in candidate_ids}
    geometry = {}
    for filename, rows in sources:
        for row in rows:
            identity = map_identity(row["id"])
            lat, lon = row.get("lat"), row.get("lon")
            if (type(lat) not in (int, float) or type(lon) not in (int, float)
                    or not isfinite(lat) or not isfinite(lon)
                    or not -90 <= lat <= 90 or not -180 <= lon <= 180
                    or (lat, lon) == (0, 0)):
                raise ValueError("Coordenadas inválidas: " + identity)
            # Ordered source precedence; do not replace higher-priority geometry.
            geometry.setdefault((identity, row["country"]), (filename, row))
    for destination in discovery["destinations"]:
        identity = map_identity(destination["id"])
        if identity in mapped:
            continue
        match = geometry.get((identity, destination["country"]))
        if match is None:
            continue
        filename, point = match
        source = point.get("source_url")
        if not isinstance(source, str) or urlsplit(source).scheme != "https":
            source = ("https://github.com/clevertondecker/europe-trip/blob/main/data/"
                      + filename)
        candidate = identity in candidates
        scope = point.get("scope", "approximate_destination_point")
        output.append({
            "id": identity, "name": destination["name"], "country": destination["country"],
            "lat": point["lat"], "lon": point["lon"],
            "phase": "italy" if destination.get("stage") == "Itália" else "france",
            "status": "candidata" if candidate else "opcional",
            "role": "Cidade-base em pesquisa" if candidate else "Destino do catálogo de descoberta",
            "description": "Referência geográfica; transporte, hospedagem e visitas não confirmados.",
            "duration": "A verificar", "source": "map01:" + filename,
            "coordinate_source_url": source, "coordinate_scope": scope,
        })
        mapped.add(identity)
    return output


def planning_base_ids(research=None):
    """The official research roster, independent of historical marker colors."""
    from base_research_expanded_model import load_research
    research = load_research(include_candidates=True) if research is None else research
    return {map_identity(row["id"]) for row in research["cities"]}


def build_planning_map_catalog(places, discovery=None, *, exploration=None, research=None):
    """Map-only composition; never change canonical planning or rail catalogs."""
    from trip01_supplemental_discovery import build_trip_discovery

    discovery = build_trip_discovery() if discovery is None else discovery
    return extend_map_catalog(places, discovery, load_map_geometry(exploration),
                              candidate_ids=planning_base_ids(research))


def map_group_counts(places):
    return {group: len(filter_map_places(places, group=group)) for group in GROUPS}


def missing_destination_names(ids, discovery):
    names = {map_identity(row["id"]): row["name"] for row in discovery["destinations"]}
    return ", ".join(sorted({names.get(map_identity(key), key) for key in ids}, key=str.casefold))
