"""DATA26A: individual housing observations, not live booking confirmations.

The historical D-004 audit is immutable. This contract records documentary
evidence separately; no JSON field can grant independent verification.
"""
from __future__ import annotations

from evidence_validation import is_https_url, parse_iso_date

import json
import re
import unicodedata
from collections import defaultdict
from copy import deepcopy
from pathlib import Path
from math import isfinite
from decimal import Decimal
from urllib.parse import parse_qs
from statistics import mean, median
from urllib.parse import urlsplit

from base_research_expanded_model import load_research
from housing_short_stay_research_model import evaluate_short_stay_quote

PATH = Path(__file__).resolve().parent / "data" / "housing_quote_observations_2027.json"

CHECKS = (
    "private_entire_unit", "furnished", "short_stay_allowed",
    "available_on_dates", "internet_verified", "work_space_verified",
    "kitchen_verified", "laundry_verified", "station_access_verified",
    "mandatory_fees_verified",
)
PRICES = ("rent_total", "cleaning_fee", "service_fee", "mandatory_taxes",
          "utilities_total", "refundable_deposit")
QUOTE_FIELDS = {"base_id", "checkin", "checkout", "source_url", "checked_at",
                "currency", "travelers", *CHECKS, *PRICES}
RECORD_FIELDS = {"id", "listing_id", "quote", "evidence_url",
                 "contract_terms", "cancellation_terms"}


def _text(value):
    return isinstance(value, str) and bool(value.strip()) and value == value.strip()


def _validate_and_project(payload, research):
    if not isinstance(payload, dict) or set(payload) - {"market_indicators", "monthly_offers"} not in ({"schema_version", "quotes"}, {"schema_version", "quotes", "candidates", "hypothetical_window"}):
        raise ValueError("Contrato de observações de moradia inválido")
    if type(payload["schema_version"]) is not int or payload["schema_version"] != 1:
        raise ValueError("Versão de observações de moradia desconhecida")
    if not isinstance(payload["quotes"], list):
        raise ValueError("Observações devem ser uma lista")
    cities = {r["id"]: r for r in research["cities"]}
    _validate_candidates(payload, cities)
    # Research-only BASE04B candidates must never acquire production-priced
    # monthly references, market indicators or structured quotes by overlay.
    cities = {k: v for k, v in cities.items() if not v.get("base04b_research_only")}
    _validate_market_indicators(payload, cities)
    _validate_monthly_offers(payload, cities)
    ids, listings, urls = set(), set(), set()
    output = []
    for record in payload["quotes"]:
        if not isinstance(record, dict) or set(record) != RECORD_FIELDS:
            raise ValueError("Campos de observação de moradia inválidos")
        ident, listing, q = record["id"], record["listing_id"], record["quote"]
        if not _text(ident) or not _text(listing) or ident in ids:
            raise ValueError("Identidade de observação ausente ou duplicada")
        if not isinstance(q, dict) or set(q) != QUOTE_FIELDS:
            raise ValueError("Campos da cotação inválidos; use null para desconhecido")
        if not _text(q["base_id"]) or q["base_id"] not in cities:
            raise ValueError("Cidade-base desconhecida")
        if not is_https_url(q["source_url"]) or not is_https_url(record["evidence_url"]):
            raise ValueError("Fonte individual e evidência documental devem usar HTTPS")
        # An evidence link describes a captured observation; it is not proof
        # that a provider still offers the accommodation at the recorded price.
        checkin, checkout, checked = map(parse_iso_date, (q["checkin"], q["checkout"], q["checked_at"]))
        if checkin.year != 2027 or checkout.year != 2027 or checked > checkin:
            raise ValueError("Cotação fora do período de 2027 ou consulta posterior ao início")
        for field in CHECKS:
            if q[field] is not None and type(q[field]) is not bool:
                raise ValueError("Condição deve ser true, false ou null: " + field)
        for field in ("contract_terms", "cancellation_terms"):
            if record[field] is not None and not _text(record[field]):
                raise ValueError("Condição textual inválida: " + field)
        # Same listing/date observation cannot inflate the sample, even with
        # another currency. Cross-provider aliasing requires explicit review.
        key = (listing.casefold(), q["checkin"], q["checkout"])
        url_key = (q["source_url"].split("#", 1)[0], q["checkin"], q["checkout"])
        if key in listings or url_key in urls:
            raise ValueError("Cotação duplicada para o mesmo imóvel e período")
        result = evaluate_short_stay_quote(q, research=research)
        ids.add(ident)
        listings.add(key)
        urls.add(url_key)
        missing = list(result["research_missing"])
        if record["contract_terms"] is None:
            missing.append("condicoes_do_contrato")
        if record["cancellation_terms"] is None:
            missing.append("condicoes_de_cancelamento")
        output.append({
            "id": ident, "listing_id": listing,
            "quote": deepcopy(q), "evidence_url": record["evidence_url"],
            "contract_terms": record["contract_terms"],
            "cancellation_terms": record["cancellation_terms"],
            "evaluation": result,
            "missing_requirements": missing,
            "documented_complete": not missing,
            "independently_verified": False,
        })
    return output


def _validate_candidates(payload, cities):
    records = payload.get("candidates", [])
    if "candidates" in payload or "hypothetical_window" in payload:
        window = payload.get("hypothetical_window")
        if not isinstance(window, dict) or set(window) != {"checkin", "checkout", "travelers", "limitations"}:
            raise ValueError("Janela hipotética ausente ou inválida")
        start, end = map(parse_iso_date, (window["checkin"], window["checkout"]))
        if (window["checkin"] != "2027-09-29" or window["checkout"] != "2027-11-27"
                or (end-start).days != 59 or type(window["travelers"]) is not int
                or window["travelers"] != 2 or not _text(window["limitations"])):
            raise ValueError("Janela hipotética deve corresponder ao estudo de 59 noites para dois adultos")
    else:
        start = None
    if not isinstance(records, list):
        raise ValueError("Candidatos devem ser uma lista")
    fields = {"id", "base_id", "name", "source_url", "checked_at", "status",
              "amenities", "advertised_internet",
              "availability", "verified_internet", "quote_total", "contract_terms",
              "cancellation_terms", "deposit"}
    seen, urls = set(), set()
    for row in records:
        if not isinstance(row, dict) or set(row) - {"planning_observations"} != fields:
            raise ValueError("Contrato de candidato documental inválido")
        if any(not _text(row[k]) for k in ("id", "base_id", "name", "amenities", "advertised_internet")):
            raise ValueError("Descrição de candidato ausente")
        if not is_https_url(row["source_url"]) or row["status"] not in ("documentary", "preliminary"):
            raise ValueError("Fonte ou classificação inválida")
        if row["base_id"] not in cities:
            # The existing BASE04B catalog is the sole authority for research
            # candidates outside the production scope. This exception applies
            # only to documentary candidates, never to quotes or monthly offers.
            from base04b_research_comparison_model import CANDIDATES
            if row["base_id"] not in CANDIDATES:
                raise ValueError("Candidato desconhecido ou duplicado")
        if row["id"] in seen or row["source_url"] in urls:
            raise ValueError("Candidato desconhecido ou duplicado")
        if start is None or parse_iso_date(row["checked_at"]) > start:
            raise ValueError("Consulta posterior à janela hipotética")
        if any(row[k] is not None for k in ("availability", "verified_internet", "quote_total",
                                           "contract_terms", "cancellation_terms", "deposit")):
            raise ValueError("Candidato não é cotação nem confirmação de internet ou disponibilidade")
        _validate_candidate_planning_observations(row)
        seen.add(row["id"])
        urls.add(row["source_url"])


def _validate_candidate_planning_observations(candidate):
    """Dated asking-price evidence, never a complete quote or booking."""
    observations = candidate.get("planning_observations", [])
    if not isinstance(observations, list):
        raise ValueError("Observações de planejamento inválidas")
    fields = {"checkin", "checkout", "travelers", "currency", "unit", "amount",
              "source_url", "components", "private_unit", "separate_bedroom",
              "private_bathroom", "kitchen", "internet_advertised", "workspace"}
    seen = set()
    for obs in observations:
        if not isinstance(obs, dict) or set(obs) != fields:
            raise ValueError("Campos de preço preliminar inválidos")
        start, end = map(parse_iso_date, (obs["checkin"], obs["checkout"]))
        if (start.year != 2027 or end.year != 2027 or not 1 <= (end-start).days <= 100
                or parse_iso_date(candidate["checked_at"]) > start
                or type(obs["travelers"]) is not int or obs["travelers"] != 2
                or obs["currency"] not in ("BRL", "EUR", "CHF")
                or obs["unit"] not in ("displayed_monthly", "displayed_stay_total")
                or not is_https_url(obs["source_url"])):
            raise ValueError("Escopo de preço preliminar inválido")
        source = urlsplit(obs["source_url"])
        identity = urlsplit(candidate["source_url"])
        query = parse_qs(source.query)
        if obs["unit"] == "displayed_stay_total":
            dates_match = (
                identity.hostname in ("www.booking.com", "booking.com")
                and query.get("checkin") == [obs["checkin"]]
                and query.get("checkout") == [obs["checkout"]]
                and query.get("group_adults") == ["2"]
                and query.get("group_children") == ["0"]
                and query.get("no_rooms") == ["1"]
                and query.get("selected_currency") == [obs["currency"]])
        else:
            dates_match = (query.get("check_in") == [obs["checkin"]]
                           and query.get("check_out") == [obs["checkout"]]
                           and query.get("adults") == ["2"])
        if (source.netloc != identity.netloc or source.path != identity.path
                or not dates_match):
            raise ValueError("Identidade ou datas de preço preliminar divergentes")
        key = (start, end)
        if key in seen:
            raise ValueError("Preço preliminar duplicado")
        seen.add(key)
        for k in ("private_unit", "separate_bedroom", "private_bathroom", "kitchen", "internet_advertised"):
            if obs[k] is not None and type(obs[k]) is not bool:
                raise ValueError("Condição de moradia inválida")
        if obs["workspace"] not in ("unknown", "shared_adequate", "separate", "inadequate"):
            raise ValueError("Espaço de trabalho inválido")
        components = obs["components"]
        total_display = obs["unit"] == "displayed_stay_total"
        expected_components = ({"lodging", "published_taxes_and_fees"} if total_display
                               else {"base", "long_discount", "platform_discount", "tax"})
        if not isinstance(components, dict) or set(components) != expected_components:
            raise ValueError("Decomposição de preço preliminar inválida")
        values = [obs["amount"], *components.values()]
        if any(type(v) not in (int, float) or not isfinite(v) for v in values):
            raise ValueError("Valor preliminar inválido")
        if total_display:
            if (obs["amount"] <= 0 or components["lodging"] <= 0
                    or components["published_taxes_and_fees"] < 0
                    or sum(Decimal(str(x)) for x in components.values()) != Decimal(str(obs["amount"]))):
                raise ValueError("Total publicado da estadia não reconciliado")
            continue
        if (obs["amount"] <= 0 or components["base"] <= 0 or not 0 <= components["tax"] < obs["amount"]
                or components["long_discount"] > 0 or components["platform_discount"] > 0
                or sum(Decimal(str(v)) for v in components.values()) != Decimal(str(obs["amount"]))):
            raise ValueError("Preço mensal preliminar não reconciliado")


# Editorially reviewed provider identities, not a claim of municipal boundaries.
# A regional table may cover multiple named markets; its specific row is required.
_AIRDNA_MARKETS = {
    "angers": ("fr/pays-de-la-loire/angers/overview", "Angers"),
    "annecy": ("fr/auvergne-rhone-alpes/annecy/overview", "Annecy"),
    "arlon": ("be/default/arlon/overview", "Arlon, Belgium"),
    "arras": ("fr/hauts-de-france/arras/overview", "Arras"),
    "baden_baden": ("de/baden-wurttemberg/baden-baden/overview", "Baden Baden"),
    "belfort": ("fr/burgundy-franche-comta", "Belfort"),
    "besancon": ("fr/burgundy-franche-comta", "Besancon"),
    "colmar": ("fr/grand-est/colmar/overview", "Colmar"),
    "dijon": ("fr/burgundy-franche-comta", "Dijon"),
    "freiburg": ("de/baden-wurttemberg/freiburg-im-breisgau/overview", "Freiburg Im Breisgau"),
    "haguenau": ("fr/grand-est/haguenau/overview", "Haguenau"),
    "karlsruhe": ("de/baden-wurttemberg/karlsruhe/overview", "Karlsruhe (not Landkreis Karlsruhe)"),
    "le_mans": ("fr/pays-de-la-loire/le-mans/overview", "Le Mans"),
    "lille": ("fr/hauts-de-france/lille/overview", "Lille"),
    "metz": ("fr/grand-est/metz/overview", "Metz"),
    "mulhouse": ("fr/grand-est/mulhouse/overview", "Mulhouse"),
    "nancy": ("fr/grand-est/nancy/overview", "Nancy"),
    "reims": ("fr/grand-est", "Reims"),
    "rennes": ("fr/brittany/rennes/overview", "Rennes"),
    "saint_louis": ("fr/grand-est/saint-louis/overview", "Saint Louis, Grand Est"),
    "saverne": ("fr/grand-est/saverne/overview", "Saverne"),
    "selestat": ("fr/grand-est/selestat/overview", "Selestat"),
    "strasbourg": ("fr/grand-est/strasbourg/overview", "Strasbourg"),
    "thionville": ("fr/grand-est/thionville/overview", "Thionville"),
    "trier": ("de/rheinland-pfalz/trier/overview", "Trier (not Landkreis Trier-Saarburg)"),
}


def _validate_market_indicators(payload, cities):
    """Market-level STR context cannot qualify an individual stay or budget."""
    records = payload.get("market_indicators", [])
    if not isinstance(records, list):
        raise ValueError("Indicadores de mercado devem ser uma lista")
    fields = {"base_id", "provider", "market_name", "geography", "source_url",
              "source_locator", "checked_at", "source_updated_at", "period_end_month", "period_months",
              "currency", "adr", "active_listings", "occupancy_pct",
              "population", "limitations"}
    seen = set()
    for row in records:
        if not isinstance(row, dict) or set(row) != fields:
            raise ValueError("Contrato de indicador de mercado inválido")
        if any(not _text(row[k]) for k in
               ("base_id", "market_name", "source_locator", "limitations")):
            raise ValueError("Identidade ou ressalva do mercado ausente")
        if (row["base_id"] not in cities or row["provider"] != "airdna"
                or row["geography"] != "provider_named_market"
                or row["population"] != "mixed_short_term_rental_types_and_channels"
                or row["currency"] != "USD" or type(row["period_months"]) is not int
                or row["period_months"] != 12):
            raise ValueError("Indicador fora do escopo de mercado documentado")
        if (not is_https_url(row["source_url"])
                or urlsplit(row["source_url"]).hostname not in ("airdna.co", "www.airdna.co")):
            raise ValueError("Fonte de mercado AirDNA inválida")
        identity = _AIRDNA_MARKETS.get(row["base_id"])
        parsed = urlsplit(row["source_url"])
        if identity is None or parsed.path.rstrip("/") != "/vacation-rental-data/app/" + identity[0] or row["market_name"] != identity[1]:
            raise ValueError("Fonte AirDNA não corresponde ao mercado revisado")
        section = "Short-term rental market summary" if identity[0].endswith("/overview") else "Largest markets"
        if not row["source_locator"].startswith(f'{section} — {identity[1]} — '):
            raise ValueError("Localizador deve identificar a seção e o mercado específico")
        month = row["period_end_month"]
        if not isinstance(month, str) or len(month) != 7:
            raise ValueError("Mês de referência inválido")
        end = parse_iso_date(month + "-01")
        checked = parse_iso_date(row["checked_at"])
        updated = parse_iso_date(row["source_updated_at"]) if row["source_updated_at"] is not None else None
        if updated is not None and (updated > checked or (updated.year, updated.month) <= (end.year, end.month)):
            raise ValueError("Data de atualização incompatível com o período e consulta")
        if (end.year, end.month) >= (checked.year, checked.month):
            raise ValueError("Indicador exige mês completo anterior à consulta")
        for key in ("adr", "occupancy_pct"):
            value = row[key]
            if type(value) not in (int, float) or not isfinite(value):
                raise ValueError("Valor de mercado inválido")
        if (row["adr"] <= 0 or not 0 <= row["occupancy_pct"] <= 100
                or type(row["active_listings"]) is not int or row["active_listings"] <= 0):
            raise ValueError("Indicador de mercado fora dos limites")
        key = (row["base_id"], row["provider"])
        if key in seen:
            raise ValueError("Indicador duplicado; substituir observação anterior")
        seen.add(key)


def _project_market_indicators(payload, cities):
    rows = {r["base_id"]: deepcopy(r) for r in payload.get("market_indicators", [])}
    return {"by_base": rows, "covered": len(rows), "total": len(cities),
            "missing_base_ids": sorted(set(cities) - set(rows)),
            "complete_quotes_from_indicators": 0, "official_plan_modified": False}


_MONTHLY_UTILITIES = ("water", "electricity", "heating", "internet")
_MONTHLY_ISSUES = frozenset({
    "duration_by_arrangement", "capacity_conflict", "layout_ambiguous",
    "occupancy_uncertain", "conflicting_versions", "unit_identity_inferred",
    "source_redirected", "published_window_outside_trip", "contract_eligibility_uncertain", "already_rented", "couple_price_uncertain", "maximum_stay_unknown", "minimum_stay_unknown", "minimum_stay_incompatible", "price_duration_tiered",
})


def _location_key(value):
    if not _text(value):
        raise ValueError("Localidade documental ausente")
    text = unicodedata.normalize("NFKD", value.casefold())
    return "".join(c for c in text if c.isalnum() and not unicodedata.combining(c))


def _validate_monthly_evidence(row, city):
    location = row["location"]
    if not isinstance(location, dict) or set(location) != {"municipality", "country", "basis"}:
        raise ValueError("Localização documental inválida")
    if (not _text(location["basis"])
            or _location_key(location["municipality"]) != _location_key(city["name"])
            or _location_key(location["country"]) != _location_key(city["country"])):
        raise ValueError("Localização documentada não corresponde à cidade-base")
    utilities = row["utilities"]
    if (not isinstance(utilities, dict) or set(utilities) != set(_MONTHLY_UTILITIES)
            or any(v is not None and type(v) is not bool for v in utilities.values())):
        raise ValueError("Utilidades devem ser incluídas, excluídas ou desconhecidas")
    scope = ("all" if all(v is True for v in utilities.values()) else
             "partial" if any(v is not None for v in utilities.values()) else "unknown")
    if row["utility_scope"] != scope:
        raise ValueError("Escopo de utilidades não corresponde aos componentes")
    status = row["source_status"]
    checked = parse_iso_date(row["checked_at"])
    rechecked = row["source_rechecked_at"]
    if status not in ("indexed_snapshot", "individual_rechecked", "redirected"):
        raise ValueError("Estado da fonte mensal inválido")
    if status == "indexed_snapshot":
        if rechecked is not None:
            raise ValueError("Snapshot não pode alegar reconferência individual")
    elif rechecked is None or parse_iso_date(rechecked) < checked:
        raise ValueError("Reconferência deve ser datada e não anterior à coleta")
    issues = row["evidence_issues"]
    if (not isinstance(issues, list) or any(not isinstance(v, str) or v not in _MONTHLY_ISSUES for v in issues)
            or len(set(issues)) != len(issues)):
        raise ValueError("Ressalvas documentais inválidas")
    if (row["max_stay_months"] == "extension_by_arrangement") != ("duration_by_arrangement" in issues):
        raise ValueError("Prorrogação negociável exige ressalva")
    if (status == "redirected") != ("source_redirected" in issues):
        raise ValueError("Fonte redirecionada exige ressalva")
    rented_since = row.get("historical_rented_since")
    if ("already_rented" in issues) != (rented_since is not None):
        raise ValueError("Imóvel alugado exige data histórica documentada")
    if rented_since is not None and parse_iso_date(rented_since) > checked:
        raise ValueError("Data de locação posterior à consulta")
    if ("maximum_stay_unknown" in issues) != (row["max_stay_months"] is None and status != "redirected" and "already_rented" not in issues):
        raise ValueError("Duração máxima desconhecida exige ressalva explícita")
    if ("minimum_stay_unknown" in issues) != (row["min_stay_months"] is None and row.get("min_stay_days") is None):
        raise ValueError("Duração mínima desconhecida exige ressalva explícita")
    terms = row.get("price_terms")
    if "price_terms" in row:
        if not isinstance(terms, dict) or set(terms) != {"scope", "couple_monthly", "monthly_by_duration"}:
            raise ValueError("Escopo de tarifa mensal inválido")
        scope, couple, tiers = terms["scope"], terms["couple_monthly"], terms["monthly_by_duration"]
        if scope not in ("single_person", "couple_unconfirmed", "duration_tier", "two_people"):
            raise ValueError("Escopo de ocupação inválido")
        if couple is not None and (type(couple) not in (int, float) or not isfinite(couple) or couple <= 0):
            raise ValueError("Tarifa de casal inválida")
        if not isinstance(tiers, list):
            raise ValueError("Faixas de duração inválidas")
        if scope == "duration_tier":
            if couple is not None or len(tiers) < 2 or "price_duration_tiered" not in issues:
                raise ValueError("Tarifa por duração exige ressalva independente")
            for tier in tiers:
                if (not isinstance(tier, dict) or set(tier) != {"months", "amount"}
                        or type(tier["months"]) is not int or tier["months"] <= 0
                        or type(tier["amount"]) not in (int, float) or not isfinite(tier["amount"])
                        or tier["amount"] <= 0):
                    raise ValueError("Faixa de tarifa inválida")
            if (len({t["months"] for t in tiers}) != len(tiers)
                    or not any(t["amount"] == row["advertised_monthly"] for t in tiers)):
                raise ValueError("Faixas não correspondem à tarifa registrada")
        elif tiers:
            raise ValueError("Faixas exigem escopo por duração")
        elif scope in ("single_person", "couple_unconfirmed"):
            if "couple_price_uncertain" not in issues:
                raise ValueError("Tarifa-base não pode ser qualificada para casal")
            if scope == "couple_unconfirmed" and couple is not None:
                raise ValueError("Não inferir tarifa de casal")
            if scope == "single_person" and couple is not None and couple < row["advertised_monthly"]:
                raise ValueError("Adicional de ocupação incoerente")
        elif couple != row["advertised_monthly"]:
            raise ValueError("Tarifa registrada deve corresponder ao casal")
    if "remote_work_signal" in row:
        signal = row["remote_work_signal"]
        if not isinstance(signal, dict) or set(signal) != {"download_mbps", "upload_mbps", "workspace_advertised"}:
            raise ValueError("Sinal documental de trabalho remoto inválido")
        for key in ("download_mbps", "upload_mbps"):
            value = signal[key]
            if value is not None and (type(value) not in (int, float) or not isfinite(value) or value < 0):
                raise ValueError("Velocidade anunciada inválida")
        if signal["workspace_advertised"] is not None and type(signal["workspace_advertised"]) is not bool:
            raise ValueError("Espaço de trabalho anunciado inválido")
    if "price_source_caveat" in row and not _text(row["price_source_caveat"]):
        raise ValueError("Ressalva de fonte inválida")
    surcharges = row["seasonal_surcharges"]
    if not isinstance(surcharges, list):
        raise ValueError("Adicionais sazonais devem ser uma lista")
    for item in surcharges:
        if not isinstance(item, dict) or set(item) != {"amount", "months", "basis", "description"}:
            raise ValueError("Adicional sazonal inválido")
        months = item["months"]
        if (type(item["amount"]) not in (int, float) or not isfinite(item["amount"])
                or item["amount"] <= 0 or item["basis"] != "mandatory_per_calendar_month"
                or not _text(item["description"]) or not isinstance(months, list) or not months
                or any(type(m) is not int or not 1 <= m <= 12 for m in months)
                or sorted(set(months)) != months):
            raise ValueError("Adicional sazonal incoerente")


def monthly_price_scope_label(row):
    terms = row.get("price_terms", {})
    scope = terms.get("scope")
    if scope == "single_person":
        couple = terms["couple_monthly"]
        return ("Tarifa-base para uma pessoa; casal anunciado: EUR " + str(couple)
                if couple is not None else "Tarifa-base para uma pessoa; casal a confirmar")
    if scope == "duration_tier":
        return "Tarifa por duração: " + "; ".join(
            f'{t["months"]} mês(es): EUR {t["amount"]}/mês' for t in terms["monthly_by_duration"])
    if scope == "couple_unconfirmed" or "couple_price_uncertain" in row.get("evidence_issues", []):
        return "Tarifa-base; preço para casal a confirmar"
    if scope == "two_people":
        return "Tarifa para duas pessoas"
    return "Preço anunciado da unidade; confirmar condições do casal"


def _qualified_monthly_offer(row):
    # Editorial checks describe documentary confidence, never bookability.
    return not row["evidence_issues"] and row["source_status"] != "redirected"


def _validate_monthly_source_identity(row):
    platform = row['platform']
    if not is_https_url(row["source_url"]):
        raise ValueError("Fonte de anúncio inválida")
    url = urlsplit(row["source_url"])
    ident = row["listing_id"]
    if platform == "morningcroissant":
        identity_ok = (url.hostname in ("morningcroissant.fr", "www.morningcroissant.fr")
                       and url.path.startswith("/appartement/")
                       and ident.isascii() and ident.isdigit()
                       and url.path.rstrip("/").endswith("-" + ident))
    elif platform == "immoweb":
        identity_ok = (url.hostname in ("immoweb.be", "www.immoweb.be")
                       and ident.isascii() and ident.isdigit()
                       and re.fullmatch(r"/fr/annonce/appartement/a-louer/[^/]+/[0-9]{4}/" + ident + r"/?", url.path))
    elif platform == "le_cocoon":
        identity_ok = (url.hostname in ("lecocoon.be", "www.lecocoon.be")
                       and row["base_id"] == "arlon" and ident == "gite-arlon"
                       and url.path.rstrip("/") == "/gite-arlon")
    elif platform == "jupas":
        identity_ok = (url.hostname in ("jupas.eu", "www.jupas.eu")
                       and row["base_id"] == "trier" and ident == "mm-plus-no-1"
                       and url.path.rstrip("/") == "/monatsmiete")
    elif platform == "immowelt":
        identity_ok = (url.hostname in ("immowelt.de", "www.immowelt.de")
                       and re.fullmatch(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", ident)
                       and url.path.rstrip("/") == "/expose/" + ident)
    elif platform == "explore_grand_est":
        identity_ok = (url.hostname in ("www.explore-grandest.com", "explore-grandest.com")
                       and row["base_id"] == "haguenau" and ident == "chez-xavier-moder"
                       and url.path.rstrip("/") == "/offres/hebergements/locations-vacances/gite-2-pieces-dans-une-maison-au-bord-de-la-moder-a-haguenau")
    elif platform == "clevacances":
        identity_ok = (url.hostname in ("www.clevacances.com", "clevacances.com")
                       and ident.isascii() and ident.isdigit()
                       and re.fullmatch(r"/fr/hebergement/" + ident + r"-[a-z0-9-]+/?", url.path))
    elif platform == "pap":
        identity_ok = (url.hostname in ("www.pap.fr", "pap.fr")
                       and re.fullmatch(r"r[0-9]+", ident)
                       and url.path.startswith("/annonces/")
                       and url.path.rstrip("/").endswith("-" + ident))
    elif platform == "leboncoin":
        identity_ok = (url.hostname in ("www.leboncoin.fr", "leboncoin.fr")
                       and ident.isascii() and ident.isdigit()
                       and url.path.rstrip("/") == "/ad/locations/" + ident)
    elif platform == "roomlala":
        identity_ok = (url.hostname in ("www.roomlala.fr", "roomlala.fr", "www.roomlala.be", "roomlala.be")
                       and ident.isascii() and ident.isdigit()
                       and re.fullmatch(r"/listing/[^/]+-" + ident + r"/?", url.path))
    elif platform == "flatio":
        identity_ok = (url.hostname in ("flatio.com", "www.flatio.com")
                       and ident.isascii() and ident.isdigit()
                       and re.fullmatch(r"/rent/apartment/" + ident + r"-[a-z0-9-]+/?", url.path))
    elif platform == "hc24":
        identity_ok = (url.hostname in ("hc24.de", "www.hc24.de")
                       and re.fullmatch(r"(?:we|aa)[0-9]+", ident)
                       and url.path.rstrip("/") == "/de/expose/" + ident)
    elif platform == "immoscout24":
        identity_ok = (url.hostname in ("immobilienscout24.de", "www.immobilienscout24.de")
                       and ident.isascii() and ident.isdigit()
                       and url.path.rstrip("/") == "/expose/" + ident)
    elif platform == "rentmovo":
        identity_ok = (url.hostname in ("rentmovo.com", "www.rentmovo.com")
                       and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", ident)
                       and url.path.rstrip("/") == "/apartments/" + ident)
    else:
        identity_ok = (url.hostname in ("kleinanzeigen.de", "www.kleinanzeigen.de")
                       and ident.isascii() and ident.isdigit()
                       and re.fullmatch(r"/s-anzeige/[^/]+/" + ident + r"-(?:199|203)-[0-9]+/?", url.path))
    if not identity_ok or url.query or url.fragment:
        raise ValueError("URL individual incompatível com o identificador")


def _validate_monthly_offers(payload, cities):
    """Undated monthly asking prices, never availability or a complete quote."""
    rows = payload.get("monthly_offers", [])
    if not isinstance(rows, list):
        raise ValueError("Amostra mensal deve ser uma lista")
    fields = {"base_id", "platform", "listing_id", "name", "source_url",
              "checked_at", "source_locator", "snapshot_age", "price_basis", "currency",
              "private_entire_unit", "furnished", "private_bathroom", "kitchen",
              "capacity", "size_m2", "bedrooms", "min_stay_months", "max_stay_months",
              "rent_monthly", "charges_monthly", "advertised_monthly", "refundable_deposit",
              "cleaning_fee", "other_fee", "utility_scope", "available_on_dates",
              "mandatory_fees_complete", "internet_verified", "workspace_verified", "notes",
              "location", "utilities", "source_status", "source_rechecked_at",
              "evidence_issues", "seasonal_surcharges"}
    seen = set()
    for row in rows:
        if (not isinstance(row, dict) or not fields <= set(row)
                or set(row) - fields - {"min_stay_days", "historical_rented_since", "price_terms", "remote_work_signal", "price_source_caveat"}):
            raise ValueError("Contrato de anúncio mensal inválido")
        if any(not _text(row[k]) for k in ("base_id", "listing_id", "name",
                                           "source_locator", "snapshot_age", "notes")):
            raise ValueError("Identidade ou evidência de anúncio ausente")
        platform = row["platform"]
        decomposed = platform in ("morningcroissant", "immoweb")
        if (row["base_id"] not in cities or platform not in ("morningcroissant", "immowelt", "kleinanzeigen", "rentmovo", "immoweb", "le_cocoon", "jupas", "immoscout24", "hc24", "flatio", "roomlala", "explore_grand_est", "clevacances", "pap", "leboncoin")
                or row["currency"] != "EUR"
                or row["price_basis"] != ("advertised_calendar_month_with_listed_charges" if decomposed
                                          else "advertised_average_per_30_days" if platform == "flatio"
                                          else "advertised_monthly_total_undecomposed")):
            raise ValueError("Anúncio fora do recorte documental")
        _validate_monthly_source_identity(row)
        _validate_monthly_evidence(row, cities[row["base_id"]])
        parse_iso_date(row["checked_at"])
        for key in ("private_entire_unit", "furnished", "private_bathroom", "kitchen"):
            if row[key] is not True:
                raise ValueError("Amostra exige unidade inteira mobiliada com cozinha e banheiro")
        unknown_capacity = (row["capacity"] is None and "occupancy_uncertain" in row["evidence_issues"])
        if ((not unknown_capacity and (type(row["capacity"]) is not int or row["capacity"] < 2))
                or type(row["bedrooms"]) is not int or row["bedrooms"] not in (0, 1, 2)):
            raise ValueError("Amostra exige capacidade para casal e permanência mínima de um mês")
        # Historical HC24 prices publish a minimum in days, not calendar months.
        # This narrow admission is not a relaxation of the qualified-offer gate.
        if ("minimum_stay_unknown" in row["evidence_issues"]
                and platform in ("clevacances", "pap", "leboncoin", "kleinanzeigen")):
            if row["min_stay_months"] is not None or "min_stay_days" in row:
                raise ValueError("Não inferir duração mínima ausente")
        elif platform == "hc24" and "minimum_stay_incompatible" in row["evidence_issues"]:
            if (row["min_stay_months"] is not None or type(row.get("min_stay_days")) is not int
                    or row["min_stay_days"] <= 59 or row["max_stay_months"] is not None):
                raise ValueError("Referência de prazo incompatível inválida")
        elif platform == "hc24":
            if (row["min_stay_months"] is not None
                    or type(row.get("min_stay_days")) is not int
                    or not 1 <= row["min_stay_days"] <= 59
                    or "already_rented" not in row["evidence_issues"]):
                raise ValueError("Referência histórica HC24 inválida")
        elif platform == "explore_grand_est":
            if (row["min_stay_months"] is not None
                    or type(row.get("min_stay_days")) is not int
                    or not 1 <= row["min_stay_days"] <= 59
                    or row["max_stay_months"] is not None
                    or not {"maximum_stay_unknown", "conflicting_versions"} <= set(row["evidence_issues"])
                    or "historical_rented_since" in row):
                raise ValueError("Referência turística exige ressalvas sobre preço e duração")
        elif platform == "roomlala":
            # Base tariff with unresolved per-guest surcharge: preliminary only.
            minimum_days = row.get("min_stay_days")
            valid_minimum = ((type(row["min_stay_months"]) is int and row["min_stay_months"] == 1
                              and "min_stay_days" not in row)
                             or (row["min_stay_months"] is None and type(minimum_days) is int
                                 and 1 <= minimum_days <= 59))
            if (not valid_minimum or not {"couple_price_uncertain", "maximum_stay_unknown"}.intersection(row["evidence_issues"])
                    or "historical_rented_since" in row
                    or (row["max_stay_months"] is not None and type(row["max_stay_months"]) is not int)):
                raise ValueError("Referência Roomlala preliminar exige duração e ressalva documental")
        elif platform == "flatio":
            if (row["min_stay_months"] is not None
                    or type(row.get("min_stay_days")) is not int
                    or not 1 <= row["min_stay_days"] <= 59
                    or row["max_stay_months"] != "unlimited"
                    or "historical_rented_since" in row):
                raise ValueError("Referência Flatio exige duração em dias e máximo ilimitado publicado")
        elif (type(row["min_stay_months"]) is not int or row["min_stay_months"] != 1
              or "min_stay_days" in row or "historical_rented_since" in row):
            raise ValueError("Permanência mensal ou campos históricos inválidos")
        maximum = row["max_stay_months"]
        if maximum == "extension_by_arrangement" and platform in ("morningcroissant", "rentmovo", "immoweb", "jupas"):
            raise ValueError("Permanência máxima deve seguir o campo publicado")
        unknown_maximum = (maximum is None and platform in ("roomlala", "immoscout24", "immowelt", "explore_grand_est",
                                                "clevacances", "pap", "leboncoin", "kleinanzeigen", "hc24")
                           and "maximum_stay_unknown" in row["evidence_issues"])
        if not (platform == "hc24" and maximum is None) and not unknown_maximum and maximum not in ("unlimited", "extension_by_arrangement") and (type(maximum) is not int or maximum < 2):
            raise ValueError("Permanência máxima insuficiente")
        for key in ("size_m2", "rent_monthly", "charges_monthly", "advertised_monthly",
                    "refundable_deposit", "cleaning_fee", "other_fee"):
            value = row[key]
            if value is None and (key in ("refundable_deposit", "cleaning_fee", "other_fee")
                                  or (not decomposed and key in ("rent_monthly", "charges_monthly"))
                                  or (platform == "le_cocoon" and key == "size_m2")):
                continue
            if type(value) not in (int, float) or not isfinite(value) or value < 0:
                raise ValueError("Medida ou preço mensal inválido")
        if (row["size_m2"] is not None and row["size_m2"] <= 0) or row["advertised_monthly"] <= 0:
            raise ValueError("Preço mensal incoerente")
        if decomposed:
            if (row["rent_monthly"] <= 0
                    or abs(row["rent_monthly"] + row["charges_monthly"] - row["advertised_monthly"]) > 0.005):
                raise ValueError("Preço mensal incoerente")
        elif row["rent_monthly"] is not None or row["charges_monthly"] is not None:
            raise ValueError("Não decompor total mensal sem evidência")
        if row["utility_scope"] not in ("all", "partial", "unknown"):
            raise ValueError("Escopo de utilidades inválido")
        if any(row[key] is not None for key in ("available_on_dates", "mandatory_fees_complete",
                                                "internet_verified", "workspace_verified")):
            raise ValueError("Anúncio sem datas não comprova condições da viagem")
        key = (row["platform"], row["listing_id"])
        if key in seen:
            raise ValueError("Anúncio mensal duplicado")
        seen.add(key)


def _project_monthly_offers(payload, cities):
    rows = payload.get("monthly_offers", [])
    grouped = defaultdict(list)
    records_by_base = defaultdict(list)
    for row in rows:
        qualified = _qualified_monthly_offer(row)
        record = {**deepcopy(row), "evidence_state": "qualified" if qualified else "preliminary"}
        records_by_base[row["base_id"]].append(record)
        if not qualified:
            continue
        # Unknown inclusions do not establish equivalence between properties.
        signature = tuple("included" if row["utilities"][key] is True else
                          "excluded" if row["utilities"][key] is False else "unknown"
                          for key in _MONTHLY_UTILITIES)
        seasonal = tuple(sorted((tuple(i["months"]), i["amount"]) for i in row["seasonal_surcharges"]))
        unique_if_unknown = row["listing_id"] if "unknown" in signature else ""
        grouped[(row["base_id"], row["platform"], row["currency"], row["price_basis"],
                 signature, seasonal, unique_if_unknown, row["bedrooms"] == 2)].append(record)
    by_base = defaultdict(list)
    for (base, platform, currency, basis, signature, seasonal, _, _two_bedrooms), records in sorted(grouped.items()):
        values = [r["advertised_monthly"] for r in records]
        by_base[base].append({"platform": platform, "currency": currency,
                              "price_basis": basis, "utility_scope": records[0]["utility_scope"],
                              "utilities": deepcopy(records[0]["utilities"]),
                              "seasonal_surcharges": deepcopy(records[0]["seasonal_surcharges"]),
                              "count": len(values),
                              "stats": {"min": min(values), "mean": round(mean(values), 2),
                                        "median": round(median(values), 2), "max": max(values)},
                              "records": records})
    return summarize_monthly_offers(by_base, records_by_base, cities)


def summarize_monthly_offers(by_base, records_by_base, cities):
    """Aggregate already validated records and qualified groups for any city scope."""
    qualified_count = sum(g["count"] for groups in by_base.values() for g in groups)
    documented = sum(len(records) for records in records_by_base.values())
    historical = {base: [r for r in records if "already_rented" in r["evidence_issues"]]
                  for base, records in records_by_base.items()}
    historical = {base: records for base, records in historical.items() if records}
    return {"by_base": dict(by_base), "records_by_base": dict(records_by_base),
            "covered": len(records_by_base), "qualified_covered": len(by_base),
            "total": len(cities), "documented": documented, "qualified": qualified_count,
            "preliminary": documented - qualified_count,
            "historical_rented": sum(len(records) for records in historical.values()),
            "historical_rented_covered": len(historical),
            "with_three_same_scope": sum(any(g["count"] >= 3 for g in groups) for groups in by_base.values()),
            "missing_qualified_base_ids": sorted(set(cities) - set(by_base)),
            "complete_quotes_from_monthly_offers": 0, "official_plan_modified": False}


def project_housing_candidates(payload, *, research=None):
    """Separate candidates from individual quotes and historical offer counts."""
    research = load_research(include_candidates=True) if research is None else research
    _validate_candidates(payload, {r["id"] for r in research["cities"]})
    return _project_candidates(payload)


def _project_candidates(payload):
    records = payload.get("candidates", [])
    by_base = defaultdict(list)
    for record in records:
        by_base[record["base_id"]].append(deepcopy(record))
    return {"by_base": dict(by_base), "documentary_candidates": len(records),
            "hypothetical_window": deepcopy(payload.get("hypothetical_window")),
            "complete_quotes_from_candidates": 0, "official_plan_modified": False}


def validate_housing_observations(payload, *, research=None):
    research = load_research(include_candidates=True) if research is None else research
    _validate_and_project(payload, research)
    return deepcopy(payload)


def load_housing_observations(path=PATH, *, research=None):
    return validate_housing_observations(json.loads(Path(path).read_text(encoding="utf-8")),
                                         research=research)


def project_housing_evidence(payload=None, *, research=None, path=PATH):
    """Validate the public inventory against its catalog, then apply the view scope.

    Explicit payloads and alternative files keep strict validation against the
    supplied catalog. The default public file can legitimately include newer
    cities outside a historical research snapshot.
    """
    research = load_research(include_candidates=True) if research is None else research
    scope = {c["id"] for c in research["cities"]}
    validation_research = research
    if payload is None:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        if Path(path).resolve() == PATH.resolve():
            # Validate all records before filtering: invalid out-of-scope
            # evidence must not be silently hidden by a historical view.
            validation_research = load_research(include_candidates=True)
    records = _validate_and_project(payload, validation_research)
    scoped_payload = {
        "candidates": [r for r in payload.get("candidates", []) if r["base_id"] in scope],
        "hypothetical_window": payload.get("hypothetical_window"),
        "market_indicators": [r for r in payload.get("market_indicators", []) if r["base_id"] in scope],
        "monthly_offers": [r for r in payload.get("monthly_offers", []) if r["base_id"] in scope],
    }
    return {"quotes": _project_quotes([r for r in records if r["quote"]["base_id"] in scope]),
            "candidates": _project_candidates(scoped_payload),
            "market_indicators": _project_market_indicators(scoped_payload, scope),
            "monthly_offers": _project_monthly_offers(scoped_payload, scope)}


def project_housing_observations(payload, *, research=None):
    research = load_research(include_candidates=True) if research is None else research
    return _project_quotes(_validate_and_project(payload, research))


def _project_quotes(records):
    by_base = defaultdict(list)
    for record in records:
        by_base[record["quote"]["base_id"]].append(record)
    result = {}
    for ident, rows in sorted(by_base.items()):
        grouped = defaultdict(list)
        for record in rows:
            q = record["quote"]
            grouped[(q["checkin"], q["checkout"], q["currency"])].append(record)
        groups = []
        for (checkin, checkout, currency), items in sorted(grouped.items()):
            groups.append({
                "checkin": checkin, "checkout": checkout, "currency": currency,
                "documented": len(items),
                "complete_documentation": sum(x["documented_complete"] for x in items),
                "independently_verified": 0,
                "records": sorted(items, key=lambda r: r["id"]),
            })
        result[ident] = {
            "documented": len(rows),
            "complete_documentation": sum(x["documented_complete"] for x in rows),
            "largest_comparable_documented_group": max(g["complete_documentation"] for g in groups),
            "independently_verified": 0,
            "groups": groups,
        }
    return {"by_base": result, "documented": len(records),
            "independently_verified": 0, "official_plan_modified": False}
