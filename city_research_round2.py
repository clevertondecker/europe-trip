"""Second-round evidence for France city research, deliberately separate from booking quotes."""
from __future__ import annotations
import json
from math import isfinite
from evidence_validation import is_https_url, parse_iso_date
from pathlib import Path

FILE = Path(__file__).resolve().parent / "data" / "city_research_round2_2026.json"

def validate_round2(data: dict) -> None:
    cities = data["cities"]
    ids = [c["id"] for c in cities]
    if len(cities) < 4 or len(ids) != len(set(ids)):
        raise ValueError("Cidades de pesquisa ausentes ou repetidas")
    required = {"mulhouse", "strasbourg", "metz", "nancy"}
    if not required.issubset(ids):
        raise ValueError("Comparação incompleta")
    sources = data["common_sources"]
    if not all(str(x["url"]).startswith("https://") for x in sources):
        raise ValueError("Fonte inválida")
    for city in cities:
        if city["residential_rent_eur_sqm_month"] <= 0:
            raise ValueError("Referência de aluguel inválida")
        if city["restaurant_two_midrange_eur"] <= 0:
            raise ValueError("Referência de restaurante inválida")
        if not city["restaurant_source_url"].startswith("https://"):
            raise ValueError("Fonte de restaurante inválida")
        place = city["coworking"]
        if not all(k in place for k in
                   ("name", "price_eur", "price_basis", "source_url", "source_type",
                    "schedule", "verified_2027", "late_work_compatible", "note")):
            raise ValueError("Coworking incompleto")
        if place["verified_2027"] is not False or place["price_eur"] <= 0:
            raise ValueError("Preço exploratório confundido com cotação de 2027")
        if not place["source_url"].startswith("https://"):
            raise ValueError("Fonte coworking inválida")
    if "dining_references" in data:
        from base_research_expanded_model import load_research
        known = {c["id"] for c in load_research(include_candidates=True)["cities"]}
        seen = set(ids)
        research = data["dining_research"]
        checked = parse_iso_date(research["checked_at"])
        def positive(value):
            return type(value) in (int, float) and isfinite(value) and value > 0
        for row in data["dining_references"]:
            base = row["base_id"]
            amount = row["amount_eur_two"]
            bounds = row["range_eur_two"]
            if (base in seen or base not in known or not positive(amount)
                    or row["unit"] != "EUR_per_two_three_course_midrange_meal"
                    or row["basis"] != "historical_indicative"
                    or row["source_type"] not in ("crowdsourced", "secondary_aggregate")
                    or row["verified_2027"] is not False
                    or not is_https_url(row["source_url"])
                    or not row["cache_age"].strip() or not row["source_locator"].strip()
                    or parse_iso_date(row["checked_at"]) > checked
                    or (bounds is not None and (not isinstance(bounds, list)
                        or len(bounds) != 2 or not all(positive(v) for v in bounds)
                        or not bounds[0] <= amount <= bounds[1]))):
                raise ValueError("Invalid city dining reference")
            seen.add(base)
        pending = [r["base_id"] for r in research["pending"]]
        if (len(pending) != len(set(pending)) or not all(r["reason"].strip() for r in research["pending"])
                or set(pending) & seen or seen | set(pending) != known):
            raise ValueError("Incomplete or overlapping DATA46D city inventory")
    if "2027" not in data["study"]:
        raise ValueError("Escopo temporal não identificado")

def load_round2(path: Path = FILE) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    validate_round2(data)
    return data


def dining_references(data: dict) -> dict:
    """Single read-only projection; preserve original complete research packets."""
    rows = {x["id"]: {"amount_eur_two": x["restaurant_two_midrange_eur"],
                      "source_url": x["restaurant_source_url"],
                      "checked_at": data.get("checked_at")}
            for x in data.get("cities", [])}
    for x in data.get("dining_references", []):
        if x["base_id"] in rows:
            raise ValueError("Duplicate city dining reference")
        rows[x["base_id"]] = {k: v for k, v in x.items() if k != "base_id"}
    return rows
