"""Second-round evidence for France city research, deliberately separate from booking quotes."""
from __future__ import annotations
import json
from math import isfinite
from datetime import date
from decimal import Decimal
from urllib.parse import urlsplit
import re
from evidence_validation import is_https_url, parse_iso_date
from pathlib import Path

FILE = Path(__file__).resolve().parent / "data" / "city_research_round2_2026.json"

# One-time DATA46D migration baseline; never append new research here.
# Lock city, venue, source URL, observed price and date, not the rolling catalog.
_MIGRATED_MENU_IDENTITIES = frozenset({
    ("angers", "milord", "https://www.brasserie-milord.fr/menu-du-marche-angers/", 25, "2026-12-02"),
    ("angers", "triporteur", "https://www.letriporteurangers.fr/", 33, "2026-12-02"),
    ("angers", "lastuce", "https://restaurant-lastuce-angers.fr/", 32, "2026-12-02"),
    ("annecy", "le_ramoneur", "https://ramoneur-savoyard-annecy.fr/menus", 25, "2026-12-02"),
    ("annecy", "letage", "https://letageannecy.com/menus/", 38, "2026-12-02"),
    ("annecy", "alegria", "https://alegria-annecy.fr/", 40, "2026-12-02"),
    ("belfort", "taj_mahal", "https://www.tajmahal90.fr/", 25, "2026-12-02"),
    ("belfort", "brasserie_expo", "https://brasserielexpo.fr/menu/", 34, "2026-12-02"),
    ("besancon", "annexe", "https://restaurantannexe.fr/", 46, "2026-12-02"),
    ("besancon", "chinatown", "https://chinatownbesancon.com/menu/", 30, "2026-12-02"),
    ("besancon", "comptoir_joa", "https://www.joa.fr/casinos/besancon/restauration-bars/comptoir-joa/carte", 23, "2026-12-02"),
    ("colmar", "aux_armes", "https://www.restaurant-auxarmesdecolmar.fr/menus-du-terroir/", 39.9, "2026-12-02"),
    ("colmar", "wistub_brenner", "https://wistub-brenner.fr/carte-menus/", 49.9, "2026-12-02"),
    ("colmar", "neuland", "https://www.auberge-neuland.fr/la-carte/", 58, "2026-12-02"),
    ("dijon", "edito", "https://www.restaurant-ledito-dijon.fr/la-carte/", 35.9, "2026-12-02"),
    ("dijon", "spica", "https://www.restaurantspica.com/menu", 46, "2026-12-02"),
    ("dijon", "pourquoi_pas", "https://www.pourquoipas-dijon.com/menu/", 49, "2026-12-02"),
    ("esch", "maison_lefevre", "https://www.lamaisonlefevre.lu/menus", 50, "2026-12-02"),
    ("le_mans", "mimoza", "https://www.brasserie-mimoza-lemans.fr/fr/nosmenus", 28.9, "2026-12-02"),
    ("le_mans", "parvis_saint_hilaire", "https://www.le-parvis-saint-hilaire.fr/menu-et-carte", 44, "2026-12-02"),
    ("le_mans", "bellifontain", "https://www.le-bellifontain-restaurant-le-mans.com/ressources/fichiers/Menu-Carte-30102026FR_ee52.pdf", 39.5, "2026-12-02"),
    ("liege", "chandelier", "https://www.lechandelier.be/", 45, "2026-12-02"),
    ("liege", "melting_pot", "https://www.melting-pot.be/la-carte/", 39, "2026-12-02"),
    ("liege", "atelier_selys", "https://www.hotelselys.be/f/286900116503946/x/04ab1bac2a/sl-fr-resto-2025-5.pdf", 61, "2026-12-02"),
    ("namur", "le_ponti_2", "https://www.leponti2.be/menu/", 40, "2026-12-02"),
    ("namur", "chateau_de_namur", "https://www.chateaudenamur.com/restaurant-namur/la-carte/", 48, "2026-12-02"),
    ("namur", "huile_sur_le_feu", "https://www.lhuilesurlefeu.be/menu/", 49.9, "2026-12-02"),
    ("reims", "excelsior", "https://www.excelsior-reims.fr/menu-brasserie", 36, "2026-12-02"),
    ("reims", "rejane_norbert", "https://rejaneetnorbert.fr/carte-formules/", 36, "2026-12-02"),
    ("reims", "version_originale", "https://www.vo-reims.fr/lesmenus.php", 48, "2026-12-02"),
    ("rennes", "deux_rue_dames", "https://www.le2ruedesdames.fr/menus-carte/", 36, "2026-12-02"),
    ("rennes", "baan_meh", "https://baanmeh.fr/notre-carte/", 34, "2026-12-02"),
    ("rennes", "beau_pre", "https://restaurant-beaupre.fr/", 33, "2026-12-02"),
    ("saarbrucken", "schloss_halberg", "https://www.le-schloss-halberg.de/speisekarte/3-gang-menue", 49, "2026-12-02"),
    ("arras", "dragon_or", "https://dragondor-arras.com/", 19.8, "2026-12-02"),
    ("arras", "le58", "https://www.le58bymercurearras.com/menus-carte/", 29, "2026-12-02"),
    ("arras", "iodaline", "https://www.iodaline.fr/pdf/menudumoment.pdf", 38, "2026-12-02"),
    ("saverne", "la_haut", "https://www.restaurant-lahaut.fr/fr/notre-carte", 34, "2026-12-02"),
    ("saverne", "la_garenne", "https://www.lagarenne.fr/fr/carte-restaurant-la-garenne", 52, "2026-12-02"),
    ("haguenau", "mamounia", "https://mamounia.fr/", 35, "2026-12-02"),
    ("haguenau", "le_jardin", "https://www.lejardinhaguenau.fr/la-carte/", 45, "2026-12-02"),
    ("haguenau", "les_pins", "https://hotelrestaurantlespinshaguenau.com/menus-du-restaurant/", 30, "2026-12-02"),
})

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
    if "coworking_references" in data:
        from base_research_expanded_model import load_research
        known = {c["id"] for c in load_research(include_candidates=True)["cities"]}
        seen = set(ids)
        for row in data["coworking_references"]:
            base = row["base_id"]
            if (base in seen or base not in known
                    or type(row["price_eur"]) not in (int, float)
                    or not isfinite(row["price_eur"]) or row["price_eur"] <= 0
                    or row["price_basis"] != "per_person_month_excluding_vat"
                    or row["source_type"] != "provider"
                    or not is_https_url(row["source_url"])
                    or not is_https_url(row["location_source_url"])
                    or not all(isinstance(row[k], str) and row[k].strip()
                               for k in ("name", "address", "source_locator", "note"))
                    or row["schedule"] != "24/7"
                    or type(row["minimum_months"]) is not int
                    or row["minimum_months"] not in (0, 1)
                    or row["internet_advertised"] is not True
                    or row["late_work_compatible"] is not True
                    or row["verified_2027"] is not False
                    or row["two_person_remote_work_verified"] is not False):
                raise ValueError("Invalid DATA47C coworking reference")
            parse_iso_date(row["checked_at"])
            seen.add(base)
    seen_alternatives = set()
    if data.get("coworking_alternatives"):
        from base_research_expanded_model import load_research
        alternative_bases = {c["id"] for c in load_research(include_candidates=True)["cities"]}
    for row in data.get("coworking_alternatives", []):
        key = (row["base_id"], row["name"])
        if (key in seen_alternatives or row["base_id"] not in alternative_bases
                or row["source_type"] != "provider" or not is_https_url(row["source_url"])
                or type(row["price_eur"]) not in (int, float)
                or not isfinite(row["price_eur"]) or row["price_eur"] <= 0
                or row["price_basis"] not in ("per_person_month_excluding_vat", "per_person_month_vat_not_applicable")
                or not all(isinstance(row[k], str) and row[k].strip() for k in ("name", "schedule", "note"))
                or type(row["late_work_compatible"]) is not bool
                or (row["late_work_compatible"] and (row["schedule"] != "24/7" or row["internet_advertised"] is not True))
                or row["internet_advertised"] not in (True, False, None)
                or row["verified_2027"] is not False
                or row["two_person_remote_work_verified"] is not False):
            raise ValueError("Invalid DATA52 coworking alternative")
        parse_iso_date(row["checked_at"])
        seen_alternatives.add(key)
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


def coworking_references(data: dict) -> dict:
    """Historical packets plus validated individual provider leads, not bookings."""
    rows = {x["id"]: dict(x["coworking"]) for x in data.get("cities", [])}
    for x in data.get("coworking_references", []):
        if x["base_id"] in rows:
            raise ValueError("Duplicate city coworking reference")
        rows[x["base_id"]] = {k: v for k, v in x.items() if k != "base_id"}
    return rows


def coworking_alternatives(data: dict, base_id: str) -> list[dict]:
    """Provider observations alongside, not replacing, the primary reference."""
    return [dict(row) for row in data.get("coworking_alternatives", [])
            if row["base_id"] == base_id]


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


def validate_a_la_carte_composition(menu):
    """A reproducible three-course basket, not an advertised set-menu price."""
    if menu.get("meal_kind", "set_menu") == "set_menu":
        if "components" in menu:
            raise ValueError("Set menu cannot carry a composed basket")
        return
    if menu.get("meal_kind") != "a_la_carte":
        raise ValueError("Unknown meal kind")
    evidence = menu.get("evidence")
    if not isinstance(evidence, dict):
        raise ValueError("Missing structured menu evidence")
    if (evidence.get("origin") != "source_checked"
            or evidence.get("dinner_confirmation") not in ("explicit", "inconclusive")):
        raise ValueError("Composed meal requires explicit dinner evidence or an inconclusive lead")
    components = menu.get("components")
    if not isinstance(components, list) or len(components) != 3:
        raise ValueError("Composed meal requires three components")
    roles = set()
    total = Decimal("0")
    for item in components:
        if not isinstance(item, dict):
            raise ValueError("Invalid meal component")
        role, price = item.get("course"), item.get("price_eur")
        if (role not in ("starter", "main", "dessert") or role in roles
                or type(price) not in (int, float) or not isfinite(price) or price <= 0
                or not isinstance(item.get("name"), str) or not item["name"].strip()
                or not isinstance(item.get("source_locator"), str) or not item["source_locator"].strip()
                or not is_https_url(item.get("source_url", ""))
                or item["source_url"] != evidence.get("meal_source_url")
                or re.search(r"\bline\s+0\b", item["source_locator"], re.IGNORECASE)):
            raise ValueError("Invalid meal component")
        roles.add(role)
        total += Decimal(str(price))
    if total != Decimal(str(menu["price_eur_person"])):
        raise ValueError("Composed meal price must equal component sum")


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
        validate_a_la_carte_composition(menu)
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
        identity = (base, menu["venue_id"], url, price, menu["checked_at"])
        if evidence["origin"] == "migrated_record" and identity not in _MIGRATED_MENU_IDENTITIES:
            raise ValueError("Migration exception restricted to original observations")
        source_keys = ("location_source_url", "meal_source_url", "dinner_source_url")
        if any(evidence.get(k) is not None and not is_https_url(evidence[k]) for k in source_keys):
            raise ValueError("Invalid specific evidence URL")
        if evidence["origin"] == "source_checked" and (
                not nonempty(evidence.get("address")) or not nonempty(evidence.get("location_locator"))
                or not all(nonempty(evidence.get(k)) and is_https_url(evidence[k]) for k in source_keys)):
            raise ValueError("New menu requires documented municipal address and specific evidence URLs")
        if any(re.search(r"\bline\s+0\b", evidence.get(k) or "", re.IGNORECASE)
               for k in ("location_locator", "meal_locator", "dinner_locator")):
            raise ValueError("Invalid zero-line evidence locator")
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
    allowed = ("explicit",) if menu.get("meal_kind") == "a_la_carte" else ("explicit", "general_menu")
    return (evidence.get("dinner_confirmation") in allowed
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
    return (("Composição à la carte · " if menu.get("meal_kind") == "a_la_carte" else "") + label + " · " + profile.get(evidence.get("venue_profile"), "perfil não documentado")
            + (" · registro migrado" if evidence.get("origin") == "migrated_record" else "")
            + (" · endereço não transcrito" if not evidence.get("address") else "")
            + ("" if dinner_menu_qualifies(menu) else " · não conta na cobertura"))


def dinner_menu_evidence_sources(menu):
    """Expose documented evidence roles without inventing links for migrated records."""
    evidence = menu.get("evidence") or {}
    return [(label, evidence[key]) for label, key in (
        ("Fonte do endereço", "location_source_url"),
        ("Fonte do cardápio", "meal_source_url"),
        ("Fonte do serviço de jantar", "dinner_source_url"),
    ) if evidence.get(key) and is_https_url(evidence[key])]


def dinner_menu_sample(reference):
    """Observed range of eligible options only; preserve incomplete leads separately."""
    menus = (reference or {}).get("direct_dinner_menus", [])
    if not menus:
        return None
    eligible = [m for m in menus if dinner_menu_qualifies(m)]
    prices = [Decimal(str(x["price_eur_person"])) * 2 for x in eligible]
    explicit = sum(m["evidence"]["dinner_confirmation"] == "explicit" for m in eligible)
    by_kind = {}
    for kind in ("set_menu", "a_la_carte"):
        values = [Decimal(str(m["price_eur_person"])) * 2 for m in eligible
                  if m.get("meal_kind", "set_menu") == kind]
        by_kind[kind] = {"count": len(values), "range_eur_two":
                         [float(min(values)), float(max(values))] if values else None}
    return {"by_kind": by_kind, "count": len(menus), "qualified_count": len(eligible),
            "explicit_count": explicit, "inferred_count": len(eligible) - explicit,
            "range_eur_two": [float(min(prices)), float(max(prices))] if prices else None,
            "minimum_reference": len(eligible) >= 3}


def dinner_menu_range_label(reference):
    """Keep published set menus and individually composed meals visibly distinct."""
    sample = dinner_menu_sample(reference)
    if not sample:
        return None
    labels = []
    for kind, label in (("set_menu", "Menu fechado"), ("a_la_carte", "À la carte (soma)")):
        bounds = sample["by_kind"][kind]["range_eur_two"]
        if bounds:
            lo, hi = bounds
            labels.append(f"{label}: {lo:g}" + (f"–{hi:g}" if lo != hi else ""))
    return " · ".join(labels) or None


def dinner_menu_component_label(menu):
    return " + ".join(f'{item["name"]} (€{item["price_eur"]:g})'
                      for item in menu.get("components", []))


def dining_coverage_level(reference):
    """Mutually exclusive provenance levels, not a new recommendation score."""
    if dining_aggregate_usable(reference):
        return "legacy" if "review_status" not in reference else "reviewed_aggregate"
    sample = dinner_menu_sample(reference)
    if sample and sample["explicit_count"] >= 3:
        return "explicit_sample"
    if sample and sample["minimum_reference"]:
        return "inferred_sample"
    return "pending"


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
        level = dining_coverage_level(reference)
        suffix = {"explicit_sample": "triagem mínima com três jantares explícitos",
                  "inferred_sample": "triagem mínima depende de carta geral inferida",
                  "pending": "amostra parcial; não encerra pendência",
                  "legacy": "amostra adicional; referência legada",
                  "reviewed_aggregate": "amostra adicional; agregado revisado"}[level]
        return (f"{label} · {sample['qualified_count']}/{sample['count']} cardápios qualificados "
                f"({sample['explicit_count']} explícitos, {sample['inferred_count']} inferidos; {suffix})")
    return label
