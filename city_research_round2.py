"""Second-round evidence for France city research, deliberately separate from booking quotes."""
from __future__ import annotations
import json
from math import isfinite
from datetime import date
from decimal import Decimal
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
            if row["review_status"] != review_dining_status(row, checked):
                raise ValueError("Inconsistent dining review status")
            if not isinstance(row["review_reasons"], list) or (row["review_status"] != "supported" and not row["review_reasons"]):
                raise ValueError("Missing dining review reasons")
        pending = [r["base_id"] for r in research["pending"]]
        scope = research["scope_ids"]
        if (len(pending) != len(set(pending)) or not all(r["reason"].strip() for r in research["pending"])
                or set(pending) & seen or len(scope) != len(set(scope))
                or seen | set(pending) != set(scope) or not set(scope) <= known):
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


def review_dining_status(row, checked):
    """Conservative DATA46D editorial gate, not a statistical confidence score.
    City contributor counts are not meal-specific. Older complete packets stay
    as legacy historical references; they are not revalidated by this policy.
    """
    n, period = row["city_contributors"], row["contributor_period_months"]
    warning = row["low_contribution_warning"]
    if n is not None and (type(n) is not int or n < 0):
        raise ValueError("Invalid city contributor count")
    if period not in (None, 12, 18) or (n is None) != (period is None):
        raise ValueError("Invalid contributor period")
    if warning is not None and type(warning) is not bool:
        raise ValueError("Invalid low-contribution warning")
    updated = row["source_updated_at"]
    recent = False
    if updated is not None:
        if not isinstance(updated, str) or len(updated) not in (7, 10):
            raise ValueError("Invalid source update date")
        observed = date.fromisoformat(updated + "-01" if len(updated) == 7 else updated)
        age = (checked.year - observed.year) * 12 + checked.month - observed.month
        if observed > checked:
            raise ValueError("Future source update")
        recent = age <= 6
    old = row["previous_observation"]
    old_amount = old["amount_eur_two"]
    if (type(old_amount) not in (int, float) or not isfinite(old_amount) or old_amount <= 0
            or not is_https_url(old["source_url"]) or parse_iso_date(old["checked_at"]) > checked):
        raise ValueError("Invalid previous observation")
    delta = abs(Decimal(str(row["amount_eur_two"])) - Decimal(str(old_amount))) / Decimal(str(old_amount))
    if delta > Decimal("0.2"):
        return "divergent"
    if (row["source_type"] != "crowdsourced" or n is None or n < 20
            or not recent or warning is True or row["range_eur_two"] is None):
        return "limited"
    return "supported"


def dining_reference_usable(reference):
    """Legacy references preserve their original semantics; new leads must pass review."""
    return bool(reference) and reference.get("review_status", "legacy") in ("legacy", "supported")


def dining_reference_label(reference):
    if not reference:
        return "Sem referência"
    return {"legacy": "Histórica legada (não revalidada)",
            "supported": "Referência exploratória revisada",
            "limited": "Limitada — pesquisa pendente",
            "divergent": "Divergente — pesquisa pendente"}.get(
                reference.get("review_status", "legacy"), "Pesquisa pendente")
