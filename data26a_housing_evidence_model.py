"""DATA26A: individual housing observations, not live booking confirmations.

The historical D-004 audit is immutable. This contract records documentary
evidence separately; no JSON field can grant independent verification.
"""
from __future__ import annotations

import json
from collections import defaultdict
from copy import deepcopy
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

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


def _https(value):
    if not isinstance(value, str) or value != value.strip():
        return False
    try:
        parsed = urlparse(value)
        return parsed.scheme == "https" and bool(parsed.hostname) and not parsed.username and not parsed.password
    except ValueError:
        return False


def _text(value):
    return isinstance(value, str) and bool(value.strip()) and value == value.strip()


def _iso(value):
    if not isinstance(value, str):
        raise ValueError("Data de evidência inválida")
    parsed = date.fromisoformat(value)
    if parsed.isoformat() != value:
        raise ValueError("Data deve usar AAAA-MM-DD")
    return parsed


def _validate_and_project(payload, research):
    if not isinstance(payload, dict) or set(payload) not in ({"schema_version", "quotes"}, {"schema_version", "quotes", "candidates"}):
        raise ValueError("Contrato de observações de moradia inválido")
    if type(payload["schema_version"]) is not int or payload["schema_version"] != 1:
        raise ValueError("Versão de observações de moradia desconhecida")
    if not isinstance(payload["quotes"], list):
        raise ValueError("Observações devem ser uma lista")
    cities = {r["id"]: r for r in research["cities"]}
    _validate_candidates(payload.get("candidates", []), cities)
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
        if not _https(q["source_url"]) or not _https(record["evidence_url"]):
            raise ValueError("Fonte individual e evidência documental devem usar HTTPS")
        # An evidence link describes a captured observation; it is not proof
        # that a provider still offers the accommodation at the recorded price.
        checkin, checkout, checked = map(_iso, (q["checkin"], q["checkout"], q["checked_at"]))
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


def _validate_candidates(records, cities):
    if not isinstance(records, list):
        raise ValueError("Candidatos devem ser uma lista")
    fields = {"id", "base_id", "name", "source_url", "checked_at", "status",
              "amenities", "advertised_internet", "checkin", "checkout", "travelers",
              "availability", "verified_internet", "quote_total", "contract_terms",
              "cancellation_terms", "deposit", "limitations"}
    seen, urls = set(), set()
    for row in records:
        if not isinstance(row, dict) or set(row) != fields:
            raise ValueError("Contrato de candidato documental inválido")
        if any(not _text(row[k]) for k in ("id", "base_id", "name", "amenities",
                                         "advertised_internet", "limitations")):
            raise ValueError("Descrição de candidato ausente")
        if row["base_id"] not in cities or row["id"] in seen or row["source_url"] in urls:
            raise ValueError("Candidato desconhecido ou duplicado")
        if not _https(row["source_url"]) or row["status"] not in ("documentary", "preliminary"):
            raise ValueError("Fonte ou classificação inválida")
        start, end, checked = map(_iso, (row["checkin"], row["checkout"], row["checked_at"]))
        if start.year != 2027 or end.year != 2027 or not 56 <= (end-start).days <= 60 or checked > start:
            raise ValueError("Janela hipotética inválida")
        if type(row["travelers"]) is not int or row["travelers"] != 2:
            raise ValueError("Escopo de candidato inválido")
        if any(row[k] is not None for k in ("availability", "verified_internet", "quote_total",
                                           "contract_terms", "cancellation_terms", "deposit")):
            raise ValueError("Candidato não é cotação nem confirmação de internet ou disponibilidade")
        seen.add(row["id"])
        urls.add(row["source_url"])


def project_housing_candidates(payload, *, research=None):
    """Separate candidates from individual quotes and historical offer counts."""
    research = load_research(include_candidates=True) if research is None else research
    records = payload.get("candidates", [])
    _validate_candidates(records, {r["id"] for r in research["cities"]})
    by_base = defaultdict(list)
    for record in records:
        by_base[record["base_id"]].append(deepcopy(record))
    return {"by_base": dict(by_base), "documentary_candidates": len(records),
            "complete_quotes_from_candidates": 0, "official_plan_modified": False}


def validate_housing_observations(payload, *, research=None):
    research = load_research(include_candidates=True) if research is None else research
    _validate_and_project(payload, research)
    return deepcopy(payload)


def load_housing_observations(path=PATH, *, research=None):
    return validate_housing_observations(json.loads(Path(path).read_text(encoding="utf-8")),
                                         research=research)


def project_housing_observations(payload, *, research=None):
    research = load_research(include_candidates=True) if research is None else research
    records = _validate_and_project(payload, research)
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
