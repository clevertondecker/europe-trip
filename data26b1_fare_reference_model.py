"""Indicative calendar references, not individual fare quotes."""
import json
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit
from rail_evidence_unified_model import canonical_place, load_rail_evidence
from data26b_rail_fare_evidence_model import load_rail_fares

PATH = Path(__file__).resolve().parent / "data" / "data26b1_fare_references_2026_11.json"
from data25_priority_rail_model import RESEARCH_BASE_IDS

BASES = set(RESEARCH_BASE_IDS)
COUNTRIES = {"paris":"FR", "colmar":"FR", "reims":"FR", "dijon":"FR", "basel":"CH",
             "bern":"CH", "interlaken":"CH", "freiburg":"DE", "luxembourg_city":"LU",
             "brussels":"BE", "bruges_be":"BE", "amsterdam":"NL"}
DOMAINS = {"sncf-connect.com", "ter.sncf.com", "ouigo.com", "bahn.de", "sbb.ch", "cfl.lu",
           "belgiantrain.be", "b-europe.com", "nsinternational.com", "eurostar.com", "tgv-lyria.com", "rvf.de", "tnw.ch"}
GAPS = {"research_pending", "source_no_price", "technical_failure", "ambiguous_destination",
        "insufficient_conditions", "non_rail_offer", "unavailable_on_date", "historical_not_reproduced"}
HISTORICAL = {"corroborated_price", "divergent_price", "not_reproduced", "not_reproduced_nonrail"}

def official_source(value):
    if not isinstance(value, str):
        return False
    try:
        p = urlsplit(value)
        host = p.hostname or ""
        return p.scheme == "https" and not p.username and not p.password and p.port in (None, 443) and any(host == d or host == "www." + d or (d == "bahn.de" and host == "int.bahn.de") or (d == "sbb.ch" and host == "network.sbb.ch") or (d == "b-europe.com" and host == "travel.b-europe.com") for d in DOMAINS)
    except ValueError:
        return False

def official_regional_product_source(value):
    """Allow the exact Cars Fluo tariff publication only for regional products."""
    return official_source(value) or value == "https://www.fluo.grandest.fr/cars-fluo/"


def pair(row):
    return canonical_place(row["origin_id"]), canonical_place(row["destination_id"])

def _unique(values):
    normalized = [canonical_place(x) for x in values]
    if len(set(normalized)) != len(normalized):
        raise ValueError("Aliases duplicados no escopo")
    return set(normalized)

def _day(value):
    parsed = date.fromisoformat(value)
    if parsed.isoformat() != value:
        raise ValueError("Data inválida")
    return parsed

def validate_catalog_scope(bases, destinations):
    from base_research_expanded_model import load_research
    from trip01_supplemental_discovery import build_exploration_discovery
    countries = {"França":"FR", "Alemanha":"DE", "Suíça":"CH", "Luxemburgo":"LU",
                 "Bélgica":"BE", "Países Baixos":"NL", "Holanda":"NL"}
    base_catalog = {canonical_place(r["id"]): countries.get(r["country"]) for r in load_research(include_candidates=True)["cities"]}
    dest_catalog = {canonical_place(r["id"]): countries.get(r["country"]) for r in build_exploration_discovery()["destinations"]}
    # Bern is a historical research endpoint, not yet a tourism catalog entry.
    # SBB documents its Swiss identity; do not add it to discovery or DATA24.
    # https://www.sbb.ch/en/travel-information/stations/find-station/bern-station.html
    research_only = {"bern": "CH"}
    mismatches = []
    for b in sorted(bases):
        if base_catalog.get(b) != "FR":
            mismatches.append(f"base {b}: {base_catalog.get(b)}")
    for d in sorted(destinations):
        actual = dest_catalog.get(d, research_only.get(d))
        if actual != COUNTRIES[d]:
            mismatches.append(f"destino {d}: {actual} != {COUNTRIES[d]}")
    if mismatches:
        raise ValueError("Identidade ou país divergente do catálogo: " + "; ".join(mismatches))

def validate_review(row, checked):
    review = row["review"]
    if not isinstance(review, dict) or not official_source(review.get("source_url")):
        raise ValueError("Fonte de revisão inválida")
    research = _day(review["researched_at"])
    capture = review["source_capture_date"]
    if research > checked or research > _day(row["travel_date"]) or (capture is not None and _day(capture) > research):
        raise ValueError("Data de revisão inválida")
    amount = review["amount_minor"]
    if amount is not None and (type(amount) is not int or amount <= 0):
        raise ValueError("Preço revisado inválido")
    mode = review["transport_mode"]
    if pair(review) != pair(row) or _day(review["travel_date"]) != _day(row["travel_date"]):
        raise ValueError("Identidade, direção ou data de revisão inválida")
    unit = (review["currency"], review["passengers"], review["direction"], review["kind"])
    expected_unit = (row["currency"], row["passengers"], row["direction"], row["kind"])
    if mode == "rail_label" and amount is not None:
        if (unit != expected_unit or type(review["passengers"]) is not int
                or review["unit_provenance"] != "matching_observed_calendar"):
            raise ValueError("Moeda, direção ou unidade de revisão incompatível")
    elif unit != (None, None, None, None) or review["unit_provenance"] != "not_documented":
        raise ValueError("Unidade de revisão não documentada")
    expected = ("not_reproduced_nonrail" if mode == "bus" else
                "not_reproduced" if mode != "rail_label" or amount is None else
                "corroborated_price" if amount == row["amount_minor"] else "divergent_price")
    if mode not in ("bus", "rail_label", "unknown") or row["status"] != expected or not review.get("note"):
        raise ValueError("Classificação de revisão inconsistente")

def _validate_return_references(rows, checked):
    """Complementary reverse calendar evidence, outside the historic outbound scope."""
    seen = {}
    for r in rows:
        origin, dest = pair(r)
        travel, research = _day(r["travel_date"]), _day(r["researched_at"])
        capture = r["source_capture_date"]
        if (origin != "paris" or dest not in BASES
                or r["source_url"] != f"https://www.sncf-connect.com/train/trajet/paris/{dest}"
                or r["origin_country"] != "FR" or r["destination_country"] != "FR"
                or research > travel or research > checked
                or (capture is not None and _day(capture) > research)
                or type(r["amount_minor"]) is not int or r["amount_minor"] <= 0
                or r["currency"] != "EUR" or r["kind"] != "advertised_from"
                or type(r["passengers"]) is not int or r["passengers"] != 1
                or r["direction"] != "oneway" or r["fare_class"] != "second"
                or r["transport_mode"] != "rail_label" or r["status"] != "observed_calendar"
                or r["valid_for_2027"] is not False or any(r[k] is not None for k in
                    ("discount_eligibility", "mandatory_fees_included", "availability",
                     "service_id", "review", "passenger_profile", "actual_operator"))
                or not r["evidence_note"] or not r["commercial_brand"]):
            raise ValueError("Referência indicativa de retorno inválida")
        key = (origin, dest, travel, research, capture, r["source_url"], r["commercial_brand"])
        if key in seen:
            raise ValueError("Referência de retorno duplicada" if seen[key] == r["amount_minor"]
                             else "Conflito de preço de retorno na mesma captura")
        seen[key] = r["amount_minor"]


def _fin18_calendar_pair(origin, dest):
    # SNCF calendar admission includes international endpoints with established URL slugs.
    bases = {"colmar", "selestat", "strasbourg", "mulhouse", "metz", "saverne",
             "saint_louis", "benfeld", "brumath", "rouffach", "barr", "chatenois",
             "haguenau", "thionville", "belfort"}
    destinations = {"belfort", "colmar", "haut_koenigsbourg", "obernai",
                    "paris", "riquewihr", "strasbourg", "amsterdam", "basel"}
    return origin != dest and ((origin in bases and dest in destinations)
                               or (dest in bases and origin in destinations))


def _validate_additional_directions(rows, checked, *, fin18=False):
    """FIN06C2 bounded directions; preserve the original DATA26B1 denominator."""
    priority={"metz","mulhouse","strasbourg","colmar"}
    endpoints=priority|{"paris","basel","obernai","belfort","amsterdam"}
    seen=set()
    for r in rows:
        origin,dest=pair(r)
        travel,research=_day(r["travel_date"]),_day(r["researched_at"])
        countries=lambda ident: {"basel":"CH","amsterdam":"NL"}.get(ident,"FR")
        slug=lambda ident: {"basel": "bale", "saint_louis": "saint-louis"}.get(ident, ident)
        parsed=urlsplit(r["source_url"])
        expected=f"/train/trajet/{slug(origin)}/{slug(dest)}"
        if (origin==dest or (not _fin18_calendar_pair(origin, dest) if fin18 else (not {origin,dest}<=endpoints or not {origin,dest}&priority))
                or r["origin_country"]!=countries(origin) or r["destination_country"]!=countries(dest)
                or not official_source(r["source_url"]) or parsed.hostname!="www.sncf-connect.com"
                or parsed.path not in {expected,"/fr-ch"+expected} or parsed.query or parsed.fragment
                or research>travel or research>checked or r["source_capture_date"] is not None
                or type(r["amount_minor"]) is not int or r["amount_minor"]<=0
                or r["currency"]!="EUR" or type(r["passengers"]) is not int or r["passengers"]!=1
                or r["direction"]!="oneway" or r["fare_class"]!="second"
                or r["kind"]!="advertised_from" or r["transport_mode"]!="rail_label"
                or r["status"]!="observed_calendar" or r["valid_for_2027"] is not False
                or any(r[k] is not None for k in ("discount_eligibility","mandatory_fees_included",
                    "availability","service_id","review","passenger_profile","actual_operator"))
                or not r["commercial_brand"] or not r["evidence_note"] or not r["distributor"]):
            raise ValueError("Referência FIN18 direcional inválida" if fin18 else "Referência FIN06C2 direcional inválida")
        key=(origin,dest,travel,research,r["commercial_brand"])
        if key in seen:
            raise ValueError("Referência FIN06C2 duplicada ou conflitante")
        seen.add(key)


def _validate_regional_products(rows, checked):
    """Published product conditions, never fare quotes or a savings calculator."""
    fields = {"id", "name", "operator", "source_url", "additional_source_urls",
              "checked_at", "amount_minor", "currency", "price_kind", "price_unit",
              "group_min", "group_max", "couple_use", "fare_class", "validity",
              "geography", "modes", "reservations", "conditions", "valid_for_2027"}
    seen = set()
    for r in rows:
        if not isinstance(r, dict) or set(r) != fields:
            raise ValueError("Produto regional inválido")
        if (not r["id"] or r["id"] in seen or not official_regional_product_source(r["source_url"])
                or not isinstance(r["additional_source_urls"], list)
                or any(not official_regional_product_source(u) for u in r["additional_source_urls"])
                or _day(r["checked_at"]) > checked or r["valid_for_2027"] is not False
                or any(not isinstance(r[k], str) or not r[k].strip() for k in
                       ("name", "operator", "validity", "geography", "conditions"))
                or r["fare_class"] not in (None, "second", "first", "both")
                or r["couple_use"] not in ("group_allowed", "individual_ticket", "requires_children", "unknown")
                or not isinstance(r["modes"], list) or not r["modes"]
                or set(r["modes"]) - {"rail", "bus", "tram", "boat"}
                or r["reservations"] is not None and not isinstance(r["reservations"], str)):
            raise ValueError("Proveniência ou condições de produto regional inválidas")
        size = (r["group_min"], r["group_max"])
        if size != (None, None) and (any(type(n) is not int for n in size)
                or not 1 <= size[0] <= size[1] <= 5):
            raise ValueError("Grupo de produto regional inválido")
        if (r["couple_use"] == "group_allowed" and (size == (None, None) or not size[0] <= 2 <= size[1])
                or r["couple_use"] == "individual_ticket" and size != (1, 1)
                or r["couple_use"] == "requires_children" and size != (4, 4)):
            raise ValueError("Elegibilidade do produto incompatível com o grupo")
        if r["amount_minor"] is None:
            if (r["currency"], r["price_kind"], r["price_unit"]) != (None, "not_published", None):
                raise ValueError("Preço de produto não publicado")
        elif (type(r["amount_minor"]) is not int or r["amount_minor"] <= 0
              or r["currency"] not in ("EUR", "CHF", "GBP")
              or r["price_kind"] not in ("fixed", "from")
              or r["price_unit"] not in ("person_day", "group_day", "person_roundtrip", "person_year")):
            raise ValueError("Unidade ou preço de produto regional inválido")
        if r["price_unit"] == "person_year" and (r["couple_use"] != "individual_ticket"
                or size != (1, 1) or r["price_kind"] != "fixed"):
            raise ValueError("Cartão anual deve ter preço fixo por titular")
        if r["price_unit"] == "group_day" and r["couple_use"] == "individual_ticket":
            raise ValueError("Unidade de produto incompatível")
        seen.add(r["id"])


def validate_published_directional_tariffs(rows, checked):
    """FIN10 bounded operator tariff table; not calendar observations/quotes."""
    fields={"origin_id","destination_id","origin_station","destination_station","currency",
            "amount_minor","passengers","direction","fare_class","valid_from","valid_until",
            "researched_at","source_url","source_page","evidence_note","operator","tax_included"}
    stations={"interlaken":"Interlaken Ost","lauterbrunnen":"Lauterbrunnen","wengen":"Wengen"}
    seen=set()
    for row in rows:
        if set(row)!=fields:
            raise ValueError("Campos de tarifa publicada inválidos")
        origin,dest=pair(row)
        key=(origin,dest,row["valid_from"],row["valid_until"])
        if (origin==dest or not {origin,dest}<=set(stations) or key in seen
                or row["origin_station"]!=stations[origin] or row["destination_station"]!=stations[dest]
                or row["operator"]!="Jungfrau Railways" or row["source_url"]!=
                    "https://dam.media.jungfrau.ch/image/upload/v1796629497/Jungfraubahnen_Fahrpreise_Preisliste_2027.pdf"
                or type(row["source_page"]) is not int or row["source_page"]!=(2 if origin=="wengen" else 1)
                or row["currency"]!="CHF" or type(row["amount_minor"]) is not int or row["amount_minor"]<=0
                or type(row["passengers"]) is not int or row["passengers"]!=1 or row["direction"]!="oneway"
                or row["fare_class"]!="second" or row["tax_included"] is not True
                or not isinstance(row["evidence_note"],str) or not row["evidence_note"].strip()
                or _day(row["researched_at"])>checked
                or _day(row["valid_from"])>_day(row["valid_until"])):
            raise ValueError("Tarifa publicada FIN10 inválida")
        seen.add(key)


def validate_observed_regular_directions(rows, checked):
    """FIN11A: dated regular offers, separate products, not annual tariffs."""
    fields={"origin_id","destination_id","origin_station","destination_station",
            "travel_date","source_url","products","amount_minor","currency",
            "passengers","direction","fare_class","discount_eligibility",
            "researched_at","operator","offer","through_ticket","evidence_note"}
    stations={"colmar":"Colmar","interlaken":"Interlaken Ost"}
    seen=set()
    for r in rows:
        if not isinstance(r,dict) or set(r)!=fields:
            raise ValueError("Campos da observação FIN11A inválidos")
        origin,dest=pair(r)
        key=(origin,dest,r["travel_date"],r["researched_at"])
        if (origin==dest or set((origin,dest))!=set(stations) or key in seen
                or r["origin_station"]!=stations[origin] or r["destination_station"]!=stations[dest]
                or r["operator"]!="SBB" or r["offer"]!="regular" or r["through_ticket"] is not False
                or r["currency"]!="CHF" or type(r["amount_minor"]) is not int or r["amount_minor"]<=0
                or type(r["passengers"]) is not int or r["passengers"]!=1
                or r["direction"]!="oneway" or r["fare_class"]!="second"
                or r["discount_eligibility"]!="none"
                or _day(r["researched_at"])>min(checked,_day(r["travel_date"]))
                or not official_source(r["source_url"]) or urlsplit(r["source_url"]).hostname!="www.sbb.ch"
                or not isinstance(r["evidence_note"],str) or not r["evidence_note"].strip()):
            raise ValueError("Observação FIN11A incompatível")
        from urllib.parse import parse_qs
        query=parse_qs(urlsplit(r["source_url"]).query)
        source_day="day" if origin=="colmar" else "retDay"
        if query.get(source_day)!=[r["travel_date"]]:
            raise ValueError("Data da consulta FIN11A incompatível")
        products=r["products"]
        if not isinstance(products,list) or len(products)!=2:
            raise ValueError("Produtos da observação FIN11A inválidos")
        for leg,(a,b) in zip(products,((origin,"basel"),("basel",dest))):
            if (not isinstance(leg,dict) or set(leg)!={"origin_id","destination_id","amount_minor","label"}
                    or (leg["origin_id"],leg["destination_id"])!=(a,b)
                    or type(leg["amount_minor"]) is not int or leg["amount_minor"]<=0
                    or leg["label"]!=("Tarif Normal" if "colmar" in (a,b) else "Regular offer International")):
                raise ValueError("Trecho da observação FIN11A inválido")
        if sum(p["amount_minor"] for p in products)!=r["amount_minor"]:
            raise ValueError("Preço FIN11A não reconciliado")
        seen.add(key)


# Dated official TER results for two adults, unlike one-adult calendar minima.
FIN18_TER_STATIONS = {"barr": "Barr", "benfeld": "Benfeld", "brumath": "Brumath",
                      "colmar": "Colmar", "haguenau": "Haguenau", "obernai": "Obernai",
                      "selestat": "Sélestat", "rouffach": "Rouffach",
                      "strasbourg": "Strasbourg", "saverne": "Saverne",
                      "belfort": "Belfort-Ville", "saint_louis": "Saint-Louis",
                      "mulhouse": "Mulhouse", "metz": "Metz", "thionville": "Thionville",
                      "basel": "Basel SBB"}


def validate_fin18_ter_regular_directions(rows, checked):
    from datetime import time
    from urllib.parse import parse_qs
    fields = {"origin_id", "destination_id", "origin_station", "destination_station",
              "travel_date", "departure_local", "arrival_local", "service_ids",
              "adult_amount_minor", "amount_minor", "currency", "passengers",
              "direction", "fare_class", "fare_profile", "discount_eligibility",
              "operator", "commercial_brand", "through_ticket", "researched_at",
              "source_url", "valid_for_2027", "evidence_note"}
    if not isinstance(rows, list):
        raise ValueError("Coleção TER FIN18 inválida")
    seen = set()
    for r in rows:
        if not isinstance(r, dict) or set(r) != fields:
            raise ValueError("Campos TER FIN18 inválidos")
        origin, dest = pair(r)
        url = urlsplit(r["source_url"]) if official_source(r["source_url"]) else None
        query = parse_qs(url.query) if url else {}
        if (origin == dest or not _fin18_calendar_pair(origin, dest)
                or origin not in FIN18_TER_STATIONS or dest not in FIN18_TER_STATIONS
                or (r["origin_id"], r["destination_id"]) != (origin, dest)
                or r["origin_station"] != FIN18_TER_STATIONS[origin]
                or r["destination_station"] != FIN18_TER_STATIONS[dest]
                or url is None or url.hostname != "www.ter.sncf.com"
                or url.path != "/grand-est/offers" or url.fragment
                or set(query) != {"search"} or len(query["search"]) != 1
                or not query["search"][0]
                or r["operator"] != "SNCF Voyageurs" or r["commercial_brand"] != "Fluo"
                or r["fare_profile"] != "Tarif Normal" or r["fare_class"] != "second"
                or r["discount_eligibility"] != "none" or r["direction"] != "oneway"
                or r["currency"] != "EUR" or type(r["passengers"]) is not int
                or r["passengers"] != 2 or r["through_ticket"] is not True
                or r["valid_for_2027"] is not False
                or any(type(r[k]) is not int or r[k] <= 0
                       for k in ("amount_minor", "adult_amount_minor"))
                or r["amount_minor"] != 2 * r["adult_amount_minor"]
                or _day(r["researched_at"]) > min(checked, _day(r["travel_date"]))
                or not isinstance(r["service_ids"], list) or not r["service_ids"]
                or any(not isinstance(s, str) or not s.isascii() or not s.isdigit()
                       for s in r["service_ids"])
                or len(set(r["service_ids"])) != len(r["service_ids"])
                or not isinstance(r["evidence_note"], str) or not r["evidence_note"].strip()):
            raise ValueError("Observação TER FIN18 incompatível")
        try:
            start, end = (time.fromisoformat(r[k]) for k in ("departure_local", "arrival_local"))
        except (TypeError, ValueError) as exc:
            raise ValueError("Horário TER FIN18 inválido") from exc
        if (start >= end or start.strftime("%H:%M") != r["departure_local"]
                or end.strftime("%H:%M") != r["arrival_local"]):
            raise ValueError("Horário TER FIN18 inválido")
        key = (origin, dest, r["travel_date"], r["departure_local"], r["researched_at"])
        if key in seen:
            raise ValueError("Observação TER FIN18 duplicada")
        seen.add(key)


# Published French operator tariff intervals: exact station, not a dated offer.
FIN18_RANGE_SOURCE = "https://www.data.gouv.fr/api/1/datasets/r/cffcec3b-1c13-4e92-b530-1db00bb3ac1b"
FIN18_RANGE_SHA256 = "bb64b9e744066b343fc15de2a2793ce1be0995e1ddc19b6fa649d457b2980bbe"
FIN18_RANGE_STATIONS = {
    "87113001": ("paris", "PARIS EST"),
    "87182014": ("colmar", "COLMAR"),
    "87182063": ("mulhouse", "MULHOUSE VILLE"),
    "87184002": ("belfort", "BELFORT VILLE"),
    "87191007": ("thionville", "THIONVILLE"),
    "87192039": ("metz", "METZ VILLE"),
    "87212027": ("strasbourg", "STRASBOURG"),
    "87212225": ("saverne", "SAVERNE"),
    "87214056": ("selestat", "SELESTAT"),
    "87300822": ("belfort", "BELFORT-MONTBELIARD TGV"),
    "87686006": ("paris", "PARIS GARE DE LYON"),
}


def validate_fin18_published_ranges(rows, checked):
    """SNCF Voyageurs ODbL tariff extract, bounded to the documented snapshot."""
    fields = {"origin_id", "destination_id", "origin_station", "destination_station", "origin_uic", "destination_uic", "operator", "fare_class", "fare_profile", "amount_min_minor", "amount_max_minor", "currency", "passengers", "direction", "valid_from", "valid_until", "researched_at", "source_url", "source_sha256", "license", "valid_for_2027"}
    if not isinstance(rows, list):
        raise ValueError("Coleção FIN18 de faixas inválida")
    seen = set()
    for r in rows:
        if not isinstance(r, dict) or set(r) != fields:
            raise ValueError("Campos de faixa FIN18 inválidos")
        origin, dest = pair(r)
        key = (r["origin_uic"], r["destination_uic"], r["operator"])
        if (not _fin18_calendar_pair(origin, dest) or key in seen
                or FIN18_RANGE_STATIONS.get(r["origin_uic"]) != (origin, r["origin_station"])
                or FIN18_RANGE_STATIONS.get(r["destination_uic"]) != (dest, r["destination_station"])
                or r["origin_id"] != origin or r["destination_id"] != dest
                or r["operator"] not in ("TGV INOUI", "OUIGO")
                or r["fare_class"] != "second" or r["fare_profile"] != "Tarif Normal"
                or r["currency"] != "EUR" or type(r["passengers"]) is not int
                or r["passengers"] != 1 or r["direction"] != "oneway"
                or any(type(r[k]) is not int for k in ("amount_min_minor", "amount_max_minor"))
                or not 0 < r["amount_min_minor"] <= r["amount_max_minor"]
                or r["valid_from"] != {"TGV INOUI": "2026-04-01", "OUIGO": "2026-01-02"}[r["operator"]]
                or r["valid_until"] is not None or r["valid_for_2027"] is not False
                or not _day(r["valid_from"]) <= _day(r["researched_at"]) <= checked
                or r["researched_at"] != "2026-12-20"
                or r["source_url"] != FIN18_RANGE_SOURCE
                or r["source_sha256"] != FIN18_RANGE_SHA256 or r["license"] != "ODbL-1.0"):
            raise ValueError("Faixa regular FIN18 incompatível")
        seen.add(key)


def validate_fin18_regional_corridors(rows, products):
    """Curated geographic pass candidates, never demonstrated service coverage."""
    if not isinstance(rows, list):
        raise ValueError("Coleção FIN18 de corredores inválida")
    ids = {p["id"] for p in products}
    bases = {"colmar", "selestat", "strasbourg", "mulhouse", "metz", "saverne",
             "saint_louis", "benfeld", "brumath", "rouffach", "barr", "haguenau", "thionville"}
    destinations = {"basel", "paris", "freiburg", "riquewihr", "haut_koenigsbourg",
                    "colmar", "obernai", "strasbourg"}
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"base_id", "destination_id", "product_ids"}:
            raise ValueError("Campos de corredor FIN18 inválidos")
        base, dest, candidates = row["base_id"], row["destination_id"], row["product_ids"]
        if (not isinstance(base, str) or not isinstance(dest, str)
                or base not in bases or dest not in destinations or base == dest
                or (base, dest) in seen
                or not isinstance(candidates, list) or not candidates
                or any(not isinstance(p, str) or p not in ids for p in candidates)
                or len(set(candidates)) != len(candidates)):
            raise ValueError("Escopo ou produtos de corredor FIN18 inválidos")
        seen.add((base, dest))



# Explicit official route/price provenance; do not reuse a network tariff for
# a line that has not been independently mapped in the FIN18 research scope.
FIN18_SURFACE_SCOPE = {
    "3": {
        "pair": [
            "basel",
            "saint_louis"
        ],
        "mode": "tram",
        "operator": "TNW / BVB / Distribus",
        "source": "https://www.tnw.ch/tickets-preise/grenzueberschreitende-angebote/angebote-ch-f/tarif-inlfex-basel-saint-louis",
        "route": [
            "https://www.tnw.ch/assets/images/content/T651.0_2026_Version_Final_DL.pdf#page=51"
        ],
        "markets": {
            "FR": "EUR",
            "CH": "CHF"
        },
        "stops": {
            "saint_louis": "Gare de Saint-Louis",
            "basel": "Basel Barfüsserplatz"
        }
    },
    "257": {
        "pair": [
            "obernai",
            "strasbourg"
        ],
        "mode": "bus",
        "operator": "Car Fluo 67 / CTBR",
        "source": "https://www.ctbr67.fr/wp-content/uploads/2026/08/67R257.pdf",
        "route": [
            "https://www.ctbr67.fr/wp-content/uploads/2026/08/67R257.pdf"
        ],
        "markets": {
            "FR": "EUR"
        },
        "stops": {
            "strasbourg": "Strasbourg Les Halles Square",
            "obernai": "Obernai Freppel - Gare"
        }
    },
    "500": {
        "pair": [
            "haut_koenigsbourg",
            "selestat"
        ],
        "mode": "bus",
        "operator": "Car Fluo 67",
        "source": "https://www.haut-koenigsbourg.fr/les-actualites/la-navette-du-haut-koenigsbourg-infos-2026/",
        "route": [
            "https://www.haut-koenigsbourg.fr/infos-pratiques/la-navette-du-haut-koenigsbourg-l500/"
        ],
        "markets": {
            "FR": "EUR"
        },
        "stops": {
            "selestat": "Sélestat Gare",
            "haut_koenigsbourg": "Château Haut-Koenigsbourg"
        }
    },
    "816": {
        "pair": [
            "colmar",
            "riquewihr"
        ],
        "mode": "bus",
        "operator": "Car Fluo 68",
        "source": "https://www.fluo.grandest.fr/cars-fluo/",
        "route": [
            "https://services.fluo.grandest.fr/en/schedules/line/30671?direction=RETURN",
            "https://services.fluo.grandest.fr/fr/schedules/line/30671"
        ],
        "markets": {
            "FR": "EUR"
        },
        "stops": {
            "colmar": "Colmar Gare SNCF",
            "riquewihr": "Riquewihr Poste"
        }
    },
    "830": {
        "pair": [
            "colmar",
            "rouffach"
        ],
        "mode": "bus",
        "operator": "Car Fluo 68 / LK",
        "source": "https://www.fluo.grandest.fr/cars-fluo/",
        "route": [
            "https://www.cc-paysderouffach-vignobles-chateaux.fr/wp-content/uploads/2026/09/830.pdf"
        ],
        "markets": {
            "FR": "EUR"
        },
        "stops": {
            "rouffach": "Rouffach CHS",
            "colmar": "Colmar Gare SNCF"
        }
    }
}


def validate_fin18_surface_fares(rows, checked):
    fields = {"origin_id", "destination_id", "origin_stop", "destination_stop",
              "line", "mode", "operator", "amount_minor", "currency",
              "purchase_market", "passengers", "direction", "source_url",
              "route_source_url", "checked_at", "valid_from", "valid_for_2027",
              "conditions"}
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) != fields:
            raise ValueError("Campos de tarifa de superfície FIN18 inválidos")
        if any(not isinstance(row[k], str) for k in
               ("line", "origin_id", "destination_id", "purchase_market", "currency")):
            raise ValueError("Identidade de superfície FIN18 inválida")
        spec = FIN18_SURFACE_SCOPE.get(row["line"])
        origin, dest = row["origin_id"], row["destination_id"]
        key = (origin, dest, row["line"], row["purchase_market"])
        if (not spec or sorted((origin, dest)) != spec["pair"] or key in seen
                or row["origin_stop"] != spec["stops"][origin]
                or row["destination_stop"] != spec["stops"][dest]
                or row["mode"] != spec["mode"] or row["operator"] != spec["operator"]
                or row["source_url"] != spec["source"]
                or row["route_source_url"] not in spec["route"]
                or row["purchase_market"] not in spec["markets"]
                or spec["markets"][row["purchase_market"]] != row["currency"]
                or (row["line"] == "816" and row["route_source_url"] !=
                    spec["route"][0 if origin == "colmar" else 1])
                or type(row["amount_minor"]) is not int or row["amount_minor"] <= 0
                or type(row["passengers"]) is not int or row["passengers"] != 1
                or row["direction"] != "oneway" or row["valid_for_2027"] is not False
                or _day(row["checked_at"]) > checked
                or (row["valid_from"] is not None
                    and _day(row["valid_from"]) > _day(row["checked_at"]))
                or not isinstance(row["conditions"], str) or not row["conditions"].strip()):
            raise ValueError("Tarifa de superfície FIN18 incompatível")
        seen.add(key)



# Explicit connection chains, separate from direct surface fare evidence.
# Only the documented network ticket is charged; domestic free legs are
# not standalone zero-price observations in the FIN18 fare matrix.
FIN18_SURFACE_CONNECTION_SCOPE = [
    {
        "origin": "benfeld",
        "destination": "obernai",
        "kind": "network_single",
        "fare": "https://www.fluo.grandest.fr/tarifs/?sf_paged=3",
        "free": None,
        "amount": 300,
        "legs": [
            [
                "263",
                "bus",
                "Benfeld Gare",
                "Erstein Gare",
                "https://www.ctbr67.fr/wp-content/uploads/2026/08/67R263.pdf"
            ],
            [
                "262",
                "bus",
                "Erstein Gare",
                "Obernai Freppel - Gare",
                "https://www.ctbr67.fr/wp-content/uploads/2026/08/67R262-1.pdf"
            ]
        ]
    },
    {
        "origin": "saverne",
        "destination": "strasbourg",
        "kind": "network_single",
        "fare": "https://www.fluo.grandest.fr/tarifs/?sf_paged=3",
        "free": None,
        "amount": 300,
        "legs": [
            [
                "404",
                "bus",
                "Saverne Gare Routière",
                "Truchtersheim Collège du Kochersberg",
                "https://www.ctbr67.fr/wp-content/uploads/2026/08/67R404.pdf"
            ],
            [
                "220",
                "bus",
                "Truchtersheim Collège du Kochersberg",
                "Strasbourg Les Halles Sébastopol",
                "https://www.ctbr67.fr/wp-content/uploads/2026/08/67R220.pdf"
            ]
        ]
    },
    {
        "origin": "thionville",
        "destination": "vianden",
        "kind": "crossborder_2h_plus_free_domestic",
        "fare": "https://www.mobiliteit.lu/fr/tarifs-et-infos-pratiques/frontaliers/",
        "free": "https://www.mobiliteit.lu/en/fares-and-practical-information/free-public-transport-and-fares/",
        "amount": 300,
        "legs": [
            [
                "501",
                "bus",
                "Thionville Foch Kiosque",
                "Kirchberg Luxexpo",
                "https://www.mobiliteit.lu/fr/lignes-et-plans/toutes-les-lignes/ligne/501/"
            ],
            [
                "T1",
                "tram",
                "Kirchberg Luxexpo",
                "Luxembourg Gare Centrale",
                "https://www.mobiliteit.lu/en/lines-and-maps/all-lines/line-details/tram-t1-luxtram/"
            ],
            [
                "10",
                "rail",
                "Luxembourg Gare Centrale",
                "Ettelbruck Gare",
                "https://www.mobiliteit.lu/en/lines-and-maps/all-lines/line-details/train-10-cfl/"
            ],
            [
                "180",
                "bus",
                "Ettelbruck Gare",
                "Vianden Gare",
                "https://www.mobiliteit.lu/fr/lignes-et-plans/toutes-les-lignes/ligne/bus-180-rgtr/"
            ]
        ]
    },
    {
        "origin": "brumath",
        "destination": "strasbourg",
        "kind": "network_combined_cts",
        "fare": "https://www.ctbr67.fr/tarifs/voyageurs-occasionnels/billet-unitaire/",
        "free": None,
        "amount": 350,
        "legs": [
            [
                "201",
                "bus",
                "Brumath Hôtel de ville",
                "Hœnheim Gare",
                "https://www.ctbr67.fr/wp-content/uploads/2026/08/67R201.pdf"
            ],
            [
                "B",
                "tram",
                "Hœnheim Gare",
                "Strasbourg République",
                "https://carto.cts-strasbourg.eu/public-transport/lines/6612/backward/281617"
            ]
        ]
    },
    {
        "origin": "chatenois",
        "destination": "haut_koenigsbourg",
        "kind": "network_single",
        "fare": "https://storage.googleapis.com/is-wp-130-prod/uploads-prod/2026/03/guide-des-tarifs-fluo67-mars2026.pdf",
        "free": None,
        "amount": 300,
        "legs": [
            [
                "510",
                "bus",
                "Châtenois Ancienne gare",
                "Sélestat Gare SNCF",
                "https://img-scoop-cms.airweb.fr/uploads/sites/49/Ligne-510-fluo-grand-est-1.pdf"
            ],
            [
                "500",
                "bus",
                "Sélestat Gare SNCF",
                "Haut-Koenigsbourg Château",
                "https://www.haut-koenigsbourg.fr/media/gduhsbbx/chateau-haut-koenigsbourg-ligne-500-fh-2026-web.pdf"
            ]
        ]
    },
    {
        "origin": "rouffach",
        "destination": "riquewihr",
        "kind": "network_single",
        "fare": "https://www.fluo.grandest.fr/cars-fluo/",
        "free": None,
        "amount": 400,
        "legs": [
            [
                "830",
                "bus",
                "Rouffach CHS",
                "Colmar Gare SNCF",
                "https://www.cc-paysderouffach-vignobles-chateaux.fr/wp-content/uploads/2026/09/830.pdf"
            ],
            [
                "816",
                "bus",
                "Colmar Gare SNCF",
                "Riquewihr Poste",
                "https://services.fluo.grandest.fr/en/schedules/line/30671?direction=RETURN"
            ]
        ],
        "reverse_sources": {
            "816": "https://services.fluo.grandest.fr/fr/schedules/line/30671"
        }
    }
]


def validate_fin18_surface_connections(rows, checked):
    fields = {"origin_id", "destination_id", "segments", "amount_minor", "currency",
              "passengers", "direction", "fare_kind", "source_url",
              "free_domestic_source_url", "checked_at", "valid_for_2027", "conditions"}
    index = {}
    for spec in FIN18_SURFACE_CONNECTION_SCOPE:
        for reverse in (False, True):
            a, b = spec["origin"], spec["destination"]
            legs = spec["legs"]
            if reverse:
                a, b = b, a
                legs = [[line, mode, dest, origin,
                         spec.get("reverse_sources", {}).get(line, url)]
                        for line, mode, origin, dest, url in reversed(legs)]
            index[(a, b)] = (spec, [dict(zip(
                ("line", "mode", "origin_stop", "destination_stop", "source_url"), leg))
                for leg in legs])
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) != fields:
            raise ValueError("Campos de conexão FIN18 inválidos")
        if not all(isinstance(row[k], str) for k in ("origin_id", "destination_id")):
            raise ValueError("Identidade de conexão FIN18 inválida")
        pair = row["origin_id"], row["destination_id"]
        if pair not in index or pair in seen:
            raise ValueError("Escopo de conexão FIN18 inválido")
        spec, legs = index[pair]
        if (row["segments"] != legs or row["fare_kind"] != spec["kind"]
                or row["source_url"] != spec["fare"]
                or row["free_domestic_source_url"] != spec["free"]
                or type(row["amount_minor"]) is not int
                or row["amount_minor"] != spec["amount"] or row["currency"] != "EUR"
                or type(row["passengers"]) is not int or row["passengers"] != 1
                or row["direction"] != "oneway" or row["valid_for_2027"] is not False
                or _day(row["checked_at"]) > checked
                or not isinstance(row["conditions"], str) or not row["conditions"].strip()):
            raise ValueError("Tarifa de conexão FIN18 incompatível")
        seen.add(pair)


def validate_fare_references(data):
    if type(data["schema_version"]) is not int or data["schema_version"] != 2:
        raise ValueError("Versão inválida")
    checked = _day(data["checked_at"])
    scope = data["scope"]
    bases, destinations, batch = (_unique(scope[k]) for k in ("bases", "destinations", "batch_destinations"))
    if bases != BASES or destinations != set(COUNTRIES) or not batch or not batch <= destinations:
        raise ValueError("Escopo histórico inválido")
    validate_catalog_scope(bases, destinations)
    universe = {(b,d) for b in bases for d in batch}
    covered, seen, gaps = set(), {}, set()
    for r in data["references"]:
        p = pair(r)
        if p not in universe or r["origin_country"] != "FR" or r["destination_country"] != COUNTRIES[p[1]] or not official_source(r["source_url"]):
            raise ValueError("Identidade ou fonte inválida")
        travel, research = _day(r["travel_date"]), _day(r["researched_at"])
        capture = r["source_capture_date"]
        if research > travel or research > checked or (capture is not None and _day(capture) > research):
            raise ValueError("Datas inconsistentes")
        if (type(r["amount_minor"]) is not int or r["amount_minor"] <= 0
            or r["currency"] not in ("EUR", "CHF", "GBP") or r["kind"] != "advertised_from"
            or type(r["passengers"]) is not int or r["passengers"] != 1 or r["direction"] != "oneway"
            or r["valid_for_2027"] is not False or any(r[k] is not None for k in
               ("discount_eligibility", "mandatory_fees_included", "availability", "service_id"))
            or not r["evidence_note"] or not r["distributor"]):
            raise ValueError("Referência inválida")
        status = r["status"]
        if status == "observed_calendar":
            if r["transport_mode"] != "rail_label" or r["review"] is not None or r["fare_class"] not in (None,"second","first"):
                raise ValueError("Modalidade ou estado inválido")
            covered.add(p)
        elif status not in HISTORICAL or r["transport_mode"] != "unknown" or not r["review"]:
            raise ValueError("Histórico inválido")
        if status in HISTORICAL:
            validate_review(r, checked)
        # Price is the observation's value, not its identity. Historical
        # claims and a newly observed calendar remain separate evidence layers.
        key = (p, travel, research, capture, r["source_url"], r["commercial_brand"],
               r["currency"], r["passengers"], r["direction"], r["kind"], r["fare_class"],
               "historical" if status in HISTORICAL else "calendar")
        if key in seen:
            if seen[key] != r["amount_minor"]:
                raise ValueError("Conflito de preço na mesma captura")
            raise ValueError("Observação duplicada")
        seen[key] = r["amount_minor"]
    # Revisions marked comparable must have an independent calendar row
    # with exactly the reviewed terms, not merely a matching number.
    for r in data["references"]:
        review = r.get("review")
        if not review or review["unit_provenance"] != "matching_observed_calendar":
            continue
        if not any(c["status"] == "observed_calendar" and pair(c) == pair(r)
                   and all(c[k] == review[k] for k in (
                       "travel_date", "researched_at", "source_capture_date", "source_url",
                       "amount_minor", "commercial_brand", "currency", "passengers",
                       "direction", "kind"))
                   for c in data["references"]):
            raise ValueError("Revisão inconsistente: calendário correspondente ausente")
    for g in data["gaps"]:
        p = pair(g)
        reason = g["reason"]
        if p not in universe or p in gaps or p in covered or reason not in GAPS:
            raise ValueError("Lacuna inválida")
        if reason == "research_pending":
            if g["researched_at"] is not None or g["source_url"] is not None:
                raise ValueError("Pesquisa pendente não pode ter consulta")
        elif not g["researched_at"] or _day(g["researched_at"]) > checked or (g["source_url"] is not None and not official_source(g["source_url"])):
            raise ValueError("Proveniência da lacuna inválida")
        gaps.add(p)
    if covered | gaps != universe:
        raise ValueError("Escopo incompleto")
    for check in data["alternative_source_checks"]:
        if pair(check) not in universe or not official_source(check["source_url"]) or _day(check["researched_at"]) > checked or not check["note"]:
            raise ValueError("Consulta alternativa inválida")
    _validate_return_references(data.get("return_references", []), checked)
    _validate_additional_directions(data.get("additional_directional_references", []), checked)
    _validate_additional_directions(data.get("fin18_calendar_references", []), checked, fin18=True)
    validate_fin18_published_ranges(data.get("fin18_published_fare_ranges", []), checked)
    validate_published_directional_tariffs(data.get("published_directional_tariffs", []), checked)
    validate_observed_regular_directions(data.get("observed_regular_directions", []), checked)
    validate_fin18_ter_regular_directions(data.get("fin18_ter_regular_directions", []), checked)
    _validate_regional_products(data.get("regional_products", []), checked)
    validate_fin18_regional_corridors(data.get("fin18_regional_corridors", []),
                                    data.get("regional_products", []))
    validate_fin18_surface_fares(data.get("fin18_surface_fares", []), checked)
    validate_fin18_surface_connections(data.get("fin18_surface_connections", []), checked)
    return data

def load_fare_references(path=PATH):
    return validate_fare_references(json.loads(Path(path).read_text(encoding="utf-8")))

def fare_reference_coverage(data=None, legacy=None, quotes=None):
    data = load_fare_references() if data is None else data
    legacy = load_rail_evidence() if legacy is None else legacy
    quotes = load_rail_fares() if quotes is None else quotes
    scope = data["scope"]
    universe = {(canonical_place(b), canonical_place(d)) for b in scope["bases"] for d in scope["destinations"]}
    batch = {(canonical_place(b), canonical_place(d)) for b in scope["bases"] for d in scope["batch_destinations"]}
    previous = {pair(r) for r in legacy["observations"] if r.get("mode") == "rail"
                and type(r.get("fare_from_eur_person_oneway")) in (int,float)
                and r["fare_from_eur_person_oneway"] > 0 and official_source(r.get("source_url"))
                and r.get("fare_conditions") and r.get("evidence_date")}
    added = {pair(r) for r in data["references"] if r["status"] == "observed_calendar"}
    complete = {pair(r["outbound"]) for r in quotes["records"] if r["scope"] == "roundtrip" and r["complete_documentation"]}
    pending = {pair(g) for g in data.get("gaps", []) if g["reason"] == "research_pending"}
    consulted = {pair(g) for g in data.get("gaps", []) if g["reason"] != "research_pending"}
    def counts(pairs):
        return {"total":len(pairs), "legacy":len(previous & pairs), "with_references":len((previous | added) & pairs),
                "batch_references":len(added & pairs),
                "legacy_overlap":len(previous & added & pairs),
                "net_new_references":len((added - previous) & pairs),
                "legacy_only":len((previous - added) & pairs),
                "complete_roundtrip":len(complete & pairs),
                "pending":len(pending & pairs), "consulted_without_result":len(consulted & pairs)}
    return {"scope":counts(universe), "batch":counts(batch),
            "by_base":{b:counts({p for p in universe if p[0]==b}) for b in sorted({p[0] for p in universe})},
            "by_destination":{d:counts({p for p in universe if p[1]==d}) for d in sorted({p[1] for p in universe})}}
