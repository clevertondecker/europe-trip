"""Second-round evidence for France city research, deliberately separate from booking quotes."""
from __future__ import annotations
import json
from math import isfinite
from datetime import date
from decimal import Decimal
from urllib.parse import urlsplit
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
            if row.get("basis") == "menu_only":
                if (base in seen or base not in known or amount is not None or bounds is not None
                        or row["source_url"] is not None or row["review_status"] != "menu_only"
                        or row["verified_2027"] is not False or parse_iso_date(row["checked_at"]) > checked
                        or not row["direct_dinner_menus"]):
                    raise ValueError("Invalid menu-only city reference")
                validate_direct_dinner_menus(row["direct_dinner_menus"], checked, base)
                seen.add(base)
                continue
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
            validate_direct_dinner_menus(row.get("direct_dinner_menus", []), checked, base)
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


def validate_direct_dinner_menus(menus, checked, base):
    """Validate actual restaurant options, not municipal aggregate estimates."""
    venues, domains = set(), set()
    if not isinstance(menus, list):
        raise ValueError("Invalid restaurant menu collection")
    for menu in menus:
        price = menu["price_eur_person"]
        url = menu["source_url"]
        if (not is_https_url(url) or type(price) not in (int, float)
                or not isfinite(price) or price <= 0
                or not all(isinstance(menu[k], str) and menu[k].strip()
                           for k in ("venue_id", "name", "source_locator", "limitations"))
                or menu["currency"] != "EUR"
                or menu["meal"] != "starter_main_dessert"
                or menu["service"] != "regular_dinner"
                or menu["price_basis"] != "per_adult_food_only"
                or menu["source_type"] != "restaurant_official"
                or menu["verified_2027"] is not False
                or parse_iso_date(menu["checked_at"]) > checked):
            raise ValueError("Invalid direct restaurant menu")
        evidence = menu.get("evidence")
        if not isinstance(evidence, dict):
            raise ValueError("Missing structured menu evidence")
        def nonempty(value):
            return isinstance(value, str) and bool(value.strip())
        if (evidence.get("municipality_id") != base
                or evidence.get("dinner_confirmation") not in ("explicit", "general_menu", "inconclusive")
                or evidence.get("origin") not in ("migrated_record", "source_checked")
                or evidence.get("venue_profile") not in ("restaurant", "brasserie", "bistro",
                    "bistronomic", "gastronomic", "hotel_restaurant", "unknown")
                or not nonempty(evidence.get("meal_locator"))
                or not nonempty(evidence.get("dinner_locator"))
                or any(evidence.get(k) is not None and not nonempty(evidence[k])
                       for k in ("address", "location_locator"))):
            raise ValueError("Invalid structured menu evidence")
        if evidence["origin"] == "source_checked" and (
                not nonempty(evidence.get("address")) or not nonempty(evidence.get("location_locator"))):
            raise ValueError("New menu requires documented municipal address")
        start = parse_iso_date(evidence["valid_from"]) if evidence.get("valid_from") else None
        end = parse_iso_date(evidence["valid_to"]) if evidence.get("valid_to") else None
        observed = parse_iso_date(menu["checked_at"])
        if (start and end and start > end) or (start and observed < start) or (end and observed > end):
            raise ValueError("Menu validity does not cover observation date")
        domain = urlsplit(url).hostname.removeprefix("www.")
        if menu["venue_id"] in venues or domain in domains:
            raise ValueError("Duplicate restaurant or provider domain")
        venues.add(menu["venue_id"])
        domains.add(domain)


def dinner_menu_qualifies(menu):
    """Minimum historical context, not confirmation of availability in 2027."""
    evidence = menu.get("evidence") or {}
    return (evidence.get("dinner_confirmation") in ("explicit", "general_menu")
            and bool(evidence.get("location_locator"))
            and bool(evidence.get("meal_locator"))
            and bool(evidence.get("dinner_locator")))


def dinner_menu_evidence_label(menu):
    evidence = menu.get("evidence") or {}
    label = {"explicit": "Jantar explícito", "general_menu": "Carta geral; jantar inferido",
             "inconclusive": "Jantar não confirmado"}.get(evidence.get("dinner_confirmation"), "Sem comprovação")
    profile = {"restaurant": "restaurante", "brasserie": "brasserie", "bistro": "bistrô",
               "bistronomic": "bistronômico", "gastronomic": "gastronômico",
               "hotel_restaurant": "restaurante de hotel", "unknown": "perfil não documentado"}
    return (label + " · " + profile.get(evidence.get("venue_profile"), "perfil não documentado")
            + ("" if dinner_menu_qualifies(menu) else " · não conta na cobertura"))


def dinner_menu_sample(reference):
    """Observed range of eligible options only; preserve incomplete leads separately."""
    menus = (reference or {}).get("direct_dinner_menus", [])
    if not menus:
        return None
    eligible = [m for m in menus if dinner_menu_qualifies(m)]
    prices = [Decimal(str(x["price_eur_person"])) * 2 for x in eligible]
    return {"count": len(menus), "qualified_count": len(eligible),
            "range_eur_two": [float(min(prices)), float(max(prices))] if prices else None,
            "minimum_reference": len(eligible) >= 3}


def dining_aggregate_usable(reference):
    """Do not promote the aggregate because unrelated individual menus exist."""
    return bool(reference) and reference.get("review_status", "legacy") in ("legacy", "supported")


def dining_reference_usable(reference):
    """A qualified aggregate OR three concrete comparable dinner options.
    This is minimum planning context, not comparable municipal price or 2027 quote.
    """
    sample = dinner_menu_sample(reference)
    return dining_aggregate_usable(reference) or bool(sample and sample["minimum_reference"])


def dining_reference_label(reference):
    if not reference:
        return "Sem referência"
    label = {"legacy": "Histórica legada (não revalidada)",
            "supported": "Referência exploratória revisada",
            "limited": "Limitada — pesquisa pendente",
            "divergent": "Divergente — pesquisa pendente",
            "menu_only": "Sem estimativa municipal"}.get(
                reference.get("review_status", "legacy"), "Pesquisa pendente")
    sample = dinner_menu_sample(reference)
    if sample:
        suffix = (("triagem mínima por cardápios" if reference.get("basis") == "menu_only"
                   else "triagem mínima por cardápios; agregado não revalidado")
                  if sample["minimum_reference"] else "amostra parcial; não encerra pendência")
        return f"{label} · {sample['qualified_count']}/{sample['count']} cardápios qualificados ({suffix})"
    return label
