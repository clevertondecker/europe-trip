"""Read and validate observed-market data, separate from 2027 quotes and 2026 editorial rankings."""
from __future__ import annotations
import json
from pathlib import Path
from statistics import median
from math import isfinite
from evidence_validation import is_https_url, parse_iso_date
from data25_priority_rail_model import RESEARCH_BASE_IDS
from copy import deepcopy

DATA_FILE = Path(__file__).resolve().parent / "data" / "city_market_observations_2026.json"

def validate_market(data: dict) -> None:
    if not 55 <= data["planned_nights_min"] <= data["planned_nights_max"] <= 75:
        raise ValueError("Janela planejada inválida")
    if data["travelers"] != 2 or len(data["cities"]) < 4:
        raise ValueError("Escopo das cidades ou de viajantes inválido")
    ids = set()
    for city in data["cities"]:
        if city["id"] in ids:
            raise ValueError("Cidade duplicada")
        ids.add(city["id"])
        if len(city["offers"]) < 3 or len(city["rail"]) < 2:
            raise ValueError("Dados insuficientes de anúncios ou linhas de trem")
        if city["rental_quote_eligible_2027"] != 0:
            raise ValueError("Cotações reais requerem verificação separada")
        for offer in city["offers"]:
            if (offer["observed_eur_month"] <= 0 or offer["size_m2"] <= 0
                or offer["quote_for_2027"] or offer["total_stay_eur"] is not None
                or offer["contract_confirmed"] or offer["two_occupants_confirmed"]
                or offer["internet_verified"]):
                raise ValueError("Preço observado não pode ser convertido em cotação")
            if offer["source_url"] != city["housing_catalogue"] or not offer["source_url"].startswith("https://"):
                raise ValueError("Proveniência de anúncios ausente")
        pass_info = city["urban_pass"]
        if pass_info["fare_eur_month_person"] <= 0 or not pass_info["source_url"].startswith("https://"):
            raise ValueError("Passe local inválido")
        for route in city["rail"]:
            if route["train_minutes"] <= 0 or not route["source_url"].startswith("https://"):
                raise ValueError("Fonte ferroviária inválida")
            fare = route["discounted_eur_leg_person"]
            if fare is not None and fare <= 0:
                raise ValueError("Tarifa ferroviária inválida")
    if data["common_costs"]["city_specific"] is not False:
        raise ValueError("Cesta histórica compartilhada não deve virar diferencial de cidade")

def _validate_urban_references(records):
    if not isinstance(records, list):
        raise ValueError("Referências urbanas devem ser uma lista")
    seen = set()
    fields = {"base_id", "product", "fare_eur_month_person", "source_url",
              "effective_from", "eligibility", "note", "conflict_source_url",
              "checked_at", "currency", "unit", "validity_2027_confirmed",
              "traveler_eligibility_confirmed"}
    for row in records:
        if not isinstance(row, dict) or set(row) != fields:
            raise ValueError("Contrato de referência urbana inválido")
        base = row["base_id"]
        if base not in RESEARCH_BASE_IDS or base in seen:
            raise ValueError("Base urbana desconhecida ou duplicada")
        seen.add(base)
        fare = row["fare_eur_month_person"]
        if type(fare) not in (int, float) or not isfinite(fare) or fare <= 0:
            raise ValueError("Preço urbano inválido")
        if row["currency"] != "EUR" or row["unit"] != "adult_month":
            raise ValueError("Unidade de referência urbana inválida")
        if row["validity_2027_confirmed"] is not False or row["traveler_eligibility_confirmed"] is not False:
            raise ValueError("Referência documental não confirma elegibilidade ou validade futura")
        for key in ("product", "eligibility", "note"):
            if not isinstance(row[key], str) or not row[key].strip():
                raise ValueError("Descrição de referência urbana ausente")
        for key in ("source_url", "conflict_source_url"):
            url = row[key]
            if key == "conflict_source_url" and url is None:
                continue
            if not is_https_url(url):
                raise ValueError("Fonte inválida")
        checked = parse_iso_date(row["checked_at"])
        if row["effective_from"] is not None:
            effective = parse_iso_date(row["effective_from"])
            if effective > checked:
                raise ValueError("Vigência documental inválida")


def urban_pass_references(data=None):
    """Current documentary references, independent of the historical snapshot."""
    if data is None:
        records = load_market().get("urban_pass_references", [])
    else:
        records = data.get("urban_pass_references", [])
        _validate_urban_references(records)
    return _project_urban_references(records)


def _project_urban_references(records):
    return {row["base_id"]: deepcopy(row) for row in records}


def project_market_evidence(data=None):
    """One validated market input for the historical view and current references."""
    if data is None:
        data = load_market()
    else:
        validate_market(data)
        _validate_urban_references(data.get("urban_pass_references", []))
    return {"market": data,
            "urban_references": _project_urban_references(data.get("urban_pass_references", []))}


def load_market(path: Path = DATA_FILE) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    validate_market(data)
    _validate_urban_references(data.get("urban_pass_references", []))
    return data

def observed_rent_summary(city: dict) -> dict:
    """Descriptive sample only, never total 60-night price or market average."""
    prices = sorted(float(o["observed_eur_month"]) for o in city["offers"])
    return {"sample_count": len(prices), "min_eur_month":prices[0],
            "max_eur_month":prices[-1], "sample_median_eur_month": median(prices)}

def example_train_couple_return(fare_eur_leg_person: float | None) -> float | None:
    """Conditional 2 travelers x 2 legs at advertised discounted per-leg tariff.

    No card ownership, dated fare, transfers or actual seats are implied.
    """
    return None if fare_eur_leg_person is None else round(fare_eur_leg_person * 4, 2)


def grocery_price_examples(payload=None):
    """Existing retail examples, not a complete weekly basket or a local price."""
    if payload is None:
        payload = json.loads((DATA_FILE.parent / "grocery_weekend_evidence_2026_11.json").read_text(encoding="utf-8"))
    if payload.get("schema_version") != 1:
        raise ValueError("Contrato de varejo inválido")
    seen, ids, rows = set(), set(), []
    for item in payload["groceries"]:
        name, price = item["item"], item["amount_eur"]
        if (name in seen or not isinstance(name, str) or not name.strip()
                or type(price) not in (int, float) or not isfinite(price) or price <= 0
                or not isinstance(item["quantity"], str) or not item["quantity"].strip()
                or not is_https_url(item["source_url"])):
            raise ValueError("Amostra de supermercado inválida")
        seen.add(name)
        checked = item.get("checked_at", payload["checked_at"])
        parse_iso_date(checked)
        ident = item["observation_id"]
        evidence = item["price_evidence"]
        if (not isinstance(ident, str) or not ident or ident in ids
                or item["purpose"] not in ("historical_outing_and_routine", "routine")
                or evidence["status"] not in ("historical_observation", "independently_rechecked", "recorded_not_independently_rechecked")
                or not isinstance(evidence["locator"], str) or not evidence["locator"].strip()
                or evidence["checked_at"] != checked):
            raise ValueError("Identidade ou rastreabilidade de varejo inválida")
        ids.add(ident)
        rows.append({**deepcopy(item), "checked_at": checked, "city_specific": False})
    return rows


def routine_cost_examples(payload=None):
    """Read-only FIN06C1 observations; never modify canonical assumptions."""
    from decimal import Decimal, ROUND_HALF_UP, ROUND_CEILING
    if payload is None:
        payload = json.loads((DATA_FILE.parent / "grocery_weekend_evidence_2026_11.json").read_text(encoding="utf-8"))
    prices = {row["item"]: row for row in grocery_price_examples(payload)}
    basket = payload["weekly_basket"]
    if (type(basket["days"]) is not int or basket["days"] != 7 or type(basket["travelers"]) is not int
            or basket["travelers"] != 2 or not isinstance(basket["scope"], str) or not basket["scope"].strip()):
        raise ValueError("Escopo da cesta inválido")
    rows, seen = [], set()
    consumed = purchased = Decimal("0")
    def money(value):
        return value.quantize(Decimal(".01"), rounding=ROUND_HALF_UP)
    for entry in basket["items"]:
        name, packages = entry["item"], entry["packages"]
        if (name in seen or name not in prices or type(packages) not in (int, float)
                or not isfinite(packages) or packages <= 0):
            raise ValueError("Quantidade ou produto inválido")
        seen.add(name)
        row = prices[name]
        q, p = Decimal(str(packages)), Decimal(str(row["amount_eur"]))
        cost = money(q * p)
        first = money(q.to_integral_value(rounding=ROUND_CEILING) * p)
        consumed += cost
        purchased += first
        rows.append({**row, "packages": packages, "consumed_eur": float(cost), "purchase_eur": float(first)})
    if seen != set(prices):
        raise ValueError("Cesta não corresponde ao catálogo")
    menus = deepcopy(payload["routine_restaurants"])
    recurring = deepcopy(payload["recurring_examples"])
    from base_research_expanded_model import load_research
    allowed_cities = {row['id'] for row in load_research(include_candidates=True)['cities']}
    identities = set()
    for row in menus + recurring:
        is_menu = "price_per_person" in row
        fields = ("city", "venue", "menu", "notes") if is_menu else ("city", "venue", "category", "unit", "notes")
        if any(not isinstance(row.get(k), str) or not row[k].strip() for k in fields):
            raise ValueError("Campo obrigatório de rotina inválido")
        if row["city"] not in allowed_cities and (is_menu or row["city"] != "franca"):
            raise ValueError("Cidade de referência inválida")
        identity = tuple(row[k].strip().casefold() for k in fields if k != "notes")
        if identity in identities:
            raise ValueError("Referência de rotina duplicada")
        identities.add(identity)
        price = row.get("price_per_person", row.get("amount_eur"))
        if (type(price) not in (int, float) or not isfinite(price) or price <= 0
                or not is_https_url(row["source_url"])):
            raise ValueError("Referência de rotina inválida")
        parse_iso_date(row["checked_at"])
    for row in menus:
        if (not isinstance(row["days"], list) or not row["days"] or len(set(row["days"])) != len(row["days"])
                or not set(row["days"]) <= {"sat", "sun"} or row["currency"] != "EUR"):
            raise ValueError("Cardápio inválido")
    return {"scope": basket["scope"], "rows": rows, "consumed_eur": float(consumed),
            "purchase_eur": float(purchased), "menus": menus, "recurring": recurring}


ROUTINE_BASKET_URL = "https://github.com/clevertondecker/europe-trip/blob/main/data/grocery_weekend_evidence_2026_11.json"


def routine_grocery_reference():
    """Same archive reference shape plus an optional content identity for revalidation."""
    from hashlib import sha256
    routine = routine_cost_examples()
    identity = {k: routine[k] for k in ("scope", "rows", "consumed_eur")}
    digest = sha256(json.dumps(identity, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    return {"weekly_eur_couple": routine["consumed_eur"], "source_url": ROUTINE_BASKET_URL,
            "checked_at": max(row["checked_at"] for row in routine["rows"]),
            "city_specific": False, "basket_digest": digest}


def routine_grocery_period_amount(nights):
    from decimal import Decimal, ROUND_HALF_UP
    if type(nights) is not int or not 1 <= nights <= 100:
        raise ValueError("Período de consumo inválido")
    weekly = Decimal(str(routine_grocery_reference()["weekly_eur_couple"]))
    return float((weekly * nights / 7).quantize(Decimal(".01"), rounding=ROUND_HALF_UP))
